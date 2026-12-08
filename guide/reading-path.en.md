[简体中文](reading-path.md) | **English**

# Further Reading

If you want to go deeper after finishing the book, follow the sequence below. Each stage corresponds to part of the book, and you can use the book's framework to orient yourself as you read.

## Stage One. Get the Big Picture

- [LLM Powered Autonomous Agents](https://lilianweng.github.io/posts/2023-06-23-agent/) (Lilian Weng) is a classic overview of agents with a section on memory and is a good starting point.
- [Effective Context Engineering for AI Agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) (Anthropic) is the source for the idea of an “attention budget.” It corresponds to Chapter 2, Section 4, and Chapter 9.
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) covers engineering lessons on KV cache hit rates, context offloading, and more. It corresponds to Chapter 6.

## Stage Two. Theoretical Origins

- [Generative Agents](https://arxiv.org/abs/2304.03442) (Park et al., 2023) introduced the first complete agent memory architecture and the practice of scoring and ranking memories by recency, importance, and relevance.
- [CoALA](https://arxiv.org/abs/2309.02427) (Sumers et al., 2023) systematically introduced working memory, episodic memory, semantic memory, and procedural memory to LLM agents. It corresponds to Chapter 2.
- [Retrieval-Augmented Generation](https://arxiv.org/abs/2005.11401) (Lewis et al., 2020) is the original RAG paper. After reading it, revisit Chapter 5 for the distinction between RAG and memory.

## Stage Three. Representative Systems

- [MemGPT](https://arxiv.org/abs/2310.08560) (Packer et al., 2023) and the [Letta documentation](https://docs.letta.com/configuration/memory) cover the operating system approach.
- [Mem0](https://arxiv.org/abs/2504.19413) (Chhikara et al., 2025) takes the memory middleware approach.
- [Zep](https://arxiv.org/abs/2501.13956) (Rasmussen et al., 2025) takes the knowledge graph approach and describes its bi-temporal model and invalidation mechanism.
- The [Claude Code memory documentation](https://code.claude.com/docs/en/memory) and [Hermes Agent memory documentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory) illustrate the file system approach.
- [ChatGPT Memory: Dreaming](https://openai.com/index/chatgpt-memory-dreaming) describes a maintenance flow at large user scale.

## Stage Four. Evaluation and Debate

- [LoCoMo](https://arxiv.org/abs/2402.17753), [LongMemEval](https://arxiv.org/abs/2410.10813), and [MemoryAgentBench](https://arxiv.org/abs/2507.05257) are the three evaluation benchmarks discussed in Chapter 8.
- [Benchmarking AI Agent Memory: Is a Filesystem All You Need?](https://www.letta.com/blog/benchmarking-ai-agent-memory) (Letta) and [Is Mem0 really SOTA in agent memory?](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/) (Zep) offer different views on benchmark results. Read both with one rule in mind: “Benchmarks abound. Test it yourself first.”

## Stage Five. Research Frontiers

- [Memory in the Age of AI Agents: A Survey](https://arxiv.org/abs/2512.13564) (Hu et al., 2025) is a more recent survey that covers theoretical frameworks beyond those in the book.
- [A-MEM](https://arxiv.org/abs/2502.12110), [MemOS](https://arxiv.org/abs/2507.03724), [HippoRAG](https://arxiv.org/abs/2405.14831), and [MemoryBank](https://arxiv.org/abs/2305.10250) explore different approaches, including memory organization, memory operating systems, biologically inspired retrieval, and forgetting curves.
