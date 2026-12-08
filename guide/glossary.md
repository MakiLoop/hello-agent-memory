**简体中文** | [English](glossary.en.md)

# 术语表

按在书中出现的顺序排列，括号里是常见的英文说法。

| 术语 | 一句话解释 | 出处 |
| --- | --- | --- |
| 上下文（Context） | 模型单次推理能看到的全部 token，包含系统提示、对话历史、记忆检索结果和工具返回等 | [第一章](https://makiloop.github.io/hello-agent-memory/part1/c1#p1-c1-s2) |
| 参数记忆 | 以神经网络参数的形式内化在模型里的知识，不在记忆系统的讨论范围内 | [第一章](https://makiloop.github.io/hello-agent-memory/part1/c1#p1-c1-s2) |
| 工作记忆（Working Memory） | 当前任务中正在使用的临时信息，通常承载在上下文中 | [第二章](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s1) |
| 情景记忆（Episodic Memory） | 过去具体经历、事件和结果的记忆 | [第二章](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s1) |
| 语义记忆（Semantic Memory） | Agent 保存的事实、概念、规律及认识；情景记忆可以经过归纳形成语义记忆 | [第二章](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s1) |
| 程序性记忆（Procedural Memory） | 关于如何执行任务的记忆，例如工作流；skills 也属于程序性记忆 | [第二章](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s1) |
| 上下文工程（Context Engineering） | 狭义上指解决上下文窗口限制和 token 成本问题的压缩、摘要等方法；广义上还包括提示词工程、知识库与工具集构建等 | [第二章（四）](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4) |
| 上下文缩减（Context Reduction） | 裁剪或摘要，直接减少上下文中的信息；有损 | [第二章（四）](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4-t1) |
| 上下文卸载（Context Offloading） | 把原始内容放到外部存储，上下文里只留引用，需要时再找回 | [第二章（四）](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4-t2) |
| 上下文隔离（Context Isolation） | 把子任务交给子 Agent，在独立的上下文里完成，只把结论交回 | [第二章（四）](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4-t3) |
| 记忆写入器（Writer） | 从原始交互中筛选值得保留的信息，并提炼成记忆 | [第三章](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2) |
| 存储与索引（Store & Index） | 以合适的形态保存记忆，并为它建立找回的路径 | [第三章](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2) |
| 记忆管理器（Manager） | 负责记忆入库后的整个生命周期：更新、删除、整合，以及权限与日志等治理 | [第三章](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2) |
| 记忆检索器（Retriever） | 把当前的需要转成查询，召回、筛选并排序出最相关的记忆 | [第三章](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2) |
| 输入流 | 写入记忆：触发、筛选、提取、比对、落库 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s1) |
| 同步写入 / 异步写入 | 对话中写完即可用但会变慢 / 对话结束后由后台写入，不影响响应速度 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s1) |
| 维护流 | 后台定期执行的整理、合并、失效、遗忘 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s2) |
| 失效（不删除） | 过时的记忆被标记为失效，检索时默认过滤，但保留以便追溯 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s2) |
| 输出流 | 找回记忆：触发、构造查询、检索召回、排序与筛选、注入上下文 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s3) |
| 初加载式 / 中间件式 / 工具式找回 | 会话开始时加载 / 框架每轮自动检索注入 / 模型按需调用检索工具 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s3) |
| 作用域（Scope） | 记忆的归属范围，如用户、项目、会话；检索时先按作用域过滤 | [第四章](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s3) |
| RAG（检索增强生成） | 从外部知识库检索内容放进上下文；从三条数据流看只有输出流，知识库可以提前离线建好 | [第五章](https://makiloop.github.io/hello-agent-memory/part2/c5) |
| Embedding | 把文本转成向量，用于按语义相似度检索 | [第三章](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2) |
| 前缀缓存（KV 缓存） | 请求开头与上一次相同的部分可以复用计算结果；system prompt 每轮改动会让它作废 | [第六章](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s1) |
| 反向交接 | 上下文快满时，先把重要信息存进记忆，再压缩上下文 | [第六章](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s3) |
| 双时间线 | Zep 为每条事实记录“现实中何时成立”和“系统何时得知”两条时间 | [第七章](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s3) |
| Sleep-time agent | Letta 中在后台专门整理记忆的 Agent | [第七章](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s1) |
| Dreaming | ChatGPT 在后台综合历史对话、持续更新记忆的机制 | [第七章](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s6) |
