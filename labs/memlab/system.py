"""把四个组件串成书中的三条数据流：
    输入流（写入记忆）：触发 → 筛选 → 提取 → 比对 → 落库
    维护流（管理记忆）：整理、合并、失效、遗忘（后台定期执行）
    输出流（找回记忆）：触发 → 构造查询 → 检索召回 → 排序与筛选 → 注入上下文
需要判断的步骤（筛选提取、比对、合并、改写查询、相关性打分、作答）都由传入的 llm 完成。
"""
from . import handoff
from .lang import EN, T
from .manager import Manager
from .retriever import Retriever
from .store import Store
from .writer import Writer

KIND = {"preference": "偏好", "fact": "事实", "lesson": "经历", "rule": "规则", "forget": "删除请求"}

ANSWER_SYSTEM = ("你是用户的 AI 助手。对话中可能附有从记忆里找回的信息，只在相关时使用；"
                 "如果没有能回答问题的信息，就直说不知道，不要编造。回答用一两句话。")
if EN:
    KIND = {"preference": "preference", "fact": "fact", "lesson": "lesson", "rule": "rule", "forget": "deletion request"}
    ANSWER_SYSTEM = ("You are the user's AI assistant. The conversation may include information recalled from memory; use it only when it is relevant. "
                     "If there is no information that answers the question, say plainly that you don't know; do not make anything up. Answer in one or two sentences.")


class MemorySystem:
    def __init__(self, llm, path=":memory:", write_mode="async", verbose=True, capacity=None, update="merge", **retriever_kw):
        self.llm = llm
        self.store = Store(path)
        self.writer = Writer(llm)
        self.manager = Manager(self.store, llm, capacity=capacity, update=update)
        self.retriever = Retriever(self.store, llm, **retriever_kw)
        self.write_mode = write_mode      # sync：边聊边写，写完即可用；async：会话结束后统一写入
        self.queue = []
        self.verbose = verbose

    def say(self, *a):
        if self.verbose:
            print(*a)

    # ================================================== 输入流
    def observe(self, text, user_id, project, now, source):
        if self.write_mode == "sync":
            self.say(T("  [触发] 同步写入：这一轮写完才继续", "  [Trigger] Synchronous write: this turn continues only after the write"))
            return self._ingest(text, user_id, project, now, source)
        self.queue.append((text, user_id, project, now, source))
        self.say(T("  [触发] 异步写入：先排队，不拖慢这一轮的回复", "  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down"))
        return []

    def end_session(self, now):
        if not self.queue:
            return []
        self.say(T(f"  会话结束，后台处理排队的 {len(self.queue)} 轮发言：", f"  Session over; processing the {len(self.queue)} queued turns in the background:"))
        out = []
        for text, uid, proj, t, src in self.queue:
            self.say(f"    · {text}")
            out += self._ingest(text, uid, proj, t, src, indent="      ")
        self.queue.clear()
        return out

    def _ingest(self, text, user_id, project, now, source, indent="  "):
        cands, reason = self.writer.process(text, now, project)
        if not cands:
            self.say(T(f"{indent}[筛选] 不记：{reason}", f"{indent}[Filter] Not remembered: {reason}"))
            return []
        decisions = []
        for c in cands:
            if EN:
                extra = f", expires {c.expires_at}" if c.expires_at else ""
                self.say(f"{indent}[Extract] {KIND.get(c.kind, c.kind)} | {c.content} (importance {c.importance:g}, scope {c.scope}{extra})")
            else:
                extra = f"，{c.expires_at} 到期" if c.expires_at else ""
                self.say(f"{indent}[提取] {KIND.get(c.kind, c.kind)}｜{c.content}（重要性 {c.importance:g}，作用域 {c.scope}{extra}）")
            d = self.manager.reconcile(c, user_id, project, now, source)
            target = f" #{d.old.id}" if d.old else (f" #{d.memory.id}" if d.op in ("NOOP", "DELETE") and d.memory else "")
            self.say(T(f"{indent}[比对] {d.op}{target}：{d.reason}", f"{indent}[Reconcile] {d.op}{target}: {d.reason}"))
            if d.op in ("ADD", "UPDATE"):
                m = d.memory
                if d.op == "UPDATE":
                    self.say(T(f"{indent}[改写] {m.content}", f"{indent}[Rewrite] {m.content}"))
                self.say(T(f"{indent}[落库] #{m.id} 作用域 {m.scope}，时间 {m.created_at}，来源 {m.source}",
                           f"{indent}[Store] #{m.id} scope {m.scope}, time {m.created_at}, source {m.source}"))
            decisions.append(d)
        return decisions

    # ================================================== 维护流
    def maintain(self, now):
        report = self.manager.maintain(now)
        for step, text in report or [("—", T("没有需要处理的记忆", "no memories need attention"))]:
            self.say(T(f"  [维护流·{step}] {text}", f"  [Maintenance · {step}] {text}"))
        return report

    # ================================================== 输出流
    def recall(self, question, user_id, project, now):
        hits, tr = self.retriever.retrieve(question, user_id, project, now)
        if EN:
            self.say(f"  [Build query] {tr['query']}")
            self.say(f"  [Retrieve] {tr['total']} valid memories → {tr['in_scope']} in scope → {tr['recalled']} recalled by keyword")
            for h in tr["dropped"]:
                self.say(f"  [Filter] Dropped #{h.memory.id} (relevance {h.relevance:.2f} is below the threshold of {self.retriever.min_relevance}) {h.memory.content}")
            if not hits:
                self.say("  [Rank & filter] No sufficiently relevant memories; nothing is injected")
            for h in hits:
                self.say(f"  [Rank & filter] #{h.memory.id} score {h.score:.2f} = relevance {h.relevance:.2f} + recency {h.recency:.2f}"
                         f" + importance {h.importance:.2f} | {h.memory.content}")
            return hits
        self.say(f"  [构造查询] {tr['query']}")
        self.say(f"  [检索召回] 全部有效记忆 {tr['total']} 条 → 作用域内 {tr['in_scope']} 条 → 关键词召回 {tr['recalled']} 条")
        for h in tr["dropped"]:
            self.say(f"  [筛选] 丢弃 #{h.memory.id}（相关性 {h.relevance:.2f} 低于阈值 {self.retriever.min_relevance}）{h.memory.content}")
        if not hits:
            self.say("  [排序与筛选] 没有足够相关的记忆，不注入")
        for h in hits:
            self.say(f"  [排序与筛选] #{h.memory.id} 总分 {h.score:.2f} = 相关 {h.relevance:.2f} + 近因 {h.recency:.2f}"
                     f" + 重要 {h.importance:.2f}｜{h.memory.content}")
        return hits

    def answer(self, question, hits, project=None):
        """注入上下文并作答：记忆块单独放在问题之前（before_user）。"""
        system = ANSWER_SYSTEM + (T(f"当前在 {project} 项目里工作。", f" You are currently working in the {project} project.") if project else "")
        msgs = handoff.build_request("before_user", system, [], question, hits)
        return self.llm.chat(msgs)

    def snapshot(self, user_id, project, limit=20):
        """会话开始时加载的记忆快照：作用域内最重要的若干条。"""
        ms = self.store.in_scope(user_id, project)
        return sorted(ms, key=lambda m: -m.importance)[:limit]
