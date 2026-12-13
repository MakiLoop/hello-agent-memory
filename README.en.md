[简体中文](README.md) | **English**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/en/header-dark.png">
    <img src="docs/images/en/header-light.png" width="100%" alt="How Does AI Remember? Agent Memory: From Cognitive Principles to System Design">
  </picture>
</p>

*How Does AI Remember?* (《AI 如何拥有记忆？》), subtitled *Agent Memory: From Cognitive Principles to System Design*, is an illustrated guide to agent memory, available in Chinese and English. It starts with how cognitive science classifies memory and clarifies how memory relates to context, RAG, and other concepts. It then introduces a general engineering framework and uses it to examine representative memory systems. The book closes with how to evaluate and design a memory system.

Whether you build agent applications, study long-term memory, or want to understand how AI can “remember” you (or why it sometimes remembers poorly), you can start here.

---

<p align="center">
  📖 <a href="https://makiloop.github.io/hello-agent-memory/en/"><b>Read online</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  🎬 <a href="https://makiloop.github.io/hello-agent-memory/en/#intro-video"><b>Intro video</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  📄 <a href="pdf/How-Does-AI-Remember.pdf"><b>Preview the PDF</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  📥 <a href="https://github.com/MakiLoop/hello-agent-memory/releases/latest"><b>Download the PDF</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  🧪 <a href="labs/README.en.md"><b>Hands-on labs</b></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  💬 <a href="https://github.com/MakiLoop/hello-agent-memory/issues"><b>Questions and errata</b></a>
</p>

<p align="center"><sub>The book was first written in Chinese. The Chinese edition is available <a href="https://makiloop.github.io/hello-agent-memory/">online</a> and as a <a href="pdf/AI如何拥有记忆.pdf">PDF</a>.</sub></p>

## Why Agent Memory?

Agents may ultimately become personal super-assistants in the mold of Jarvis, with one tailored to each person. To make judgments and decisions for someone, an agent first needs to understand that person's long-term preferences, past actions, and accumulated experience. As foundation models converge in capability, memory often determines how far an agent can go.

Harrison Chase, founder and CEO of LangChain, said in a [podcast interview](https://www.mattturck.com/podcast/everything-gets-rebuilt-the-new-ai-agent-stack-harrison-chase-langchain), “I do think that memory defines an agent.” I agree. Memory is one of an agent's core capabilities. It greatly shapes the agent's ability to make independent judgments and decisions on long-running tasks, and it will only become more important as personal agents become widespread.

The concepts in agent memory are scattered. Context, RAG, vector databases, the four types of memory, Mem0, and knowledge graphs come up often, but their relationships rarely get explained clearly. This book follows a common thread through these concepts, methods, and technologies to bring them into one framework.

<p align="center"><img src="assets/en/p1-01.jpg" width="620" alt="Agent memory: familiar yet strange"></p>

## Full Table of Contents

<p align="center"><img src="docs/images/en/toc.png" width="720" alt="Full table of contents"></p>

<p align="center"><sub>In the online edition, use the sidebar to jump to any chapter. The PDF's table of contents and bookmarks also link to the chapters. <a href="#quick-links">Quick Links</a> below opens any chapter directly.</sub></p>

## Why I wrote this?

I started studying and organizing papers and tools on agent memory because a project required it. As the AI agent era took off, I came to appreciate more and more how important memory is, so I went back over what I had learned, reorganized it, and wrote two long articles for the LINUX DO forum. I hadn't expected so many forum members to appreciate and enjoy them, and the discussions in the original threads also gave me ideas for much of Part II. Later, friends kept asking whether there was a PDF version. Inspired by Bojie Li's open-source textbook, I thought I might as well turn the articles into a short, open-source technical book. I combined and reorganized the two parts, then designed and added the companion labs, making up for the original articles' lack of hands-on practice. That's how this book came together.

This book is about how agents remember what they should and forget what they should. The time I spent writing the articles and this book has become a memory I cherish. If the book helps you understand a concept you've long found confusing, or gives you a bit more inspiration and saves you a few detours when designing your own agent memory system, it will have served its purpose.

## What the Book Covers

The book has two parts. Part I starts with cognitive science and asks what memory is for an agent. Part II turns to engineering and asks how to build a memory system. Each part stands on its own and connects to the other.

### Part I. Cognitive Science and Theoretical Foundations

Agent memory draws on two traditions. The first is cognitive psychology. Generative Agents built the first complete agent memory architecture, and CoALA systematically introduced the distinction between working memory, episodic memory, semantic memory, and procedural memory to LLM agents. The second is operating systems. LangChain made memory an agent component, and MemGPT drew on hierarchical memory management so its memory system could page information between context and external storage like a scheduler.

Part I follows the cognitive science thread. It explains the role of each type of memory and how the four relate, describes how long-term memory, working memory, and context work together, and introduces three common context engineering techniques: reduction, offloading, and isolation.

<table>
  <tr>
    <td width="50%" align="center"><img src="assets/en/p1-06.jpg" alt="The two origins of agent memory"><br><sub>The two origins of agent memory</sub></td>
    <td width="50%" align="center"><img src="assets/en/p1-11.jpg" alt="Long-term memory, working memory, and context"><br><sub>Long-term memory, working memory, and context</sub></td>
  </tr>
</table>

### Part II. Engineering Practice and System Design

Part II centers on a general framework that breaks any memory system into four components. The **Memory Writer** decides what to remember. **Storage & Index** determines how to store it. The **Memory Manager** handles updates and forgetting. The **Memory Retriever** retrieves memories when needed.

<p align="center"><img src="assets/en/p2-08.jpg" width="680" alt="The four core components of a memory system"></p>

Memory moves between these components along three data flows. The **input flow** writes new interactions to memory, the **maintenance flow** continually organizes memories in the background, and the **output flow** returns relevant memories to context.

<p align="center"><img src="assets/en/p2-09.jpg" width="680" alt="The three data flows of memory"></p>

Using this framework, Part II explains how RAG relates to agent memory and discusses how and where to inject memories into context. It then examines the memory designs and trade-offs of MemGPT / Letta, Mem0, Zep, Claude Code, Hermes Agent, and ChatGPT. It concludes by introducing widely used evaluation benchmarks and summarizing principles for designing a memory system.

<p align="center"><img src="assets/en/p2-16.jpg" width="620" alt="The main approaches to agent memory systems"></p>

## What You'll Learn

- 🧭 **A map of the field.** Trace agent memory from its roots in cognitive psychology and operating systems, and see what milestones such as Generative Agents, CoALA, and MemGPT contributed.
- 🧠 **The four types of memory.** Understand the roles of working memory, episodic memory, semantic memory, and procedural memory, and how episodic experiences are consolidated into semantic knowledge.
- 🪟 **The boundary between memory and context.** Understand why context is not memory that is “retained,” but background information assembled afresh and given to the model on each turn. Learn three ways to manage context—reduction, offloading, and isolation—and see where RAG and memory overlap and differ.
- 🏗️ **A general framework for analysis.** Use four components and three data flows to see which technologies a memory system uses and why it was designed that way.
- 🔍 **How the major approaches compare.** Learn how representative systems based on operating systems, memory middleware, knowledge graphs, and file systems make different trade-offs in writing, storing, managing, and retrieving memories.
- 🛠️ **How to evaluate and design memory systems.** Get to know benchmarks such as LoCoMo, LongMemEval, and MemoryAgentBench, decide when a memory system is needed, and apply design principles component by component.

## Hands-on Labs and Study Guides

The book has five [companion labs](labs/README.en.md), each tied to chapters in the book. They require Python 3.10 or later and use only the standard library. An LLM handles memory extraction, conflict detection, consolidation, relevance scoring, and answer generation. With no model configured, the program demonstrates the lab by replaying recorded model responses from the repository. Enter the endpoint, API key, and model name for an OpenAI-compatible API in `labs/.env` to run with live model calls. See the [lab overview](labs/README.en.md) for configuration, the number of model calls, and each lab's acceptance criteria.

| Lab | Chapters | What it covers |
| --- | --- | --- |
| [01 Context Reduction, Offloading, and Isolation](labs/01-context/README.en.md) | Chapter 2 | Use one 19-step execution trace to compare context length under five context management approaches and see whether the final step can reproduce the error from step 1 verbatim |
| [02 Build a Memory System from Scratch](labs/02-memory-system/README.en.md) | Chapters 3, 4, and 6 | Four components and three data flows: filtering and extraction, comparison and updates, invalidation and consolidation, deletion, retrieval by scope, abstention, and cache hits across three injection positions |
| [03 Time-Aware Facts](labs/03-temporal/README.en.md) | Chapter 7 | Track valid time and record (transaction) time on two timelines, mark old facts as invalidated without deleting them, and compare the results with an overwrite store |
| [04 File-Based Memory](labs/04-file-memory/README.en.md) | Chapters 6 and 7 | Memory tools with character limits, consolidation within the same turn when capacity is reached, session snapshots, and keeping the index always loaded with details on demand |
| [05 A Small Evaluation of a Memory System](labs/05-eval/README.en.md) | Chapter 8 | Evaluate context sufficiency and answer correctness separately across 12 questions and four approaches |

Use the [study guides](guide/README.en.md) as a reference while reading or to review afterward. They include a [quick reference for six memory systems](guide/systems.en.md), [what kind of memory your agent needs](guide/choosing.en.md), a [glossary](guide/glossary.en.md), and a [path for further reading](guide/reading-path.en.md).

## Quick Links

<p align="center">
  <a href="pdf/How-Does-AI-Remember.pdf"><img src="docs/images/en/cover.png" width="300" alt="Preview the PDF"></a>
  <br>
  <a href="pdf/How-Does-AI-Remember.pdf"><b>📄 Preview the PDF</b></a>
</p>

<details>
<summary>Show all chapters (click a title to open it in the online edition)</summary>

- **[Part I: Cognitive Science and Theoretical Foundations](https://makiloop.github.io/hello-agent-memory/en/part1/)**
  - **[Chapter 1: What Is Agent Memory?](https://makiloop.github.io/hello-agent-memory/en/part1/c1)**
    - [1.1 The origins of agent memory](https://makiloop.github.io/hello-agent-memory/en/part1/c1#p1-c1-s1)
    - [1.2 Concepts related to agent memory](https://makiloop.github.io/hello-agent-memory/en/part1/c1#p1-c1-s2)
    - [1.3 Defining an agent memory system](https://makiloop.github.io/hello-agent-memory/en/part1/c1#p1-c1-s3)
  - **[Chapter 2: A Cognitive Science Taxonomy of Agent Memory](https://makiloop.github.io/hello-agent-memory/en/part1/c2)**
    - [2.1 The four types of agent memory](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s1)
    - [2.2 How the four types of agent memory relate](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s2)
    - [2.3 How agent memory relates to context](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s3)
    - [2.4 Context engineering and common management techniques](https://makiloop.github.io/hello-agent-memory/en/part1/c2#p1-c2-s4)
- **[Part II: Engineering Practice and System Design](https://makiloop.github.io/hello-agent-memory/en/part2/)**
  - **[Chapter 3: A General Engineering Architecture for Agent Memory Systems](https://makiloop.github.io/hello-agent-memory/en/part2/c3)**
    - [3.1 How a memory system integrates with an agent](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s1)
    - [3.2 The four core components of a memory system](https://makiloop.github.io/hello-agent-memory/en/part2/c3#p2-c1-s2)
  - **[Chapter 4: The Three Data Flows of Memory](https://makiloop.github.io/hello-agent-memory/en/part2/c4)**
    - [4.1 Input flow — writing memories](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s1)
    - [4.2 Maintenance flow — managing memories](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s2)
    - [4.3 Output flow — retrieving memories](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s3)
  - **[Chapter 5: RAG and Agent Memory](https://makiloop.github.io/hello-agent-memory/en/part2/c5)**
  - **[Chapter 6: Memory–Context Handoff](https://makiloop.github.io/hello-agent-memory/en/part2/c6)**
    - [6.1 Where to inject memory into context](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s1)
    - [6.2 How to inject memory into context](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s2)
    - [6.3 Reverse handoff — from context to memory](https://makiloop.github.io/hello-agent-memory/en/part2/c6#p2-c4-s3)
  - **[Chapter 7: How Representative Memory Systems Work](https://makiloop.github.io/hello-agent-memory/en/part2/c7)**
    - [7.1 The operating system approach — MemGPT / Letta](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s1)
    - [7.2 The memory middleware approach — Mem0](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s2)
    - [7.3 The knowledge graph approach — Zep (Graphiti)](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s3)
    - [7.4 The file system approach — Claude Code](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s4)
    - [7.5 The file system approach — Hermes Agent](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s5)
    - [7.6 ChatGPT Dreaming](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s6)
  - **[Chapter 8: How to Evaluate a Memory System](https://makiloop.github.io/hello-agent-memory/en/part2/c8)**
  - **[Chapter 9: How to Design a Good Memory System](https://makiloop.github.io/hello-agent-memory/en/part2/c9)**
    - [9.1 Do you need a memory system?](https://makiloop.github.io/hello-agent-memory/en/part2/c9#p2-c7-s1)
    - [9.2 Why make the memory system a black box?](https://makiloop.github.io/hello-agent-memory/en/part2/c9#p2-c7-s2)
    - [9.3 Design principles for each component](https://makiloop.github.io/hello-agent-memory/en/part2/c9#p2-c7-s3)

</details>

## How to Read the Book

The two parts are relatively independent. You can read them in order or start with Part II. Part I focuses on concepts and theory and requires almost no programming background. Part II focuses on implementation and system design and is better suited to readers already building agents.

The book's cross-references are clickable in the downloaded PDF and the online edition. GitHub's PDF preview disables them.

## Origins and Acknowledgments

I put this book together from two articles I published on LINUX DO ([Part I](https://linux.do/t/topic/3236449), [Part II](https://linux.do/t/topic/3312539)). The discussions in the original threads gave me ideas for much of the book. Bojie Li's open-source textbook [*AI Agents in Depth*](https://github.com/bojieli/ai-agent-book) (《深入理解 AI Agent：设计原理与工程实践》) inspired me to turn the articles into an open-source technical book and informed how I designed and organized the companion labs.

I thank the LINUX DO community and everyone who joined the discussions, as well as Bojie Li and the authors of CoALA, Generative Agents, MemGPT, Mem0, Zep, and related work. I'm also grateful to Letta, LangChain, Anthropic, and OpenAI for sharing their documentation and engineering practices.

## Contributing and Feedback

I'll continue to update the book. If you find an error or would like to add an analysis of a memory system, please open an [issue](https://github.com/MakiLoop/hello-agent-memory/issues/new/choose) or submit a pull request. See [CONTRIBUTING.en.md](CONTRIBUTING.en.md) for how to contribute. If the book helps you, you're welcome to give it a star.

## License

The text and illustrations are licensed under [CC BY-NC-SA 4.0](LICENSE). You are welcome to redistribute, translate, and adapt them for noncommercial use with attribution. Please share adaptations under the same license. The code is licensed under [MIT](LICENSE-CODE). Copyright for the 4 screenshots in the book belongs to the original websites and applications.
