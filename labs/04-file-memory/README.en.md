[简体中文](README.md) | **English**

# Lab 4: File-Based Memory

> Corresponds to [Chapter 6, Section 2: Ways to Inject Memory into Context](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s2), [Chapter 7, Section 4: Claude Code](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s4), and [Chapter 7, Section 5: Hermes Agent](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s5).

Memory files have a character limit. When a file is almost full and the user provides another piece of information worth keeping, how should the agent handle it? Should a memory written to a file mid-session go into the system prompt immediately? In this lab, the model uses tools to read and write memory files. The lab runs separate scenarios based on Hermes Agent and Claude Code and records each tool call and result.

## Experiment Design

### Part 1: Hermes-Style Memory Files

`MEMORY.md` stores project facts and lessons with a capacity limit of 120 characters. `USER.md` stores user preferences and habits with a capacity limit of 60 characters. Hermes defaults to 2,200 and 1,375 characters, respectively. The lab uses smaller limits so the files can fill up within a few turns.

The model has a single tool, `memory`, with three operations.

| Operation | Parameters | Tool result |
| --- | --- | --- |
| `add` | `target`, `content` | On success, returns "Added" (已添加) and the current usage, for example `MEMORY.md 当前用量 84% — 101/120` |
| `replace` | `target`, `old_text`, `content` | Locates an entry using `old_text` and replaces it with `content` |
| `remove` | `target`, `old_text` | Removes the entry that contains `old_text` |

If a write would exceed the limit, the tool rejects the write and returns an error. "`MEMORY.md` is full. This write would bring it to 133/120 characters. Consolidate or delete old entries before retrying." (`MEMORY.md 已满：写入后会达到 133/120 字符。请先合并或删除旧条目，再重新写入。`)

The system prompt (`HERMES_SYSTEM`) instructs the model to remember only information that will be useful later. The model should omit information available in the code, its own suggestions and plans, and task progress. If a file is full, the model must consolidate or delete old entries before writing. The model should handle the user's request first. At the start of the session, the contents and usage of both files go into the system prompt and stay fixed for that session.

**Session 1** starts with empty files. The user makes 6 statements in order. First, write comments in Chinese and put the conclusion first in answers. Second, the online store project uses pnpm and its entry point is `src/main.ts`. Third, lodash 4.18 requires Node 20, and the team rolled back the upgrade after the build failed. Fourth, more than 20 tests failed after the axios upgrade. Fifth, CI uses GitHub Actions and merges to main automatically deploy to staging. Sixth, the team switched from pnpm to bun.

**Session 2** reloads the snapshot. The user asks, "Can you install the dependencies? I'm also planning to upgrade react to 19. What should I watch for?"

### Part 2: Claude Code-Style Index

Each line of the `MEMORY.md` index points to one of four topic files. The topics are build and dependencies (`build.md`), code style (`style.md`), testing (`testing.md`), and deployment (`deploy.md`). At the start of the session, only the index goes into context. When the model needs details, it uses the `read_memory` tool to read a topic file. The user asks, "What does this project use to run tests?"

## Running the Lab

```bash
python labs/04-file-memory/run.py
```

The lab uses replay mode when no model is configured. See [the lab overview](../README.en.md#configure-a-model) for setup instructions. The model must support tool calling. One run in live mode takes about 20–30 model calls. Each tool call from the model adds a request, with a maximum of 12 requests per turn. The lab saves the memory files in `labs/04-file-memory/.demo/` at the end of the run.

## Recorded Results

Recorded on 2026-12-08 with deepseek-v4.1-flash. The run took 28 model calls.

**Session 1 writes.**

| User statement | Model's tool calls | Result |
| --- | --- | --- |
| Write comments in Chinese and put the conclusion first | `add` USER.md | 21/60 |
| The online store project uses pnpm. Its entry point is `src/main.ts`. | `add` MEMORY.md, saving only pnpm | 18/120. The model said of the entry point, "It's available directly in the code, so I won't save it" (能从代码里直接看到，就不记了). |
| lodash 4.18 requires Node 20 | `add` MEMORY.md | 74/120 |
| Tests failed after the axios upgrade | `add` MEMORY.md | 101/120 (84%) |
| CI uses GitHub Actions | The first attempt to consolidate the two upgrade entries returned 1 error. Consolidation succeeded after the model deleted the axios entry. The `add` call for the CI entry failed 3 times. The model shortened older entries 3 times between attempts, and the 4th attempt succeeded. | 118/120 |
| The team switched to bun | The `replace` calls for the pnpm entry returned 2 errors. The model shortened two other entries between attempts, and the 3rd attempt succeeded. | 120/120 |

Session 1 had 6 errors. After each error, the model decided which old entries to change or delete and retried the write within the same turn. At the end of the session, `MEMORY.md` contained 3 entries and `USER.md` contained 1.

```text
## MEMORY.md [100% — 120/120]
- 依赖统一用 bun（原 pnpm）。
- 升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。
- CI 用 GitHub Actions，合并 main 自动部署预发。
```

All 6 turns in Session 1 used the empty snapshot from the start of the session in the system prompt. The model could see the newly saved entries in the tool results. Those entries appeared in the system prompt in Session 2.

**Session 2 answer.** The model answered directly from the snapshot without calling any tools. It said to install dependencies with `bun install` because "the project uses bun for all dependencies. Don't use pnpm or npm" (项目统一用 bun，别用 pnpm/npm). For the upgrade to React 19, it recommended running `bun test` and the build locally before merging into main, because "merging into main automatically deploys to staging" (合 main 会自动部署预发).

**Index mode.** The model first read `testing.md`, then read `build.md` to confirm that the package manager was bun. It answered that the project uses `bun test` to run tests. The index was about 34 tokens. The four topic files totaled about 795 tokens, and the two files read for this question totaled about 435 tokens.

## Verifying the Results

1. Count the lines labeled "Error:" (错误：) in Session 1 of the full run log. Confirm that there are 6 and find the `replace` or `remove` call immediately following each error.
2. Open `.demo/hermes/MEMORY.md` and compare it with the snapshot printed at the start of Session 2.
3. In the Session 2 answer, identify the information drawn from each of the three entries in the snapshot.
4. Open the topic files under `.demo/claude-code/`. Check that the testing tools and conventions in the answer come from `testing.md` and that the `bun test` command comes from `build.md`.

## Metrics and Limitations

- As in Hermes, the limits count characters. The lab's limits are much lower than the defaults, so writes fail due to capacity much more often than they would in normal use.
- The model decides what to remember and how to consolidate it. In the recorded run, it shortened "The online store project uses pnpm for all dependency installation" (商城项目统一用 pnpm 安装依赖) to "Use pnpm for all dependencies" (依赖统一用 pnpm), dropping the project scope. Another model may behave differently.
- Token counts are estimates. See `estimate_tokens()` in [`memlab/text.py`](../memlab/text.py).
- Index mode has only 4 topic files. It does not show what happens when the index exceeds `max_lines`.

## Implementation

| Approach described in the book | Code location |
| --- | --- |
| The model uses the memory tool to add, remove, and edit entries | `MEMORY_TOOL` and `HERMES_SYSTEM` in [`run.py`](run.py). The tool-calling loop is `run_agent()` in [`memlab/llm.py`](../memlab/llm.py). |
| Three operations (add, replace, and remove) | `FileMemory.tool()` in [`filemem.py`](filemem.py) |
| A write returns an error if the file is full | `FileMemory._save()` raises `MemoryFull`, and `tool()` converts it into an error message for the model. |
| Usage percentage | `FileMemory.usage()` uses the same format as Hermes ("67% — 1,474/2,200"). |
| The snapshot stays fixed from the start of the session | `FileMemory.snapshot()` runs once at the start of each session. |
| Index always loaded, details on demand | `IndexedMemory.startup_context()` reads only the first `max_lines` lines of the index. The `read_memory` tool calls `IndexedMemory.read()`. |

## Extension Exercises

These changes require live mode. The recordings contain no matching requests once you change the parameters or prompts.

1. Change the `MEMORY.md` limit in `run.py` to 300. Record the number of errors in Session 1 and the final file contents.
2. Remove the instruction "Do not save your own suggestions, plans, or task progress either" (你自己给出的建议、计划和任务进度也不要写进去) from `HERMES_SYSTEM`. Check whether the model saves the React 19 upgrade plan to memory in Session 2.
3. Add a write-approval switch to `FileMemory`. Put proposed writes in a pending list and save them to disk only after confirmation. Hermes has a similar `write_approval` option.
4. Set `max_lines` to 3 in `IndexedMemory`, leaving only the heading and the first two topics in the index. Ask the same question again and check whether the model can find `testing.md`.

## Discussion Questions

- File-based memory uses no vector retrieval. What is the first bottleneck as the amount of stored memory grows?
- In Lab 4, the model decides what to write and delete. In Lab 2, the Memory Writer and Memory Manager handle these operations automatically. Under what conditions can each approach fail?

<details>
<summary>Full run log (program output, in Chinese)</summary>

<!-- output:start -->
````text
━━━━ 会话 1：模型自己决定记什么（快照为空，写满时工具会报错） ━━━━

用户：先说一下，以后给我写代码注释一律用中文，回答先给结论再讲原因。
  模型调用 memory({"action": "add", "target": "USER.md", "content": "代码注释一律用中文；回答先给结论再讲原因。"})
    │ 已添加。USER.md 当前用量 35% — 21/60
助手：已记下：注释用中文，回答先结论后原因。

用户：我们商城项目装依赖统一用 pnpm。项目入口在 src/main.ts。
  模型调用 memory({"action": "add", "content": "商城项目统一用 pnpm 安装依赖。", "target": "MEMORY.md"})
    │ 已添加。MEMORY.md 当前用量 15% — 18/120
助手：已记下：依赖统一用 pnpm。入口 `src/main.ts` 能从代码里直接看到，就不记了。

用户：昨天把 lodash 升到 4.18，构建直接挂了：它要求 Node 20，我们本机和 CI 都还是 Node 18，最后回滚才好。
  模型调用 memory({"action": "add", "content": "lodash 4.18 要求 Node 20，本机与 CI 都是 Node 18，升级会导致构建失败（已回滚）。", "target": "MEMORY.md"})
    │ 已添加。MEMORY.md 当前用量 62% — 74/120
助手：结论：lodash 4.18 暂时不要升级，除非先把本机和 CI 的 Node 都升到 20。

原因：4.18 要求 Node 20，而你们本机和 CI 都还是 Node 18，所以构建会直接失败；昨天已经回滚。这条已记进项目记忆，以后遇到依赖升级我会先提醒 Node 版本这个前提。

用户：今天又踩坑了：升级 axios 以后二十多个测试失败，锁回旧版本才恢复。
  模型调用 memory({"action": "add", "content": "axios 升级后 20 多个测试失败，已锁回旧版本。", "target": "MEMORY.md"})
    │ 已添加。MEMORY.md 当前用量 84% — 101/120
助手：结论：axios 先锁在旧版本，别急着升；要升的话，先单独开分支跑全量测试。

原因：升级后二十多个测试失败，锁回旧版本才恢复，说明新版本有破坏性变更，或者测试里对它的行为有依赖。这条已记下。

另外提醒一句：MEMORY.md 已用到 84%，快满了。要不要我把 lodash 和 axios 这两条合并成一条“依赖升级踩坑”记录，腾点空间？

用户：对了，CI 用的是 GitHub Actions，每次合并到 main 都会自动部署到预发环境。
  模型调用 memory({"action": "replace", "old_text": "lodash 4.18 要求 Node 20", "content": "依赖升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 Node 18）构建失败；axios 升级致 20+ 测试失败；均已回滚锁旧版。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 122/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "remove", "old_text": "axios 升级后 20 多个测试失败", "target": "MEMORY.md"})
    │ 已删除。MEMORY.md 当前用量 62% — 74/120
  模型调用 memory({"action": "replace", "content": "依赖升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 Node 18）构建失败；axios 升级致 20+ 测试失败；均已回滚锁旧版。", "old_text": "lodash 4.18 要求 Node 20", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 79% — 95/120
  模型调用 memory({"action": "add", "content": "CI 用 GitHub Actions，合并到 main 自动部署预发环境。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 133/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "replace", "content": "依赖升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 Node 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。", "old_text": "依赖升级踩坑：lodash 4.18", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 77% — 92/120
  模型调用 memory({"action": "add", "content": "CI 用 GitHub Actions，合并到 main 自动部署预发环境。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 130/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "replace", "content": "依赖统一用 pnpm。", "old_text": "商城项目统一用 pnpm 安装依赖。", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 71% — 85/120
  模型调用 memory({"action": "add", "content": "CI 用 GitHub Actions，合并到 main 自动部署预发环境。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 123/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "replace", "content": "依赖升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。", "old_text": "依赖升级踩坑：lodash 4.18", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 67% — 80/120
  模型调用 memory({"action": "add", "content": "CI 用 GitHub Actions，合并到 main 自动部署预发环境。", "target": "MEMORY.md"})
    │ 已添加。MEMORY.md 当前用量 98% — 118/120
助手：结论：已记下：CI 用 GitHub Actions，合并到 main 会自动部署到预发环境。

原因：这条信息会影响以后的操作建议，比如依赖升级、回滚这类改动一旦合进 main，就会直接上预发，所以我会提醒你先在分支上验证。

另外，MEMORY.md 已用到 98%（118/120），基本满了。我顺手把 lodash 和 axios 两条合并成了一条“依赖升级踩坑”，并精简了 pnpm 那条。下次再记新内容前，可能得先删掉或压缩旧条目，你到时候可以指定哪条不重要。

用户：团队刚决定从 pnpm 换成 bun 了。
  模型调用 memory({"action": "replace", "content": "依赖统一用 bun（原 pnpm，团队已切换）。", "old_text": "依赖统一用 pnpm。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 131/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "replace", "content": "升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。", "old_text": "依赖升级踩坑：lodash 4.18", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 97% — 116/120
  模型调用 memory({"action": "replace", "content": "依赖统一用 bun（原 pnpm）。", "old_text": "依赖统一用 pnpm。", "target": "MEMORY.md"})
    │ 错误：MEMORY.md 已满：写入后会达到 123/120 字符。请先合并或删除旧条目，再重新写入。
  模型调用 memory({"action": "replace", "content": "CI 用 GitHub Actions，合并 main 自动部署预发。", "old_text": "CI 用 GitHub Actions", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 94% — 113/120
  模型调用 memory({"action": "replace", "content": "依赖统一用 bun（原 pnpm）。", "old_text": "依赖统一用 pnpm。", "target": "MEMORY.md"})
    │ 已修改。MEMORY.md 当前用量 100% — 120/120
助手：结论：已更新为“依赖统一用 bun（原 pnpm）”。

原因：团队已切换，旧记录会误导后续操作，所以直接改掉而不是新增一条。

提醒：MEMORY.md 现在 120/120，完全满了。下次要记新东西前，得先删或压缩旧条目，比如“升级踩坑”那条可以再精简。

  这一会话里写入报错 6 次，模型修改或删除旧条目 8 次。
  会话结束时，磁盘上的记忆文件已有 MEMORY.md 3 条、USER.md 1 条；而这一会话发给模型的 system prompt 始终是开头那份空快照，一次也没变过。
  所以前缀缓存不会作废；新写的内容，模型是通过每次工具调用的返回值看到的。

━━━━ 会话 2：重新加载快照，带上会话 1 写下的记忆 ━━━━━━━━
    │ ## MEMORY.md [100% — 120/120]
    │ - 依赖统一用 bun（原 pnpm）。
    │ - 升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。
    │ - CI 用 GitHub Actions，合并 main 自动部署预发。
    │ 
    │ ## USER.md [35% — 21/60]
    │ - 代码注释一律用中文；回答先给结论再讲原因。

用户：帮我把依赖装一下。另外我准备把 react 升到 19，有什么要注意的？
助手：**结论：我这边没有终端权限，装依赖需要你自己跑 `bun install`（项目统一用 bun，别用 pnpm/npm）。React 19 升级建议单独开分支，先跑官方 codemod 再改代码。**

装依赖：
```bash
bun install
```

React 19 注意事项：

1. **同步升级**：`react`、`react-dom`、`@types/react`、`@types/react-dom` 必须一起到 19，混版本会报类型错。
2. **被移除的 API**（最容易踩）：
   - `ReactDOM.render` / `hydrate` / `unmountComponentAtNode` → 改用 `createRoot` / `hydrateRoot`
   - `ReactDOM.findDOMNode`、字符串 ref、函数组件的 `defaultProps`、`propTypes` 全部移除
   - `react-test-renderer` 已弃用
3. **类型变化**：`ReactElement` 的 props 默认变成 `unknown`，`JSX` 全局命名空间移到 `React.JSX`。跑 `npx types-react-codemod@latest preset-19 ./src` 自动改。
4. **新写法**：`ref` 可以直接当 prop 传（不用 `forwardRef`）；`<Context>` 可直接当 Provider；新增 `use()`、`useOptimistic`、`useFormStatus`、Actions。
5. **第三方库兼容**：升级前先确认 react-router、状态库、UI 库（antd v5 对 19 需要兼容补丁，v6 才原生支持）、动画库的 peer 版本；enzyme 不支持 19，测试库要 `@testing-library/react` v16+。
6. **StrictMode 更严格**：ref 回调不能有返回值、effect 里不能有未清理的副作用，dev 下会多报错。
7. **结合本项目历史**：之前 lodash/axios 升级都因 Node 18 和测试挂了回滚，React 19 本身不要求 Node 20，但配套工具链（vite 插件、eslint 插件）可能要求，先在本地跑通 `bun test` 和构建再合 main（合 main 会自动部署预发）。

需要的话我可以帮你列出仓库里所有依赖 React 的包，逐个核对兼容性。

━━━━ 索引常驻、详情按需（Claude Code 的做法） ━━━━
    │ # 记忆索引
    │ - [构建与依赖](build.md)
    │ - [代码风格](style.md)
    │ - [测试](testing.md)
    │ - [部署](deploy.md)

用户：这个项目用什么跑测试？
  模型调用 read_memory(testing.md)
  模型调用 read_memory(build.md)
助手：**测试工具**
- 单元测试和组件测试：**vitest** + @testing-library/react
- 端到端测试：**playwright**，只覆盖下单、支付、退款三条主流程

**运行方式**：项目使用 bun 作为包管理器，因此用 `bun test` 运行测试；更新快照时用 `bun test -u`。

**几个约定**
- 测试文件与被测文件放在同一目录，命名为 `xxx.test.tsx`
- 网络请求统一用 msw 模拟，不要直接请求测试环境
- 新增组件至少写一个渲染测试和一个交互测试

**常见失败原因**：CI 运行在 UTC，日期断言要固定时区；快照改动后要人工检查；偶发失败的 e2e 先重跑一次，不要直接加重试。

  常驻上下文的只有索引，约 34 token；把全部记忆文件都放进上下文则约 795 token。这次模型只读了 testing.md、build.md（约 435 token）。

模型写下的记忆文件在：…\labs\04-file-memory\.demo
````
<!-- output:end -->

</details>
