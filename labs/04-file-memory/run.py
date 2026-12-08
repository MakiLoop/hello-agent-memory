"""实验 4：文件式记忆——真正由模型操作的记忆工具、容量上限、会话快照、索引常驻

运行：python labs/04-file-memory/run.py
跑完后可以打开 labs/04-file-memory/.demo/ 看模型写下的记忆文件。
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
sys.stdout.reconfigure(encoding="utf-8")
from memlab import llm as llm_mod               # noqa: E402
from memlab.text import estimate_tokens          # noqa: E402
from filemem import FileMemory, IndexedMemory    # noqa: E402

DEMO = HERE / ".demo"

MEMORY_TOOL = [{"type": "function", "function": {
    "name": "memory", "description": "管理长期记忆文件。USER.md 记用户的偏好和习惯，MEMORY.md 记项目的事实和经验。",
    "parameters": {"type": "object", "properties": {
        "action": {"type": "string", "enum": ["add", "replace", "remove"], "description": "add 新增一条；replace 修改一条；remove 删除一条"},
        "target": {"type": "string", "enum": ["USER.md", "MEMORY.md"]},
        "content": {"type": "string", "description": "add、replace 时的新内容（一条，一句话）"},
        "old_text": {"type": "string", "description": "replace、remove 时，用来找到原条目的一段文字"}},
        "required": ["action", "target"]}}}]

HERMES_SYSTEM = """你是一个编程助手，回答尽量简短。
你有一个 memory 工具，可以把以后用得上的信息存进两个记忆文件：USER.md 记用户的偏好和习惯，MEMORY.md 记项目的事实和经验。
只在用户透露了以后用得上的信息时才写记忆：能从代码里直接查到的不用记，你自己给出的建议、计划和任务进度也不要写进去。
每个文件有字符上限：写满时工具会报错，这时请先合并或删除旧条目，再重新写入。记忆是辅助，先把用户的请求处理好。

下面是会话开始时的记忆快照：

{snapshot}"""

SESSION1 = [
    "先说一下，以后给我写代码注释一律用中文，回答先给结论再讲原因。",
    "我们商城项目装依赖统一用 pnpm。项目入口在 src/main.ts。",
    "昨天把 lodash 升到 4.18，构建直接挂了：它要求 Node 20，我们本机和 CI 都还是 Node 18，最后回滚才好。",
    "今天又踩坑了：升级 axios 以后二十多个测试失败，锁回旧版本才恢复。",
    "对了，CI 用的是 GitHub Actions，每次合并到 main 都会自动部署到预发环境。",
    "团队刚决定从 pnpm 换成 bun 了。",
]
SESSION2 = "帮我把依赖装一下。另外我准备把 react 升到 19，有什么要注意的？"

INDEX_SYSTEM = """你是一个编程助手，回答尽量简短。下面是项目的记忆索引，每一行指向一个记忆文件；需要细节时，用 read_memory 工具读取对应的文件。

{index}"""
READ_TOOL = [{"type": "function", "function": {"name": "read_memory", "description": "读取一个记忆文件的全文",
              "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "文件名，如 build.md"}},
                             "required": ["name"]}}}]


TOPIC_BUILD = """## 包管理器
2026-12 起使用 bun，之前用 pnpm。安装依赖：`bun install`；锁文件是 bun.lockb，不要手动编辑。

## 依赖升级的经验
- 2026-11-30：lodash 升到 4.18 后构建失败。4.18 要求 Node 20，本机和 CI 都是 Node 18。处理：锁定 4.17.21。
- 2026-12-03：axios 升级后 23 个测试失败，原因是默认的超时配置变了。处理：锁回旧版本，等统一调整超时后再升。
- 结论：升级依赖前先看发布说明里的 engines 和破坏性变更，单独开分支升级，跑完整测试再合并。

## 构建
`bun run build` 输出到 dist/；构建时会检查类型，类型错误会让构建失败。
构建偶尔因为缓存出错，可以先删掉 node_modules/.vite 再试。
"""
TOPIC_STYLE = """## 注释与命名
注释一律用中文；函数名和变量名用小驼峰，组件名用大驼峰，常量全大写加下划线。

## 文件组织
每个组件一个目录：组件文件、样式文件、测试文件放在一起。单个文件不超过 300 行，超过就拆分。
工具函数放在 src/utils/，按领域分文件（format、cart、search），不要建一个大而全的 utils.ts。

## 其他约定
- 禁止使用 any，确实需要时用 unknown 再收窄类型。
- 异步函数统一用 async/await，不混用 then。
- 提交信息按“类型: 说明”格式书写，例如“fix: 修复购物车数量显示错误”。
"""
TOPIC_TESTING = """## 测试工具
单元测试和组件测试用 vitest，配合 @testing-library/react；端到端测试用 playwright，只覆盖下单、支付、退款三条主流程。

## 约定
- 测试文件与被测文件放在同一目录，命名为 xxx.test.tsx。
- 涉及网络请求的测试统一用 msw 模拟接口，不要直接请求测试环境。
- 新增组件至少写一个渲染测试和一个交互测试。

## 常见失败原因
- 时区：CI 运行在 UTC，涉及日期的断言要固定时区。
- 快照：改动样式后记得用 `bun test -u` 更新快照，并在提交前人工检查。
- 偶发失败的端到端测试先重跑一次，仍失败再排查，不要直接加重试。
"""
TOPIC_DEPLOY = """## 流程
合并到 main 后由 GitHub Actions 自动部署到预发环境；每天 18:00 从预发发布到正式环境，周五不发布。

## 回滚
在部署平台上选择上一个版本一键回滚，回滚后在群里同步原因。数据库迁移不能自动回滚，上线前要准备好回滚脚本。

## 注意
- 环境变量在部署平台上配置，不要写进代码仓库。
- 大促前一周冻结发布，只允许修复紧急问题。
"""


def title(s):
    print(f"\n{'━' * 4} {s} {'━' * max(4, 56 - len(s) * 2)}")


def show(text, prefix="    │ "):
    print(prefix + text.replace("\n", "\n" + prefix))


def part_hermes(client):
    mem = FileMemory(DEMO / "hermes", limits={"MEMORY.md": 120, "USER.md": 60})
    stats = {"errors": 0, "fixes": 0}

    def tool(action, target, content=None, old_text=None):
        result = mem.tool(action, target, content, old_text)
        if result.startswith("错误"):
            stats["errors"] += 1
        elif action in ("replace", "remove"):
            stats["fixes"] += 1
        return result

    def on_call(name, args, result):
        print(f"  模型调用 memory({json.dumps(args, ensure_ascii=False)})")
        show(result.split("，内容：")[0] if not result.startswith("错误") else result)

    title("会话 1：模型自己决定记什么（快照为空，写满时工具会报错）")
    system = HERMES_SYSTEM.replace("{snapshot}", mem.snapshot())
    messages = [{"role": "system", "content": system}]
    for text in SESSION1:
        print(f"\n用户：{text}")
        reply, messages, _ = llm_mod.run_agent(client, messages + [{"role": "user", "content": text}], MEMORY_TOOL,
                                               {"memory": tool}, max_rounds=12, on_call=on_call)
        print(f"助手：{reply}")
    print(f"\n  这一会话里写入报错 {stats['errors']} 次，模型修改或删除旧条目 {stats['fixes']} 次。")
    same = messages[0]["content"] == system
    counts = "、".join(f"{t} {len(mem.entries(t))} 条" for t in mem.limits)
    print(f"  会话结束时，磁盘上的记忆文件已有 {counts}；而这一会话发给模型的 system prompt "
          f"{'始终是开头那份空快照，一次也没变过' if same else '被改动过'}。")
    print("  所以前缀缓存不会作废；新写的内容，模型是通过每次工具调用的返回值看到的。")

    title("会话 2：重新加载快照，带上会话 1 写下的记忆")
    snap = mem.snapshot()
    show(snap)
    print(f"\n用户：{SESSION2}")
    reply, _, _ = llm_mod.run_agent(client, [{"role": "system", "content": HERMES_SYSTEM.replace("{snapshot}", snap)},
                                             {"role": "user", "content": SESSION2}], MEMORY_TOOL, {"memory": tool},
                                    max_rounds=12, on_call=on_call)
    print(f"助手：{reply}")


def part_index(client):
    title("索引常驻、详情按需（Claude Code 的做法）")
    mem = IndexedMemory(DEMO / "claude-code", max_lines=200)
    topics = {
        "build.md": ("构建与依赖", TOPIC_BUILD),
        "style.md": ("代码风格", TOPIC_STYLE),
        "testing.md": ("测试", TOPIC_TESTING),
        "deploy.md": ("部署", TOPIC_DEPLOY),
    }
    for name, (t, body) in topics.items():
        mem.write_topic(name, t, body)
    index = mem.startup_context()
    show(index)
    reads = []
    q = "这个项目用什么跑测试？"
    print(f"\n用户：{q}")
    reply, _, usages = llm_mod.run_agent(client, [{"role": "system", "content": INDEX_SYSTEM.replace("{index}", index)},
                                                  {"role": "user", "content": q}], READ_TOOL, {"read_memory": mem.read},
                                         on_call=lambda n, a, r: (reads.append(a.get("name")), print(f"  模型调用 read_memory({a.get('name')})")))
    print(f"助手：{reply}")
    read = sum(estimate_tokens(mem.read(n)) for n in reads)
    print(f"\n  常驻上下文的只有索引，约 {estimate_tokens(index)} token；把全部记忆文件都放进上下文则约 "
          f"{estimate_tokens(mem.everything())} token。这次模型只读了 {'、'.join(reads) or '（没有读）'}"
          f"{f'（约 {read} token）' if reads else ''}。")


def main():
    client = llm_mod.connect(HERE)
    shutil.rmtree(DEMO, ignore_errors=True)
    part_hermes(client)
    part_index(client)
    print(f"\n模型写下的记忆文件在：{DEMO}")


if __name__ == "__main__":
    main()
