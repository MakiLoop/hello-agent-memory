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
from memlab.lang import EN, T                    # noqa: E402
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


LIMITS = {"MEMORY.md": 120, "USER.md": 60}
TOPICS = {"build.md": ("构建与依赖", TOPIC_BUILD), "style.md": ("代码风格", TOPIC_STYLE),
          "testing.md": ("测试", TOPIC_TESTING), "deploy.md": ("部署", TOPIC_DEPLOY)}
TEST_Q = "这个项目用什么跑测试？"

if EN:
    MEMORY_TOOL = [{"type": "function", "function": {
        "name": "memory", "description": "Manage the long-term memory files. USER.md holds the user's preferences and habits; MEMORY.md holds facts and lessons about the project.",
        "parameters": {"type": "object", "properties": {
            "action": {"type": "string", "enum": ["add", "replace", "remove"], "description": "add: add an entry; replace: change an entry; remove: delete an entry"},
            "target": {"type": "string", "enum": ["USER.md", "MEMORY.md"]},
            "content": {"type": "string", "description": "The new content for add or replace (one entry, one sentence)"},
            "old_text": {"type": "string", "description": "For replace or remove, a piece of text that identifies the existing entry"}},
            "required": ["action", "target"]}}}]
    HERMES_SYSTEM = """You are a coding assistant. Keep your answers as short as possible.
You have a memory tool that can save information useful later into two memory files: USER.md holds the user's preferences and habits, and MEMORY.md holds facts and lessons about the project.
Write memory only when the user reveals something that will be useful later: do not record what can be looked up in the code, and do not write down your own suggestions, plans, or task progress.
Each file has a character limit: when a file is full, the tool returns an error; then merge or delete old entries first, and write again. Memory is secondary; handle the user's request first.

Below is the memory snapshot taken at the start of the session:

{snapshot}"""
    SESSION1 = [
        "Just so you know: from now on, always write code comments for me in Chinese, and when you answer, give the conclusion first and then the reasons.",
        "Our shop project always installs dependencies with pnpm. The project's entry point is src/main.ts.",
        "Yesterday I upgraded lodash to 4.18 and the build broke outright: it requires Node 20, but our machines and CI are still on Node 18. Only rolling back fixed it.",
        "Hit another snag today: after upgrading axios, more than twenty tests failed; pinning it back to the old version fixed it.",
        "Oh, and CI runs on GitHub Actions; every merge into main deploys automatically to the staging environment.",
        "The team just decided to switch from pnpm to bun.",
    ]
    SESSION2 = "Please install the dependencies for me. Also, I'm planning to upgrade react to 19; what should I watch out for?"
    INDEX_SYSTEM = """You are a coding assistant. Keep your answers as short as possible. Below is the project's memory index; each line points to a memory file. When you need details, read the corresponding file with the read_memory tool.

{index}"""
    READ_TOOL = [{"type": "function", "function": {"name": "read_memory", "description": "Read the full text of a memory file",
                  "parameters": {"type": "object", "properties": {"name": {"type": "string", "description": "File name, such as build.md"}},
                                 "required": ["name"]}}}]
    TOPIC_BUILD = """## Package manager
bun since 2026-12; pnpm before that. Install dependencies with `bun install`; the lockfile is bun.lockb, and it must not be edited by hand.

## Lessons from dependency upgrades
- 2026-11-30: the build failed after upgrading lodash to 4.18. 4.18 requires Node 20, but local machines and CI run Node 18. Fix: pinned 4.17.21.
- 2026-12-03: 23 tests failed after upgrading axios, because the default timeout configuration changed. Fix: pinned the old version until timeouts are adjusted across the board.
- Takeaway: before upgrading a dependency, check engines and breaking changes in the release notes, upgrade on a separate branch, and merge only after the full test suite passes.

## Build
`bun run build` outputs to dist/; the build checks types, and type errors fail the build.
The build occasionally fails because of the cache; try deleting node_modules/.vite first.
"""
    TOPIC_STYLE = """## Comments and naming
Write all comments in Chinese; use camelCase for functions and variables, PascalCase for components, and UPPER_SNAKE_CASE for constants.

## File organization
One directory per component: keep the component file, style file, and test file together. Keep each file under 300 lines, and split it if it grows beyond that.
Put utility functions in src/utils/, split into files by domain (format, cart, search); do not create one catch-all utils.ts.

## Other conventions
- Do not use any; when you really need it, use unknown and narrow the type.
- Use async/await for all asynchronous code; do not mix in then.
- Write commit messages as "type: description", for example "fix: correct the cart quantity display".
"""
    TOPIC_TESTING = """## Testing tools
Unit and component tests use vitest with @testing-library/react; end-to-end tests use playwright and cover only the three main flows: ordering, payment, and refunds.

## Conventions
- Put test files in the same directory as the code they test, named xxx.test.tsx.
- Tests that make network requests mock the API with msw; do not call the test environment directly.
- Every new component gets at least one render test and one interaction test.

## Common causes of failure
- Time zones: CI runs in UTC, so assertions involving dates must fix the time zone.
- Snapshots: after changing styles, update snapshots with `bun test -u` and review them by hand before committing.
- Rerun a flaky end-to-end test once; if it still fails, investigate it; do not just add retries.
"""
    TOPIC_DEPLOY = """## Process
After a merge into main, GitHub Actions deploys automatically to staging; every day at 18:00, staging is released to production, with no releases on Fridays.

## Rollback
Roll back to the previous version with one click on the deployment platform, and post the reason in the team chat afterwards. Database migrations cannot be rolled back automatically, so prepare a rollback script before going live.

## Notes
- Configure environment variables on the deployment platform; never put them in the code repository.
- Releases are frozen for the week before a big sale; only urgent fixes are allowed.
"""
    # 英文条目的字符数比中文多，上限相应放大；放大后仍要让会话 1 里写满报错的情形出现（300 时模型提前合并、一次也没满）
    LIMITS = {"MEMORY.md": 200, "USER.md": 100}
    TOPICS = {"build.md": ("Build and dependencies", TOPIC_BUILD), "style.md": ("Code style", TOPIC_STYLE),
              "testing.md": ("Testing", TOPIC_TESTING), "deploy.md": ("Deployment", TOPIC_DEPLOY)}
    TEST_Q = "What does this project use to run tests?"


def title(s):
    if EN:
        print(f"\n{'━' * 4} {s} {'━' * max(4, 64 - len(s))}")
        return
    print(f"\n{'━' * 4} {s} {'━' * max(4, 56 - len(s) * 2)}")


def show(text, prefix="    │ "):
    print(prefix + text.replace("\n", "\n" + prefix))


def part_hermes(client):
    mem = FileMemory(DEMO / "hermes", limits=dict(LIMITS))
    stats = {"errors": 0, "fixes": 0}
    err = T("错误", "Error")

    def tool(action, target, content=None, old_text=None):
        result = mem.tool(action, target, content, old_text)
        if result.startswith(err):
            stats["errors"] += 1
        elif action in ("replace", "remove"):
            stats["fixes"] += 1
        return result

    def on_call(name, args, result):
        print(T(f"  模型调用 memory({json.dumps(args, ensure_ascii=False)})", f"  Model calls memory({json.dumps(args, ensure_ascii=False)})"))
        show(result.split(T("，内容：", "; contents:"))[0] if not result.startswith(err) else result)

    if EN:
        return hermes_en(client, mem, stats, tool, on_call)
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


def hermes_en(client, mem, stats, tool, on_call):
    title("Session 1: the model decides what to remember (the snapshot is empty; the tool errors when a file is full)")
    system = HERMES_SYSTEM.replace("{snapshot}", mem.snapshot())
    messages = [{"role": "system", "content": system}]
    for text in SESSION1:
        print(f"\nUser: {text}")
        reply, messages, _ = llm_mod.run_agent(client, messages + [{"role": "user", "content": text}], MEMORY_TOOL,
                                               {"memory": tool}, max_rounds=12, on_call=on_call)
        print(f"Assistant: {reply}")
    print(f"\n  In this session, writes failed {stats['errors']} times, and the model changed or deleted old entries {stats['fixes']} times.")
    same = messages[0]["content"] == system
    counts = ", ".join(f"{t}: {len(mem.entries(t))} entries" for t in mem.limits)
    print(f"  At the end of the session, the memory files on disk hold {counts}; but the system prompt sent to the model in this session "
          f"{'stayed the same empty snapshot from the start and never changed once' if same else 'was changed'}.")
    print("  So the prefix cache is never invalidated; the model sees newly written content through the return value of each tool call.")

    title("Session 2: reload the snapshot, now with the memories written in session 1")
    snap = mem.snapshot()
    show(snap)
    print(f"\nUser: {SESSION2}")
    reply, _, _ = llm_mod.run_agent(client, [{"role": "system", "content": HERMES_SYSTEM.replace("{snapshot}", snap)},
                                             {"role": "user", "content": SESSION2}], MEMORY_TOOL, {"memory": tool},
                                    max_rounds=12, on_call=on_call)
    print(f"Assistant: {reply}")


def part_index(client):
    title(T("索引常驻、详情按需（Claude Code 的做法）", "Index always loaded, details on demand (the Claude Code approach)"))
    mem = IndexedMemory(DEMO / "claude-code", max_lines=200)
    for name, (t, body) in TOPICS.items():
        mem.write_topic(name, t, body)
    index = mem.startup_context()
    show(index)
    reads = []
    q = TEST_Q
    print(T(f"\n用户：{q}", f"\nUser: {q}"))
    reply, _, usages = llm_mod.run_agent(client, [{"role": "system", "content": INDEX_SYSTEM.replace("{index}", index)},
                                                  {"role": "user", "content": q}], READ_TOOL, {"read_memory": mem.read},
                                         on_call=lambda n, a, r: (reads.append(a.get("name")),
                                                                  print(T(f"  模型调用 read_memory({a.get('name')})", f"  Model calls read_memory({a.get('name')})"))))
    print(T(f"助手：{reply}", f"Assistant: {reply}"))
    read = sum(estimate_tokens(mem.read(n)) for n in reads)
    if EN:
        print(f"\n  Only the index stays in context, about {estimate_tokens(index)} tokens; putting all the memory files in context would take about "
              f"{estimate_tokens(mem.everything())} tokens. This time the model read only {', '.join(reads) or '(nothing)'}"
              f"{f' (about {read} tokens)' if reads else ''}.")
        return
    print(f"\n  常驻上下文的只有索引，约 {estimate_tokens(index)} token；把全部记忆文件都放进上下文则约 "
          f"{estimate_tokens(mem.everything())} token。这次模型只读了 {'、'.join(reads) or '（没有读）'}"
          f"{f'（约 {read} token）' if reads else ''}。")


def main():
    client = llm_mod.connect(HERE)
    shutil.rmtree(DEMO, ignore_errors=True)
    part_hermes(client)
    part_index(client)
    print(T(f"\n模型写下的记忆文件在：{DEMO}", f"\nThe memory files the model wrote are in: {DEMO}"))


if __name__ == "__main__":
    main()
