[简体中文](glossary.md) | **English**

# Glossary

Terms are listed in the order they appear in the book.

| Term | One-sentence definition | Source |
| --- | --- | --- |
| Context | All the tokens a model can see in a single inference, including the system prompt, conversation history, retrieved memories, and tool outputs | [Chapter 1](https://makiloop.github.io/hello-agent-memory/en/part1/c1#p1-c1-s2) |
| Parametric memory | Knowledge encoded in a neural network's parameters, outside the scope of memory systems as discussed here | [Chapter 1](https://makiloop.github.io/hello-agent-memory/en/part1/c1#p1-c1-s2) |
| Working memory | Temporary information in use for the current task, usually held in context | [Chapter 2](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s1) |
| Episodic memory | Memory of specific past experiences, events, and outcomes | [Chapter 2](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s1) |
| Semantic memory | Facts, concepts, patterns, and insights an agent retains, including knowledge formed by consolidating episodic memories | [Chapter 2](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s1) |
| Procedural memory | Memory of how to carry out tasks, including workflows and skills | [Chapter 2](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s1) |
| Context engineering | In the narrower sense, techniques such as compression and summarization that address context window limits and token costs, and in the broader sense, practices such as prompt engineering and building knowledge bases and toolsets | [Chapter 2, Section 4](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4) |
| Context reduction | Lossy trimming or summarization that directly reduces the information in context | [Chapter 2, Section 4](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4-t1) |
| Context offloading | Moving original content to external storage while leaving only a reference in context, so the content can be retrieved when needed | [Chapter 2, Section 4](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4-t2) |
| Context isolation | Delegating a subtask to a sub-agent that works in a separate context and returns only its conclusion | [Chapter 2, Section 4](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4-t3) |
| Memory Writer (Writer) | Selects information worth keeping from raw interactions and distills it into memories | [Chapter 3](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2) |
| Storage & Index (Store & Index) | Stores memories in a suitable form and provides a way to retrieve them | [Chapter 3](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2) |
| Memory Manager (Manager) | Handles the full lifecycle of stored memories, including updates, deletion, consolidation, and governance such as permissions and logs | [Chapter 3](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2) |
| Memory Retriever (Retriever) | Turns the current need into a query, then recalls, filters, and ranks memories to find the most relevant ones | [Chapter 3](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2) |
| Input flow | The process of writing memories, from triggering and filtering through extraction, comparison, and storage | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s1) |
| Synchronous / asynchronous writes | Synchronous writes make memories available during the conversation and slow the response, while asynchronous writes happen in the background after the conversation without slowing the response | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s1) |
| Maintenance flow | Periodic background work to organize, consolidate, invalidate, and forget memories | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s2) |
| Invalidated (not deleted) | Outdated memories are marked as invalidated and filtered out of retrieval by default, but retained for traceability | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s2) |
| Output flow | The process of retrieving memories, from triggering and query construction through recall, ranking, filtering, and injection into context | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s3) |
| Preloaded / middleware-based / tool-based retrieval | Memories are loaded at session start, retrieved and injected automatically by the framework each turn, or retrieved on demand when the model calls a tool | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s3) |
| Scope | The user, project, session, or other boundary a memory belongs to, by which retrieval filters first | [Chapter 4](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s3) |
| RAG (retrieval-augmented generation) | Retrieves content from an external knowledge base and puts it into context, using only the output flow of the three data flows, with the option to build the knowledge base offline in advance | [Chapter 5](https://makiloop.github.io/hello-agent-memory/en/part2/c5) |
| Embedding | A vector representation of text used to retrieve content by semantic similarity | [Chapter 3](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2) |
| Prefix cache (KV cache) | Reuses computation for the part at the start of a request that matches the previous request, so changing the system prompt each turn invalidates the cache | [Chapter 6](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s1) |
| Reverse handoff | Saving important information to memory before compressing a context that is nearly full | [Chapter 6](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s3) |
| Bi-temporal (two timelines) | Zep records valid time (when the fact holds in the real world) and record (transaction) time (when the system learned it) for each fact | [Chapter 7](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s3) |
| Sleep-time agent | An agent in Letta dedicated to organizing memories in the background | [Chapter 7](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s1) |
| Dreaming | ChatGPT's mechanism for synthesizing past conversations and keeping memory up to date in the background | [Chapter 7](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s6) |
