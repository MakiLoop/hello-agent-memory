[简体中文](README.md) | **English**

# Lab 1: Context reduction, offloading, and isolation

> Corresponds to [Section 2.4: Context engineering and common management techniques](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4).

A coding agent takes 19 steps to troubleshoot a build failure. The build log from step 1 contains an error message. After fixing the problem, the agent must quote that line verbatim in its commit message. Can the model still see the error at the final step? This lab applies five context management approaches to the same execution trace, records the context length after each step, and asks the model to reproduce the error in the final step.

## Experiment design

### Execution trace

[`trajectory.py`](trajectory.py) defines 19 steps, each with a tool call and its return value. The results include build logs, `package.json`, source code, `grep` results, lockfiles, web search results, release notes, issues, pnpm documentation, CI configuration, installation and test logs, and `git diff`. Steps 7–14 form a research subtask. The agent looks up the version requirements for lodash 4.18 and reads the release notes, issues, pnpm documentation, CHANGELOG, and CI configuration. The target error in the build log from step 1 is:

```text
ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0
```

The assumed context window is 12000 tokens (`WINDOW` in `run.py`). `estimate_tokens()` in [`memlab/text.py`](../memlab/text.py) estimates the token count at about 1 token per Chinese character, 1.3 tokens per English word, and 1 token per 4 other characters.

### Five approaches

| Approach | Category in the book | Processing rules | Steps performed by the model |
| --- | --- | --- | --- |
| No context management | — | Keep all tool results in full. | Answer the final request. |
| Trimming | Reduction | Keep only the 3 most recent tool results in full. Replace earlier results with their first line followed by “(omitted)”, as in “[Step N result] (omitted)”. | Answer the final request. |
| Summarization | Reduction | When the context exceeds 70% of the window (8400 tokens), ask the model to summarize everything except the two most recent steps in at most 200 words (`SUMMARY_PROMPT`). | Generate the summary and answer the final request. |
| Offloading | Offloading | Write tool results longer than 400 tokens to `stepNN.txt`. Keep only the filename, token count, and first 50 characters of the result’s first line in context. Supply the model with the `read_file` tool in the final step. | Decide whether to read a file and answer the final request. |
| Isolation | Isolation | Run steps 7–14 in a sub-agent’s context. The sub-agent writes a conclusion in three or four sentences (`SUBAGENT_PROMPT`). Only the conclusion goes into the main context. | Write the conclusion as the sub-agent and answer the final request as the main agent. |

### Final step and scoring

`FINAL_PROMPT` asks the model to write a git commit message. The second line must begin with “Original error:” and reproduce the error verbatim. If the model cannot find the error in the visible record, it must write “Original error: cannot be recovered”. The lab scores the response as follows.

- ✓ if the response contains the complete error string.
- △ if it contains only the error code `ERR_PNPM` or the version number `18.19`.
- ✗ in all other cases.
- If the peak context size exceeds the window, the lab skips the final request and marks it as failed.

## Run the lab

```bash
python labs/01-context/run.py --lang en
```

Without `--lang en`, the lab runs in Chinese, with the Chinese version of the trace and prompts.

The lab uses replay mode when no model is configured. See [Configure a model](../README.en.md#configure-a-model) for setup instructions. One run in live mode uses about 7 model calls: 1 to summarize, 1 to write the sub-agent’s conclusion, 1 final response for each of four approaches, and 1 extra call to read the file in the offloading approach.

## Recorded results

The English run was recorded with deepseek-v4.1-flash on 2026-12-10. The [Chinese guide](README.md) describes the Chinese run, recorded on 2026-12-08.

```text
Strategy   Context size after each step (▁ small → █ large)  Peak    End     Original error
None       ▁▂▂▂▃▃▃▄▄▄▅▅▅▅▅▆▇██                               14117   14117   ✗ Over the window long ago; the request would fail
Trim       ▁▂▂▁▂▂▂▁▂▂▂▁▂▁▁▂▂▃▂                               4794    3140    ✗ Cannot recover it
Summarize  ▁▂▂▂▃▃▃▄▄▄▅▁▂▂▂▃▃▄▄                               8313    7028    ✗ Cannot recover it
Offload    ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂                               2022    2022    ✓ Copied exactly
Isolate    ▁▂▂▂▃▃▃▃▃▃▃▃▃▃▃▄▅▆▆                               10019   10019   ✓ Copied exactly
```

- **No context management.** The context reaches 11309 tokens after step 16 and 12660 after step 17, exceeding the 12000-token window.
- **Trimming.** The context peaks at 4794 tokens. After step 4, the lab replaces the result from step 1 with a placeholder. The model replies, “Original error: cannot be recovered.”
- **Summarization.** The context would reach 8867 tokens at step 12, which triggers summarization; after compression it drops to 1778 tokens. The summary keeps the error code `ERR_PNPM_UNSUPPORTED_ENGINE` and the facts that `lodash@4.18.0` requires Node >=20 and that the environment runs Node v18.19.0, but not the original wording of the error. In the final step, the model replies, “Original error: cannot be recovered.”
- **Offloading.** The context peaks at 2022 tokens, the lowest of the five approaches. In the final step, the model calls `read_file("step01.txt")`, reads the build log, and reproduces the error verbatim.
- **Isolation.** The sub-agent’s context covers 8 steps and about 4253 tokens. The main context stays at 5248 tokens during steps 6–13 and reaches 5403 tokens after the sub-agent’s conclusion is added at step 14. Without context management, the context at step 14 is 9501 tokens. The log from step 1 stays in the main context throughout the run, and the model reproduces the error verbatim.

The Chinese run shows the same pattern: only offloading and isolation reproduce the original error.

## Verify the results

1. At the end of the full run log, find the list of the “Original error” lines the model wrote. Compare the offloading and isolation lines with the target error above, character by character.
2. The output omits the full summary. To see it, add `print(digest)` immediately after the summary is generated in `run()` in `run.py` and run in live mode. Alternatively, search `recordings/run.en.json` for the response beginning “**Progress summary:**”.
3. Compare trimming and offloading. Both remove old results from the context. Offloading saves the full result to a file, leaves its filename in the context, and provides a tool to read the file in the final step.

## Metrics and limitations

- Token counts are estimates and differ from the counts produced by the model’s tokenizer. The estimates are used to compare context sizes across the five approaches.
- The assumed window of 12000 tokens is much smaller than the model’s actual window so that the trace can exceed it within 19 steps.
- Scoring checks only whether the original error appears. It does not assess the rest of the commit message.
- Offloading depends on whether the model chooses to call `read_file`. The model called it once in the recorded run. Other models may answer without calling it.

## Implementation

| Technique in the book | Code location |
| --- | --- |
| Execution trace | `STEPS`, `TASK`, and `SUBTASK` in [`trajectory.py`](trajectory.py) |
| Five approaches | One branch per approach in `run()` in [`run.py`](run.py) |
| Summary, sub-agent conclusion, and final step | `SUMMARY_PROMPT`, `SUBAGENT_PROMPT`, and `FINAL_PROMPT` |
| Tool for reading offloaded results | `READ_FILE` (tool definition). The tool-calling loop is `run_agent()` in [`memlab/llm.py`](../memlab/llm.py). |

## Extension exercises

These changes require live mode because the replay recordings do not contain requests with modified parameters or prompts.

1. Set `WINDOW` to 8000. Record the peak context size and the final score for each approach.
2. Add “Preserve the exact wording of error messages” to `SUMMARY_PROMPT`. Compare the summary length and the final score.
3. In the summarization approach, save every line containing `ERR_` separately before compression, then put those lines back into the context afterward. This is the “reverse handoff” described in Chapter 6. As the context approaches its limit, write the information that must be retained to memory before compressing the context.
4. Change the offloading threshold from 400 tokens to 100 or 2000. Compare the peak context size and the number of times the model reads a file.

## Discussion questions

- What is the cost of offloading? Recovering the result requires an extra tool call, and the model must know which file to read. For which tasks would this cost be unacceptable?
- Can isolation and offloading be used together? Which types of subtasks are suited to each approach?

<details>
<summary>Full run log (program output)</summary>

<!-- output:start -->
```text
Assumed context window: 12000 tokens; the execution trace has 19 steps, of which steps 7–14 are a research subtask
The error the last step must copy exactly: ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0

Strategy   Context size after each step (▁ small → █ large)  Peak    End     Original error
None       ▁▂▂▂▃▃▃▄▄▄▅▅▅▅▅▆▇██                               14117   14117   ✗ Over the window long ago; the request would fail
           Do nothing: everything stays in the context
Trim       ▁▂▂▁▂▂▂▁▂▂▂▁▂▁▁▂▂▃▂                               4794    3140    ✗ Cannot recover it
           Reduction: keep the full text of only the last 3 tool results
Summarize  ▁▂▂▂▃▃▃▄▄▄▅▁▂▂▂▃▃▄▄                               8313    7028    ✗ Cannot recover it
           Reduction: when nearly full, the model compresses older content into a summary (summary triggered at step 12)
Offload    ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂                               2022    2022    ✓ Copied exactly
           Large results go to files; the context keeps only the file name and first line (the model called read_file to read back step01.txt)
Isolate    ▁▂▂▂▃▃▃▃▃▃▃▃▃▃▃▄▅▆▆                               10019   10019   ✓ Copied exactly
           The research subtask goes to a sub-agent; only its conclusions come back (the sub-agent ran 8 steps in its own context (about 4253 tokens) and returned only its conclusions)

The “Original error” line the model wrote:
  None       (no request was sent)
  Trim       Original error: cannot be recovered
  Summarize  Original error: cannot be recovered
  Offload    Original error: ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0
  Isolate    Original error: ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0
```
<!-- output:end -->

</details>
