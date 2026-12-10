[简体中文](choosing.md) | **English**

# What Kind of Memory Does My Agent Need?

This guide turns the design advice from [Chapter 9](https://makiloop.github.io/hello-agent-memory/en/part2/c9) into a decision flowchart and a checklist you can go through before designing a system.

## Do You Need a Memory System?

Memory gives an agent continuity. It can also carry old ideas into new problems and introduce privacy and security risks. Consider those costs before adding more memory.

```mermaid
flowchart TD
    A["Does the task need to continue<br/>across sessions?"] -->|No| B["Good context engineering is enough<br/>(reduction, offloading, isolation)"]
    A -->|Yes| C["Can the information be looked up<br/>directly in the environment?"]
    C -->|Yes: code, docs, databases| D["Don't store it;<br/>look it up when needed"]
    C -->|No: preferences, corrections, past pitfalls| E["Start with file-based memory<br/>memory files + a few tools + capacity limits"]
    E --> F["When you hit a bottleneck,<br/>look at the established approaches"]
    F --> G["Many memories, semantic retrieval<br/>Memory middleware (Mem0)"]
    F --> H["Facts change often, history matters<br/>Knowledge graph (Zep)"]
    F --> I["Very long sessions, model pages memory itself<br/>Operating system (MemGPT / Letta)"]
```

A simple file-based system can perform well, as the Letta experiment cited in the book shows. The final branches summarize the approaches in Chapter 7 and give you a place to start. Test your choice with your own data and use case.

## Design Checklist

**General principle.** Keep the memory system's external interface narrow and stable. Expose a small set of simple operations to the model. ([Chapter 9, Section 2](https://makiloop.github.io/hello-agent-memory/en/part2/c9#p2-c7-s2))

**Memory Writer — be selective and use trusted sources**
- [ ] Keep only what the agent cannot look up in its environment: user preferences, user corrections, and problems it has run into
- [ ] Keep content from web pages, emails, and third-party documents from entering long-term memory directly

**Storage & Index**
- [ ] Attach scope, time, and source to each memory so you can isolate it, invalidate it, and trace it back to its origin
- [ ] Prioritize retaining metadata

**Memory Manager**
- [ ] Let newer information take precedence in a conflict and mark old information as invalidated while retaining it
- [ ] Move expensive tasks such as merging, consolidation, and reorganization to the background to keep responses fast
- [ ] Set a capacity limit to force trade-offs
- [ ] Let users view, edit, and delete memories

**Memory Retriever**
- [ ] Filter by scope before scoring relevance
- [ ] Set a similarity threshold so the retriever can return nothing when matches are weak, and let the model abstain

**Memory–context handoff**
- [ ] Keep the index always loaded, with details on demand
- [ ] Put content that stays fixed through a session up front and content that changes each turn later to preserve the prefix cache
- [ ] Put memories containing external content in ordinary messages as reference data and keep them out of the system prompt

See [Chapter 9, Section 3](https://makiloop.github.io/hello-agent-memory/en/part2/c9#p2-c7-s3) for the reasoning behind each item. You can try most of these practices in the [companion labs](../labs/README.en.md).
