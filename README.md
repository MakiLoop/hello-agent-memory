**简体中文** | [English](README.en.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/header-dark.png">
    <img src="docs/images/header-light.png" width="100%" alt="AI 如何拥有记忆？——Agent Memory：从认知原理到系统设计">
  </picture>
</p>

这是一份系统介绍 Agent 记忆的图解式中英文学习指南。它从认知科学中的记忆分类讲起，厘清记忆与上下文、RAG 等概念之间的关系；再给出一套通用的工程框架，用它拆解当下有代表性的记忆系统；最后讨论如何评价、如何设计一个记忆系统。

无论你正在开发 Agent 应用、研究长期记忆，还是想弄明白 AI 为什么能“记住”你（或为什么“记不好”），都可以从这里开始。

---

<p align="center">
  📖 <a href="https://makiloop.github.io/hello-agent-memory/"><b>在线阅读</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  🎬 <a href="https://makiloop.github.io/hello-agent-memory/#介绍视频"><b>介绍视频</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  📄 <a href="pdf/AI如何拥有记忆.pdf"><b>PDF 预览</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  📥 <a href="https://github.com/MakiLoop/hello-agent-memory/releases/latest"><b>下载 PDF</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  🧪 <a href="labs/"><b>动手实验</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  💬 <a href="https://github.com/MakiLoop/hello-agent-memory/issues"><b>提问与勘误</b></a>
</p>

## Why Agent Memory？

Agent 发展的终点，很可能是独属于每个人的贾维斯式“个人超级助手”。要替人做判断、做决定，Agent 首先需要真正了解这个人：长期的偏好、做过的事、积累下来的经验。当基础模型的能力逐渐趋同，决定一个 Agent 能走多远的，往往是它的记忆。

LangChain 创始人兼 CEO Harrison Chase 在一次[播客访谈](https://www.mattturck.com/podcast/everything-gets-rebuilt-the-new-ai-agent-stack-harrison-chase-langchain)中说过：“I do think that memory defines an agent.”（我确实认为，记忆定义了一个 Agent。）笔者也这样认为：记忆是 Agent 最核心的能力之一，极大地塑造了一个 Agent 在长时工作中的独立判断和决策能力；而且随着未来个人 Agent 普及式发展的时代，它只会越来越重要。

然而，Agent Memory 领域的概念相当分散。上下文、RAG、向量数据库、四类记忆、Mem0、知识图谱……这些词频繁出现，彼此之间的关系却很少被讲清楚。本书希望以一条清晰的主线，将这些相对分散的概念、方法与技术纳入统一的理解框架。

<p align="center"><img src="assets/p1-01.jpg" width="620" alt="熟悉又陌生的 Agent Memory"></p>

## 本书完整目录

<p align="center"><img src="docs/images/toc.png" width="720" alt="完整章节目录"></p>

<p align="center"><sub>在线阅读时可以从侧边栏跳转到任意章节；PDF 的目录和书签同样可以点击跳转。后文的<a href="#快速跳转">快速跳转</a>可以直接打开对应章节。</sub></p>

## Why I wrote this？

回顾自己与Agent Memory这个方向的渊源：最早因为Agent项目的长期记忆需要，于是开始接触 Agent Memory，扎进了相关的论文、博客文章和开源工具中，一轮啃下来后收获颇丰；然在 AI Agent时代的浪潮中愈发感受到记忆的重要性，于是遂把学到的东西系统回顾、重新梳理，写成上下两篇长文，发在了 LINUX DO 论坛，希望以一条清晰的主线，将Agent Memory中相对分散的概念、方法与技术纳入统一的理解框架：

- 11 月底，Agent Memory的上篇率先在L站发表，沿着认知科学这条线讲 Agent 记忆的原理和体系；
- 12 月初，下篇完结，转向工程实践和真实系统的拆解。两篇合计快两万字，前前后后写了整整两周

没有想到的是，发布之后收获到了很多论坛佬友的认可与鼓励，诚惶诚恐之余，也深受鼓舞。而评论区佬友们的交流与探讨，同样让我受益匪浅，不少观点拓宽了我原有的思路，也为下篇的创作带来了许多新的灵感。

后来陆续有朋友私信是否能提供 PDF 版本，受李博杰老师开源教材的启发，我想到不如把它整理成一本开源的技术小书：于是花费了一个周左右的时间，将上下两篇重新整合、梳理，并设计补充了相关的配套实验，弥补了原文没有实践属性的遗憾，于是有了这本书，希望能成为一个大家都能参与勘误的、持续更新的Agent Memory学习资料。

这本书里写的，是 Agent 怎样记住该记的、忘掉该忘的；而写长文、写这本书的这段日子，也成了我自己很珍惜的一段记忆。如果它能在某个时刻帮你看清一个困惑已久的概念，或者在设计自己的 Agent Memory 系统时多一点灵感、少走一点弯路，那便是这本小书最大的意义。

## 这本书讲了什么

全书分为上下两篇。上篇从认知科学出发，回答“Agent 的记忆是什么”；下篇转向工程，回答“记忆系统应该怎样构建”。两篇各成体系，又前后呼应。

### 上篇　认知科学与理论基础

Agent Memory 的思想有两条源头。一条来自认知心理学：Generative Agents 搭建了第一个完整的 Agent 记忆架构，CoALA 则把工作记忆、情景记忆、语义记忆与程序性记忆的划分系统地引入了 LLM Agent。另一条来自操作系统：LangChain 把 memory 做成 Agent 的组件，MemGPT 借鉴分层内存管理，让记忆系统像调度器一样在上下文与外部存储之间换页。

上篇沿着认知科学这条线展开：逐一介绍四类记忆各自承担的功能和它们之间的关系，说明长期记忆、工作记忆与上下文如何协同，并梳理上下文工程中缩减、卸载与隔离三种典型的管理技术。

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/p1-06.jpg" alt="Agent Memory 的双源起点"><br><sub>Agent Memory 的双源起点</sub></td>
    <td width="50%" align="center"><img src="assets/p1-11.jpg" alt="长期记忆、工作记忆与上下文"><br><sub>长期记忆、工作记忆与上下文</sub></td>
  </tr>
</table>

### 下篇　工程实践与系统设计

下篇的核心是一套通用框架：任何记忆系统都可以拆成四个组件。**写入器**决定记住什么，**存储与索引**决定如何保存，**管理器**负责更新与遗忘，**检索器**负责在需要时找回。

<p align="center"><img src="assets/p2-08.jpg" width="680" alt="记忆系统的四个核心组件"></p>

记忆在这些组件之间沿三条数据流运转：**输入流**将新的交互写入记忆，**维护流**在后台持续整理，**输出流**把相关的记忆送回上下文。

<p align="center"><img src="assets/p2-09.jpg" width="680" alt="记忆的三条数据流"></p>

在这套框架之上，下篇辨析了 RAG 与 Agent Memory 的关系，讨论记忆应当以什么方式、放在上下文的什么位置；随后逐一拆解 MemGPT / Letta、Mem0、Zep、Claude Code、Hermes Agent 与 ChatGPT 的记忆设计，比较它们的取舍；最后介绍主流的评测基准，并总结设计一个记忆系统时应当遵循的原则。

<p align="center"><img src="assets/p2-16.jpg" width="620" alt="Agent 记忆系统的几大流派"></p>

## 读完这本书，你会收获

- 🧭 **一张完整的知识地图**：看清 Agent Memory 从认知心理学与操作系统两条源头发展至今的脉络，知道 Generative Agents、CoALA、MemGPT 这些里程碑各自带来了什么。
- 🧠 **对四类记忆的准确理解**：工作记忆、情景记忆、语义记忆与程序性记忆分别承担什么，情景经验又是如何沉淀为语义知识的。
- 🪟 **记忆与上下文的清晰边界**：理解为什么上下文不是被“保留”下来的记忆，而是每一轮重新组装、交给模型的背景信息；掌握上下文缩减、卸载与隔离三种管理手段，也分清 RAG 与记忆的异同。
- 🏗️ **一套通用的分析框架**：用四个组件与三条数据流拆解任何一个记忆系统，从“它用了什么技术”深入到“它为什么这样设计”。
- 🔍 **对主流方案的横向认识**：了解操作系统派、记忆中间件派、知识图谱派与文件系统派的代表实现，以及它们在写入、存储、管理与检索上的不同取舍。
- 🛠️ **评价与设计的能力**：认识 LoCoMo、LongMemEval、MemoryAgentBench 等评测基准，判断什么时候真正需要记忆系统，并按组件落实设计原则。

## 动手实验与学习资料

本书共有五个[配套实验](labs/)，实验内容与书中章节相对应。实验运行要求 Python 3.10 及以上，只用标准库即可。实验中的记忆提取、冲突判断、归纳、相关性打分和作答由大模型完成：未配置模型时，程序回放仓库中录制的模型回复进行演示；在 `labs/.env` 中填写 OpenAI 兼容接口的地址、密钥和模型名后，改为实时调用模型。配置方法、调用量和各实验的验收条件见[实验总说明](labs/README.md)。

| 实验 | 对应章节 | 内容 |
| --- | --- | --- |
| [01 上下文的缩减、卸载与隔离](labs/01-context/) | 第二章 | 同一条 19 步的执行轨迹，比较五种上下文管理方式的上下文长度，以及最后一步能否原样写出第 1 步的报错 |
| [02 从零搭一个记忆系统](labs/02-memory-system/) | 第三、四、六章 | 四个组件、三条数据流：筛选与提取、比对与更新、失效与归纳、删除、按作用域检索、拒答，以及三种注入位置的缓存命中 |
| [03 时间感知的事实](labs/03-temporal/) | 第七章 | 事实时间与记录时间两条时间线，旧事实失效而不删除，与覆盖写存储对比 |
| [04 文件式记忆](labs/04-file-memory/) | 第六、七章 | 带字符上限的记忆工具、写满后的当轮合并、会话快照，以及索引常驻、按需读取 |
| [05 给记忆系统做一次小评测](labs/05-eval/) | 第八章 | 12 道题、四种做法，分别评上下文是否到位与回答是否正确 |

[学习资料](guide/)供读书时查阅和读完后回顾：[六个记忆系统速查](guide/systems.md)、[我的 Agent 需要什么样的记忆](guide/choosing.md)、[术语表](guide/glossary.md)和[延伸阅读路线](guide/reading-path.md)。

## 快速跳转

<p align="center">
  <a href="pdf/AI如何拥有记忆.pdf"><img src="docs/images/cover.png" width="300" alt="在线预览 PDF"></a>
  <br>
  <a href="pdf/AI如何拥有记忆.pdf"><b>📄 在线预览 PDF</b></a>
</p>

<details>
<summary>展开全部章节，点击章节名直接打开在线阅读</summary>

- **[上篇　认知科学与理论基础](https://makiloop.github.io/hello-agent-memory/part1/)**
  - **[第一章　什么是 Agent Memory？](https://makiloop.github.io/hello-agent-memory/part1/c1)**
    - [（一）Agent Memory 的思想起源](https://makiloop.github.io/hello-agent-memory/part1/c1#p1-c1-s1)
    - [（二）与 Agent Memory 相关的概念](https://makiloop.github.io/hello-agent-memory/part1/c1#p1-c1-s2)
    - [（三）Agent Memory 系统的定义](https://makiloop.github.io/hello-agent-memory/part1/c1#p1-c1-s3)
  - **[第二章　认知科学路线的 Agent 记忆分类体系](https://makiloop.github.io/hello-agent-memory/part1/c2)**
    - [（一）Agent 四类记忆](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s1)
    - [（二）Agent 四类记忆的关系](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s2)
    - [（三）Agent 记忆与上下文的关系](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s3)
    - [（四）上下文工程与典型管理技术](https://makiloop.github.io/hello-agent-memory/part1/c2#p1-c2-s4)
- **[下篇　工程实践与系统设计](https://makiloop.github.io/hello-agent-memory/part2/)**
  - **[第三章　工程实践路线的 Agent Memory 系统通用架构](https://makiloop.github.io/hello-agent-memory/part2/c3)**
    - [（一）记忆系统如何接入 Agent](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s1)
    - [（二）记忆系统的四个核心组件](https://makiloop.github.io/hello-agent-memory/part2/c3#p2-c1-s2)
  - **[第四章　记忆的三条数据流](https://makiloop.github.io/hello-agent-memory/part2/c4)**
    - [（一）输入流——写入记忆](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s1)
    - [（二）维护流——记忆管理](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s2)
    - [（三）输出流——找回记忆](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s3)
  - **[第五章　RAG 与 Agent Memory](https://makiloop.github.io/hello-agent-memory/part2/c5)**
  - **[第六章　记忆与上下文的交接](https://makiloop.github.io/hello-agent-memory/part2/c6)**
    - [（一）记忆注入上下文的位置](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s1)
    - [（二）记忆注入上下文的方式](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s2)
    - [（三）反向交接：上下文——>记忆](https://makiloop.github.io/hello-agent-memory/part2/c6#p2-c4-s3)
  - **[第七章　典型记忆系统的实现逻辑](https://makiloop.github.io/hello-agent-memory/part2/c7)**
    - [（一）操作系统派 —— MemGPT / Letta](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s1)
    - [（二）记忆中间件派——Mem0](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s2)
    - [（三）知识图谱派——Zep (Graphiti)](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s3)
    - [（四）文件系统派——Claude Code](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s4)
    - [（五）文件系统派——Hermes Agent](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s5)
    - [（六）ChatGPT Dreaming](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s6)
  - **[第八章　如何评价一个记忆系统](https://makiloop.github.io/hello-agent-memory/part2/c8)**
  - **[第九章　如何设计一个好的记忆系统](https://makiloop.github.io/hello-agent-memory/part2/c9)**
    - [（一）必要性：真的需要一个记忆系统吗](https://makiloop.github.io/hello-agent-memory/part2/c9#p2-c7-s1)
    - [（二）将记忆系统做成黑盒的原因](https://makiloop.github.io/hello-agent-memory/part2/c9#p2-c7-s2)
    - [（三）记忆系统各功能组件的设计原则](https://makiloop.github.io/hello-agent-memory/part2/c9#p2-c7-s3)

</details>

## 阅读建议

上下两篇相对独立，可以按顺序阅读，也可以直接从下篇开始。上篇侧重概念与理论，几乎不需要编程基础；下篇侧重工程实现与系统设计，更适合已经在开发 Agent 的读者。

书中的交叉引用都可以直接跳转。在 GitHub 上预览 PDF 时链接不可点击，下载后或在线阅读时即可正常使用。

## 来历与致谢

本书由作者在 LINUX DO 发布的两篇文章（[上篇](https://linux.do/t/topic/3236449)、[下篇](https://linux.do/t/topic/3312539)）整理而成，原帖评论区的讨论为书中不少内容带来了启发。将两篇长文整理成一本开源技术书，是受到李博杰老师开源教材[《深入理解 AI Agent：设计原理与工程实践》](https://github.com/bojieli/ai-agent-book)的启发，本书配套实验的设计与组织方式也借鉴自这本教材。

感谢 LINUX DO 社区和每一位参与讨论的朋友，感谢李博杰老师，也感谢 CoALA、Generative Agents、MemGPT、Mem0、Zep 等工作的作者，以及 Letta、LangChain、Anthropic、OpenAI 公开的文档与工程实践。

## 参与和反馈

本书会持续更新。如果你发现了错误，或希望补充某个系统的分析，欢迎提交 [Issue](https://github.com/MakiLoop/hello-agent-memory/issues/new/choose) 或 Pull Request，参与方式见 [CONTRIBUTING.md](CONTRIBUTING.md)。如果这本书对你有帮助，也欢迎点一个 Star。

## 许可

正文与插图采用 [CC BY-NC-SA 4.0](LICENSE) 协议，欢迎在注明出处、非商业使用的前提下转载、翻译和改编，改编作品请以相同协议发布。代码采用 [MIT](LICENSE-CODE) 协议。书中 4 幅截图的版权归原网站与应用所有。
