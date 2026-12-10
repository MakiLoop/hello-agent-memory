[简体中文](README.md) | **English**

# Lab 4: File-Based Memory

> Corresponds to [Section 6.2: How to inject memory into context](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s2), [Section 7.4: The file system approach — Claude Code](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s4), and [Section 7.5: The file system approach — Hermes Agent](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s5).

Memory files have a character limit. When a file is almost full and the user provides another piece of information worth keeping, how should the agent handle it? Should a memory written to a file mid-session go into the system prompt immediately? In this lab, the model uses tools to read and write memory files. The lab runs separate scenarios based on Hermes Agent and Claude Code and records each tool call and result.

## Experiment Design

### Part 1: Hermes-Style Memory Files

`MEMORY.md` stores project facts and lessons with a capacity limit of 200 characters. `USER.md` stores user preferences and habits with a capacity limit of 100 characters. (The Chinese run uses 120 and 60, since Chinese text is more compact.) Hermes defaults to 2,200 and 1,375 characters, respectively. The lab uses much smaller limits so the files fill up within a few turns.

The model has a single tool, `memory`, with three operations.

| Operation | Parameters | Tool result |
| --- | --- | --- |
| `add` | `target`, `content` | On success, returns "Added." and the current usage, for example `MEMORY.md usage is now 92% — 184/200` |
| `replace` | `target`, `old_text`, `content` | Locates an entry using `old_text` and replaces it with `content` |
| `remove` | `target`, `old_text` | Removes the entry that contains `old_text` |

If a write would exceed the limit, the tool rejects the write and returns an error, for example `Error: MEMORY.md is full: this write would bring it to 214/200 characters. Merge or delete old entries first, then write again.`

The system prompt (`HERMES_SYSTEM`) instructs the model to remember only information that will be useful later. The model should omit information available in the code, its own suggestions and plans, and task progress. If a file is full, the model must consolidate or delete old entries before writing. The model should handle the user's request first. At the start of the session, the contents and usage of both files go into the system prompt and stay fixed for that session.

**Session 1** starts with empty files. The user makes 6 statements in order. First, write comments in Chinese and put the conclusion first in answers. Second, the shop project uses pnpm and its entry point is `src/main.ts`. Third, lodash 4.18 requires Node 20, and the team rolled back the upgrade after the build failed. Fourth, more than 20 tests failed after the axios upgrade. Fifth, CI uses GitHub Actions and merges to main automatically deploy to staging. Sixth, the team switched from pnpm to bun.

**Session 2** reloads the snapshot. The user asks, "Please install the dependencies for me. Also, I'm planning to upgrade react to 19; what should I watch out for?"

### Part 2: Claude Code-Style Index

Each line of the `MEMORY.md` index points to one of four topic files. The topics are build and dependencies (`build.md`), code style (`style.md`), testing (`testing.md`), and deployment (`deploy.md`). At the start of the session, only the index goes into context. When the model needs details, it uses the `read_memory` tool to read a topic file. The user asks, "What does this project use to run tests?"

## Running the Lab

```bash
python labs/04-file-memory/run.py --lang en
```

Without `--lang en`, the lab runs in Chinese, with the Chinese statements, prompts, and topic files.

The lab uses replay mode when no model is configured. See [the lab overview](../README.en.md#configure-a-model) for setup instructions. The model must support tool calling. One run in live mode takes about 20–30 model calls. Each tool call from the model adds a request, with a maximum of 12 requests per turn. The lab saves the memory files in `labs/04-file-memory/.demo/` at the end of the run.

## Recorded Results

The English run was recorded on 2026-12-10 with deepseek-v4.1-flash and took 21 model calls. The [Chinese guide](README.md) describes the Chinese run.

**Session 1 writes.**

| User statement | Model's tool calls | Result |
| --- | --- | --- |
| Write comments in Chinese and put the conclusion first | `add` USER.md for the first preference. The second `add` failed (107/100), so the model merged both preferences into one entry with `replace`. | 89/100 |
| The shop project uses pnpm. Its entry point is `src/main.ts`. | `add` MEMORY.md, one entry for both | 73/200 |
| lodash 4.18 requires Node 20 | `add` MEMORY.md | 184/200 (92%) |
| Tests failed after the axios upgrade | The model first shortened two entries with `replace`. Adding the axios entry still failed (214/200), so it merged the axios lesson into the lodash entry. | 155/200 |
| CI uses GitHub Actions | Folding CI into the first entry failed (204/200). The model shortened two entries, then added the CI entry. | 188/200 |
| The team switched to bun | The first `replace` failed (212/200). A shorter version of the same entry succeeded. | 198/200 |

Session 1 had 4 errors. After each error, the model decided which entries to shorten or merge and retried within the same turn. At the end of the session, `MEMORY.md` contained 3 entries and `USER.md` contained 1.

```text
## MEMORY.md [99% — 198/200]
- Shop: bun deps (was pnpm), entry src/main.ts.
- Keep deps pinned: lodash 4.18 needs Node 20 (we run 18); axios upgrade broke 20+ tests.
- CI is GitHub Actions; every merge to main auto-deploys to staging.
```

Unlike the Chinese run, the model kept the entry point in memory (combined with the package manager), although the system prompt says not to record what can be looked up in the code.

All 6 turns in Session 1 used the empty snapshot from the start of the session in the system prompt. The model could see the newly saved entries in the tool results. Those entries appeared in the system prompt in Session 2.

**Session 2 answer.** The model answered directly from the snapshot without calling any tools. It gave `bun install` because "it uses bun, not pnpm". For the upgrade to React 19, it advised doing the upgrade on a branch first because "CI auto-deploys every merge to main to staging", and pinning exact versions because of the project's history with axios.

**Index mode.** The model read only `testing.md` and answered that the project uses Vitest with Testing Library for unit and component tests and Playwright for end-to-end tests. The index was about 29 tokens. The four topic files totaled about 714 tokens, and the file read for this question was about 183 tokens.

## Verifying the Results

1. Count the lines labeled "Error:" in Session 1 of the full run log. Confirm that there are 4 and find the `replace` or `remove` call immediately following each error.
2. Open `.demo/hermes/MEMORY.md` and compare it with the snapshot printed at the start of Session 2.
3. In the Session 2 answer, identify the information drawn from each of the three entries in the snapshot.
4. Open the topic files under `.demo/claude-code/`. Check that the testing tools and conventions in the answer come from `testing.md`.

## Metrics and Limitations

- As in Hermes, the limits count characters. The lab's limits are much lower than the defaults, so writes fail due to capacity much more often than they would in normal use.
- The model decides what to remember and how to consolidate it. In the recorded run, it shortened "Shop project installs dependencies with pnpm; entry point is src/main.ts." step by step to "Shop: bun deps (was pnpm), entry src/main.ts." Each round of shortening makes the entries terser and harder to understand out of context. Another model may behave differently.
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

1. Change the English `MEMORY.md` limit (`LIMITS` in `run.py`) to 300. Record the number of errors in Session 1 and the final file contents. When we tried 300, the model merged entries before the file filled up, and no write failed.
2. Remove the instruction "do not write down your own suggestions, plans, or task progress" from `HERMES_SYSTEM`. Check whether the model saves the React 19 upgrade plan to memory in Session 2.
3. Add a write-approval switch to `FileMemory`. Put proposed writes in a pending list and save them to disk only after confirmation. Hermes has a similar `write_approval` option.
4. Set `max_lines` to 3 in `IndexedMemory`, leaving only the heading and the first two topics in the index. Ask the same question again and check whether the model can find `testing.md`.

## Discussion Questions

- File-based memory uses no vector retrieval. What is the first bottleneck as the amount of stored memory grows?
- In Lab 4, the model decides what to write and delete. In Lab 2, the Memory Writer and Memory Manager handle these operations automatically. Under what conditions can each approach fail?

<details>
<summary>Full run log (program output)</summary>

<!-- output:start -->
````text
━━━━ Session 1: the model decides what to remember (the snapshot is empty; the tool errors when a file is full) ━━━━

User: Just so you know: from now on, always write code comments for me in Chinese, and when you answer, give the conclusion first and then the reasons.
  Model calls memory({"action": "add", "target": "USER.md", "content": "Prefers code comments written in Chinese."})
    │ Added. USER.md usage is now 41% — 41/100
  Model calls memory({"action": "add", "target": "USER.md", "content": "Prefers answers that state the conclusion first, then the reasons."})
    │ Error: USER.md is full: this write would bring it to 107/100 characters. Merge or delete old entries first, then write again.
  Model calls memory({"action": "replace", "old_text": "Prefers code comments written in Chinese.", "content": "Wants code comments in Chinese; wants answers to give the conclusion first, then reasons.", "target": "USER.md"})
    │ Changed. USER.md usage is now 89% — 89/100
Assistant: Got it — I've saved both preferences.

- Code comments: Chinese from now on.
- Answers: conclusion first, then the reasons.

User: Our shop project always installs dependencies with pnpm. The project's entry point is src/main.ts.
  Model calls memory({"action": "add", "content": "Shop project installs dependencies with pnpm; entry point is src/main.ts.", "target": "MEMORY.md"})
    │ Added. MEMORY.md usage is now 36% — 73/200
Assistant: Noted and saved: pnpm for dependency installs, and `src/main.ts` as the entry point.

User: Yesterday I upgraded lodash to 4.18 and the build broke outright: it requires Node 20, but our machines and CI are still on Node 18. Only rolling back fixed it.
  Model calls memory({"action": "add", "content": "lodash 4.18 needs Node 20; project and CI run Node 18, so upgrading breaks the build — stay on the old version.", "target": "MEMORY.md"})
    │ Added. MEMORY.md usage is now 92% — 184/200
Assistant: Saved. Conclusion: don't upgrade lodash past the current version until Node 20 is adopted.

Reasons: lodash 4.18 requires Node 20, while your machines and CI are on Node 18, so the build fails outright — rolling back was the only fix. I've recorded this so I won't suggest that upgrade again.

User: Hit another snag today: after upgrading axios, more than twenty tests failed; pinning it back to the old version fixed it.
  Model calls memory({"action": "replace", "content": "Shop project: pnpm for deps, entry src/main.ts.", "old_text": "Shop project installs dependencies with pnpm; entry point is src/main.ts.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 79% — 158/200
  Model calls memory({"action": "replace", "content": "lodash 4.18 needs Node 20 (we run Node 18) — upgrade breaks build, stay pinned.", "old_text": "lodash 4.18 needs Node 20; project and CI run Node 18", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 63% — 126/200
  Model calls memory({"action": "add", "content": "axios upgrade broke 20+ tests; pinning back to old version fixed it — keep axios pinned.", "target": "MEMORY.md"})
    │ Error: MEMORY.md is full: this write would bring it to 214/200 characters. Merge or delete old entries first, then write again.
  Model calls memory({"action": "replace", "content": "Keep deps pinned: lodash 4.18 needs Node 20 (we run 18) and breaks the build; axios upgrade broke 20+ tests.", "old_text": "lodash 4.18 needs Node 20 (we run Node 18) — upgrade breaks build, stay pinned.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 78% — 155/200
Assistant: Saved. Conclusion: keep axios pinned to the old version, same as lodash.

Reasons: the axios upgrade caused 20+ test failures and pinning back fixed it; lodash 4.18 already failed for a Node 20 requirement. Both are now recorded as "don't upgrade" so I won't propose them again.

User: Oh, and CI runs on GitHub Actions; every merge into main deploys automatically to the staging environment.
  Model calls memory({"action": "replace", "content": "Shop: pnpm deps, entry src/main.ts, CI on GitHub Actions, merge to main auto-deploys to staging.", "old_text": "Shop project: pnpm for deps, entry src/main.ts.", "target": "MEMORY.md"})
    │ Error: MEMORY.md is full: this write would bring it to 204/200 characters. Merge or delete old entries first, then write again.
  Model calls memory({"action": "replace", "content": "Shop: pnpm deps, entry src/main.ts.", "old_text": "Shop project: pnpm for deps, entry src/main.ts.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 72% — 143/200
  Model calls memory({"action": "replace", "content": "Keep deps pinned: lodash 4.18 needs Node 20 (we run 18); axios upgrade broke 20+ tests.", "old_text": "Keep deps pinned: lodash 4.18 needs Node 20 (we run 18) and breaks the build; axios upgrade broke 20+ tests.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 61% — 122/200
  Model calls memory({"action": "add", "content": "CI is GitHub Actions; every merge to main auto-deploys to staging.", "target": "MEMORY.md"})
    │ Added. MEMORY.md usage is now 94% — 188/200
Assistant: Saved. Conclusion: treat merges to `main` as production-like — they deploy to staging automatically.

Reasons: CI is GitHub Actions, and every merge into `main` triggers an automatic staging deploy, so a broken dependency bump merged to `main` goes straight out. Combined with the pinned-deps notes, that's why those upgrades should be tested on a branch first.

User: The team just decided to switch from pnpm to bun.
  Model calls memory({"action": "replace", "content": "Shop: bun for deps (switched from pnpm), entry src/main.ts.", "old_text": "Shop: pnpm deps, entry src/main.ts.", "target": "MEMORY.md"})
    │ Error: MEMORY.md is full: this write would bring it to 212/200 characters. Merge or delete old entries first, then write again.
  Model calls memory({"action": "replace", "content": "Shop: bun deps (was pnpm), entry src/main.ts.", "old_text": "Shop: pnpm deps, entry src/main.ts.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 99% — 198/200
  Model calls memory({"action": "replace", "content": "Keep deps pinned: lodash 4.18 needs Node 20 (we run 18); axios upgrade broke 20+ tests.", "old_text": "Keep deps pinned: lodash 4.18 needs Node 20 (we run 18); axios upgrade broke 20+ tests.", "target": "MEMORY.md"})
    │ Changed. MEMORY.md usage is now 99% — 198/200
Assistant: Saved. Conclusion: from now on I'll use `bun` for installs/scripts in this project, not pnpm.

Reasons: the team switched package managers, so pnpm commands would be stale; the entry point (`src/main.ts`), pinned-deps notes, and the GitHub Actions → staging deploy flow are unchanged. Note that CI and local machines still need bun installed, and the lockfile will need regenerating.

  In this session, writes failed 4 times, and the model changed or deleted old entries 8 times.
  At the end of the session, the memory files on disk hold MEMORY.md: 3 entries, USER.md: 1 entries; but the system prompt sent to the model in this session stayed the same empty snapshot from the start and never changed once.
  So the prefix cache is never invalidated; the model sees newly written content through the return value of each tool call.

━━━━ Session 2: reload the snapshot, now with the memories written in session 1 ━━━━
    │ ## MEMORY.md [99% — 198/200]
    │ - Shop: bun deps (was pnpm), entry src/main.ts.
    │ - Keep deps pinned: lodash 4.18 needs Node 20 (we run 18); axios upgrade broke 20+ tests.
    │ - CI is GitHub Actions; every merge to main auto-deploys to staging.
    │ 
    │ ## USER.md [89% — 89/100]
    │ - Wants code comments in Chinese; wants answers to give the conclusion first, then reasons.

User: Please install the dependencies for me. Also, I'm planning to upgrade react to 19; what should I watch out for?
Assistant: I can't run commands in this session — no shell access — so you'll need to run the install yourself:

```bash
bun install
```

(That's the right one for this repo; it uses bun, not pnpm.)

## React 19 upgrade — what to watch

**Biggest risks for this repo, in order:**

1. **Don't merge straight to main.** CI auto-deploys every merge to main to staging, so do the upgrade on a branch and let CI run there first.
2. **Pin the versions.** This project has a history of breakage from loose upgrades (axios cost 20+ tests). Pin `react`/`react-dom` to exact 19.x and `@types/react`/`@types/react-dom` to matching 19.x — mismatched types are the #1 source of noise.
3. **Node 18 constraint.** React 19 itself is fine on 18, but check that any new tooling pulled in by the upgrade doesn't need Node 20 (same trap as lodash 4.18).

**Breaking changes that actually bite:**

- `ReactDOM.render` / `hydrate` / `unmountComponentAtNode` are gone → `createRoot` / `hydrateRoot`.
- `findDOMNode`, string refs, legacy context, `defaultProps` on function components, and `propTypes` are all removed.
- `react-test-renderer` is deprecated; `act` now comes from `react`, not `react-dom/test-utils`. If the test suite uses Enzyme, it's effectively unsupported — plan a migration to Testing Library.
- `ref` is now a normal prop, so `forwardRef` is unnecessary (still works, but you can simplify).
- Ref callbacks can return a cleanup function — returning anything else is now an error.
- StrictMode double-invokes effects more aggressively; look for effects that aren't idempotent.

**Ecosystem check before you start:** verify peer-dep ranges for react-router, your UI library, form/state libs, and anything doing `ReactDOM.render` internally. Run `bun install` and read the peer warnings — that list is your real work plan.

Want me to look at the actual `package.json` and test setup and give you a concrete migration checklist?

━━━━ Index always loaded, details on demand (the Claude Code approach) ━━━━
    │ # Memory index
    │ - [Build and dependencies](build.md)
    │ - [Code style](style.md)
    │ - [Testing](testing.md)
    │ - [Deployment](deploy.md)

User: What does this project use to run tests?
  Model calls read_memory(testing.md)
Assistant: **Vitest** (with `@testing-library/react`) for unit/component tests, and **Playwright** for end-to-end tests (covering ordering, payment, and refunds).

Notes:
- Test files live next to the code as `xxx.test.tsx`.
- Network calls are mocked with **msw**.
- Update snapshots with `bun test -u` (and review them manually).

  Only the index stays in context, about 29 tokens; putting all the memory files in context would take about 714 tokens. This time the model read only testing.md (about 183 tokens).

The memory files the model wrote are in: …\labs\04-file-memory\.demo
````
<!-- output:end -->

</details>
