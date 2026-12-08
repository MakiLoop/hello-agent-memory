**简体中文** | [English](systems.en.md)

# 六个记忆系统速查

书中第七章用同一套框架拆解了六个有代表性的记忆系统。这张表把它们放在一起，方便横向对比；每一行的细节和出处请回到对应小节阅读。

> 框架回顾：**写入器**决定记住什么，**存储与索引**决定如何保存，**管理器**负责更新与遗忘，**检索器**负责在需要时找回；找回的记忆最终要**交接**进上下文。

| 系统 | 写入器 | 存储与索引 | 管理器 | 检索器 | 交接进上下文 |
| --- | --- | --- | --- | --- | --- |
| [MemGPT / Letta](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s1) | 模型自己调用工具写入 | 两级存储：主上下文 + 外部上下文（回忆存储、归档存储） | 模型自己编辑；内存压力提醒 + 递归摘要；后来加入后台的 sleep-time agent | 模型自己调用函数检索 | 检索结果分页放回上下文 |
| [Mem0](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s2) | LLM 抽取原子事实 | 向量库，带 user_id 等作用域标识 | LLM 在新增、更新、删除、不操作之间选择 | 语义检索 + 过滤 + 可选重排 | 书中未展开 |
| [Zep / Graphiti](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s3) | LLM 抽取实体与关系 | 时序知识图谱，双时间线 | 出现矛盾时标记旧关系失效，而非直接删除 | 图检索，返回组装好的上下文块 | 建议放在最新一条用户消息之前，每轮替换，不放进 system prompt |
| [Claude Code](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s4) | 人工编写规则 + 模型编写记忆笔记 | Markdown 文件 + 索引 | 模型自行改删 + 用户审阅 | 索引常驻上下文，记忆文件按需读取 | CLAUDE.md 以用户消息的形式放在 system prompt 之后；记忆索引只加载前 200 行（或 25KB） |
| [Hermes Agent](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s5) | 模型主动调用记忆工具 | 两个具有容量上限的记忆文件 + 会话库 | 通过容量上限促使模型取舍 | 记忆快照常驻上下文，会话历史按需检索 | 会话开始时把快照放进 system prompt，会话中保持不变 |
| [ChatGPT](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s6) | 按用户要求写入 saved memories；后台从历史对话中综合 | 记忆与聊天记录分开存放 | Dreaming 在后台综合对话、持续更新；用户可在记忆摘要页查看和修改 | 只在可能有帮助时查找相关上下文 | 书中未展开 |

## 各家最值得借鉴的一点

| 系统 | 做法 | 动手试试 |
| --- | --- | --- |
| MemGPT / Letta | 让模型自己决定换入换出；耗时的整理交给后台 | [实验 1：上下文的缩减、卸载与隔离](../labs/01-context/) |
| Mem0 | 用 user_id、agent_id、run_id 标明记忆归属；写入时在新增、更新、删除、不操作之间选择 | [实验 2：从零搭一个记忆系统](../labs/02-memory-system/) |
| Zep / Graphiti | 冲突以新为准，旧事实失效而不删除；每条事实可以追溯回原始对话 | [实验 3：时间感知的事实](../labs/03-temporal/) |
| Claude Code | 只记从代码里推导不出的信息；索引常驻、详情按需 | [实验 4：文件式记忆](../labs/04-file-memory/) |
| Hermes Agent | 设置容量上限，逼着系统做取舍；冻结快照，保住前缀缓存 | [实验 4：文件式记忆](../labs/04-file-memory/) |
| ChatGPT | 记忆对用户可见、可改、可删；临时对话不创建、不更新记忆 | —— |

## 三个评测基准

出自书中[第八章](https://makiloop.github.io/hello-agent-memory/part2/c8)。

| 基准 | 规模与形式 | 考察什么 | 主要对应的组件 |
| --- | --- | --- | --- |
| [LoCoMo](https://arxiv.org/abs/2402.17753)（2024） | 平均约 300 轮、最多 35 个会话的超长对话 | 能否从超长对话中找回信息 | 输出流 |
| [LongMemEval](https://arxiv.org/abs/2410.10813)（ICLR 2025） | 500 道题 | 信息抽取、多会话推理、时间推理、知识更新、拒答 | 知识更新主要考管理器；拒答主要考检索器找不到时是否承认不知道 |
| [MemoryAgentBench](https://arxiv.org/abs/2507.05257)（ICLR 2026） | —— | 准确检索、测试时学习、长程理解、选择性遗忘 | —— |

想自己体验这几类题目，可以跑一下[实验 5：给记忆系统做一次小评测](../labs/05-eval/)。
