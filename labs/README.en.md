[简体中文](README.md) | **English**

# Companion labs

Lin tells a coding assistant, “Last week the shop project switched from pnpm to bun.” Six days later, he says, “Please install the dependencies for me.” The assistant should give `bun install`, rather than the previously recorded `pnpm install`. This requires four steps. The system must write the statement to memory, detect the conflict with the old memory, retrieve the new memory, and place it in the appropriate position in the context. The five labs test the book’s descriptions of these steps, along with context management techniques and evaluation methods.

The labs run in Chinese by default. Add `--lang en` to any lab command to run it in English: the prompts, data, and program output are then in English, and replay mode uses the English recordings (`recordings/*.en.json`).

[Back to the repository home](../README.en.md) · [Read the book online](https://makiloop.github.io/hello-agent-memory/en/)

## Your first lab runs

1. Run Lab 2 with `python labs/02-memory-system/run.py --lang en`. Under the first utterance in session S2, read the “[Reconcile]” and “[Rewrite]” lines. Note which operation the Memory Manager selected, which memory ID was superseded, and what the updated memory says. Then go to “Question · 2026-12-09T09:30”. Check which memory the Memory Retriever discarded, which one it injected, and which command appears in the answer.
2. Run Lab 5 with `python labs/05-eval/run.py --lang en --detail`. Find the question “Did I start learning guitar first, or change jobs first?”. Compare the context injected by the full history and memory system approaches, and see how the Memory Writer recorded the date of the job change.
3. Run Lab 1 with `python labs/01-context/run.py --lang en`. Find the list of “Original error” lines the model wrote. Check which two context management approaches reproduce the error from step 1 verbatim in the final step.

To investigate an incorrect answer, start with the user’s original statement. Follow the input flow through the content and time extracted by the Memory Writer, then the Memory Manager’s reconciliation operation. Finally, check which memory the Memory Retriever retrieved and injected. Lab 2 prints its output and the operation log at the end in this order.

## Lab list

The results below are from the English recordings; the [Chinese overview](README.md) lists the Chinese ones.

| No. | Lab | Book sections | Design and recorded results |
| :--: | --- | --- | --- |
| 1 | [Context reduction, offloading, and isolation](01-context/README.en.md) | [Chapter 2, Section 4](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4) | Five approaches manage context over the same 19-step build troubleshooting trace. With an assumed context window of 12000 tokens, the unmanaged context exceeds the window at step 17. Only offloading and isolation reproduce the step 1 error verbatim in the final step. |
| 2 | [Build a memory system from scratch](02-memory-system/README.en.md) | [Chapters 3, 4, and 6](https://makiloop.github.io/hello-agent-memory/en/part2/c3) | Four sessions, one background maintenance run, and five questions cover nine concepts from the book. Of the three injection positions, the approach that rewrites the system prompt on every turn reports 0 cached tokens on all three turns. |
| 3 | [Time-aware facts](03-temporal/README.en.md) | [Chapter 7, Section 3](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s3) | The system extracts five facts with effective dates from four statements. For questions about mid-September, October 20, and December 2, the bi-temporal store answers all three correctly, while the overwrite store gets all three wrong. |
| 4 | [File-based memory](04-file-memory/README.en.md) | [Chapter 6, Section 2](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s2), [Chapter 7, Sections 4 and 5](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s4) | With a 200-character limit on MEMORY.md and 100 on USER.md, 4 writes fail in session 1. Each time, the model shortens or merges older entries and retries within the same turn. In index mode, the model reads 1 topic file of about 183 tokens. |
| 5 | [Evaluate a memory system](05-eval/README.en.md) | [Chapter 8](https://makiloop.github.io/hello-agent-memory/en/part2/c8) | Four approaches answer 12 questions. The memory system answers 11/12 correctly and injects 58 tokens on average. The replace-on-update control group scores 7/12. |

## Running the labs

### Environment

The labs require Python 3.10 or later and use only the standard library. No additional dependencies are required. Run all commands from the repository root.

### Two modes

| | Live mode | Replay mode |
| --- | --- | --- |
| Activation | All three model settings are provided (see the next section) | The model is unconfigured, or the command includes `--replay` |
| Model calls | Send live requests to the configured endpoint | Read recorded responses from `recordings/run.json` in the lab directory (`run.en.json` with `--lang en`) without accessing the network |
| Output | May vary between runs | Matches the “Full run log” at the end of each lab README (the English guides show the English run) |
| After changing data or prompts | Runs normally | The program exits with an error if the recording does not contain the request |

In replay mode, the program executes each step as usual. When it needs to call the model, it uses the SHA-256 hash of the request contents (messages, tools, and whether JSON output is requested) to look up the corresponding response in the recording. If the same request occurs more than once, responses are returned in the order they were recorded.

The first line of output shows the current mode.

### Configure a model

1. Copy the configuration template with `cp labs/.env.example labs/.env` (Windows Command Prompt: `copy labs\.env.example labs\.env`).
2. Set the following three variables in `labs/.env`.

   | Variable | Meaning | Example |
   | --- | --- | --- |
   | `MEMLAB_LLM_BASE_URL` | URL of the OpenAI-compatible endpoint, usually ending in `/v1` | `https://api.deepseek.com/v1` |
   | `MEMLAB_LLM_API_KEY` | API key | |
   | `MEMLAB_LLM_MODEL` | Model name | `deepseek-chat` |

   Environment variables with the same names take precedence over `labs/.env`. The `.gitignore` file lists `labs/.env`.
3. Run `python labs/check.py --lang en`. It sends three types of requests in order: a regular chat request, a JSON output request, and a tool call request. It reports whether each one succeeded and how long it took.

The API must support Chat Completions. Labs 1 and 4 require tool calling (function calling). If the API does not support `response_format={"type": "json_object"}`, the program removes the parameter and parses JSON from the response text. All requests use `temperature=0`. The program automatically retries network errors and 429 or 5xx responses 5 times.

### Number of model calls

| Lab | Number of model calls in one recorded English run |
| :--: | --- |
| 1 | 7 |
| 2 | 46 (37 with `--sync`) |
| 3 | 17 |
| 4 | 21 |
| 5 | 163 |

The number of calls varies slightly with the model’s responses. In Lab 4, for example, the model may use different numbers of tool-calling turns.

### Recordings

The Chinese recordings (`recordings/*.json`) were generated with deepseek-v4.1-flash on 2026-12-08, and the English recordings (`recordings/*.en.json`) with the same model on 2026-12-10. Each file contains `meta` (model, date, and number of calls) and `items` (request hashes and model responses, with no original request text or API keys). See [CONTRIBUTING.md](../CONTRIBUTING.en.md#modifying-the-labs) for instructions on making new recordings and updating the documentation.

## Acceptance criteria

Each lab corresponds to a set of claims in the book. `TestLabsReplay` and `TestLabsReplayEn` in `labs/tests/test_labs.py` run all five labs in replay mode, in Chinese and in English, to verify that the recorded runs satisfy the following criteria.

| Lab | Claims in the book | Acceptance criteria |
| :--: | --- | --- |
| 1 | Reduction loses information. Offloading and isolation preserve the original information. | The unmanaged context exceeds the window. Trimming and summarization receive ✗. Offloading and isolation receive “✓ Copied exactly”. Offloading includes a `read_file` call. |
| 2 | The Memory Writer filters information. New information takes precedence in a conflict, and the old memory is invalidated. Duplicates are skipped. Expired memories are invalidated. Experiences are consolidated into a rule. Memories are deleted on user request. Scope filtering comes first. When there is no relevant memory, nothing is injected. Injection position affects the prefix cache. | The entry point path is skipped. UPDATE, NOOP, and DELETE operations appear (the Chinese test also checks their memory IDs). The maintenance flow includes invalidation and consolidation. The dependency installation answer contains bun. The blog project answer contains npm and omits bun. The city question gets “I don’t know”. `system_each_turn` has 0 cached tokens on all three turns. `--sync` can be replayed. |
| 3 | Old facts are invalidated and remain in storage. Valid time and record (transaction) time can be queried independently. | An invalidated record appears. For the mid-September question, the bi-temporal store receives ✓ and the overwrite store receives ✗. For October 20, the answer is Company A by record (transaction) time and Company B by valid time. |
| 4 | At the capacity limit, the write tool reports an error, and the model decides in the same turn what to keep. The snapshot stays fixed within a session. The index is always loaded, with details on demand. | The write error count is greater than 0. The session 1 system prompt stays unchanged. The session 2 answer contains bun. The model reads `testing.md`. |
| 5 | The more information is condensed, the more of the original context is lost. | The memory system answers more questions correctly than the replace-on-update control group and injects the fewest tokens on average. |

```bash
python -m unittest discover -s labs/tests -v
```

Testing has two parts. Component tests check each component’s logic with a mock model that returns scripted replies. Replay acceptance tests check the criteria above. GitHub Actions runs the same tests on Python 3.10 and 3.12.

## memlab: A minimal memory system

Labs 2 and 5 use the memory system in [`memlab/`](memlab/). Its files correspond to the components described in the book.

| File | Component in the book | Implementation | Steps performed by the model |
| --- | --- | --- | --- |
| [`writer.py`](memlab/writer.py) | Memory Writer | Determines whether an utterance is worth remembering. Extracts one or more memories with type, importance, scope, and expiration time. | Filtering and extraction (`EXTRACT_PROMPT`) |
| [`store.py`](memlab/store.py) | Storage & Index | SQLite storage records scope, creation time, source, and invalidation reason. Includes a BM25 keyword index and an operation log. | None |
| [`manager.py`](memlab/manager.py) | Memory Manager | On writes, BM25 finds the 5 most similar existing memories, and the model chooses ADD / UPDATE / NOOP / DELETE. Background maintenance invalidates expired memories, consolidates experiences, applies forgetting based on retention score, and enforces the capacity limit. | Reconciliation (`RECONCILE_PROMPT`), consolidation (`CONSOLIDATE_PROMPT`) |
| [`retriever.py`](memlab/retriever.py) | Memory Retriever | Rewrite the query → filter by scope → recall 8 memories via BM25 → have the model assign relevance scores → discard scores below 0.5 → rank by the sum of relevance, recency, and importance → take the top 3 | Query rewriting (`REWRITE_PROMPT`), relevance scoring (`RERANK_PROMPT`) |
| [`handoff.py`](memlab/handoff.py) | Memory–context handoff | Provides three injection positions and computes the common prefix of requests on consecutive turns. | None |
| [`system.py`](memlab/system.py) | Three data flows | Connects the four components into the input flow, maintenance flow, and output flow. Supports synchronous and asynchronous write triggers. | Answering with memories |
| [`llm.py`](memlab/llm.py) | — | Model configuration, clients for live and replay modes, and the tool-calling loop. | — |

Recall uses BM25 keyword search alone. The system is designed for a few hundred memories to illustrate the mechanisms.
