"""实验的自动化测试，分两层：
1. 组件逻辑：用一个按剧本回复的假模型，测存储、比对、维护、检索、交接的代码逻辑是否正确；
2. 五个实验：用回放模式各跑一遍（回放的是录制好的真实模型运行），检查书中要演示的结论是否成立。

运行：python -m unittest discover -s labs/tests -v
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

from memlab import MemorySystem, handoff                 # noqa: E402
from memlab.llm import Client                            # noqa: E402
from memlab.store import Memory, Store                   # noqa: E402
from memlab.text import BM25, tokenize, jaccard          # noqa: E402


class ScriptedLLM(Client):
    """按顺序返回预先写好的回复，只用来测代码逻辑。"""
    mode = "测试"

    def __init__(self, *replies):
        self.replies = list(replies)

    def complete(self, messages, tools=None, json_mode=False):
        r = self.replies.pop(0)
        return {"message": {"role": "assistant", "content": r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)}, "usage": {}}


def run_lab(name, *args):
    r = subprocess.run([sys.executable, str(LABS / name / "run.py"), "--replay", *args],
                       capture_output=True, text=True, encoding="utf-8", timeout=180)
    if r.returncode != 0:
        raise AssertionError(f"{name} 运行失败：\n{r.stdout[-2000:]}\n{r.stderr}")
    return r.stdout


class TestText(unittest.TestCase):
    def test_tokenize_mixed(self):
        toks = tokenize("升级 lodash 后构建挂了")
        self.assertIn("lodash", toks)
        self.assertIn("构建", toks)

    def test_bm25_ranks_relevant_first(self):
        idx = BM25()
        idx.add(1, "项目用 bun 安装依赖")
        idx.add(2, "用户希望注释用中文")
        self.assertEqual(idx.search("安装依赖")[0][0], 1)

    def test_jaccard(self):
        self.assertGreater(jaccard("注释用中文", "注释一律用中文"), jaccard("注释用中文", "项目用 bun"))


class TestComponents(unittest.TestCase):
    def mem(self, *replies, **kw):
        return MemorySystem(ScriptedLLM(*replies), write_mode="sync", verbose=False, **kw)

    def test_writer_skip(self):
        m = self.mem({"memories": [], "reason": "寒暄"})
        self.assertEqual(m.observe("你好", "u", "p", "2026-12-01T10:00", "t"), [])

    def test_update_invalidates_not_deletes(self):
        m = self.mem({"memories": [{"content": "项目用 pnpm 安装依赖", "kind": "fact", "scope": "project"}]},
                     {"memories": [{"content": "项目改用 bun 安装依赖", "kind": "fact", "scope": "project"}]},
                     {"op": "UPDATE", "target": 1, "reason": "同一件事变了"})
        m.observe("用 pnpm", "u", "p", "2026-12-01T10:00", "t")
        d = m.observe("换成 bun", "u", "p", "2026-12-02T10:00", "t")
        self.assertEqual(d[0].op, "UPDATE")
        old = m.store.get(1)
        self.assertFalse(old.valid)
        self.assertEqual(old.superseded_by, 2)

    def test_forget_really_deletes(self):
        m = self.mem({"memories": [{"content": "用户住在杭州", "kind": "fact"}]},
                     {"memories": [{"content": "用户住在杭州", "kind": "forget"}]},
                     {"op": "DELETE", "target": 1, "reason": "用户要求删除"})
        m.observe("我住杭州", "u", None, "2026-12-01T10:00", "t")
        m.observe("忘掉住址", "u", None, "2026-12-02T10:00", "t")
        self.assertIsNone(m.store.get(1))
        self.assertEqual(m.store.history()[-1]["op"], "DELETE")

    def test_async_write_waits_for_session_end(self):
        m = MemorySystem(ScriptedLLM({"memories": [{"content": "项目用 bun 安装依赖"}]}), write_mode="async", verbose=False)
        m.observe("x", "u", None, "2026-12-01T10:00", "t")
        self.assertEqual(m.store.all(), [])
        m.end_session("2026-12-01T10:30")
        self.assertEqual(len(m.store.all()), 1)

    def test_maintenance_expire_and_merge(self):
        m = self.mem({"rules": [{"from": [2, 3], "rule": "升级依赖前先锁版本"}]})
        s = m.store
        s.add(Memory("这周赶上线", "preference", "u", created_at="2026-12-01T10:00", expires_at="2026-12-07T00:00"))
        s.add(Memory("升级 lodash 挂了", "lesson", "u", created_at="2026-12-02T10:00"))
        s.add(Memory("升级 axios 挂了", "lesson", "u", created_at="2026-12-03T10:00"))
        report = dict(m.maintain("2026-12-08T03:00"))
        self.assertIn("失效", report)
        self.assertIn("合并", report)
        self.assertEqual([x.content for x in s.all(include_invalid=False)], ["升级依赖前先锁版本"])

    def test_scope_filter_and_threshold(self):
        m = self.mem("安装依赖", {"scores": {"2": 0.9}})
        m.store.add(Memory("商城项目用 bun 安装依赖", "fact", "u", "shop", created_at="2026-12-01T10:00"))
        m.store.add(Memory("博客项目用 npm 安装依赖", "fact", "u", "blog", created_at="2026-12-01T10:00"))
        hits, tr = m.retriever.retrieve("博客用什么装依赖", "u", "blog", "2026-12-03T10:00")
        self.assertEqual(tr["in_scope"], 1)
        self.assertEqual([h.memory.content for h in hits], ["博客项目用 npm 安装依赖"])

    def test_no_recall_means_no_injection(self):
        m = self.mem("狗 名字")
        m.store.add(Memory("用户希望注释用中文", "preference", "u", created_at="2026-12-01T10:00"))
        hits, _ = m.retriever.retrieve("我的狗叫什么", "u", None, "2026-12-03T10:00")
        self.assertEqual(hits, [])


class TestHandoff(unittest.TestCase):
    def test_positions(self):
        s = Store()
        s.add(Memory("项目用 bun", "fact", "u", created_at="2026-12-01T10:00"))
        from memlab.retriever import Hit
        hits = [Hit(s.get(1), 1, 1, 1, 3)]
        hist = [{"role": "user", "content": "之前的问题"}, {"role": "assistant", "content": "之前的回答"}]
        a = handoff.build_request("system_each_turn", "系统", hist, "问题", hits)
        b = handoff.build_request("before_user", "系统", hist, "问题", hits)
        self.assertIn("项目用 bun", a[0]["content"])
        self.assertEqual(b[0]["content"], "系统")
        self.assertIn("项目用 bun", b[-2]["content"])
        self.assertEqual(b[:3], [{"role": "system", "content": "系统"}, *hist])


class TestLabsReplay(unittest.TestCase):
    """用回放模式把每个实验跑一遍，检查书中要演示的结论在录制的那次真实运行里成立。"""

    @staticmethod
    def row(out, name):
        return next(l for l in out.splitlines() if l.startswith(name))

    def test_lab01(self):
        out = run_lab("01-context")
        self.assertIn("早已超出窗口", self.row(out, "不处理"))
        for name in ("裁剪", "摘要"):
            self.assertIn("✗", self.row(out, name))
        for name in ("卸载", "隔离"):
            self.assertIn("✓ 原样写出", self.row(out, name))
        self.assertIn("read_file", out)

    def test_lab02(self):
        out = run_lab("02-memory-system")
        self.assertIn("[筛选] 不记", out.split("· 项目的入口文件在 src/main.ts。")[1].split("\n")[1])
        self.assertIn("UPDATE #2", out)
        self.assertIn("NOOP #1", out)
        self.assertIn("DELETE #4", out)
        self.assertIn("[维护流·合并]", out)
        self.assertIn("[维护流·失效]", out)
        install = out.split("帮我把依赖装一下")[1].split("[回答]")[1].split("\n")[0]
        self.assertIn("bun", install)
        blog = out.split("项目 blog ━")[-1].split("[回答]")[1].split("\n")[0]
        self.assertIn("npm", blog)
        self.assertNotIn("bun", blog)
        city = out.split("我住在哪个城市")[1]
        self.assertIn("不知道", city.split("[回答]")[1].split("\n")[0])
        each_turn = out.split("system_each_turn")[1].split("frozen_snapshot")[0]
        self.assertNotRegex(each_turn, r"实际命中缓存 [1-9]")              # 每轮改 system，一次也命中不了

    def test_lab02_sync(self):
        out = run_lab("02-memory-system", "--sync")
        self.assertIn("UPDATE #2", out)

    def test_lab03(self):
        out = run_lab("03-temporal")
        self.assertIn("旧事实失效（不删除）", out)
        past = out.split("9 月中旬")[1]
        self.assertTrue(past.split("双时间线")[1].split("\n")[0].rstrip().endswith("✓"))
        self.assertTrue(past.split("覆盖写")[1].split("\n")[0].rstrip().endswith("✗"))
        self.assertIn("A公司", out.split("按记录时间")[1].split("\n")[0].replace(" ", ""))
        self.assertIn("B公司", out.split("按事实时间")[1].split("\n")[0].replace(" ", ""))

    def test_lab04(self):
        out = run_lab("04-file-memory")
        self.assertRegex(out, r"写入报错 [1-9]\d* 次")
        self.assertIn("始终是开头那份空快照", out)
        session2 = out.split("会话 2")[1].split("索引常驻")[0]
        self.assertIn("bun", session2.split("助手：")[1])
        self.assertIn("read_memory(testing.md)", out)

    def test_lab05(self):
        out = run_lab("05-eval")
        answers = out.split("回答是否正确")[1]
        total = lambda name: int(self.row(answers.split("\n", 2)[2], name).split()[-1].split("/")[0])  # noqa: E731
        self.assertGreater(total("记忆系统 "), total("记忆系统·整条替换"))   # 整条替换会丢细节
        ctx = out.split("上下文是否到位")[1].split("回答是否正确")[0]
        tokens = {m: int(self.row(ctx.split("\n", 2)[2], m).split()[-2]) for m in ("全量历史", "朴素 RAG", "记忆系统 ")}
        self.assertEqual(min(tokens, key=tokens.get), "记忆系统 ")          # 记忆系统注入的上下文最少


class TestLabsReplayEn(unittest.TestCase):
    """英文模式（--lang en）：回放英文录制（recordings/*.en.json），检查同样的结论。
    英文运行里模型给出的记忆编号可能和中文不同，所以只检查操作类型，不比对具体编号。"""
    row = staticmethod(TestLabsReplay.row)

    def test_lab01(self):
        out = run_lab("01-context", "--lang", "en")
        self.assertIn("Over the window", self.row(out, "None"))
        for name in ("Trim", "Summarize"):
            self.assertIn("✗", self.row(out, name))
        for name in ("Offload", "Isolate"):
            self.assertIn("✓ Copied exactly", self.row(out, name))
        self.assertIn("read_file", out)

    def test_lab02(self):
        out = run_lab("02-memory-system", "--lang", "en")
        self.assertIn("[Filter] Not remembered", out.split("· The project's entry file is src/main.ts.")[1].split("\n")[1])
        self.assertRegex(out, r"\[Reconcile\] UPDATE #\d+")
        self.assertRegex(out, r"\[Reconcile\] NOOP #\d+")
        self.assertRegex(out, r"\[Reconcile\] DELETE #\d+")
        self.assertIn("[Maintenance · merge]", out)
        self.assertIn("[Maintenance · invalidate]", out)
        install = out.split("User: Please install the dependencies for me.")[1].split("[Answer]")[1].split("\n")[0]
        self.assertIn("bun", install)
        blog = out.split("project blog ━")[-1].split("[Answer]")[1].split("\n")[0]
        self.assertIn("npm", blog)
        self.assertNotIn("bun", blog)
        city = out.split("User: Which city do I live in?")[1].split("[Answer]")[1].split("\n")[0]
        self.assertRegex(city.lower(), r"(don.t|do not) know")
        # 缓存是否命中还取决于服务端（可能命中别处留下的缓存），这里检查由注入位置决定的“可复用前缀”
        prefix = lambda part: [int(x) for x in re.findall(r"reusable prefix about (\d+)%", part)]   # noqa: E731
        self.assertTrue(all(r < 10 for r in prefix(out.split("system_each_turn")[1].split("frozen_snapshot")[0])[1:]))
        self.assertTrue(all(r >= 50 for r in prefix(out.split("before_user")[1])[1:]))

    def test_lab02_sync(self):
        out = run_lab("02-memory-system", "--sync", "--lang", "en")
        self.assertRegex(out, r"UPDATE #\d+")

    def test_lab03(self):
        out = run_lab("03-temporal", "--lang", "en")
        self.assertIn("Old fact invalidated (not deleted)", out)
        past = out.split("Q: Where did Lin work in mid-September 2026?")[1]       # 回答里也会出现 mid-September，按整句问题切
        self.assertTrue(past.split("Two timelines")[1].split("\n")[0].rstrip().endswith("✓"))
        self.assertTrue(past.split("Overwrite")[1].split("\n")[0].rstrip().endswith("✗"))
        self.assertIn("company a", out.split("By record time")[1].split("\n")[0].lower())
        self.assertIn("company b", out.split("By valid time")[1].split("\n")[0].lower())

    def test_lab04(self):
        out = run_lab("04-file-memory", "--lang", "en")
        self.assertRegex(out, r"writes failed [1-9]\d* times")
        self.assertIn("stayed the same empty snapshot", out)
        session2 = out.split("Session 2")[1].split("Index always loaded")[0]
        self.assertIn("bun", session2.split("Assistant:")[1])
        self.assertIn("read_memory(testing.md)", out)

    def test_lab05(self):
        out = run_lab("05-eval", "--lang", "en")
        answers = out.split("Answer correctness")[1]
        total = lambda name: int(self.row(answers.split("\n", 2)[2], name).split()[-1].split("/")[0])  # noqa: E731
        self.assertGreater(total("Memory system  "), total("Memory system ·"))   # 整条替换会丢细节
        ctx = out.split("Context sufficiency")[1].split("Answer correctness")[0]
        tokens = {m: int(self.row(ctx.split("\n", 2)[2], m).split()[-2]) for m in ("Full history", "Naive RAG", "Memory system  ")}
        self.assertEqual(min(tokens, key=tokens.get), "Memory system  ")    # 记忆系统注入的上下文最少


if __name__ == "__main__":
    unittest.main()
