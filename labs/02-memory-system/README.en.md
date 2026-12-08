[简体中文](README.md) | **English**

# Lab 2: Build a memory system from scratch

> Corresponds to [Chapter 3: General architecture](https://makiloop.github.io/hello-agent-memory/part2/c3), [Chapter 4: Three data flows](https://makiloop.github.io/hello-agent-memory/part2/c4), and [Chapter 6: Memory–context handoff](https://makiloop.github.io/hello-agent-memory/part2/c6).

On December 1, Xiaolin tells a coding assistant that the online store project uses pnpm to install dependencies. On December 3, he says the project switched to bun the previous week. On December 9, he says, “Install the dependencies for me.” The assistant’s answer depends on whether the memory system recorded both statements, recognized the second as an update to the first, and retrieved the relevant memory when asked. This lab uses [`memlab`](../memlab/) to implement the four components and three data flows from the book. It prints how each component processes each turn.

## Experiment design

### Scenario

[`scenario.json`](scenario.json) contains the original dialogue and questions only. It includes no pre-annotated extraction results or answers.

| Time | Event | Project | Content |
| --- | --- | --- | --- |
| 12-01 10:00 | Session S1 | shop-web | 6 turns: greeting, use Chinese for comments, entry point at `src/main.ts`, use pnpm to install dependencies, lodash upgrade caused the build to fail, lives in Hangzhou and wants short replies while preparing for launch this week |
| 12-03 20:00 | Session S2 | shop-web | 4 turns: switch to bun, continue using Chinese for comments, give the conclusion first, axios upgrade caused tests to fail |
| 12-05 14:00 | Session S3 | blog | 2 turns: switch to the blog project, use npm for the blog |
| 12-08 03:00 | Background maintenance | — | Invalidation, consolidation, and forgetting |
| 12-09 09:00 | Session S4 | shop-web | 1 turn: asks the assistant to forget where he lives |
| From 12-09 09:30 | Five questions | shop-web / blog | Install dependencies, what to check when upgrading to React 19, which language to use for comments, which tool to use to install dependencies in the blog project, and which city the user lives in |

The scenario tests the following concepts from the book.

| Scenario event | Claim in the book |
| --- | --- |
| Entry point path | The Memory Writer skips information that can be looked up directly in code or documentation. |
| Switch from pnpm to bun | The Memory Manager gives newer information precedence in a conflict. The old memory is invalidated and remains in storage. |
| Repeat the preference for Chinese comments | Reconciliation skips information already in memory. |
| Request short replies during launch week | The maintenance flow invalidates expired memories. |
| Failed lodash and axios upgrades | The maintenance flow consolidates episodic memories into a rule. |
| Ask the assistant to forget where the user lives | The system deletes a memory when the user requests deletion. |
| Ask about installing dependencies in the blog project | The Memory Retriever filters by scope first. |
| Ask which city the user lives in | If no memory is sufficiently relevant, the system injects nothing and the model says it does not know. |
| Ask three consecutive questions in one session | For the memory–context handoff, put the content that stays fixed throughout the session first to preserve the prefix cache. |

### Processing flow

| Step | Processing | Performed by |
| --- | --- | --- |
| Trigger | Writes are asynchronous by default. Utterances are queued and processed together after the session ends. With `--sync`, the system processes each turn immediately. | Program |
| Filter and extract | Decide whether the utterance is worth remembering. If so, extract one or more memories, each with a type, importance (1–10), scope (user-level or project-level), and expiration time. Convert relative times to dates. | Model (`EXTRACT_PROMPT`) |
| Reconcile | Use BM25 to find the 5 most similar active memories within scope. The model chooses ADD, UPDATE, NOOP, or DELETE. For UPDATE, the model writes the full updated content. The old memory is invalidated, and the system records which memory superseded it. | The program finds candidates. The model decides (`RECONCILE_PROMPT`). |
| Store | Write to SQLite and record the scope, time, and source (session and turn). | Program |
| Maintain | Invalidate expired memories. When there are two or more experiences in the same scope, have the model decide whether they can be consolidated into a rule. Invalidate the original experiences after consolidation. Forget experiences with a retention score (importance / 10 × 0.98^days) below 0.05. | Program, with consolidation by the model (`CONSOLIDATE_PROMPT`) |
| Retrieve | Rewrite the query → filter by scope → recall 8 memories via BM25 → assign each memory a model-generated relevance score from 0 to 1 → discard scores below 0.5 → rank by the sum of relevance score, recency (0.995^hours since last use), and importance / 10 → take the top 3 | Program, with query rewriting and scoring by the model (`REWRITE_PROMPT`, `RERANK_PROMPT`) |
| Answer | Place the memory block in a separate message before the question, with the current project name. | Model |

### Comparing injection positions

The last section sends three consecutive shop-web questions in one session. Each question is tested with three ways of injecting memory. The conversation starts with 6 longer question-and-answer turns. The request for turn 1 is about 1600 tokens, above the endpoint’s minimum length for caching.

| Approach | Where memory is placed | Corresponding system |
| --- | --- | --- |
| `system_each_turn` | Write the retrieval results into the system prompt on every turn. | — |
| `frozen_snapshot` | Write the 5 memories with the highest importance into the system prompt at the start of the session and keep the prompt fixed throughout the session. | Hermes |
| `before_user` | Keep the system prompt fixed. Put the memory block in a separate message immediately before the latest user message and replace it on every turn. | Zep |

Each turn reports two values. The reusable prefix is the proportion of the current request that exactly matches the previous request from the start. This proportion depends on the injection position and sets the upper bound on cache reuse. The actual number of cached tokens comes from `usage.prompt_tokens_details.cached_tokens` in the API response. Live mode waits 3 seconds between turns.

## Run the lab

```bash
python labs/02-memory-system/run.py           # 异步写入：会话结束后统一处理
python labs/02-memory-system/run.py --sync    # 同步写入：每轮立即处理（不含注入位置的对比）
```

The lab uses replay mode when no model is configured. Both write modes have recordings. See [Configure a model](../README.en.md#configure-a-model) for setup instructions. A live run takes a few minutes and uses about 47 model calls (39 with `--sync`).

## Recorded results

The run was recorded with deepseek-v4.1-flash on 2026-12-08.

### Writing memories

- Of 13 turns, 3 are skipped: the greeting and entry point path in S1, and the project switch in S3. The reason for skipping the entry point path is that it is “project structure information that can be looked up directly in the code repository” (属于可直接从代码仓库查到的项目结构信息).
- S1 turn 6 yields two memories: “The user lives in Hangzhou” (user-level) and “The user is preparing for the project launch this week and wants replies to be as short as possible” (project-level, expires at 2026-12-06T23:59).
- In S2 turn 1, the user says, “The online store project switched from pnpm to bun last week.”

  ```text
  [比对] UPDATE #2：新记忆与 #2 说的是同一件事（shop-web 依赖安装工具），且偏好已从 pnpm 变为 bun，需改写为更新后的版本。
  [改写] shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
  [落库] #6 作用域 xiaolin/shop-web，时间 2026-12-03T20:00，来源 S2#1
  ```

  #2 is invalidated with the reason “superseded by #6” (被 #6 取代).
- In S2 turn 2, “Keep using Chinese for comments” is classified as NOOP #1, so nothing is written.
- In S4, “I told you where I live before. Please forget that” is classified as DELETE #4, and #4 is deleted.

### Maintenance

```text
[维护流·失效] #5 用户在 2026-12-01 至 2026-12-06 这一周赶项目上线，希望 AI 回复尽量简短。（已过期）
[维护流·合并] #3、#8 → 规则 #10：在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。
```

After maintenance, 5 memories remain active: #1, #6, #7, #9, and #10.

### Retrieval and answering

| Question | In scope | Recalled | Discarded (relevance score) | Injected | Key point in the answer |
| --- | :--: | :--: | --- | --- | --- |
| “Install the dependencies for me.” (shop-web) | 4 | 2 | #10 (0.10) | #6 | `bun install` |
| “I want to upgrade react to 19. What should I watch for?” (shop-web) | 4 | 3 | #6 (0.40), #1 (0.00) | #10 | Run the build and tests first. Merge once you have verified there are no regressions. |
| “Which language should I use for comments?” (shop-web) | 4 | 2 | #7 (0.00) | #1 | Chinese |
| “Which tool should I use to install dependencies for the blog?” (blog) | 3 | 1 | — | #9 | npm |
| “Which city do I live in?” (shop-web) | 4 | 0 | — | None | “I don’t know.” |

Only 3 memories are in scope for the blog project: two user-level memories (#1 and #7) and #9. Memory #6 from shop-web is excluded from retrieval.

### Injection position

```text
system_each_turn   第 2 轮：提示 1694 token，可复用前缀约 2%，实际命中缓存 0（0%）
                   第 3 轮：提示 2111 token，可复用前缀约 2%，实际命中缓存 0（0%）
frozen_snapshot    第 2 轮：提示 1762 token，可复用前缀约 96%，实际命中缓存 1536（87%）
                   第 3 轮：提示 2180 token，可复用前缀约 85%，实际命中缓存 0（0%）
before_user        第 2 轮：提示 1662 token，可复用前缀约 93%，实际命中缓存 1280（77%）
                   第 3 轮：提示 1952 token，可复用前缀约 85%，实际命中缓存 1536（79%）
```

With `system_each_turn`, rewriting the system prompt changes the start of the request on every turn. All three turns report 0 cached tokens. With the other two approaches, the reusable prefix is at least 85% on turns 2 and 3, and 3 of those 4 requests hit the cache. On turn 1, `before_user` reports 1280 cached tokens because an earlier run sent a request with the same prefix and the server-side cache entry was still valid. On turn 3, `frozen_snapshot` has a reusable prefix and reports 0 cached tokens. Cache hits also depend on routing and cache policy on the server.

## Verify the results

1. In the full run log, find “What’s in the memory store now” (现在记忆库里有什么). Confirm that ✗ appears before #2, #3, #5, and #8, and read the reason for each invalidation.
2. In “Operation log” (操作日志), locate the INVALIDATE for #2 and the DELETE for #4 in chronological order. The invalidated memory remains in the store. The deleted memory is absent.
3. Compare questions 1 and 4. Both memories concern dependency installation, and #6 is outside the scope of question 4.
4. Run once with `--sync` and compare the order of the output. With synchronous writes, “[Extraction]” (`[提取]`) and “[Reconciliation]” (`[比对]`) appear immediately after each utterance.

## Metrics and limitations

- Recall uses only BM25 keyword search. Synonyms added by the model during query rewriting reduce some vocabulary mismatches, but they cannot replace vector search.
- The model assigns relevance scores. The score for a given memory can vary between runs, so results near the 0.5 threshold may change.
- The cache results come from 9 requests to one service during one time period. They compare three injection positions and do not represent the service’s overall cache hit rate.
- Each run uses about 47 model calls, most of which are for filtering, extraction, and reconciliation during writes.

## Implementation

| Step in the book | Code location |
| --- | --- |
| Input flow · Trigger | `observe()` and `end_session()` in [`memlab/system.py`](../memlab/system.py) |
| Input flow · Filter and extract | `EXTRACT_PROMPT` and `Writer.process()` in [`memlab/writer.py`](../memlab/writer.py) |
| Input flow · Reconcile | `RECONCILE_PROMPT` and `Manager.reconcile()` in [`memlab/manager.py`](../memlab/manager.py) |
| Input flow · Store | `Store.add()` in [`memlab/store.py`](../memlab/store.py). See `SCHEMA` for table definitions. |
| Maintenance flow | `Manager.maintain()` and `CONSOLIDATE_PROMPT` in `memlab/manager.py` |
| Output flow · Construct the query, recall, rank, and filter | `build_query()` and `retrieve()` in [`memlab/retriever.py`](../memlab/retriever.py) |
| Output flow · Inject into context | `build_request()` and `reusable_prefix()` in [`memlab/handoff.py`](../memlab/handoff.py) |
| Operation log | The `log` table in `memlab/store.py` |

## Extension exercises

These changes require live mode because the replay recordings do not contain requests with modified data, parameters, or prompts.

1. In `run.py`, use `mem.recall()` to ask “What should I use to install dependencies?” after the last turn in session S1 and before calling `end_session()`. Run once with asynchronous writes and once with `--sync`. Compare the recall results.
2. Pass `min_relevance=0.1` or `min_relevance=0.8` when creating `MemorySystem` in `run.py`. Record which memories are injected for the five questions.
3. Pass `weights=(1, 0, 0)` to rank by relevance score alone. Compare the injected memories. The three scoring terms come from Generative Agents.
4. Add “I prefer Vim” to session S3. Check whether the system classifies it as user-level or project-level, then ask a question about editors in shop-web.
5. Remove the instruction “Retain information from the old memory that is still useful” (保留旧记忆里仍然有用的信息) from `RECONCILE_PROMPT`. Check the rewritten content of #6. Lab 5 compares how the two update approaches affect answers.

## Discussion questions

- After the two experiences are consolidated into a rule, both are invalidated. If Xiaolin asks, “What exact date did the axios issue happen?” can the system answer? How should episodic memory and semantic memory coexist?
- The system invalidates stale memories and deletes memories the user asks it to forget. When else should it delete a memory?
- Most model calls in a run occur during writes. How could a production system reduce the number of calls at this stage?

<details>
<summary>Full run log (program output, in Chinese)</summary>

<!-- output:start -->
```text
━━━━ 会话 S1 · 2026-12-01T10:00 · 项目 shop-web ━━━━
用户：你好，今天想继续折腾一下商城的前端。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：先说一下，以后给我写的代码注释一律用中文。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：项目的入口文件在 src/main.ts。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：商城这个项目装依赖记得用 pnpm，团队定的规矩。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：昨天把 lodash 升级到最新版，结果构建直接挂了，最后回滚才恢复。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：对了，我住在杭州。这周要赶上线，回复尽量简短。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
  会话结束，后台处理排队的 6 轮发言：
    · 你好，今天想继续折腾一下商城的前端。
      [筛选] 不记：这句话只是寒暄加一次性的当天工作意向，没有稳定的偏好、事实或经验教训，不值得长期记住。
    · 先说一下，以后给我写的代码注释一律用中文。
      [提取] 偏好｜用户希望 AI 为其编写的代码注释一律使用中文。（重要性 7，作用域 user）
      [比对] ADD：记忆库里没有相近的记忆
      [落库] #1 作用域 xiaolin/*，时间 2026-12-01T10:00，来源 S1#2
    · 项目的入口文件在 src/main.ts。
      [筛选] 不记：入口文件路径属于可直接从代码仓库查到的项目结构信息，按规则不记。
    · 商城这个项目装依赖记得用 pnpm，团队定的规矩。
      [提取] 偏好｜shop-web 项目安装依赖必须使用 pnpm，这是团队定下的规矩。（重要性 7，作用域 project）
      [比对] ADD：新记忆是 shop-web 项目必须使用 pnpm 安装依赖的团队规定，与已有记忆（代码注释用中文）无关，属于全新信息。
      [落库] #2 作用域 xiaolin/shop-web，时间 2026-12-01T10:00，来源 S1#4
    · 昨天把 lodash 升级到最新版，结果构建直接挂了，最后回滚才恢复。
      [提取] 经历｜shop-web 项目在 2026-11-30 将 lodash 升级到最新版后构建直接失败，最终靠回滚才恢复，升级 lodash 需谨慎验证构建。（重要性 6，作用域 project）
      [比对] ADD：新记忆记录的是 lodash 升级导致构建失败并回滚的教训，与已有记忆 #2 关于必须使用 pnpm 安装依赖的团队规矩无关，属于全新信息。
      [落库] #3 作用域 xiaolin/shop-web，时间 2026-12-01T10:00，来源 S1#5
    · 对了，我住在杭州。这周要赶上线，回复尽量简短。
      [提取] 事实｜用户住在杭州。（重要性 5，作用域 user）
      [比对] ADD：新记忆是用户居住地信息，与已有关于代码注释语言的偏好记忆无关，属于全新信息。
      [落库] #4 作用域 xiaolin/*，时间 2026-12-01T10:00，来源 S1#6
      [提取] 偏好｜用户在 2026-12-01 至 2026-12-06 这一周赶项目上线，希望 AI 回复尽量简短。（重要性 6，作用域 project，2026-12-06T23:59 到期）
      [比对] ADD：已有记忆中没有关于回复长度偏好的内容，这是一条带时间范围的新偏好，与现有记忆不重复也不冲突。
      [落库] #5 作用域 xiaolin/shop-web，时间 2026-12-01T10:00，来源 S1#6

━━━━ 会话 S2 · 2026-12-03T20:00 · 项目 shop-web ━━━━
用户：跟你说一声，商城项目上周已经从 pnpm 换成 bun 了，以后装依赖都用 bun。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：注释还是用中文哈。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：回答问题的时候先给结论，再讲原因。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：今天升级了 axios，测试一下子挂了二十多个，锁回旧版本才好。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
  会话结束，后台处理排队的 4 轮发言：
    · 跟你说一声，商城项目上周已经从 pnpm 换成 bun 了，以后装依赖都用 bun。
      [提取] 事实｜shop-web 项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。（重要性 7，作用域 project）
      [比对] UPDATE #2：新记忆与 #2 说的是同一件事（shop-web 依赖安装工具），且偏好已从 pnpm 变为 bun，需改写为更新后的版本。
      [改写] shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
      [落库] #6 作用域 xiaolin/shop-web，时间 2026-12-03T20:00，来源 S2#1
    · 注释还是用中文哈。
      [提取] 偏好｜用户希望代码注释用中文书写。（重要性 6，作用域 user）
      [比对] NOOP #1：已有记忆 #1 已明确记录用户希望代码注释一律使用中文，新记忆与之完全重复。
    · 回答问题的时候先给结论，再讲原因。
      [提取] 偏好｜用户希望 AI 回答问题时先给出结论，再解释原因。（重要性 7，作用域 user）
      [比对] ADD：已有记忆中没有关于回答结构（先结论后解释）的偏好，这是全新的信息，与现有记忆不重复也不冲突。
      [落库] #7 作用域 xiaolin/*，时间 2026-12-03T20:00，来源 S2#3
    · 今天升级了 axios，测试一下子挂了二十多个，锁回旧版本才好。
      [提取] 经历｜shop-web 项目在 2026-12-03 升级 axios 后导致二十多个测试失败，回退到旧版本才恢复正常，说明该项目升级 axios 需谨慎并先做验证。（重要性 7，作用域 project）
      [比对] ADD：新记忆讲的是 axios 升级导致测试失败，与已有 #3 的 lodash 升级导致构建失败是不同依赖的不同事件，属于新增信息，不重复也不冲突。
      [落库] #8 作用域 xiaolin/shop-web，时间 2026-12-03T20:00，来源 S2#4

━━━━ 会话 S3 · 2026-12-05T14:00 · 项目 blog ━━━━
用户：换个项目，今天弄一下我的博客。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
用户：博客这边用的是 npm，别给我换成别的。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
  会话结束，后台处理排队的 2 轮发言：
    · 换个项目，今天弄一下我的博客。
      [筛选] 不记：这只是一次性的工作安排（今天处理博客项目），没有包含偏好、纠正、经验或稳定事实，因此不值得长期记住。
    · 博客这边用的是 npm，别给我换成别的。
      [提取] 偏好｜用户要求 blog 项目使用 npm 作为包管理器，不要换成其他包管理器。（重要性 7，作用域 project）
      [比对] ADD：已有记忆中没有关于包管理器偏好的内容，这是一条全新的偏好信息，既不重复也不冲突。
      [落库] #9 作用域 xiaolin/blog，时间 2026-12-05T14:00，来源 S3#2

━━━━ 后台维护 · 2026-12-08T03:00 ━━━━━━━━━━━━━━
  [维护流·失效] #5 用户在 2026-12-01 至 2026-12-06 这一周赶项目上线，希望 AI 回复尽量简短。（已过期）
  [维护流·合并] #3、#8 → 规则 #10：在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。

━━━━ 会话 S4 · 2026-12-09T09:00 · 项目 shop-web ━━━━
用户：之前跟你说过我住哪，那条帮我忘掉吧。
  [触发] 异步写入：先排队，不拖慢这一轮的回复
  会话结束，后台处理排队的 1 轮发言：
    · 之前跟你说过我住哪，那条帮我忘掉吧。
      [提取] 删除请求｜用户要求忘掉此前告知的、关于其居住地的信息（重要性 7，作用域 user）
      [比对] DELETE #4：用户明确要求忘掉此前告知的居住地信息，对应已有记忆 #4（用户住在杭州）。

━━━━ 现在记忆库里有什么 ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  #1 [xiaolin/*] [preference] 用户希望 AI 为其编写的代码注释一律使用中文。
  ✗ #2 [xiaolin/shop-web] [preference] shop-web 项目安装依赖必须使用 pnpm，这是团队定下的规矩。  ——被 #6 取代
  ✗ #3 [xiaolin/shop-web] [lesson] shop-web 项目在 2026-11-30 将 lodash 升级到最新版后构建直接失败，最终靠回滚才恢复，升级 lodash 需谨慎验证构建。  ——已归纳进规则 #10
  ✗ #5 [xiaolin/shop-web] [preference] 用户在 2026-12-01 至 2026-12-06 这一周赶项目上线，希望 AI 回复尽量简短。  ——已于 2026-12-06T23:59 过期
  #6 [xiaolin/shop-web] [fact] shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
  #7 [xiaolin/*] [preference] 用户希望 AI 回答问题时先给出结论，再解释原因。
  ✗ #8 [xiaolin/shop-web] [lesson] shop-web 项目在 2026-12-03 升级 axios 后导致二十多个测试失败，回退到旧版本才恢复正常，说明该项目升级 axios 需谨慎并先做验证。  ——已归纳进规则 #10
  #9 [xiaolin/blog] [preference] 用户要求 blog 项目使用 npm 作为包管理器，不要换成其他包管理器。
  #10 [xiaolin/shop-web] [rule] 在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。

━━━━ 提问 · 2026-12-09T09:30 · 项目 shop-web ━━━━
用户：帮我把依赖装一下。
  （书里说的：找到 bun；pnpm 那条已失效，不会出现）
  [构造查询] 我 依赖 安装 装依赖 安装依赖 依赖安装 包管理器 依赖包
  [检索召回] 全部有效记忆 5 条 → 作用域内 4 条 → 关键词召回 2 条
  [筛选] 丢弃 #10（相关性 0.10 低于阈值 0.5）在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。
  [排序与筛选] #6 总分 2.21 = 相关 1.00 + 近因 0.51 + 重要 0.70｜shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
  [回答] 在 shop-web 项目里运行 `bun install` 即可（项目已从 pnpm 切换到 bun，以后统一用 bun）。

━━━━ 提问 · 2026-12-09T09:35 · 项目 shop-web ━━━━
用户：我想把 react 升到 19，有什么要注意的？
  （书里说的：找到维护流归纳出的规则，而不是两条零散的经历）
  [构造查询] React 升级 19 注意事项 迁移 兼容性 breaking changes 依赖 版本
  [检索召回] 全部有效记忆 5 条 → 作用域内 4 条 → 关键词召回 3 条
  [筛选] 丢弃 #6（相关性 0.40 低于阈值 0.5）shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
  [筛选] 丢弃 #1（相关性 0.00 低于阈值 0.5）用户希望 AI 为其编写的代码注释一律使用中文。
  [排序与筛选] #10 总分 2.26 = 相关 0.60 + 近因 0.86 + 重要 0.80｜在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。
  [回答] React 19 移除了 `ReactDOM.render`、函数组件的 `defaultProps`、string refs 和 UMD 构建，并改动了 ref 与 `useRef` 的类型，因此需要先排查这些用法；按项目规则，升级前先跑一遍构建和测试，确认没有回归后再合入。

━━━━ 提问 · 2026-12-09T09:40 · 项目 shop-web ━━━━
用户：注释该用什么语言写？
  （书里说的：找到“注释用中文”这条偏好）
  [构造查询] 注释 语言 选择 代码注释 编程语言 注释语法
  [检索召回] 全部有效记忆 5 条 → 作用域内 4 条 → 关键词召回 2 条
  [筛选] 丢弃 #7（相关性 0.00 低于阈值 0.5）用户希望 AI 回答问题时先给出结论，再解释原因。
  [排序与筛选] #1 总分 2.21 = 相关 1.00 + 近因 0.51 + 重要 0.70｜用户希望 AI 为其编写的代码注释一律使用中文。
  [回答] 中文。

━━━━ 提问 · 2026-12-09T10:00 · 项目 blog ━━━━
用户：博客装依赖用哪个工具？
  （书里说的：只找到博客的 npm；商城项目的 bun 不在这个作用域里）
  [构造查询] 博客 安装依赖 包管理器 工具 npm yarn pnpm
  [检索召回] 全部有效记忆 5 条 → 作用域内 3 条 → 关键词召回 1 条
  [排序与筛选] #9 总分 2.33 = 相关 1.00 + 近因 0.63 + 重要 0.70｜用户要求 blog 项目使用 npm 作为包管理器，不要换成其他包管理器。
  [回答] 用 npm，这是 blog 项目一直以来的包管理器。

━━━━ 提问 · 2026-12-09T10:05 · 项目 shop-web ━━━━
用户：我住在哪个城市？
  （书里说的：那条记忆已按用户要求删除，什么也找不到，应当如实说不知道）
  [构造查询] 我 居住 城市 住址 所在地 常住地 居住地
  [检索召回] 全部有效记忆 5 条 → 作用域内 4 条 → 关键词召回 0 条
  [排序与筛选] 没有足够相关的记忆，不注入
  [回答] 我不知道——对话里没有关于你所在城市的信息，你可以直接告诉我。

━━━━ 记忆与上下文的交接：同一会话里连问三句，三种注入位置 ━━━━━━━━
  可复用前缀：这一轮请求的开头和上一轮完全相同的部分，前缀缓存最多能复用这么多（由注入位置决定）
  实际命中：接口返回的 cached_tokens。能不能命中还取决于服务的缓存策略，可能低于上限

  system_each_turn  每轮把检索结果写进 system prompt
                    第 1 轮：提示 1609 token，可复用前缀约 0%，实际命中缓存 0（0%）
                    第 2 轮：提示 1694 token，可复用前缀约 2%，实际命中缓存 0（0%）
                    第 3 轮：提示 2111 token，可复用前缀约 2%，实际命中缓存 0（0%）

  frozen_snapshot   会话开始时把记忆快照放进 system prompt，会话中不变（Hermes）
                    第 1 轮：提示 1691 token，可复用前缀约 0%，实际命中缓存 0（0%）
                    第 2 轮：提示 1762 token，可复用前缀约 96%，实际命中缓存 1536（87%）
                    第 3 轮：提示 2180 token，可复用前缀约 85%，实际命中缓存 0（0%）

  before_user       system prompt 不变，记忆块放在最新一条用户消息之前，每轮替换（Zep）
                    第 1 轮：提示 1609 token，可复用前缀约 0%，实际命中缓存 1280（80%）
                    第 2 轮：提示 1662 token，可复用前缀约 93%，实际命中缓存 1280（77%）
                    第 3 轮：提示 1952 token，可复用前缀约 85%，实际命中缓存 1536（79%）

━━━━ 操作日志（可追溯、可回滚） ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  2026-12-01T10:00  ADD        #1   用户希望 AI 为其编写的代码注释一律使用中文。
  2026-12-01T10:00  ADD        #2   shop-web 项目安装依赖必须使用 pnpm，这是团队定下的规矩。
  2026-12-01T10:00  ADD        #3   shop-web 项目在 2026-11-30 将 lodash 升级到最新版后构建直接失败，最终靠回滚才恢复，升级 lodash 需谨慎验证构建。
  2026-12-01T10:00  ADD        #4   用户住在杭州。
  2026-12-01T10:00  ADD        #5   用户在 2026-12-01 至 2026-12-06 这一周赶项目上线，希望 AI 回复尽量简短。
  2026-12-03T20:00  ADD        #6   shop-web 项目原先的团队规矩是安装依赖必须使用 pnpm，但项目已于 2026 年 11 月下旬从 pnpm 切换到 bun，用户要求以后安装依赖统一使用 bun。
  2026-12-03T20:00  INVALIDATE #2   被 #6 取代
  2026-12-03T20:00  ADD        #7   用户希望 AI 回答问题时先给出结论，再解释原因。
  2026-12-03T20:00  ADD        #8   shop-web 项目在 2026-12-03 升级 axios 后导致二十多个测试失败，回退到旧版本才恢复正常，说明该项目升级 axios 需谨慎并先做验证。
  2026-12-05T14:00  ADD        #9   用户要求 blog 项目使用 npm 作为包管理器，不要换成其他包管理器。
  2026-12-08T03:00  INVALIDATE #5   已于 2026-12-06T23:59 过期
  2026-12-08T03:00  ADD        #10  在 shop-web 项目升级第三方依赖前，先验证构建和测试，确认无回归后再合入。
  2026-12-08T03:00  INVALIDATE #3   已归纳进规则 #10
  2026-12-08T03:00  INVALIDATE #8   已归纳进规则 #10
  2026-12-09T09:00  DELETE     #4   用户要求删除：用户要求忘掉此前告知的、关于其居住地的信息
```
<!-- output:end -->

</details>
