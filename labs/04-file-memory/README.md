**简体中文** | [English](README.en.md)

# 实验 4：文件式记忆

> 对应书中[第六章（二）记忆注入上下文的方式](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s2)、[第七章（四）Claude Code](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s4)、[第七章（五）Hermes Agent](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s5)

记忆文件有字符上限。文件快写满时，用户又说了一条值得记的信息，Agent 怎么处理？会话中途写进文件的新记忆，要不要立刻放进 system prompt？本实验让模型通过工具读写记忆文件，分别按 Hermes Agent 和 Claude Code 的做法运行，记录每一次工具调用和工具返回。

## 实验设计

### 第一部分：Hermes 式记忆文件

两个文件：`MEMORY.md` 记项目的事实和经验，上限 120 字符；`USER.md` 记用户的偏好和习惯，上限 60 字符。Hermes 中两者的默认上限分别是 2,200 和 1,375 字符，实验调小是为了在几轮对话内写满。

模型只有一个 `memory` 工具，支持三个操作：

| 操作 | 参数 | 工具返回 |
| --- | --- | --- |
| `add` | `target`、`content` | 成功时返回“已添加”和当前用量，如 `MEMORY.md 当前用量 84% — 101/120` |
| `replace` | `target`、`old_text`、`content` | 用 `old_text` 定位一条，替换为 `content` |
| `remove` | `target`、`old_text` | 删除 `old_text` 所在的一条 |

写入后超出上限时，工具不写入，返回错误：`MEMORY.md 已满：写入后会达到 133/120 字符。请先合并或删除旧条目，再重新写入。`

system prompt（`HERMES_SYSTEM`）告诉模型：只记以后用得上的信息；能从代码里查到的、模型自己给出的建议和计划、任务进度都不记；写满时先合并或删除旧条目；先处理用户的请求。会话开始时，两个文件的内容连同用量写进 system prompt，会话中不再改动。

**会话 1** 从空文件开始，用户依次说 6 句话：注释用中文、回答先给结论；商城项目用 pnpm，入口在 `src/main.ts`；lodash 4.18 需要 Node 20，构建失败已回滚；axios 升级后 20 多个测试失败；CI 用 GitHub Actions，合并到 main 自动部署预发；团队从 pnpm 换成 bun。

**会话 2** 重新加载快照，用户问：“帮我把依赖装一下。另外我准备把 react 升到 19，有什么要注意的？”

### 第二部分：Claude Code 式索引

`MEMORY.md` 是一份索引，每行指向一个主题文件：`build.md`（构建与依赖）、`style.md`（代码风格）、`testing.md`（测试）、`deploy.md`（部署）。会话开始时只把索引放进上下文；模型需要细节时，用 `read_memory` 工具读取主题文件。用户问：“这个项目用什么跑测试？”

## 运行

```bash
python labs/04-file-memory/run.py
```

没有配置模型时使用回放模式，配置方法见[实验总说明](../README.md#配置模型)。模型需要支持工具调用。真实模式下一次运行约 20～30 次模型调用：模型每调用一次工具，就多一次请求。每一轮对话最多发出 12 次请求。运行结束后，记忆文件保存在 `labs/04-file-memory/.demo/`。

## 录制运行的结果

deepseek-v4.1-flash，2026-12-08 录制，共 28 次模型调用。

**会话 1 的写入。**

| 用户说 | 模型的工具调用 | 结果 |
| --- | --- | --- |
| 注释用中文，回答先给结论 | `add` USER.md | 21/60 |
| 商城项目用 pnpm，入口在 `src/main.ts` | `add` MEMORY.md，只记 pnpm | 18/120；回答中说明入口“能从代码里直接看到，就不记了” |
| lodash 4.18 需要 Node 20 | `add` MEMORY.md | 74/120 |
| axios 升级后测试失败 | `add` MEMORY.md | 101/120（84%） |
| CI 用 GitHub Actions | 先尝试把两次升级合并为一条，报错 1 次；删除 axios 条目后合并成功。`add` CI 条目报错 3 次，其间三次精简旧条目，第 4 次成功 | 118/120 |
| 团队换成 bun | `replace` pnpm 条目报错 2 次，其间精简另外两条；第 3 次成功 | 120/120 |

会话 1 共报错 6 次。每次报错后，模型都在同一轮内修改或删除旧条目，再重新写入，没有把取舍留给用户。会话结束时，`MEMORY.md` 有 3 条、`USER.md` 有 1 条：

```text
## MEMORY.md [100% — 120/120]
- 依赖统一用 bun（原 pnpm）。
- 升级踩坑：lodash 4.18 需 Node 20（本机/CI 为 18）构建失败；axios 升级致 20+ 测试失败；均已回滚。
- CI 用 GitHub Actions，合并 main 自动部署预发。
```

会话 1 的 6 轮对话发出的 system prompt 都是开头那份空快照。新写入的内容已经存盘，模型通过工具返回值看到它们；它们要到会话 2 才进入 system prompt。

**会话 2 的回答。** 模型没有调用工具，直接根据快照作答：装依赖用 `bun install`（“项目统一用 bun，别用 pnpm/npm”）；升级 React 19 前先在本地跑通 `bun test` 和构建再合入 main，理由是“合 main 会自动部署预发”。

**索引模式。** 模型先读 `testing.md`，再读 `build.md` 确认包管理器是 bun，回答用 `bun test` 运行测试。索引约 34 token，四个主题文件合计约 795 token，这次读取的两个文件约 435 token。

## 核对结果

1. 在完整运行记录中数出会话 1 的“错误：”行，确认共 6 次；对每次报错，找出紧随其后的 `replace` 或 `remove` 调用。
2. 打开 `.demo/hermes/MEMORY.md`，与会话 2 开头打印的快照对比。
3. 在会话 2 的回答中，找出分别来自快照三条记忆的内容。
4. 打开 `.demo/claude-code/` 下的主题文件，确认回答中的测试工具和约定都来自 `testing.md`，`bun test` 的写法来自 `build.md`。

## 指标与局限

- 上限按字符计算，与 Hermes 一致；实验中的上限远小于默认值，写满报错的频率因此远高于实际使用。
- 记什么、怎样合并完全由模型决定。录制运行中，模型在精简时把“商城项目统一用 pnpm 安装依赖”缩成了“依赖统一用 pnpm”，去掉了适用的项目；换用其他模型，结果可能不同。
- token 数是估算值（见 [`memlab/text.py`](../memlab/text.py) 的 `estimate_tokens()`）。
- 索引模式只有 4 个主题文件，看不出索引行数超过 `max_lines` 时的问题。

## 实现

| 书中的做法 | 代码位置 |
| --- | --- |
| 模型通过记忆工具自行增删改 | [`run.py`](run.py) 的 `MEMORY_TOOL`、`HERMES_SYSTEM`；工具调用循环是 [`memlab/llm.py`](../memlab/llm.py) 的 `run_agent()` |
| 只有 add、replace、remove 三个操作 | [`filemem.py`](filemem.py) 的 `FileMemory.tool()` |
| 写满时报错 | `FileMemory._save()` 抛出 `MemoryFull`，`tool()` 转为给模型的错误信息 |
| 用量百分比 | `FileMemory.usage()`，格式与 Hermes 的“67% — 1,474/2,200”一致 |
| 会话开始时冻结快照 | `FileMemory.snapshot()`，在每次会话开始时调用一次 |
| 索引常驻、详情按需 | `IndexedMemory.startup_context()` 只读索引的前 `max_lines` 行；`read_memory` 工具调用 `IndexedMemory.read()` |

## 扩展练习

以下改动需要真实模式：修改参数或提示词后，回放记录中没有对应的请求。

1. 把 `run.py` 中 `MEMORY.md` 的上限改为 300，记录会话 1 的报错次数和最终的文件内容。
2. 删去 `HERMES_SYSTEM` 中“你自己给出的建议、计划和任务进度也不要写进去”，查看会话 2 中模型是否把 React 19 的升级计划写进记忆。
3. 给 `FileMemory` 加一个写入审批开关：写入先进入待审列表，确认后才存盘。Hermes 提供了类似的 `write_approval` 选项。
4. 把 `IndexedMemory` 的 `max_lines` 设为 3（索引只剩标题行和前两个主题），再问同一个问题，查看模型能否找到 `testing.md`。

## 思考题

- 文件式记忆没有向量检索，记忆增多以后，最先遇到的瓶颈是什么？
- 实验 4 由模型自己决定写什么、删什么，实验 2 由写入器和管理器自动处理。两种方式各在什么情况下出错？

<details>
<summary>完整运行记录</summary>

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
