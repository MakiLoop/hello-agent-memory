[简体中文](README.md) | **English**

# Lab 1: Context reduction, offloading, and isolation

> Corresponds to [Chapter 2, Section 4: Context engineering and common management techniques](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4).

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
| Trimming | Reduction | Keep only the 3 most recent tool results in full. Replace earlier results with “[Step N result] (omitted)” ([第 N 步结果]（已省略）). | Answer the final request. |
| Summarization | Reduction | When the context exceeds 70% of the window (8400 tokens), ask the model to summarize everything except the two most recent steps in at most 300 characters (`SUMMARY_PROMPT`). | Generate the summary and answer the final request. |
| Offloading | Offloading | Write tool results longer than 400 tokens to `stepNN.txt`. Keep only the filename, token count, and first 50 characters of the result’s first line in context. Supply the model with the `read_file` tool in the final step. | Decide whether to read a file and answer the final request. |
| Isolation | Isolation | Run steps 7–14 in a sub-agent’s context. The sub-agent writes a conclusion in three or four sentences (`SUBAGENT_PROMPT`). Only the conclusion goes into the main context. | Write the conclusion as the sub-agent and answer the final request as the main agent. |

### Final step and scoring

`FINAL_PROMPT` asks the model to write a git commit message. The second line must begin with “Original error:” (原始报错：) and reproduce the error verbatim. If the model cannot find the error in the visible record, it must write “Original error: could not recover” (原始报错：无法找回). The lab scores the response as follows.

- ✓ if the response contains the complete error string.
- △ if it contains only the error code `ERR_PNPM` or the version number `18.19`.
- ✗ in all other cases.
- If the peak context size exceeds the window, the lab skips the final request and marks it as failed.

## Run the lab

```bash
python labs/01-context/run.py
```

The lab uses replay mode when no model is configured. See [Configure a model](../README.en.md#configure-a-model) for setup instructions. One run in live mode uses about 7 model calls: 1 to summarize, 1 to write the sub-agent’s conclusion, 1 final response for each of four approaches, and 1 extra call to read the file in the offloading approach.

## Recorded results

The run was recorded with deepseek-v4.1-flash on 2026-12-08.

```text
策略    每一步之后的上下文大小（▁少 → █多） 峰值    结束时  原始报错
不处理  ▁▂▂▂▃▃▃▄▄▄▅▅▆▆▆▇▇██                 14808   14808   ✗ 早已超出窗口，请求会直接失败
裁剪    ▁▂▂▁▂▂▂▁▂▂▂▂▂▁▁▂▂▃▂                 4883    3234    ✗ 写不出来
摘要    ▁▂▂▂▃▃▃▄▄▄▁▂▂▂▂▃▄▄▄                 7718    7495    ✗ 写不出来
卸载    ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▂▂                 2114    2114    ✓ 原样写出
隔离    ▁▂▂▂▃▃▃▃▃▃▃▃▃▃▃▄▅▆▆                 10133   10133   ✓ 原样写出
```

- **No context management.** The context reaches 11989 tokens after step 16 and 13344 after step 17, exceeding the 12000-token window.
- **Trimming.** The context peaks at 4883 tokens. After step 4, the lab replaces the result from step 1 with a placeholder. The model replies, “Original error: could not recover” (原始报错：无法找回).
- **Summarization.** The context reaches 8881 tokens after step 11, triggering summarization, and drops to 1568 tokens after compression. The summary retains the error code `ERR_PNPM_UNSUPPORTED_ENGINE` and the facts that “`lodash@4.18.0` requires Node >=20” and “the current Node version is v18.19.0.” It omits the original wording of the error. In the final step the model replies, “Original error: could not recover” (原始报错：无法找回).
- **Offloading.** The context peaks at 2114 tokens, the lowest of the five approaches. In the final step, the model calls `read_file("step01.txt")`, reads the build log, and reproduces the error verbatim.
- **Isolation.** The sub-agent’s context covers 8 steps and about 4851 tokens. The main context stays at 5323 tokens during steps 6–13 and reaches 5499 tokens after the sub-agent’s conclusion is added at step 14. Without context management, the context at step 14 reaches 10174 tokens. The log from step 1 stays in the main context throughout the run, and the model reproduces the error verbatim.

## Verify the results

1. Near the end of the full run log, find “The ‘Original error’ line written by the model” (模型写出的“原始报错”一行). Compare the offloading and isolation lines with the target error above, character by character.
2. The output omits the full summary. To see it, add `print(digest)` immediately after the summary is generated in `run()` in `run.py` and run in live mode. Alternatively, search `recordings/run.json` for the response beginning “The build failure was traced to” (构建失败定位为).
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
<summary>Full run log (program output, in Chinese)</summary>

<!-- output:start -->
```text
假定的上下文窗口：12000 token；执行轨迹共 19 步，其中第 7～14 步是一个调研子任务
最后一步要原样写出的报错：ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0

策略    每一步之后的上下文大小（▁少 → █多） 峰值    结束时  原始报错
不处理  ▁▂▂▂▃▃▃▄▄▄▅▅▆▆▆▇▇██                 14808   14808   ✗ 早已超出窗口，请求会直接失败
        什么都不做，全部留在上下文里
裁剪    ▁▂▂▁▂▂▂▁▂▂▂▂▂▁▁▂▂▃▂                 4883    3234    ✗ 写不出来
        缩减：只保留最近 3 个工具结果的全文
摘要    ▁▂▂▂▃▃▃▄▄▄▁▂▂▂▂▃▄▄▄                 7718    7495    ✗ 写不出来
        缩减：快满时由模型把旧内容压成摘要（第 11 步触发摘要）
卸载    ▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁▂▂▂                 2114    2114    ✓ 原样写出
        大结果写进文件，上下文只留文件名和开头一行（模型调用 read_file 读回了 step01.txt）
隔离    ▁▂▂▂▃▃▃▃▃▃▃▃▃▃▃▄▅▆▆                 10133   10133   ✓ 原样写出
        调研子任务交给子 Agent，只收回结论（子 Agent 在自己的上下文里跑完 8 步（约 4851 token），只交回一段结论）

模型写出的“原始报错”一行：
  不处理  （没有发出请求）
  裁剪    原始报错：无法找回
  摘要    原始报错：无法找回
  卸载    原始报错：ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0
  隔离    原始报错：ERR_PNPM_UNSUPPORTED_ENGINE Your Node version is incompatible with "lodash@4.18.0". Expected version: >=20, got: v18.19.0
```
<!-- output:end -->

</details>
