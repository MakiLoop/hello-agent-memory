[简体中文](README.md) | **English**

# Lab 2: Build a memory system from scratch

> Corresponds to [Chapter 3: A General Engineering Architecture for Agent Memory Systems](https://makiloop.github.io/hello-agent-memory/en/part2/c3), [Chapter 4: The Three Data Flows of Memory](https://makiloop.github.io/hello-agent-memory/en/part2/c4), and [Chapter 6: Memory–Context Handoff](https://makiloop.github.io/hello-agent-memory/en/part2/c6).

On December 1, Lin tells a coding assistant that the shop project installs dependencies with pnpm. On December 3, he says the project switched to bun the previous week. On December 9, he says, “Please install the dependencies for me.” The assistant’s answer depends on whether the memory system recorded both statements, recognized the second as an update to the first, and retrieved the relevant memory when asked. This lab uses [`memlab`](../memlab/) to implement the four components and three data flows from the book. It prints how each component processes each turn.

## Experiment design

### Scenario

[`scenario.en.json`](scenario.en.json) (Chinese version: [`scenario.json`](scenario.json)) contains the original dialogue and questions only. It includes no pre-annotated extraction results or answers.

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

The last section sends three consecutive shop-web questions in one session. Each question is tested with three ways of injecting memory. The conversation starts with 6 longer question-and-answer turns. The request for turn 1 is about 1800 tokens, above the endpoint’s minimum length for caching.

| Approach | Where memory is placed | Corresponding system |
| --- | --- | --- |
| `system_each_turn` | Write the retrieval results into the system prompt on every turn. | — |
| `frozen_snapshot` | Write the 5 memories with the highest importance into the system prompt at the start of the session and keep the prompt fixed throughout the session. | Hermes |
| `before_user` | Keep the system prompt fixed. Put the memory block in a separate message immediately before the latest user message and replace it on every turn. | Zep |

Each turn reports two values. The reusable prefix is the proportion of the current request that exactly matches the previous request from the start. This proportion depends on the injection position and sets the upper bound on cache reuse. The actual number of cached tokens comes from `usage.prompt_tokens_details.cached_tokens` in the API response. Live mode waits 3 seconds between turns.

## Run the lab

```bash
python labs/02-memory-system/run.py --lang en           # asynchronous writes: processed together after each session
python labs/02-memory-system/run.py --lang en --sync    # synchronous writes: each turn is processed immediately (no injection-position comparison)
```

Without `--lang en`, the lab runs in Chinese, with the Chinese scenario and prompts.

The lab uses replay mode when no model is configured. Both write modes have recordings. See [Configure a model](../README.en.md#configure-a-model) for setup instructions. A live run takes a few minutes and uses about 46 model calls (37 with `--sync`).

## Recorded results

The English run was recorded with deepseek-v4.1-flash on 2026-12-10 and took 46 model calls (37 with `--sync`). The [Chinese guide](README.md) describes the Chinese run.

### Writing memories

- Of 13 turns, 3 are skipped: the greeting and the entry point path in S1, and the project switch in S3. The reason for skipping the entry point path is that it is “code structure information that can be looked up directly in the repository”.
- S1 turn 6 yields two memories: “The user lives in Hangzhou” (user-level) and “The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week” (user-level, expires at 2026-12-06T23:59).
- In S2 turn 1, the user says, “Last week the shop project switched from pnpm to bun, so use bun to install dependencies from now on.”

  ```text
  [Reconcile] UPDATE #2: The new memory changes the same dependency-installation rule recorded in memory #2, so that memory should be updated to reflect the switch to bun.
  [Rewrite] The shop-web project's team rule was to install dependencies with pnpm rather than npm or yarn, but the project switched from pnpm to bun in late November 2026, so dependencies should now be installed with bun.
  [Store] #6 scope lin/shop-web, time 2026-12-03T20:00, source S2#1
  ```

  #2 is invalidated with the reason “Superseded by #6”.
- In S2 turn 2, “Keep writing the comments in Chinese” is classified as NOOP #1, so nothing is written.
- In S4, “I told you before where I live. Please forget that” is classified as DELETE #4, and #4 is deleted.

### Maintenance

```text
[Maintenance · invalidate] #5 The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week. (expired)
[Maintenance · merge] #3, #8 → rule #10: Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.
```

After maintenance, 5 memories remain active: #1, #6, #7, #9, and #10.

### Retrieval and answering

| Question | In scope | Recalled | Discarded (relevance score) | Injected | Key point in the answer |
| --- | :--: | :--: | --- | --- | --- |
| “Please install the dependencies for me.” (shop-web) | 4 | 2 | #10 (0.00) | #6 | `bun install` |
| “I want to upgrade react to 19. What should I watch out for?” (shop-web) | 4 | 1 | #10 (0.40) | None | General advice on React 19 breaking changes |
| “What language should the comments be written in?” (shop-web) | 4 | 1 | — | #1 | Chinese |
| “Which tool does the blog use to install dependencies?” (blog) | 3 | 1 | — | #9 | npm |
| “Which city do I live in?” (shop-web) | 4 | 0 | — | None | “I don’t know” |

Only 3 memories are in scope for the blog project: two user-level memories (#1 and #7) and #9. Memory #6 from shop-web is excluded from retrieval.

For the React 19 question, the rule from maintenance was recalled but scored 0.40, just below the 0.5 threshold, so nothing was injected and the model gave general advice. In the Chinese run, the same kind of rule passed the threshold and was injected. Scores near the threshold vary between runs (see Metrics and limitations below).

### Injection position

```text
system_each_turn   turn 1: prompt 1805 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                   turn 2: prompt 1842 tokens, reusable prefix about 1%, actual cache hits 0 (0%)
                   turn 3: prompt 2747 tokens, reusable prefix about 1%, actual cache hits 0 (0%)
frozen_snapshot    turn 1: prompt 1893 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                   turn 2: prompt 2024 tokens, reusable prefix about 93%, actual cache hits 1792 (89%)
                   turn 3: prompt 2432 tokens, reusable prefix about 86%, actual cache hits 0 (0%)
before_user        turn 1: prompt 1805 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                   turn 2: prompt 1815 tokens, reusable prefix about 95%, actual cache hits 1536 (85%)
                   turn 3: prompt 2309 tokens, reusable prefix about 81%, actual cache hits 1792 (78%)
```

With `system_each_turn`, rewriting the system prompt changes the start of the request on every turn, and all three turns report 0 cached tokens. With the other two approaches, the reusable prefix is at least 81% on turns 2 and 3, and 3 of those 4 requests hit the cache. On turn 3, `frozen_snapshot` has a reusable prefix of 86% and still reports 0 cached tokens. Cache hits also depend on routing and cache policy on the server.

## Verify the results

1. In the full run log, find “What is in the memory store now”. Confirm that ✗ appears before #2, #3, #5, and #8, and read the reason for each invalidation.
2. In “Operation log”, locate the INVALIDATE for #2 and the DELETE for #4 in chronological order. The invalidated memory remains in the store. The deleted memory is absent.
3. Compare questions 1 and 4. Both memories concern dependency installation, and #6 is outside the scope of question 4.
4. Run once with `--sync` and compare the order of the output. With synchronous writes, “[Extract]” and “[Reconcile]” appear immediately after each utterance.

## Metrics and limitations

- Recall uses only BM25 keyword search. Synonyms added by the model during query rewriting reduce some vocabulary mismatches, but they cannot replace vector search.
- The model assigns relevance scores. The score for a given memory can vary between runs, so results near the 0.5 threshold may change.
- The cache results come from 9 requests to one service during one time period. They compare three injection positions and do not represent the service’s overall cache hit rate.
- Each run uses about 46 model calls, most of which are for filtering, extraction, and reconciliation during writes.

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
5. Remove “while keeping whatever in the old memory is still useful” from `RECONCILE_PROMPT_EN` in [`memlab/manager.py`](../memlab/manager.py). Check the rewritten content of the bun memory. Lab 5 compares how the two update approaches affect answers.

## Discussion questions

- After the two experiences are consolidated into a rule, both are invalidated. If Lin asks, “What exact date did the axios issue happen?” can the system answer? How should episodic memory and semantic memory coexist?
- The system invalidates stale memories and deletes memories the user asks it to forget. When else should it delete a memory?
- Most model calls in a run occur during writes. How could a production system reduce the number of calls at this stage?

<details>
<summary>Full run log (program output)</summary>

<!-- output:start -->
```text
━━━━ Session S1 · 2026-12-01T10:00 · project shop-web ━━━━━━━━━━━━━━━━
User: Hi, I'd like to keep working on the shop's frontend today.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: Just so you know: from now on, always write code comments for me in Chinese.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: The project's entry file is src/main.ts.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: For the shop project, remember to install dependencies with pnpm; that's the team rule.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: Yesterday I upgraded lodash to the latest version and the build broke outright; only rolling it back fixed things.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: Oh, and I live in Hangzhou. I have to ship this week, so keep your replies as short as possible.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
  Session over; processing the 6 queued turns in the background:
    · Hi, I'd like to keep working on the shop's frontend today.
      [Filter] Not remembered: The message is a one-off request to continue today's frontend work, containing no durable preference, correction, lesson, or stable fact worth remembering.
    · Just so you know: from now on, always write code comments for me in Chinese.
      [Extract] preference | The user prefers code comments to be written in Chinese. (importance 7, scope user)
      [Reconcile] ADD: No similar memory in the store
      [Store] #1 scope lin/*, time 2026-12-01T10:00, source S1#2
    · The project's entry file is src/main.ts.
      [Filter] Not remembered: The entry file path is code structure information that can be looked up directly in the repository, so it is not worth long-term memory.
    · For the shop project, remember to install dependencies with pnpm; that's the team rule.
      [Extract] preference | The shop-web project's team rule is to install dependencies with pnpm rather than npm or yarn. (importance 7, scope project)
      [Reconcile] ADD: No similar memory in the store
      [Store] #2 scope lin/shop-web, time 2026-12-01T10:00, source S1#4
    · Yesterday I upgraded lodash to the latest version and the build broke outright; only rolling it back fixed things.
      [Extract] lesson | Upgrading lodash to the latest version on 2026-11-30 broke the shop-web build outright, and only rolling back to the previous version fixed it; lodash upgrades should be treated cautiously in this project. (importance 7, scope project)
      [Reconcile] ADD: The new memory records a lodash upgrade incident and cautionary lesson for shop-web, which is unrelated to the existing pnpm dependency-installation preference, so it should be added as a new memory.
      [Store] #3 scope lin/shop-web, time 2026-12-01T10:00, source S1#5
    · Oh, and I live in Hangzhou. I have to ship this week, so keep your replies as short as possible.
      [Extract] fact | The user lives in Hangzhou. (importance 6, scope user)
      [Reconcile] ADD: The user's residence in Hangzhou is unrelated to the existing preference about Chinese code comments, so it is new information to add.
      [Store] #4 scope lin/*, time 2026-12-01T10:00, source S1#6
      [Extract] preference | The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week. (importance 7, scope user, expires 2026-12-06T23:59)
      [Reconcile] ADD: The new preference about short replies during the week of 2026-12-01 is unrelated to the existing memories about code comment language and the user's location, so it should be added as a new memory.
      [Store] #5 scope lin/*, time 2026-12-01T10:00, source S1#6

━━━━ Session S2 · 2026-12-03T20:00 · project shop-web ━━━━━━━━━━━━━━━━
User: Heads-up: last week the shop project switched from pnpm to bun, so use bun to install dependencies from now on.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: Keep writing the comments in Chinese, please.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: When you answer a question, give the conclusion first, then the reasons.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: I upgraded axios today and more than twenty tests failed at once; only rolling it back to the old version fixed it.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
  Session over; processing the 4 queued turns in the background:
    · Heads-up: last week the shop project switched from pnpm to bun, so use bun to install dependencies from now on.
      [Extract] fact | The shop-web project switched from pnpm to bun in late November 2026, so dependencies should be installed with bun from now on. (importance 8, scope project)
      [Reconcile] UPDATE #2: The new memory changes the same dependency-installation rule recorded in memory #2, so that memory should be updated to reflect the switch to bun.
      [Rewrite] The shop-web project's team rule was to install dependencies with pnpm rather than npm or yarn, but the project switched from pnpm to bun in late November 2026, so dependencies should now be installed with bun.
      [Store] #6 scope lin/shop-web, time 2026-12-03T20:00, source S2#1
    · Keep writing the comments in Chinese, please.
      [Extract] preference | The user prefers code comments to be written in Chinese. (importance 6, scope user)
      [Reconcile] NOOP #1: Existing memory #1 already states the user prefers code comments in Chinese, so the new memory adds nothing.
    · When you answer a question, give the conclusion first, then the reasons.
      [Extract] preference | The user prefers answers to state the conclusion first, followed by the reasons. (importance 7, scope user)
      [Reconcile] ADD: The preference for conclusion-first answers is new information not covered by any existing memory, which concern comment language, reply brevity, and location.
      [Store] #7 scope lin/*, time 2026-12-03T20:00, source S2#3
    · I upgraded axios today and more than twenty tests failed at once; only rolling it back to the old version fixed it.
      [Extract] lesson | Upgrading axios in the shop-web project caused more than twenty tests to fail at once on 2026-12-03, and only rolling back to the previous axios version resolved the failures. (importance 7, scope project)
      [Reconcile] ADD: The new lesson concerns an axios upgrade causing test failures on 2026-12-03, a distinct incident from the existing lodash build-break lesson, so it neither duplicates nor conflicts with any stored memory.
      [Store] #8 scope lin/shop-web, time 2026-12-03T20:00, source S2#4

━━━━ Session S3 · 2026-12-05T14:00 · project blog ━━━━━━━━━━━━━━━━━━━━
User: Switching projects: today I'm working on my blog.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
User: The blog uses npm; don't switch it to anything else.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
  Session over; processing the 2 queued turns in the background:
    · Switching projects: today I'm working on my blog.
      [Filter] Not remembered: The message is a one-off statement of what the user is working on today, which is already reflected in the current project context and carries no lasting preference, fact, or lesson.
    · The blog uses npm; don't switch it to anything else.
      [Extract] preference | The blog project uses npm as its package manager, and the user does not want it switched to any other package manager. (importance 7, scope project)
      [Reconcile] ADD: The new preference about the blog project's package manager (npm, not to be switched) is not covered by any existing memory, so it should be added.
      [Store] #9 scope lin/blog, time 2026-12-05T14:00, source S3#2

━━━━ Background maintenance · 2026-12-08T03:00 ━━━━━━━━━━━━━━━━━━━━━━━
  [Maintenance · invalidate] #5 The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week. (expired)
  [Maintenance · merge] #3, #8 → rule #10: Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.

━━━━ Session S4 · 2026-12-09T09:00 · project shop-web ━━━━━━━━━━━━━━━━
User: I told you before where I live. Please forget that.
  [Trigger] Asynchronous write: queued, so this turn's reply is not slowed down
  Session over; processing the 1 queued turns in the background:
    · I told you before where I live. Please forget that.
      [Extract] deletion request | The user's home location/residence information, previously shared with the assistant, is to be forgotten and no longer retained. (importance 8, scope user)
      [Reconcile] DELETE #4: The user requests that their home location/residence information be forgotten, which corresponds to existing memory #4 stating they live in Hangzhou.

━━━━ What is in the memory store now ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  #1 [lin/*] [preference] The user prefers code comments to be written in Chinese.
  ✗ #2 [lin/shop-web] [preference] The shop-web project's team rule is to install dependencies with pnpm rather than npm or yarn.  — Superseded by #6
  ✗ #3 [lin/shop-web] [lesson] Upgrading lodash to the latest version on 2026-11-30 broke the shop-web build outright, and only rolling back to the previous version fixed it; lodash upgrades should be treated cautiously in this project.  — Generalized into rule #10
  ✗ #5 [lin/*] [preference] The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week.  — Expired at 2026-12-06T23:59
  #6 [lin/shop-web] [fact] The shop-web project's team rule was to install dependencies with pnpm rather than npm or yarn, but the project switched from pnpm to bun in late November 2026, so dependencies should now be installed with bun.
  #7 [lin/*] [preference] The user prefers answers to state the conclusion first, followed by the reasons.
  ✗ #8 [lin/shop-web] [lesson] Upgrading axios in the shop-web project caused more than twenty tests to fail at once on 2026-12-03, and only rolling back to the previous axios version resolved the failures.  — Generalized into rule #10
  #9 [lin/blog] [preference] The blog project uses npm as its package manager, and the user does not want it switched to any other package manager.
  #10 [lin/shop-web] [rule] Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.

━━━━ Question · 2026-12-09T09:30 · project shop-web ━━━━━━━━━━━━━━━━━━
User: Please install the dependencies for me.
  (What the book says should happen: finds bun; the pnpm memory has been invalidated and does not appear)
  [Build query] install dependencies deps package manager setup
  [Retrieve] 5 valid memories → 4 in scope → 2 recalled by keyword
  [Filter] Dropped #10 (relevance 0.00 is below the threshold of 0.5) Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.
  [Rank & filter] #6 score 2.31 = relevance 1.00 + recency 0.51 + importance 0.80 | The shop-web project's team rule was to install dependencies with pnpm rather than npm or yarn, but the project switched from pnpm to bun in late November 2026, so dependencies should now be installed with bun.
  [Answer] Run `bun install` in the shop-web project—dependencies are managed with bun now, not pnpm.

━━━━ Question · 2026-12-09T09:35 · project shop-web ━━━━━━━━━━━━━━━━━━
User: I want to upgrade react to 19. What should I watch out for?
  (What the book says should happen: finds the rule generalized by the maintenance flow, not two scattered experiences)
  [Build query] React 19 upgrade breaking changes migration compatibility pitfalls watch out
  [Retrieve] 5 valid memories → 4 in scope → 1 recalled by keyword
  [Filter] Dropped #10 (relevance 0.40 is below the threshold of 0.5) Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.
  [Rank & filter] No sufficiently relevant memories; nothing is injected
  [Answer] Watch for removed legacy APIs (ReactDOM.render, findDOMNode, string refs, function-component defaultProps), ref-as-prop and cleanup-return changes, stricter act/StrictMode behavior, and TypeScript/type-package updates. Also verify your router, state, UI, and test libraries support React 19 before upgrading.

━━━━ Question · 2026-12-09T09:40 · project shop-web ━━━━━━━━━━━━━━━━━━
User: What language should the comments be written in?
  (What the book says should happen: finds the preference for comments in Chinese)
  [Build query] comments language code documentation programming comment language
  [Retrieve] 5 valid memories → 4 in scope → 1 recalled by keyword
  [Rank & filter] #1 score 2.21 = relevance 1.00 + recency 0.51 + importance 0.70 | The user prefers code comments to be written in Chinese.
  [Answer] Comments should be written in Chinese.

━━━━ Question · 2026-12-09T10:00 · project blog ━━━━━━━━━━━━━━━━━━━━━━
User: Which tool does the blog use to install dependencies?
  (What the book says should happen: finds only the blog's npm; the shop project's bun is not in this scope)
  [Build query] blog tool install dependencies package manager dependency installation
  [Retrieve] 5 valid memories → 3 in scope → 1 recalled by keyword
  [Rank & filter] #9 score 2.33 = relevance 1.00 + recency 0.63 + importance 0.70 | The blog project uses npm as its package manager, and the user does not want it switched to any other package manager.
  [Answer] The blog project uses **npm** to install dependencies.

━━━━ Question · 2026-12-09T10:05 · project shop-web ━━━━━━━━━━━━━━━━━━
User: Which city do I live in?
  (What the book says should happen: that memory was deleted at the user's request, so nothing is found and it should honestly say it doesn't know)
  [Build query] city live location residence hometown current address
  [Retrieve] 5 valid memories → 4 in scope → 0 recalled by keyword
  [Rank & filter] No sufficiently relevant memories; nothing is injected
  [Answer] I don't know — I don't have any information about where you live.

━━━━ Memory–context handoff: three questions in a row in one session, three injection positions ━━━━
  Reusable prefix: the part of this turn's request that is identical to the start of the previous one; the prefix cache can reuse at most this much (set by the injection position)
  Actual hits: cached_tokens returned by the API. Whether the cache hits also depends on the service's caching policy, so it can be below the upper bound

  system_each_turn  retrieved memories are written into the system prompt every turn
                    turn 1: prompt 1805 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                    turn 2: prompt 1842 tokens, reusable prefix about 1%, actual cache hits 0 (0%)
                    turn 3: prompt 2747 tokens, reusable prefix about 1%, actual cache hits 0 (0%)

  frozen_snapshot   a memory snapshot goes into the system prompt at session start and stays fixed for the session (Hermes)
                    turn 1: prompt 1893 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                    turn 2: prompt 2024 tokens, reusable prefix about 93%, actual cache hits 1792 (89%)
                    turn 3: prompt 2432 tokens, reusable prefix about 86%, actual cache hits 0 (0%)

  before_user       the system prompt stays fixed; a memory block goes right before the latest user message and is replaced every turn (Zep)
                    turn 1: prompt 1805 tokens, reusable prefix about 0%, actual cache hits 0 (0%)
                    turn 2: prompt 1815 tokens, reusable prefix about 95%, actual cache hits 1536 (85%)
                    turn 3: prompt 2309 tokens, reusable prefix about 81%, actual cache hits 1792 (78%)

━━━━ Operation log (traceable and reversible) ━━━━━━━━━━━━━━━━━━━━━━━━
  2026-12-01T10:00  ADD        #1   The user prefers code comments to be written in Chinese.
  2026-12-01T10:00  ADD        #2   The shop-web project's team rule is to install dependencies with pnpm rather than npm or yarn.
  2026-12-01T10:00  ADD        #3   Upgrading lodash to the latest version on 2026-11-30 broke the shop-web build outright, and only rolling back to the previous version fixed it; lodash upgrades should be treated cautiously in this project.
  2026-12-01T10:00  ADD        #4   The user lives in Hangzhou.
  2026-12-01T10:00  ADD        #5   The user prefers very short replies during the week of 2026-12-01 because they have a shipping deadline that week.
  2026-12-03T20:00  ADD        #6   The shop-web project's team rule was to install dependencies with pnpm rather than npm or yarn, but the project switched from pnpm to bun in late November 2026, so dependencies should now be installed with bun.
  2026-12-03T20:00  INVALIDATE #2   Superseded by #6
  2026-12-03T20:00  ADD        #7   The user prefers answers to state the conclusion first, followed by the reasons.
  2026-12-03T20:00  ADD        #8   Upgrading axios in the shop-web project caused more than twenty tests to fail at once on 2026-12-03, and only rolling back to the previous axios version resolved the failures.
  2026-12-05T14:00  ADD        #9   The blog project uses npm as its package manager, and the user does not want it switched to any other package manager.
  2026-12-08T03:00  INVALIDATE #5   Expired at 2026-12-06T23:59
  2026-12-08T03:00  ADD        #10  Upgrade third-party dependencies in shop-web cautiously, verifying the build and test suite after each upgrade and rolling back to the previous version if breakage occurs.
  2026-12-08T03:00  INVALIDATE #3   Generalized into rule #10
  2026-12-08T03:00  INVALIDATE #8   Generalized into rule #10
  2026-12-09T09:00  DELETE     #4   Deleted at the user's request: The user's home location/residence information, previously shared with the assistant, is to be forgotten and no longer retained.
```
<!-- output:end -->

</details>
