**简体中文** | [English](reading-path.en.md)

# 延伸阅读路线

读完本书想继续深入，可以按下面的顺序阅读。每一阶段都对应书中的某一部分，读的时候可以把书里的框架当作索引。

## 第一站：建立整体印象

- [LLM Powered Autonomous Agents](https://lilianweng.github.io/posts/2023-06-23-agent/)（Lilian Weng）：Agent 的经典综述，记忆是其中一节，适合作为起点
- [Effective Context Engineering for AI Agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)（Anthropic）：“注意力预算”的说法出自这里，对应书中第二章（四）和第九章
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus)：KV 缓存命中率、上下文卸载等工程经验，对应第六章

## 第二站：理论源头

- [Generative Agents](https://arxiv.org/abs/2304.03442)（Park et al., 2023）：第一个完整的 Agent 记忆架构；记忆按近因性、重要性、相关性打分排序的做法出自这里
- [CoALA](https://arxiv.org/abs/2309.02427)（Sumers et al., 2023）：把工作记忆、情景记忆、语义记忆、程序性记忆的划分系统引入 LLM Agent，对应第二章
- [Retrieval-Augmented Generation](https://arxiv.org/abs/2005.11401)（Lewis et al., 2020）：RAG 原论文，读完再回看第五章 RAG 与记忆的辨析

## 第三站：代表系统

- [MemGPT](https://arxiv.org/abs/2310.08560)（Packer et al., 2023）与 [Letta 文档](https://docs.letta.com/configuration/memory)：操作系统派
- [Mem0](https://arxiv.org/abs/2504.19413)（Chhikara et al., 2025）：记忆中间件派
- [Zep](https://arxiv.org/abs/2501.13956)（Rasmussen et al., 2025）：知识图谱派，双时间线与失效机制
- [Claude Code 记忆文档](https://code.claude.com/docs/en/memory)、[Hermes Agent 记忆文档](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory)：文件系统派
- [ChatGPT Memory: Dreaming](https://openai.com/index/chatgpt-memory-dreaming)：面向海量用户的维护流

## 第四站：评测与争议

- [LoCoMo](https://arxiv.org/abs/2402.17753)、[LongMemEval](https://arxiv.org/abs/2410.10813)、[MemoryAgentBench](https://arxiv.org/abs/2507.05257)：三个评测基准，对应第八章
- [Benchmarking AI Agent Memory: Is a Filesystem All You Need?](https://www.letta.com/blog/benchmarking-ai-agent-memory)（Letta）与 [Is Mem0 really SOTA in agent memory?](https://www.getzep.com/blog/lies-damn-lies-statistics-is-mem0-really-sota-in-agent-memory/)（Zep）：读一读各家对跑分的不同看法，再体会“跑分千万条，实测第一条”

## 第五站：前沿方向

- [Memory in the Age of AI Agents: A Survey](https://arxiv.org/abs/2512.13564)（Hu et al., 2025）：较新的综述，覆盖了本书之外的更多理论体系
- [A-MEM](https://arxiv.org/abs/2502.12110)、[MemOS](https://arxiv.org/abs/2507.03724)、[HippoRAG](https://arxiv.org/abs/2405.14831)、[MemoryBank](https://arxiv.org/abs/2305.10250)：记忆组织、记忆操作系统、仿生检索、遗忘曲线等不同思路
