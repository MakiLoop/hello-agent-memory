# Introduction
  Many people around me are somewhat confused about the concepts behind agent memory, and so was I when I first learned about agents from Li Bojie’s textbook:

+ When we use agents day to day, we keep running into context engineering techniques such as the context window and context compression, and agent textbooks always seem to hand us the four classic types of agent memory rather abruptly. So we naturally connect these concepts with agent memory.

+ Yet when the industry discusses agent memory systems, or when we read technical articles about them, the conversation seems to be more about storing and retrieving information in external memory systems. A dizzying array of terms shows up, such as RAG and external databases, along with engineering products such as Mem0. These certainly belong to agent memory too, but they are far harder to make sense of than the first group, which drapes agent memory in a veil that feels both familiar and strange.

![Agent memory: familiar yet strange](../../assets/en/p1-01.jpg)

In fact, both kinds of discussion fall within agent memory; they simply start from different perspectives:

+ **<u>The cognitive science perspective</u>** focuses on the cognitive functions that memory serves in an agent. Borrowing from the human memory system, it divides agent memory into different types and explores how they take part in reasoning and decision-making.
+ **The engineering perspective** focuses on how to implement these memory functions, especially how to use external storage, retrieval, and memory management mechanisms, within a limited context window, so that an agent can effectively retain and use past information.

The two perspectives are not mutually exclusive: the cognitive science perspective looks at what memory does, and the engineering perspective looks at how it is done. That is why this book is divided into **two parts**, one on cognitive theory and one on engineering practice, working step by step from theory to practice through the architecture and principles of agent memory.

# 1. What Is Agent Memory?

Whenever we enter a new concept or field, we usually start with a definition. But what makes agent memory complex is not its definition, which reads clearly enough; it is the tangle of ideas around it. So this chapter focuses on sorting out how agent memory is organized.

## 1.1 The origins of agent memory

When agent memory comes up today, we tend to treat it as a pair of words that naturally belong together. But let’s try something fun: stare at the two words until the concept slowly comes apart in your mind (much like a word that stops looking like a word once you have stared at it long enough). The point is to shake off our habits of thought and rekindle our curiosity. Now let’s dig into where the concept came from:

![Staring at a concept: making a familiar word strange again](../../assets/en/p1-02.jpg)

In fact, the concept of memory (strictly speaking, the theory of memory) did not originate in the LLM field:

+ In April 2023, Stanford published [Generative Agents](https://arxiv.org/abs/2304.03442), which proposed the memory stream (in essence, an append-only timestamped log, plus retrieval, plus periodic reflection). It was the first representative, complete agent memory architecture, but at that point agent memory had not yet become a systematic theory.

![Generative Agents: the first complete agent memory architecture](../../assets/en/p1-03.jpg)

+ In September 2023, [CoALA](https://arxiv.org/abs/2309.02427) drew on the memory taxonomy of cognitive psychology and of traditional cognitive architectures such as Soar, and systematically brought working memory, episodic memory, semantic memory, and procedural memory into the cognitive architecture of language agents. It has since become the theoretical cornerstone handed down by countless agent textbooks (such as [AI Agents in Depth](https://bojieli.github.io/ai-agent-book/)) and theory articles.

![CoALA: bringing cognitive psychology’s ideas about memory into LLM agents](../../assets/en/p1-04.jpg)

+ It is worth noting, however, that on another route, **the engineering route**, [LangChain](https://www.langchain.com/) turned memory into a pluggable module as early as 2022, which established and spread the idea in the engineering world that “memory is a component of an agent.” The following year, [MemGPT](https://arxiv.org/abs/2310.08560) explicitly borrowed the layered memory management of operating systems: by moving data between memory tiers, it lets an LLM use information beyond the capacity of its context window.

![The engineering route: LangChain makes memory a component of the agent](../../assets/en/p1-05.jpg)

So in the research community, the concept of agent memory was borrowed into the LLM field from cognitive psychology, which also reflects how people see agents as analogous to the architecture of the human mind.

> By the way, the phenomenon above, where staring at a concept makes it come apart, has a name in psychology: semantic satiation. What a coincidence 😆 😆

On the **engineering route**, by contrast, the metaphor for agent memory comes mostly from operating systems: an agent’s memory system resembles a scheduler that pages information in from external storage (the hard disk). We will come back to this when we look at concrete techniques in [Part II](#p2-c5-s1).

![The two origins of agent memory](../../assets/en/p1-06.jpg)

From this we can see that **agent memory seems to have had two sources from birth: its design draws inspiration from several fields, including cognitive science, traditional cognitive architectures, and computer systems**.

## 1.2 Concepts related to agent memory

Discussions of agent memory are confusing not only because the subject is complex in itself, but also, to a large extent, because the LLM agent field has so many concepts tied to the abstract idea of **memory** (some of which even overlap). A partial list:

+ **Parametric memory (foundation model weights)**

   Knowledge internalized in the model as neural network parameters. To some extent, this is the knowledge base the model stands on. Updating and modifying it belongs to pre-training and post-training research and lies beyond what the design of agent memory can touch, so it falls outside the memory systems discussed in this book.

+ **The cognitive science taxonomy of agent memory**

   (Important; [explained below](#p1-c2))

+ **Agent memory systems in engineering practice**

   (Explained in [Part II](#part-2))

+ **Context**

   All the tokens the model can see in a single inference, including the system prompt, conversation history, memory retrieval results, tool outputs, and so on ([explained below](#p1-c2-s3))

+ **External knowledge bases**

   External knowledge bases as agent memory entered mainstream research mainly through **retrieval-augmented generation (RAG)**. Early agent memory, however, often just dumped chat logs into a RAG index as well. So RAG can be either a technique that sits alongside agent memory and overlaps with it, or merely one component of it, which is another source of confusion. [Chapter 5](#p2-c3) briefly sorts this out.

We will not go deep into all of these concepts here. The book has two parts, each focusing on one aspect:

1. The cognitive science route: the four types of memory in agent memory, how they relate to context, and typical context engineering techniques in the narrow sense [an important theoretical foundation for understanding agent memory]
2. The industrial practice route: the core logic of influential memory architectures [an important practical foundation for building agent memory yourself]

## 1.3 Defining an agent memory system

Finally, we come to the definition. Although there is no widely accepted definition of an agent memory system, we can understand it through its **role** and its **function**. After all, a good definition is one people can actually understand:

+ One of the motivations behind memory systems is to address the context window limits of LLM agents built on the Transformer architecture.
+ A memory system lets an AI agent, much like a person, keep context coherent within a single conversation (short-term memory) while remembering user preferences, past interactions, and domain knowledge across sessions (long-term memory).

---
# 2. A Cognitive Science Taxonomy of Agent Memory

For an agent with an explicit external memory system, a typical run can be summarized as follows:

1. Receive the user’s request
2. **Load before reasoning (load and retrieve relevant information from long-term memory based on the request)**
3. **Inject into context (add the information retrieved from long-term memory to the current short-term memory, as context that helps the LLM reason)**
4. **The LLM reasons, decides, and acts based on the context**
5. **Update, forget, or write to long-term memory as needed**

![The basic workflow of agent memory](../../assets/en/p1-07.jpg)

The logic is clear enough. Next, we start from the four types of agent memory that are widely known on the cognitive science route, and learn the theoretical foundations of agent memory.

## 2.1 The four types of agent memory

### 2.1.1 Working memory

Working memory is the most straightforward and simplest kind of memory in an agent memory system. It holds the active state of the current task in the current session, so it is a kind of “short-term memory.”

Working memory usually lives directly in the conversation, and information from long-term memory is also retrieved into short-term working memory as needed. In this sense, for an LLM agent, **the context of the current task** is an important carrier of working memory. Because context is limited, the agent has to summarize and trim its short-term conversational memory, which brings us to something we deal with every day: context compression.

> Working memory is short-term memory; the three types below are all long-term memory.

### 2.1.2 Episodic memory

**Episodic:** one dictionary sense of the word is *made up of separate especially loosely connected episodes*.

So we can think of episodic memory as an agent’s memory of <u>specific past experiences, events, and their outcomes</u>. When an agent runs into a problem similar to one it has seen before, it can retrieve that past experience for reference.

### 2.1.3 Semantic memory

Semantic memory is the facts, concepts, patterns, and understanding that an agent keeps.

At this point you might be a little confused: doesn’t episodic memory also keep what was learned in the past? Let’s use an example to draw the essential line between episodic and semantic memory. Suppose one day a user works with an agent to fix a login failure bug, and the agent traces the root cause to an exhausted database connection pool. It is about to record this experience in memory:

+ **Episodic memory** stores memories tied to a “specific situation,” for example: <u>“On Wednesday, xx/xx/xxxx, I handled a login failure and eventually found that the database connection pool was exhausted”</u>
+ **Semantic memory** stores memories tied to “semantic facts”; here, the distilled experiential fact <u>“An exhausted database connection pool can cause login requests to fail”</u>

So the two are suited to different questions. If the user asks whether a login failure caused by an exhausted connection pool has ever happened before, that situational question is best answered by retrieving episodic memory. If the user asks why login is failing and what causes it, that factual question is best answered by retrieving semantic memory. Episodic memories can also be distilled into semantic memory.

![Distilling semantic memory from episodic memory](../../assets/en/p1-08.jpg)

Semantic memory usually fits well in external resources such as documents, vector indexes, relational databases, or knowledge graphs, where the agent can look up facts.

### 2.1.4 Procedural memory

Procedural memory is an agent’s memory of how to carry out tasks. It is good at capturing how work gets done, such as workflows. Does that remind you of something we use every day? Skills. Exactly: skills, as reusable abilities, are also procedural memory.

So in an agent’s memory system, procedural memory is usually stored as standardized templates, instructions, and the like, and the agent generally does not **silently** modify it on its own.

It is worth mentioning that in CoALA’s concrete architecture, procedural memory also covers the model parameters, code, and executable mechanisms that control the agent’s behavior. In a sense, then, the system prompt, the foundation model’s parameters, the tool list, and even the harness program all count as procedural memory.

## 2.2 How the four types of agent memory relate

After going through the four types, the most important thing to understand is this: they are classified by function. Developers can of course take them as inspiration and design each one separately, but that does not mean an implementation must have four separate databases. They can share storage, and they may overlap.

Also, CoALA’s four types are a classic classification of an agent’s cognitive functions, not the only theory of agent memory (if you are interested, see [[2512.13564] Memory in the Age of AI Agents](https://arxiv.org/abs/2512.13564), which proposes a modern taxonomy that differs from the traditional four types).

Finally, on this route, we can make the agent memory workflow above more concrete, as a workflow specific to this taxonomy:

![Where the memory system takes part in an agent’s run](../../assets/en/p1-09.jpg)

## 2.3 How agent memory relates to context

As for context: what we usually call context can contain all four types of memory at once. To avoid confusion, we need to tell the two concepts apart:

+ Memory type: what cognitive function a piece of memory serves in the agent
+ Context: which pieces of memory are currently provided to the agent (along with the current user request, tool definitions, new observations of the environment, and so on)

![The four types of memory supply different information to the context](../../assets/en/p1-10.jpg)

So **the four memory types and context are neither mutually exclusive nor parallel concepts.** Context is the set of information actually provided to the model right now; it can contain working memory as well as content pulled from episodic, semantic, and procedural memory. Context engineering is concerned precisely with getting the right information into the model’s context at the right time ([as Anthropic puts it](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)).

![Long-term memory, working memory, and context](../../assets/en/p1-11.jpg)

> Test your understanding of the four types of memory with a few examples:
>
> 1. This turn, the user asks: show every amount in the report to two decimal places, without rounding
> 2. On March 12, 2026, I upgraded lodash in this repository; the build broke, and only a rollback fixed it
> 3. Upgrading lodash in this repository breaks the build
> 4. To process a refund, first check the order status, then check inventory, then go through the approval flow
> 5. The user is especially sensitive to shipping delays; when logistics comes up, explain the reason first
> 6. The user wants me to give the conclusion first when I answer

::: answer Suggested answers

1. **Working memory**

   A temporary requirement within the current task

2. **Episodic memory**

   A past experience with a specific time, action, and outcome

3. **Semantic memory**

   Experiential knowledge about the project, whose validity still needs to be checked

4. **Procedural memory**

   A reusable procedure for carrying out a task

5. **Semantic memory + procedural memory**

   The first half is an understanding of the user; the second half is the corresponding rule of behavior

6. **Semantic memory or procedural memory**

   A preference of the user’s; once turned into a behavioral instruction, it can also serve as procedural memory

---

These answers are for reference only. Note that memory types are not strictly mutually exclusive; how a memory is classified depends on the function it serves in the agent.

:::

## 2.4 Context engineering and common management techniques

Context engineering also tends to mean different things in different settings.

Context engineering in the narrow sense (the sense we usually discuss) refers to the compression methods, summarization mechanisms, and other techniques that deal with context window limits and token costs in short-term conversational memory. Its typical management techniques include:

### 2.4.1 Context reduction

+ **Core idea:** ease the window limit and token consumption by directly reducing the information in the context
+ **Main methods:**
    - **Trimming:** delete useless information from the context by rule, for example removing duplicate JSON or deleting tool outputs from more than three turns ago
    - **Summarization:** the most common method. The LLM summarizes the context according to some strategy, keeps the useful key information, and rebuilds a leaner context

![Context reduction](../../assets/en/p1-12.jpg)

This approach is simple and effective, but its most obvious drawback is that information gets lost or damaged (adding an external storage system can make up for this, which led to the practice of context offloading).

### 2.4.2 Context offloading

The most direct difference between context offloading and context reduction is that offloading moves the original content out to an external storage system and keeps the ability to access it again, instead of deleting it irreversibly.

To make the original content easy to retrieve, the context can keep a minimal identifier as a reference, so that the memory can be recovered directly.

![Context offloading](../../assets/en/p1-13.jpg)

### 2.4.3 Context isolation

Context isolation is mostly used in multi-agent systems where one agent can call and direct sub-agents. The main agent dispatches tasks, collects results, and analyzes and decides; it does not keep useless intermediate context. Sub-agents return only their results, which keeps the main context free of useless information that would scatter its attention.

![Context isolation](../../assets/en/p1-14.jpg)

These are a few common context management strategies. LangChain’s official article groups common context engineering strategies into four: Write (writing context out to storage), Select (selecting context), Compress (compressing context), and Isolate (isolating context).

Context engineering in the broad sense goes beyond handling short-term memory. It usually covers a wider range of context optimization strategies, such as the work done before the model reasons: prompt engineering, building knowledge bases, building tool sets, and so on. We will not expand on it here.

::: lab 1 Context Reduction, Offloading, and Isolation
The book comes with five hands-on labs that correspond to its chapters; the code is in the [labs directory](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/README.en.md) of the open-source repository. The labs require Python 3.10 or later and use only the standard library. Memory extraction, conflict detection, consolidation, relevance scoring, and answering are done by a large language model: if no model is configured, the programs replay model responses recorded in the repository as a demonstration; once you fill in the URL, key, and model name of an OpenAI-compatible API in `labs/.env`, they call the model live. Add `--lang en` to a lab command to run it in English. The labs overview in that directory covers configuration, the number of model calls, and each lab’s acceptance criteria.

Lab 1 uses a 19-step build troubleshooting trace to compare context length under five context management approaches, and asks the model to reproduce the error from step 1 verbatim at the last step. In the recorded run, only offloading and isolation reproduced the original text.

Run `python labs/01-context/run.py --lang en`; see the [lab guide](https://github.com/MakiLoop/hello-agent-memory/blob/main/labs/01-context/README.en.md) for details.
:::

---

Gathering material and organizing this article took me almost two days, and in the end I decided to save the industrial route for [Part II](#part-2).
I am still finding my feet as a writer of popular technical articles, so please point out anything that is wrong! That more or less covers the theoretical foundations of agent memory. In [the next part](#part-2), we will look at how agent memory systems are put together, and at instructive real-world examples, from an industrial perspective, and explore together how to design an excellent agent memory system.
