> Note: This part largely stands on its own; you can read it even if you have not read Part I. Part I is more theoretical: it aims to clear away obstacles to understanding agent memory systems and build a framework for them (if you are interested, see [Part I](#part-1)).

# Introduction
In [Part I](#part-1), we laid out the theory of agent memory from **the perspective of cognitive science**. The working memory, episodic memory, semantic memory, and procedural memory found in so many agent textbooks and guides are classified by **the function memory serves** in an agent system; and the **context compression** (summarization) and **context offloading and isolation** (a main agent and its sub-agents) we meet every day in various harnesses are, at heart, ways of managing short-term working memory.

In this part, we turn to the engineering practice of agent memory. We will grasp the general components of an agent memory system and how to build one, use that to take apart several representative memory systems, and discuss how to design a good memory system for our own agents.

# 3. A General Engineering Architecture for Agent Memory Systems
When I was preparing this part, my first idea was to introduce the typical systems one by one. But I soon found that if the article simply walked through each system’s implementation like an assembly line, it would easily sink into a pile of product-specific concepts, and you would come away knowing the surface but not the substance.

So we should first build a general engineering framework, then use it to take apart how each system is implemented.

![Framework first, then the systems](../../assets/en/p2-01.jpg)

## 3.1 How a memory system integrates with an agent
Seen from the top, every agent system runs on the source of all agents: the agent loop. In each iteration of the loop, the foundation model can see only what is in its context window: each turn’s working memory has to be placed in the agent’s context, directly or after processing, before the model can use it.

In psychology, the American Psychological Association (APA) Dictionary of Psychology defines memory as:

> *the ability to retain information or a representation of past experience, …*
>
> —— [APA Dictionary of Psychology](https://dictionary.apa.org/memory)

The psychology textbook from OpenStax (**a well-known, peer-reviewed open education initiative at Rice University**) goes straight to a computer analogy and describes memory as:

> *Memory is the set of processes used to encode, store, and retrieve information over different periods of time.*
>
> —— [OpenStax, *Psychology 2e*, 8.1 How Memory Functions](https://openstax.org/books/psychology-2e/pages/8-1-how-memory-functions)

So we find that, because large models are themselves stateless and each turn’s context is assembled from scratch and handed to the LLM anew, context is in a sense not memory that has been “retained.” It is more like a background briefing: it tells the agent who it is, what its current task is, and what happened in the past. Real long-term memory is usually kept in a fairly independent module outside the context, with fairly complex processing inside it. In short, this module outside the context, together with the logic for reading and writing it, is the memory system this part is about.

![The memory system lives outside the context](../../assets/en/p2-02.jpg)

> Note: As mentioned above, the memory systems in this part mainly mean long-term memory kept across sessions. Techniques for managing the context itself, and how memory relates to context, were covered in [Part I](#p1-c2-s3); below, only the chapter on [“memory–context handoff”](#p2-c4) discusses the boundary between the two.

In agent development practice, the long-term memory module usually takes one of two forms:

+ An external memory layer service, such as Mem0, Zep, or Letta: the agent connects through an SDK, an API, or MCP, and writing, retrieving, and organizing memory all happen inside the service

+ Memory built into the agent, such as the memory files of Claude Code or Hermes Agent: the memory logic is written directly into the agent’s own runtime framework

![Two forms of the memory module](../../assets/en/p2-03.jpg)

The first thing worth understanding is that, whatever its form, a memory system should be a black box to the agent and expose only a few basic write and read operations. That is indeed how it is done in practice, for example:

**[Mem0 docs](https://docs.mem0.ai/platform/quickstart)**: Mem0 provides two basic operations, `add()` and `search()`, for writing and reading (plus `update()` and `delete()` for modifying and deleting), and uses user_id, agent_id, and run_id to mark whom a memory belongs to.

![Mem0’s basic operations (Source: Mem0 docs)](../../assets/p2-04.jpg)

**[LangGraph docs](https://docs.langchain.com/oss/python/langgraph/stores)**: LangGraph’s Store provides basic operations such as put, search, get, and delete, and uses namespaces to divide scope.

![Basic operations of the LangGraph Store (Source: LangChain docs)](../../assets/p2-05.jpg)

**[Claude docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool)**: The Claude API goes a step further and turns memory into a set of file operations (the ones we know well from operating systems courses: viewing, creating, replacing text in, inserting text into, deleting, and renaming files).

![File commands of Claude’s memory tool (Source: Claude docs)](../../assets/en/p2-06.jpg)

To sum up, what a memory system offers an agent comes down to three kinds of operations, namely write, retrieve, and modify or delete, plus a set of identifiers that mark scope. [Chapter 9, “How to Design a Good Memory System”](#p2-c7) explains in detail why an agent’s memory system should be designed as an independent black box. In brief:

+ From a software engineering standpoint, to **separate interface from implementation**: the underlying technology can be swapped out without affecting the agent itself

+ From the nature of agents, to **keep the model’s attention from being spread too thin**: the model does not need to understand the memory system’s internal structure, which saves its limited attention and context

This also shows a core trait of agent memory systems: **there is a great deal of room in how the underlying technology is implemented, but relatively little room in the basic functions offered to the outside**.

## 3.2 The four core components of a memory system
When it comes to memory systems, many technical articles and LLM answers list technical components, trying to show readers what an agent memory system is made of. The Alibaba Cloud Developer Community, for example, writes:

> Long-term memory involves two core processes, record and retrieve, and needs the following core components: an LLM, an embedder, a vector store, a graph store, a reranker, and SQLite
>
> —— Alibaba Cloud Developer Community, [“AI Agent Memory Systems: Architecture and Practice from Short-Term to Long-Term”](https://developer.aliyun.com/article/1704117) (in Chinese; the original is a numbered list, and the description of each component is omitted here)

However, this way of dividing things describes one particular kind of implementation (Claude Code’s memory, for instance, is organized as markdown files, with no vectorization or vector database, and it can still do the related work), and exposing this much technical complexity makes the subject harder to understand and learn.

So that the framework applies to any memory system, let’s take a different angle and divide the components by function:

![The four core components of a memory system](../../assets/en/p2-08.jpg)

### 3.2.1 Memory Writer
The memory writer sits at the entrance of the memory system. It picks out the information worth keeping from raw interactions and refines it into memories.

+ Not every interaction is worth remembering. Information that can be looked up directly in the environment (code, documents, git history) does not need to be remembered again; what is really worth remembering is usually the user’s preferences, the corrections the user gives, and the pitfalls already run into.
+ How memories are refined depends on the overall design of the memory system (especially the storage form discussed below): raw interaction → original text / summary / atomic fact entries / entities and relations. The deeper the refinement, the leaner and easier to retrieve the memory becomes, but the more of its original context is lost.

### 3.2.2 Storage & Index
Storage & Index can be thought of as the warehouse where memories are kept. It makes no judgments of its own; it keeps memories in a suitable form and builds the paths for finding them again.

Take the two most typical forms as examples:

+ **Stored as vectors**: memories are first turned into vectors with an **embedding model**, stored in a **vector database** with a **vector index**, and later found again by **semantic similarity**. This is also the retrieval method **RAG** uses most often.

+ **Stored as md files**: memories are organized by directory and file name and found again through an index file (such as Claude Code’s `MEMORY.md`) or keyword search. But as memories pile up, how well they can be found depends more and more on the quality of the index.

### 3.2.3 Memory Manager
The memory manager is responsible for the whole life cycle of a memory after it is stored. By updating, deleting, or consolidating memories according to specific rules, it keeps memory accurate, lean, and under control.

The specific ways of managing memory correspond to [“Maintenance flow — managing memories” in the next chapter](#p2-c2-s2).

Besides managing the memories themselves, the memory manager also governs the memory system as a whole: for example, it decides whether users may view, modify, or delete the system’s memories, and whether the system keeps an operation log for tracing and rollback.

### 3.2.4 Memory Retriever
The memory retriever sits at the exit of the memory system. It turns the current need into a query, then recalls, filters, and ranks the most relevant memories from Storage & Index.

The specific ways of retrieving memory correspond to [“Output flow — retrieving memories” in the next chapter](#p2-c2-s3).

# 4. The Three Data Flows of Memory
The four components in the previous chapter describe the static division of labor in a memory system. How memory data actually moves through the system can be summarized as three flows: the input flow writes memories, the maintenance flow manages them in the background, and the output flow retrieves them. The data moves as follows:

![The three data flows of memory](../../assets/en/p2-09.jpg)

## 4.1 Input flow — writing memories
### 4.1.1 Trigger

+ **Synchronous writes**: memory is written while the conversation is going on and can be used as soon as it is written, but responses get slower (like the hot path in LangGraph)

+ **Asynchronous writes**: after the turn ends, a separate background service takes care of writing memory; the memory is available only once that write finishes, but response speed is unaffected

In practice, many memory layers use the latter by default. Mem0’s write API, for example, is asynchronous: a call first returns a queued status.

### 4.1.2 Filter
Decide whether a piece of information is worth turning into memory, usually through an LLM’s reasoning and judgment at the semantic level.

### 4.1.3 Extract
Depending on the storage and indexing method, refine raw information into structured memory (by function, the refined memories can correspond to the episodic, semantic, and procedural memory described in detail in [Part I](#p1-c2-s1)).

### 4.1.4 Reconcile
Compare the new information with existing memories and, depending on whether they conflict or duplicate each other, decide on a write strategy: add, modify, or delete.

### 4.1.5 Store
Update storage according to the write strategy, build the index, and attach metadata (basic information such as scope, time, and source).

![Input flow: writing memories](../../assets/en/p2-10.jpg)

## 4.2 Maintenance flow — managing memories
Some work is not triggered by any particular conversation but carried out periodically by the memory manager in the background. Here we treat it separately as the maintenance flow of memory. Common kinds of maintenance:

+ Organize: tidy up memory periodically, keeping the total amount of memories and indexes under control and keeping them clearly organized

+ Merge: similar episodic memories can be merged and distilled into more reliable rules (this is exactly what we mentioned in [Part I](#p1-c2-s1-t3): “episodic memories can be distilled into semantic memory”)
+ Invalidate: memories that have been dealt with or have expired should be detected periodically and marked invalid; invalidated memories are filtered out by default at retrieval time (they are not deleted outright, which keeps them traceable and guards against wrong judgments)
+ Forget: a more advanced strategy. Memories that have gone unused for a long time can have their priority decay with time or lack of use, until they are deleted

![Maintenance flow: managing memories](../../assets/en/p2-11.jpg)

## 4.3 Output flow — retrieving memories
### 4.3.1 Trigger

+ **Preloaded retrieval**: memories are loaded only at the start of a session (often into the system prompt, which then stays unchanged; memories written in the middle of the session show up at the end of the context as results returned by the memory tool);

+ **Middleware-based retrieval**: before each turn, the memory framework automatically retrieves memories based on the user’s input and injects them into the context
+ **Tool-based retrieval**: retrieval is exposed to the LLM as a tool, and the LLM decides for itself whether to call it

### 4.3.2 Build query
Turn this turn’s user input into a query, directly or after preprocessing, and hand it to retrieval.

### 4.3.3 Retrieve
First filter by scope, so that memories from other scopes do not interfere (unless there is a special requirement, memories must not be retrieved across scopes, even relevant and helpful ones).

Then, according to the storage and indexing strategy, find **candidate memories** by vector similarity, keywords, or graph relations, and hand them over for ranking and filtering.

### 4.3.4 Rank & filter
+ Ranking strategy: rank candidate memories by relevance, recency, importance, and so on
+ Filtering strategy: use Top-K, a similarity threshold, or other filters to choose from the candidates the part that should be injected into the context

> Remember the first representative, complete agent memory architecture we mentioned in [Part I](#p1-c1-s1)? Stanford’s [Generative Agents](https://arxiv.org/abs/2304.03442) was the first to rank and filter memories: it scores each memory on recency, importance, and relevance, normalizes the scores, and adds them up to rank the memories.

### 4.3.5 Inject into context
Finally, the memories that made it through retrieval, ranking, and filtering are sent into the agent’s context and become environmental information the model can observe in this turn. Where in the context they go, and how much goes in, is the subject of [Chapter 6, “Memory–Context Handoff”](#p2-c4).

![Output flow: retrieving memories](../../assets/en/p2-12.jpg)

::: lab 2 Build a Memory System from Scratch
This lab uses memlab, a minimal memory system, to implement the four components from Chapter 3 and the three data flows from this chapter. The scenario is four sessions and five questions between a developer and a coding assistant. The output lists, turn by turn, the results of filtering, extraction, reconciliation, and storage; invalidation and consolidation during background maintenance; and scope filtering, relevance scoring, and threshold filtering at retrieval time. Finally, it uses real requests to compare prefix cache hits for the three injection positions discussed in Chapter 6.

Run `python labs/02-memory-system/run.py --lang en`; see the [lab guide](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/02-memory-system/README.en.md) for details.
:::

# 5. RAG and Agent Memory
In [Part I](#p1-c1-s2), we left a question open: what exactly is the relationship between RAG and agent memory?

Now we can answer it clearly. Looking at the three data flows of memory we defined in [the previous chapter](#p2-c2), the difference is obvious: RAG has only the output flow. Its knowledge base can be built offline in advance, and in a RAG system the agent only reads knowledge out.

![RAG and agent memory](../../assets/en/p2-13.jpg)

Of course, as technologies develop and merge and memory systems flourish, the two are not completely separate; a memory system’s retriever is often a full-fledged RAG pipeline in its own right. We can see it the way Part I summarized it: RAG can sit alongside agent memory and overlap with it, or it can exist merely as one of its components.

# 6. Memory–Context Handoff
In [Section 4.3, “Output flow — retrieving memories”](#p2-c2-s3), we mentioned that the trigger of the output flow is **where the handoff from memory to context begins**. It comes in three main kinds: preloaded retrieval at the start of a session, middleware-based retrieval triggered automatically every turn, and tool-based retrieval called by the model when it needs it.

This chapter looks at the handoff between memory and context itself:

## 6.1 Where to inject memory into context
In practice, different systems inject memory at different places in the context.

+ To **preserve the prefix cache**, Hermes puts a snapshot of memory into the system prompt at the start of a session, and the system prompt then stays unchanged for the rest of the session. New memories written mid-session are saved to disk immediately, and the model can see the latest content through the memory tool’s return values, but they enter the system prompt only in the next session

+ Zep’s [docs](https://help.getzep.com/v4/retrieving-context), noting that **memory may carry content from users or third parties**, explicitly advise against putting it in the system prompt. Instead, it goes after the conversation history and before the latest user message, and the memory block should be replaced every turn

+ Claude Code’s `CLAUDE.md` is placed after the system prompt as a user message, and the [official docs](https://code.claude.com/docs/en/memory) acknowledge that, as a result, it is not guaranteed to be followed strictly

![Where three systems inject memory](../../assets/en/p2-14.jpg)

The fairly mainstream view in the industry today is that putting the selected memories into the system prompt is the simplest and most stable option, and also the best for KV cache hits ([the Manus team](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus) even calls the KV cache hit rate the single most important metric for an agent in production). The catch is that memories in the system prompt bring prefix cache benefits only if they stay unchanged within the session. If every turn’s retrieved memories are written into the system prompt, the cache is invalidated every turn instead.

So where memory goes in the context should be weighed against real business needs:

+ First, **caching**: memories that stay fixed during a session go earlier, and memories that change every turn go later (memories from tool-based retrieval are naturally appended to the end of the context as tool results);
+ Second, **authority**: the closer something is to the system prompt, the more the model treats it as an instruction to follow, so memories containing external content are better placed in ordinary messages as reference data

![Where to inject memory into context, and the trade-offs](../../assets/en/p2-15.jpg)

## 6.2 How to inject memory into context
Context is a scarce resource, so it needs a budget and a cap. A common approach is to keep an index loaded and read details on demand: Claude Code, for example, loads only the first 200 lines (or 25KB) of its memory index at the start of a session and reads specific memory files only when they are needed.

## 6.3 Reverse handoff — from context to memory
It is worth pointing out that the handoff between context and memory is not just about injecting memory into context. When the context is nearly full, important information in it is usually saved to memory first, and only then is the context compressed.

+ When context usage passes a threshold, MemGPT inserts a “memory pressure” warning so that the model saves important content first; when the limit is reached, the context is compressed
+ Before clearing old tool results, the Claude API’s [context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) also reminds the model to write key information to memory files first

This is really the [context offloading covered in Part I](#p1-c2-s4-t2); the only difference is that the content is offloaded into the agent’s long-term memory system.

# 7. How Representative Memory Systems Work
With the general framework from [Chapter 3](#p2-c1), we can take apart each memory system in an organized way. The industry often groups the representative memory systems into a few routes:

+ The operating system approach (Letta, MemGPT, and others)
+ The memory middleware approach (Mem0 and others)
+ The knowledge graph approach (Zep and others)
+ The file system approach, which is increasingly popular in coding agents (Claude Code and others)

> So many approaches. Writing this late at night is making me hungry (just kidding)

![The main approaches to agent memory systems](../../assets/en/p2-16.jpg)

For each approach below, we first explain the core idea of its implementation, then organize its representative systems by [the functional components from Chapter 3](#p2-c1-s2).

## 7.1 The operating system approach — MemGPT / Letta
The defining trait of the operating system approach is that it carries the operating system’s idea of virtual memory into the agent and lets the model decide for itself when to page information in and out of the context. This is what Part I described as “letting the model act as its own paging scheduler.”

[MemGPT](https://arxiv.org/abs/2310.08560), published in 2023, started this approach and later evolved into the open-source framework [Letta](https://docs.letta.com/):

![MemGPT / Letta overview](../../assets/en/p2-17.jpg)

### 7.1.1 MemGPT: writing, storage, and indexing
MemGPT splits memory into two tiers:

+ **Main memory**: the main context, which is the part the model can see directly, including system instructions, a readable and writable working context, and a first-in, first-out message queue
+ **Disk storage**: the external context, which is further divided into:
    - Recall Storage: the full original conversation, saved automatically by the system
    - Archival Storage: a read-write database that can hold text of any length, where the model saves long-term knowledge on its own initiative or where documents are imported in advance

### 7.1.2 MemGPT: memory management
As mentioned in [Chapter 6, “Memory–Context Handoff”](#p2-c4), when the context approaches its limit, MemGPT inserts a memory pressure warning, and the model saves important content to Archival Storage on its own initiative; once the context is actually full, the system evicts some old messages and folds them into a recursive summary. Letta later added a [sleep-time agent](https://docs.letta.com/configuration/memory) that organizes memory in the background.

![MemGPT’s two tiers of memory](../../assets/en/p2-18.jpg)

### 7.1.3 MemGPT: memory retrieval
Retrieval, too, is done by the model calling functions to search Recall Storage and Archival Storage, and the results are paged back into the context.

---

In terms of our functional components, this approach can be summarized roughly as follows:

| Agent memory system | MemGPT / Letta |
| :--- | :--- |
| Memory Writer | The model writes by calling tools |
| Storage & Index | The two-tier storage architecture above |
| Memory Retriever | The model retrieves by calling tools |
| Memory Manager | The model edits memory itself; a background sleep-time agent was added later |

Its limitation, however, is that memory management uses up the LLM’s reasoning steps, and the memory system’s performance depends heavily on the LLM’s own ability.

## 7.2 The memory middleware approach — Mem0
The defining trait of the memory middleware approach is that it turns memory into an independent middleware service: writing and management are handled by dedicated pipelines, and the model only makes judgments rather than carrying out the work.

[Mem0](https://docs.mem0.ai/) represents this approach and is available both as open source and as a hosted platform.

![Mem0 overview](../../assets/en/p2-19.jpg)

### 7.2.1 Mem0: writing, storage, and indexing
Mem0 works in two main phases.

**First comes the extraction phase**: candidate facts are distilled from new conversations and then go into the update phase handled by the manager below; the final memories are stored in a vector store.

Mem0’s graph variant, Mem0g, stores entities as nodes and relations as edges in a graph database.

### 7.2.2 Mem0: memory management
**The update phase**: each candidate fact is compared with existing memories, and the LLM chooses one of four operations:

+ ADD: no semantically equivalent memory exists yet, so add a new one
+ UPDATE: supplement an existing memory with new details
+ DELETE: the old memory has been overturned by new information, so delete it
+ NOOP: no change is needed

![Mem0’s extraction and update](../../assets/en/p2-20.jpg)

### 7.2.3 Mem0: memory retrieval
Fairly standard: semantic search plus scope filtering, optional reranking, and a configurable number of results and similarity threshold.

---

| Agent memory system | Mem0 |
| :--- | :--- |
| Memory Writer | The LLM extracts atomic facts |
| Storage & Index | A vector store, with scope identifiers such as user_id |
| Memory Retriever | Semantic search + filtering + optional reranking |
| Memory Manager | The LLM chooses among add, update, delete, and no-op |

## 7.3 The knowledge graph approach — Zep (Graphiti)
The defining trait of the knowledge graph approach is that it organizes memory as a graph of entities and relations, so the connections between memories are stored explicitly rather than as isolated pieces of text.

[Zep](https://www.getzep.com/) is a memory layer service for agents, and its core engine, [Graphiti](https://github.com/getzep/graphiti), is open source.

![Zep overview](../../assets/en/p2-21.jpg)

### 7.3.1 Zep: writing, storage, and indexing
An LLM extracts entities and relations from raw conversations and organizes memory into a temporal knowledge graph. The original messages are also kept in the graph as episodes, so every fact can be traced back to the conversation it came from. Every relation in the graph carries time information on two timelines:

+ **Valid time**: when the fact became true in the real world, and when it stopped being true
+ **Record time**: when the system learned of it, and when the system judged it to be invalid

### 7.3.2 Zep: memory management
When a new fact contradicts an old one, Zep does not delete the old relation. Instead, it sets the old relation’s invalidation time to the time the new relation became valid, and it trusts the newer information.

![Zep: old relations are invalidated, not deleted](../../assets/en/p2-22.jpg)

### 7.3.3 Zep: memory retrieval
As you would expect, Zep retrieves memory through graph search: it recalls candidates through semantic similarity, keywords (BM25), and breadth-first search over the graph at the same time, reranks them, and then assembles the relevant facts, together with their validity intervals, into a block of text for the context.

| Agent memory system | Zep / Graphiti |
| :--- | :--- |
| Memory Writer | The LLM extracts entities and relations |
| Storage & Index | A temporal knowledge graph with two timelines |
| Memory Retriever | Graph search that returns an assembled context block |
| Memory Manager | On conflict, marks the old relation invalid instead of deleting it, keeping the history |

::: lab 3 Time-Aware Facts
Following Zep’s approach, this lab records two timelines for each fact: the time it held in reality and the time it was recorded. When a new fact contradicts an old one, the old one is marked invalid rather than deleted, so queries can ask separately “what was true in reality on a given day” and “what the system believed at the time.” The control group is an overwrite store that keeps only the latest value; in the recorded run, it got all three questions about the past wrong.

Run `python labs/03-temporal/run.py --lang en`; see the [lab guide](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/03-temporal/README.en.md) for details.
:::

## 7.4 The file system approach — Claude Code
The defining trait of the file system approach is that it builds the memory system out of md files and the structure of the file system, which both people and agents can open, read, and write directly.

After the intricate systems above, look back at the coding agent many of us use every day, [Claude Code](https://code.claude.com/docs/en/memory) (cc below), and the personal agent [Hermes Agent](https://hermes-agent.nousresearch.com/docs/user-guide/features/memory) (Hermes below), and you may be surprised to find that these companies chose a remarkably plain design: file-based memory.

The implementation is so simple that it even fits the everyday habits of ordinary working people. So how well does such a plain design perform? The Letta team ran [an experiment](https://www.letta.com/blog/benchmarking-ai-agent-memory): they put the conversation history from LoCoMo, a long-conversation memory benchmark (briefly introduced in [Chapter 8](#p2-c6)), directly into files and gave the agent only basic tools such as searching and opening files. With GPT-4o mini, it scored 74.0%, even higher than the 68.5% reported for the best graph variant in the [Mem0 paper](https://arxiv.org/abs/2504.19413). So in the right setting, a plain design can also perform well.

![Claude Code overview](../../assets/en/p2-23.jpg)

### 7.4.1 Claude Code: writing, storage, and indexing
cc has two main sets of memory:

+ `CLAUDE.md` (now natively compatible with `AGENTS.md`, ha): holds rules such as coding conventions, workflows, and project architecture. By [the taxonomy in Part I](#p1-c2-s1), it mainly serves as procedural and semantic memory
+ Auto memory: cc writes important information such as project background and user preferences on its own, stored by default under `~/.claude/projects/<project>/memory/`. `MEMORY.md` is an index, and each specific memory is saved as its own topic file. Memory directories are divided by git repository, so the directory itself serves as the scope

### 7.4.2 Claude Code: memory management
cc modifies and deletes memory files on its own during a session, and users can view and edit them at any time with `/memory`.

### 7.4.3 Claude Code: memory retrieval
Index always loaded, details on demand: at the start of a session, only the first 200 lines (or 25KB) of `MEMORY.md` are loaded, and specific memory files are read when they are needed.

| Agent memory system | Claude Code |
| :--- | :--- |
| Memory Writer | Rules written by people + memory notes written by the model |
| Storage & Index | Markdown files + an index |
| Memory Retriever | The index stays in context; memory files are read on demand |
| Memory Manager | The model edits and deletes on its own + user review |

## 7.5 The file system approach — Hermes Agent

![Hermes Agent overview](../../assets/en/p2-24.jpg)

### 7.5.1 Hermes Agent: writing, storage, and indexing
Hermes’s memory system is small but complete. It has only two memory files, both of which the agent adds to, modifies, and deletes from on its own through a memory tool:

+ **`MEMORY.md`**: the agent’s own notes (capped at 2,200 characters)
+ **`USER.md`**: the agent’s overall picture of the user (capped at 1,375 characters)

Past sessions, meanwhile, are stored separately, not mixed into the memory files, and are searched on demand.

### 7.5.2 Hermes Agent: memory management
The capacity caps force the agent to make choices before it writes a new memory: once a file is full, the tool simply returns an error, and the agent must merge or delete old entries on the spot before it can write anything new. In effect, the **forgetting** part of memory management is built right into the design.

### 7.5.3 Hermes Agent: memory retrieval
The two files stay in the context as a snapshot: at the start of a session, the snapshot is frozen into the system prompt to preserve the prefix cache; past sessions are searched with `session_search` and injected into the context when needed.

| Agent memory system | Hermes Agent |
| :--- | :--- |
| Memory Writer | The model calls the memory tool on its own initiative |
| Storage & Index | Two capped memory files + a session store |
| Memory Retriever | The memory snapshot stays in context; past sessions are searched on demand |
| Memory Manager | Capacity caps push the model to make choices about memory |

::: lab 4 File-Based Memory
This lab implements file-based memory the way Hermes Agent and Claude Code do. The model reads and writes memory files through a tool with only three operations: add, modify, and delete. When a file is full, the tool returns an error, and the model merges or deletes old entries within the same turn; the memory snapshot taken at the start of a session stays unchanged during the session. In the Claude Code style, the index stays in the context and the model reads topic files on demand.

Run `python labs/04-file-memory/run.py --lang en`; see the [lab guide](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/04-file-memory/README.en.md) for details.
:::

![The file system approach: Claude Code and Hermes Agent](../../assets/en/p2-25.jpg)

What left the deepest impression on me in this approach, though, is a personal agent app called [Today ai](https://todayai.cn/) that came out a few months ago, because the way it organizes memory is so intuitive: the product puts memory right in front of the user as one of its core pages. That gives the user an effortless sense of control (and isn’t that reassuring sense of control exactly what a personal agent should offer?), and lets the user truly feel their personal agent growing along with their life. Take a look:

![Today ai’s memory page, in the app’s Chinese interface (Screenshot by the author)](../../assets/p2-26.jpg)

Personally, I found it quite fun to use. Unfortunately, personal agents still offer limited support for China’s domestic app ecosystem. If you have used it, feel free to share your experience in the comments on the original forum post.

## 7.6 ChatGPT Dreaming
With hundreds of millions of users, ChatGPT is where OpenAI has focused on the maintenance flow of memory data. Its memory management has gone through roughly three stages:

+ In April 2024, it officially launched [saved memories](https://openai.com/index/memory-and-new-controls-for-chatgpt/): users can ask it to remember and save something
+ In April 2025, it began drawing on past conversations beyond saved memories; this was the first version of Dreaming
+ In June 2026, it launched [Dreaming V3](https://openai.com/index/chatgpt-memory-dreaming), which uses a stronger architecture to organize memory automatically in the background from past conversations, and provides a memory summary page that users can view and edit

**For OpenAI (or “CloseAI,” as some people jokingly call it), we mainly discuss what can be gathered from its official descriptions about how memory is written, managed, and retrieved:**

![ChatGPT overview](../../assets/en/p2-27.jpg)

### 7.6.1 ChatGPT: memory writing
There are two write paths: saved memories written at the user’s request during a conversation, and memories synthesized in the background from past conversations. Memories are stored separately from chat history.

### 7.6.2 ChatGPT: memory management
Dreaming synthesizes large numbers of conversations in the background and keeps updating the state of memory.

Among the three goals OpenAI set for “good memory” is staying up to date over time. The official example: a user is planning a birthday party for next Saturday, but Sunday always comes, and by then the party is in the past.

Users can also view, add, and edit memories on the memory summary page. Note, though, that deleting a conversation does not automatically delete the memories generated from it; those have to be deleted separately.

### 7.6.3 ChatGPT: memory retrieval
As for retrieval, the official description says it does not search past conversations for every reply; it looks for relevant context only when that may help.

---

Honestly, though, in actual use, having the model draw on all past conversations is often not good for work: the model refers back to past experiences and mistakes almost obsessively, so on topics that call for creativity and brainstorming it keeps coming across as too rigid, and memory pollutes the model’s new ideas.

One reader’s comment under Part I’s original post put it very insightfully: global memory mixes old conversations into new ideas and tears down the partition that starting a new conversation was supposed to provide. The product’s response is also telling: temporary chats neither create nor update memories, you can choose not to use existing memories before you start, and the memory summary page lets users see what is remembered and correct it.

# 8. How to Evaluate a Memory System
We will not go deep here, but simply introduce a few representative memory benchmarks:

+ [LoCoMo](https://arxiv.org/abs/2402.17753) (2024): builds very long conversations averaging about 300 turns and up to 35 sessions, and tests whether information can be found again in them; it mainly tests the output flow
+ [LongMemEval](https://arxiv.org/abs/2410.10813) (ICLR 2025): 500 questions testing five abilities: **information extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention**. Of these:
    - knowledge updates mainly test the manager
    - abstention mainly tests whether the retriever admits it does not know when it finds nothing, instead of retrieving irrelevant memories and making up an answer
+ [MemoryAgentBench](https://arxiv.org/abs/2507.05257) (ICLR 2026): tests four abilities: **accurate retrieval, test-time learning, long-range understanding, and selective forgetting**

A final reminder: there are countless benchmarks, but testing it yourself comes first.

::: lab 5 A Small Evaluation of a Memory System
Following LongMemEval’s five ability categories, this lab poses 12 questions and compares four approaches: the full history, naive RAG, the memory system from Lab 2, and a control group that replaces the whole old memory on every update. It scores separately whether the right context was supplied and whether the answer was correct. In the recorded run, the control group lost details such as the “orange cat” when it replaced whole memories, and got five questions wrong; the memory system’s only lost point came from a memory that recorded the job change only “as of 2026-11-20”, so the model would not say whether guitar lessons or the new job came first. Both losses bear out what Chapter 3 says: the deeper the refinement, the easier memories are to retrieve, and the more of their original context is lost.

Run `python labs/05-eval/run.py --lang en`; see the [lab guide](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/05-eval/README.en.md) for details.
:::

# 9. How to Design a Good Memory System
In this final chapter, we distill what came before into a few design suggestions and explore together how to design an excellent agent memory system. I look forward to more views and ideas in the comments on the original post.

## 9.1 Do you need a memory system?
First, we need to ask ourselves a question: does our system really need an independent memory system?

More memory is not always better. Along with continuity, it brings costs: it can pollute new ideas, and it introduces new privacy and security risks. In the following cases, you may not need a separate memory system at all:

+ **The task can be finished within a single session**: with nothing to carry across sessions, doing the [context engineering from Part I](#p1-c2-s4) well (compression, offloading, isolation) is enough; in most cases, simply maintaining a project-level or even system-level prompt across sessions is entirely sufficient
+ **The information you need can be looked up directly in the environment**: for things already in the code repository, documents, or databases, it is better to let the agent look them up when needed. This is also why Claude Code has auto memory record only the project background that cannot be derived from the code

And even if you really do need a memory module, consider starting with the plainest file-based memory. The Letta experiment we cited in [Chapter 7](#p2-c5-s4) already shows that plain does not mean weak.

![Do you really need a memory system?](../../assets/en/p2-28.jpg)

## 9.2 Why make the memory system a black box?
As we mentioned in [the first chapter of this part](#p2-c1-s1), whatever its form, a memory system’s internal implementation should be a black box to the agent, exposing only basic write and read operations.

From a software engineering point of view, behind this is a classic idea: separating interface from implementation. Each module should hide its internal design decisions and interact with other modules through relatively stable interfaces, so that changes inside it affect other modules as little as possible. Agent memory is a textbook application of this idea: low coupling between the system and the agent, and high cohesion within the system, make every component of the agent system replaceable, extensible, and maintainable.

More specifically, given the nature of agents, an LLM’s attention, context capacity, and ability to choose tools are all limited; in its [article on context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), Anthropic compares this limitation to an “attention budget.” If we did not encapsulate the memory system and instead exposed its whole underlying implementation and all its complex operations to the agent, then besides finishing the user’s task, the LLM would also have to understand the memory system’s internal structure, choose the right tools, and correctly orchestrate the whole memory management process. That would inevitably scatter the LLM’s attention, add pointless context overhead and decision complexity, and raise the chance of tool call errors, dragging down the agent’s performance considerably.

Note, though, that a black box does not mean the model never touches memory: in the original MemGPT paper, editing and retrieving memory are entirely up to the model, and Claude Code likewise lets the model read and write its memory files itself. But what they expose to the model is only a handful of simple, familiar operations, not a whole complex process that the model has to understand and orchestrate.

So, to sum up, a more accurate statement of this principle is:

A memory system’s **external interface should be narrow and stable, and the operations it exposes to the model should be few and simple**.

## 9.3 Design principles for each component
Besides the overall principle of a **narrow, stable interface**, let’s follow [the order of the components in Chapter 3](#p2-c1-s2) and distill the practices worth borrowing from the systems above into a few design principles:

### 9.3.1 Memory Writer: quality over quantity, trusted sources only
+ **Remember only what cannot be found in the environment**: don’t remember what can be looked up directly in the code, documents, or git history; what is really worth remembering is the user’s preferences, their corrections, and the pitfalls already run into. The more cluttered memory becomes, the more easily the useful parts get buried
+ **Keep content from untrusted sources out of long-term memory**: once a sentence from a web page, an email, or a third-party document is saved as memory, it may be treated as fact, or even as an instruction, in every conversation afterwards. Zep’s docs specifically warn that memory may carry content from users or third parties and must not be given too high an instruction priority

### 9.3.2 Storage & Index
The three metadata fields, scope, time, and source, are the foundation for isolation, invalidation, and tracing later on:

+ Mem0 uses user_id, agent_id, and run_id to mark ownership
+ Zep lets every fact be traced back to its original conversation
+ Claude Code simply divides its directories by repository

Metadata is also the data to keep above all else; almost every principle below depends on it.

### 9.3.3 Memory Manager
+ **On conflict, trust the newer; mark the old invalid instead of deleting it**: you can have both an up-to-date view and the history (Zep)
+ **Move heavy work to the background**: decouple time-consuming work such as merging, consolidating, and organizing from the conversation so that it does not slow down responses (Letta’s sleep-time agent, ChatGPT’s Dreaming)
+ **Build in a capacity limit**: force the system to make choices so that memory does not keep piling up (Hermes)
+ **Make memory visible, editable, and deletable by users**: in the end, memory exists to serve the user (ChatGPT’s memory summary page, Claude Code’s /memory)

### 9.3.4 Memory Retriever
+ **Filter by scope first, then compute relevance**: memories from other users or other projects should not appear, however relevant they are
+ **Return nothing rather than something barely relevant**: set a similarity threshold, rely on the model’s ability to abstain, and choose a suitable model

### 9.3.5 Memory–context handoff
+ **Keep the index loaded, read details on demand**: context is a scarce resource, so keep only a lean index loaded at all times (Claude Code)
+ **Put what stays fixed for the session first and what changes every turn later**: to preserve the prefix cache (Hermes, Zep, Manus)
+ **Treat memories that contain external content as reference data**: put them in ordinary messages rather than in high-authority places such as the system prompt (Zep)
