[简体中文](systems.md) | **English**

# Quick Reference for Six Memory Systems

Chapter 7 uses the same framework to examine six representative memory systems. The table puts them side by side for easy comparison. Follow the links in each row for details and sources.

> The **Memory Writer** decides what to remember. **Storage & Index** determines how to store it. The **Memory Manager** handles updates and forgetting. The **Memory Retriever** retrieves memories when needed. The **memory–context handoff** brings retrieved memories into context.

| System | Memory Writer | Storage & Index | Memory Manager | Memory Retriever | Handoff into context |
| --- | --- | --- | --- | --- | --- |
| [MemGPT / Letta](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s1) | The model calls tools to write memories | Two storage tiers: main context and external context (recall storage and archival storage) | The model edits memories itself, with memory pressure warnings and recursive summarization. A background sleep-time agent was added later. | The model calls functions to retrieve memories | Retrieved results are paginated into context |
| [Mem0](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s2) | An LLM extracts atomic facts | Vector database with scope identifiers such as user_id | An LLM chooses among adding, updating, deleting, and taking no action | Semantic retrieval, filtering, and optional reranking | Outside the scope of the book's analysis |
| [Zep / Graphiti](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s3) | An LLM extracts entities and relationships | Bi-temporal knowledge graph (two timelines) | When a contradiction arises, the old relationship is marked as invalidated and retained | Graph retrieval returns an assembled context block | The recommendation is to put the block immediately before the latest user message and replace it each turn, keeping it out of the system prompt |
| [Claude Code](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s4) | People write rules and the model writes memory notes | Markdown files and an index | The model edits and deletes memories, with user review | The index stays loaded in context and memory files are read on demand | CLAUDE.md appears as a user message after the system prompt. Only the first 200 lines (or 25KB) of the memory index are loaded. |
| [Hermes Agent](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s5) | The model calls memory tools on its own | Two memory files with capacity limits and a session database | Capacity limits force the model to make trade-offs | A memory snapshot stays in context and session history is retrieved on demand | The snapshot goes into the system prompt at the start of a session and remains fixed throughout it |
| [ChatGPT](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s6) | Writes saved memories at the user's request and synthesizes past conversations in the background | Memories and chat history are stored separately | Dreaming synthesizes conversations in the background and continually updates memory. Users can review and edit memories on the memory summary page. | Looks for relevant context only when it might help | Outside the scope of the book's analysis |

## One Practice to Borrow from Each System

| System | Practice | Try it |
| --- | --- | --- |
| MemGPT / Letta | Let the model decide what to page in and out, and move time-consuming maintenance to the background | [Lab 1: Context Reduction, Offloading, and Isolation](../labs/01-context/README.en.md) |
| Mem0 | Use user_id, agent_id, and run_id to specify memory ownership. When writing, choose among adding, updating, deleting, and taking no action. | [Lab 2: Build a Memory System from Scratch](../labs/02-memory-system/README.en.md) |
| Zep / Graphiti | Let newer facts take precedence in a conflict, retaining old facts after they are invalidated. Every fact can be traced back to the original conversation. | [Lab 3: Time-Aware Facts](../labs/03-temporal/README.en.md) |
| Claude Code | Remember only information that cannot be inferred from the code. Keep the index always loaded, with details on demand. | [Lab 4: File-Based Memory](../labs/04-file-memory/README.en.md) |
| Hermes Agent | Set capacity limits to force trade-offs and freeze the snapshot to preserve the prefix cache | [Lab 4: File-Based Memory](../labs/04-file-memory/README.en.md) |
| ChatGPT | Let users view, edit, and delete memories. Temporary chats neither create nor update memories. | —— |

## Three Evaluation Benchmarks

From [Chapter 8](https://makiloop.github.io/hello-agent-memory/part2/c8).

| Benchmark | Scale and format | What it tests | Main component or flow tested |
| --- | --- | --- | --- |
| [LoCoMo](https://arxiv.org/abs/2402.17753) (2024) | Very long conversations averaging about 300 turns across up to 35 sessions | Whether the system can retrieve information from very long conversations | Output flow |
| [LongMemEval](https://arxiv.org/abs/2410.10813) (ICLR 2025) | 500 questions | Information extraction, multi-session reasoning, temporal reasoning, knowledge update, and abstention | Knowledge update mainly tests the Memory Manager. Abstention mainly tests whether the system acknowledges that it does not know when the Memory Retriever finds no answer. |
| [MemoryAgentBench](https://arxiv.org/abs/2507.05257) (ICLR 2026) | —— | Accurate retrieval, test-time learning, long-range understanding, and selective forgetting | —— |

To try these types of questions yourself, run [Lab 5: A Small Evaluation of a Memory System](../labs/05-eval/README.en.md).
