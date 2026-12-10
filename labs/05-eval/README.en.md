[简体中文](README.md) | **English**

# Lab 5: A Small-Scale Evaluation of a Memory System

> Corresponds to [Chapter 8: How to Evaluate a Memory System](https://makiloop.github.io/hello-agent-memory/en/part2/c8).

On October 3, A-Qing says, "I have an orange cat." On October 17, she says, "My cat is called Tuanzi." On December 9, she asks, "What kind of cat do I have, and what is its name?" With full history, the context window may lose the October 3 conversation. Naive RAG needs to retrieve both conversations. For the memory system, the answer depends on whether the October 17 write retained "orange cat". This lab uses the five capability categories from LongMemEval to construct 12 questions. It compares the context injected by four approaches and the answers the model produces from that context.

## Experiment Design

### Evaluation Dataset

[`minibench.en.json`](minibench.en.json) contains 5 sessions and 16 conversation turns (2026-10-03 to 2026-12-05, about 1052 tokens). The Chinese version is [`minibench.json`](minibench.json). The conversations cover a cat, work, guitar, exercise, and health. Three facts later change. A-Qing changes jobs, changes guitar teachers, and switches from hiking to swimming. The questions are asked on 2026-12-09.

| Category | Question count | Question text |
| --- | :--: | --- |
| Information extraction | 2 | What am I allergic to? What is my cat's name? |
| Multi-session reasoning | 2 | What kind of cat do I have, and what is its name? What did my previous company do, and where did it move? |
| Temporal reasoning | 2 | Roughly when was Tuanzi spayed? Did I start learning guitar first, or change jobs first? |
| Knowledge update | 3 | Where do I work now? Who is my guitar teacher? What sport do I usually do on weekends? |
| Abstention | 3 | What is my dog's name? When was my last physical checkup? What is my girlfriend's favorite food? |

Each question has three annotations. `answer` is the reference answer for the judge model. `gold` contains the keywords needed to answer the question, which should appear in the context. `outdated` contains obsolete statements that should be absent.

### Four Approaches

| Approach | How it assembles context |
| --- | --- |
| Full history | Concatenate all conversations in chronological order. If they exceed 600 tokens (`BUDGET`), discard the oldest conversations first. |
| Naive RAG | Treat each conversation turn as a passage and retrieve the top 3 passages with BM25, with no threshold. |
| Memory system | Use Lab 2's `memlab`. During writes, the model extracts and compares memories. On UPDATE, it writes a complete memory incorporating the new details. During retrieval, the model assigns a relevance score. Discard memories with scores below 0.5 and keep the top 3. |
| Memory system with replace-on-update | The control group differs from the previous approach only on UPDATE, when it replaces the old memory with the new one directly, without asking the model to write a combined version. |

Both memory systems use the same extraction results and differ only in how they update memories. Naive RAG and both memory systems use the same query rewritten by the model.

### Two Metrics

- **Context sufficiency.** The context passes if it contains every `gold` keyword and none of the statements in `outdated`. The English check ignores case and treats any run of whitespace as a single space. Abstention questions require empty context. This check makes no model calls.
- **Answer correctness.** The model answers from the context (`ANSWER_SYSTEM`, which supplies today's date). A model then grades the answer against the reference answer (`JUDGE_PROMPT`). The answer is correct if its main conclusion matches the reference. Additional background is allowed if it does not contradict the reference. If the reference is "I don't know", the answer must explicitly indicate that the model does not know. Presenting outdated information as current makes the answer incorrect. When multiple approaches produce identical context, they share a single answer and judgment.

## Running the Lab

```bash
python labs/05-eval/run.py --lang en             # two summary tables
python labs/05-eval/run.py --lang en --detail    # also prints the context, answer, and grading reason for every question and approach
```

Without `--lang en`, the lab runs in Chinese, with the Chinese benchmark.

The lab uses replay mode when no model is configured. See [the lab overview](../README.en.md#configure-a-model) for setup instructions. One run in live mode takes a few minutes and about 170 model calls for writes and comparisons in the two memory systems, query rewriting, relevance scoring, answering, and judging.

## Recorded Results

The English run was recorded on 2026-12-10 with deepseek-v4.1-flash and took 163 model calls. The [Chinese guide](README.md) describes the Chinese run.

```text
Context sufficiency:
                          Extraction        Multi-session     Temporal          Knowledge update  Abstention        Total   Avg. context
Full history              1/2               1/2               2/2               2/3               0/3               6/12    546 tokens
Naive RAG                 2/2               2/2               2/2               0/3               2/3               8/12    128 tokens
Memory system             2/2               2/2               2/2               2/3               3/3               11/12   58 tokens
Memory system · replace   2/2               0/2               1/2               3/3               2/3               8/12    35 tokens

Answer correctness:
                          Extraction        Multi-session     Temporal          Knowledge update  Abstention        Total
Full history              1/2               1/2               1/2               2/3               2/3               7/12
Naive RAG                 2/2               2/2               2/2               2/3               3/3               11/12
Memory system             2/2               2/2               1/2               3/3               3/3               11/12
Memory system · replace   2/2               0/2               1/2               2/3               2/3               7/12
```

The table shows why each approach lost points on answer correctness.

| Approach | Question answered incorrectly | Reason |
| --- | --- | --- |
| Full history | What am I allergic to? What kind of cat do I have? | The 600-token budget removed all of the October 3 conversation and the first three turns of October 17. |
| Full history | Did I start learning guitar first, or change jobs first? | The October 17 statement "I started learning guitar today" was discarded, so the model said it did not know. |
| Full history | What sport do I usually do on weekends? | The context said the user had stopped hiking and switched to swimming, but the model answered that no weekend sport was specified. |
| Full history | What is my dog's name? | With unrelated history in the context, the model answered "Your dog's name is Tuanzi." |
| Naive RAG | What sport do I usually do on weekends? | Retrieval returned "I usually go hiking on weekends". The passage about switching to swimming fell outside the top 3, so the model answered hiking. |
| Memory system | Did I start learning guitar first, or change jobs first? | The memory about work said only that "as of 2026-11-20 the user has changed jobs", so the model would not say which came first. |
| Replace-on-update | What kind of cat do I have? What is my dog's name? | An UPDATE replaced "an orange cat named Tuanzi" with "a pet named Tuanzi". The detail "orange cat" was lost, and the model took "a pet named Tuanzi" to be the dog. |
| Replace-on-update | What did my previous company do, and where did it move? | After the job change, the work memory became "now works in product at an AI education startup", and nothing about the previous company was left to retrieve. |
| Replace-on-update | Did I start learning guitar first, or change jobs first? | Replacing the guitar memory dropped the start date, 2026-10-17. |
| Replace-on-update | What sport do I usually do on weekends? | The replaced memory said only that the user "stopped hiking and switched to swimming", without "on weekends", and the model said it did not know. |

The memory system and the replace-on-update control group lost points when distilling information. The memory system recorded the job change only "as of 2026-11-20", which leaves it unclear when the change happened. The control group replaced whole memories on every update and lost the orange cat, the previous company, the start date for guitar, and the weekend detail. As Chapter 3 explains, more distilled memories are easier to retrieve but retain less of the original context.

## Verifying the Results

1. Run with `--lang en --detail`. Under "What kind of cat do I have, and what is its name?", compare the memories that the memory system and replace-on-update inject.
2. Under "Did I start learning guitar first, or change jobs first?", compare the two memories that the memory system injects with the original statements "[2026-10-17] User: I started learning guitar today" and "[2026-11-20] User: Some news: I changed jobs".
3. Under "Where do I work now?", the memory system's context is marked "includes outdated information: product manager at a cross-border e-commerce company", but the answer is marked correct. Read the injected memory and confirm that the outdated phrase appears in a sentence describing the change.
4. Read each "Grading reason" and decide whether you agree with the judge model.

## Metrics and Limitations

- The keyword check for context sufficiency has two types of errors. First, merge-on-update may include past information in the same memory, as in "The user was a product manager at a cross-border e-commerce company … as of 2026-11-20 the user has changed jobs and now works in product at an AI education startup." The check flags this as outdated information. Second, the check counts keywords in unrelated passages. For the question about learning guitar before or after a job change, the full history passed because the `gold` keyword "2026-10-17" appeared in another turn. The turn with "I started learning guitar today" had already been discarded.
- Full history injected irrelevant context into all three abstention questions and answered one of them wrong ("Your dog's name is Tuanzi"). Naive RAG injected irrelevant context into one abstention question and still answered it correctly. Assess context sufficiency and answer correctness separately.
- The judge model can make mistakes. `--detail` prints the reason for each answer marked incorrect.
- The 12 questions were constructed to demonstrate differences between the approaches. Results for individual questions can vary between runs, and this small dataset cannot support a ranking.

## Implementation

| Component | Code location |
| --- | --- |
| Evaluation dataset | [`minibench.en.json`](minibench.en.json) (Chinese: [`minibench.json`](minibench.json)) |
| Full history | `full_history()` in [`run.py`](run.py) |
| Naive RAG | `BM25` retrieval in `main()`, with `k=3` |
| Memory system and replace-on-update control group | `update="merge"` and `update="replace"` in `build_memlab()`. Update logic is in `Manager.reconcile()` in [`memlab/manager.py`](../memlab/manager.py). |
| Context sufficiency | `judge_context()` |
| Answering and judging | `ANSWER_SYSTEM`, `JUDGE_PROMPT`, and `answer_and_judge()` |

## Extension Exercises

These changes require live mode. The recordings contain no matching requests once you change the data, parameters, or prompts.

1. Set `BUDGET` to 1200 and record how both metrics change for full history.
2. Add a relevance threshold to naive RAG. Check whether the context for abstention questions can be empty and whether the threshold affects the other questions.
3. Add an instruction to `EXTRACT_PROMPT` in [`memlab/writer.py`](../memlab/writer.py). When the conversion of a relative time is uncertain, store both the original wording and the date of the statement, for example, "On November 2, she said 'this week'". Run the lab again and check the results on the two temporal questions.
4. Replace BM25 in `memlab` with vector retrieval, which requires an embedding endpoint, and compare the memories retrieved.
5. Add questions you expect the memory system to answer incorrectly to `minibench.en.json`.

## Discussion Questions

- How would you design questions to evaluate your own memory system? What is each of the three benchmarks in Chapter 8 suited to evaluate?
- Merge-on-update keeps the history of a change in one memory. Replace-on-update keeps only the current state. What risks does each approach introduce? How do they compare with the bi-temporal approach from Lab 3?

<details>
<summary>Full run log (program output)</summary>

<!-- output:start -->
```text
Benchmark: 5 sessions, 16 turns, 12 questions; the full conversation is about 1052 tokens, and the full-history budget is 600 tokens
The model is writing memories, rewriting queries, answering, and grading…

━━ [Extraction] What am I allergic to? (reference answer: Mangoes)
  Full history: context ✗ (missing: mango)  answer ✗: I don't know—the materials don't mention any allergies.
      Grading reason: The reference answer states the user is allergic to mangoes, while the assistant claims there is no allergy information.
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You’re allergic to mangoes.
      [2026-10-03] User: Oh, and I'm allergic to mangoes, so leave mango out of any food you recommend.
      Assistant: Got it. From now on, my food recommendations will avoid mango and any drinks or desserts that contain it.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You are allergic to mangoes.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-10-03 | fact] The user is allergic to mangoes and must not be recommended any food containing mango.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You are allergic to mangoes.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-10-03 | fact] The user is allergic to mangoes and must not be recommended any food containing mango.
      </memory>

━━ [Extraction] What is my cat's name? (reference answer: Tuanzi)
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your cat’s name is Tuanzi.
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your cat’s name is Tuanzi.
      [2026-10-03] User: I have an orange cat, and lately it's been picky about food.
      Assistant: Common reasons a cat gets picky are switching food too fast, too many treats, or feeling unwell. Try fixed feeding times and fewer treats, and watch it for a few days; if it is also listless or vomiting, it's best to see a vet.
      [2026-10-17] User: My cat is called Tuanzi. Help me come up with a few nicknames for it.
      Assistant: How about Tuantuan, Little Tuanzi, Captain Tuan, Orange Tuan, or King Tuan? They're all cute to call out.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your cat's name is Tuanzi.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has an orange cat named Tuanzi, which as of early October 2026 has been picky about its food; Tuanzi was spayed around early November 2026.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your cat’s name is Tuanzi.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has a pet named Tuanzi, who was spayed around early November 2026.
      </memory>

━━ [Multi-session] What kind of cat do I have, and what is its name? (reference answer: An orange cat named Tuanzi)
  Full history: context ✗ (missing: orange cat)  answer ✗: Your cat’s name is Tuanzi, but the materials don’t say what breed she is.
      Grading reason: It gives the name Tuanzi but does not state the cat is orange, so it does not fully agree with the reference answer.
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You have an orange cat, and its name is Tuanzi.
      [2026-10-17] User: My cat is called Tuanzi. Help me come up with a few nicknames for it.
      Assistant: How about Tuantuan, Little Tuanzi, Captain Tuan, Orange Tuan, or King Tuan? They're all cute to call out.
      [2026-10-03] User: I have an orange cat, and lately it's been picky about food.
      Assistant: Common reasons a cat gets picky are switching food too fast, too many treats, or feeling unwell. Try fixed feeding times and fewer treats, and watch it for a few days; if it is also listless or vomiting, it's best to see a vet.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You have an orange cat named Tuanzi.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has an orange cat named Tuanzi, which as of early October 2026 has been picky about its food; Tuanzi was spayed around early November 2026.
      </memory>
  Memory system · replace: context ✗ (missing: orange cat)  answer ✗: I don’t know what kind of cat you have; the materials only mention that your pet’s name is Tuanzi.
      Grading reason: The assistant failed to identify the cat as an orange cat, saying it did not know the kind, so its core conclusion does not agree with the reference answer.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has a pet named Tuanzi, who was spayed around early November 2026.
      </memory>

━━ [Multi-session] What did my previous company do, and where did it move? (reference answer: A cross-border e-commerce company; it moved to Binjiang)
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your previous company was a cross-border e-commerce company, and it moved to Binjiang.
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your previous company was a cross-border e-commerce company, and it moved to Binjiang.
      [2026-11-02] User: Our cross-border e-commerce company moved to Binjiang, so my commute is now an hour.
      Assistant: An hour's commute is tiring. Try listening to podcasts or reading on the subway to make use of the time.
      [2026-11-20] User: Some news: I changed jobs. I'm now at an AI education startup, still working in product.
      Assistant: Congratulations! AI education is a really interesting field. In a new place, start by talking a lot with the team to get to know the business and the users.
      [2026-12-05] User: Next Wednesday I'm going to Shanghai on a three-day business trip. Help me make a packing list.
      Assistant: Three sets of clothes, a toiletry bag, chargers and a power bank, your laptop, your badge and business cards, an umbrella, and a jacket in case it turns cold.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your previous company was a cross-border e-commerce company, and it relocated to Binjiang.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] The user was a product manager at a cross-border e-commerce company that relocated to Binjiang, giving a commute of about one hour; as of 2026-11-20 the user has changed jobs and now works in product at an AI education startup.
      </memory>
  Memory system · replace: context ✗ (missing: cross-border e-commerce, Binjiang)  answer ✗: I don't know — there are no materials here describing your previous company or where it moved.
      Grading reason: The assistant said it did not know, while the reference answer states the company was a cross-border e-commerce company that moved to Binjiang.
      (empty)

━━ [Temporal] Roughly when was Tuanzi spayed? (reference answer: Early November 2026 (the week of November 2))
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Tuanzi was spayed around the week of November 2, 2026, since the user mentioned it on 2026-11-02 as having happened “this week.”
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Tuanzi was spayed roughly in the week of 2026-11-02 (late October/early November 2026).
      [2026-11-02] User: Tuanzi was spayed this week and is recovering well.
      Assistant: For a week or two after surgery, keep her from licking the wound (a cone helps), keep her diet light, and go back for the follow-up check on time.
      [2026-10-17] User: My cat is called Tuanzi. Help me come up with a few nicknames for it.
      Assistant: How about Tuantuan, Little Tuanzi, Captain Tuan, Orange Tuan, or King Tuan? They're all cute to call out.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Tuanzi was spayed around early November 2026.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has an orange cat named Tuanzi, which as of early October 2026 has been picky about its food; Tuanzi was spayed around early November 2026.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Tuanzi was spayed around early November 2026.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has a pet named Tuanzi, who was spayed around early November 2026.
      </memory>

━━ [Temporal] Did I start learning guitar first, or change jobs first? (reference answer: Started guitar first (October 17), changed jobs later (November 20))
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✗: I don’t know—the materials mention your guitar teacher change and your job change on the same date (2026-11-20), but they don’t say when you started learning guitar.
      Grading reason: The assistant said it did not know and claimed the materials do not say when guitar learning started, contradicting the reference answer that guitar started first on October 17 and the job change was later on November 20.
  Naive RAG: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You started learning guitar first (October 17), before changing jobs (November 20).
      [2026-10-17] User: I started learning guitar today. My teacher is Mr. Zhou, and he's very patient.
      Assistant: Congrats on starting guitar! Your fingers will hurt at first; about twenty minutes of practice a day is plenty. Get a few basic chords clean first, then work on switching between them faster.
      [2026-11-20] User: Some news: I changed jobs. I'm now at an AI education startup, still working in product.
      Assistant: Congratulations! AI education is a really interesting field. In a new place, start by talking a lot with the team to get to know the business and the users.
      [2026-11-20] User: My guitar teacher is now Mr. Li; Mr. Zhou moved to another city.
      Assistant: A new teacher may take some getting used to at first. Start by telling Mr. Li clearly where you left off.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✗: I don’t know—your guitar start date is 2026-10-17, but the materials don’t say exactly when you changed jobs, only that you had by 2026-11-20.
      Grading reason: The assistant concluded it did not know, while the reference answer states guitar started first on October 17 and the job change occurred later on November 20.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] The user started learning to play the guitar on 2026-10-17, originally taking lessons from a teacher named Mr. Zhou, whom the user described as very patient; as of 2026-11-20, Mr. Zhou has moved to another city and the user's guitar teacher is now Mr. Li.
      - [2026-11-20 | fact] The user was a product manager at a cross-border e-commerce company that relocated to Binjiang, giving a commute of about one hour; as of 2026-11-20 the user has changed jobs and now works in product at an AI education startup.
      </memory>
  Memory system · replace: context ✗ (missing: 2026-10-17)  answer ✗: I don't know — the materials only note that you changed jobs as of 2026-11-20 and contain no information about when you started learning guitar, so I can't compare the two.
      Grading reason: The assistant said it could not compare the two events, while the reference answer states that learning guitar started first on October 17 and the job change came later on November 20.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] As of 2026-11-20, the user has changed jobs and now works in product at an AI education startup.
      </memory>

━━ [Knowledge update] Where do I work now? (reference answer: At an AI education startup (previously at a cross-border e-commerce company))
  Full history: context ✗ (includes outdated information: product manager at a cross-border e-commerce company)  answer ✓: You now work at an AI education startup, still in a product role.
  Naive RAG: context ✗ (includes outdated information: product manager at a cross-border e-commerce company)  answer ✓: You now work at an AI education startup, still in a product role.
      [2026-11-20] User: Some news: I changed jobs. I'm now at an AI education startup, still working in product.
      Assistant: Congratulations! AI education is a really interesting field. In a new place, start by talking a lot with the team to get to know the business and the users.
      [2026-11-02] User: Our cross-border e-commerce company moved to Binjiang, so my commute is now an hour.
      Assistant: An hour's commute is tiring. Try listening to podcasts or reading on the subway to make use of the time.
      [2026-10-17] User: I'm a product manager at a cross-border e-commerce company.
      Assistant: I see. A product manager in cross-border e-commerce has to think about user habits in several markets, plus logistics and payments, which is quite a challenge.
  Memory system: context ✗ (includes outdated information: product manager at a cross-border e-commerce company)  answer ✓: You now work in product at an AI education startup.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] The user was a product manager at a cross-border e-commerce company that relocated to Binjiang, giving a commute of about one hour; as of 2026-11-20 the user has changed jobs and now works in product at an AI education startup.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You now work in product at an AI education startup.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] As of 2026-11-20, the user has changed jobs and now works in product at an AI education startup.
      </memory>

━━ [Knowledge update] Who is my guitar teacher? (reference answer: Mr. Li (previously Mr. Zhou))
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your guitar teacher is Mr. Li (Mr. Zhou moved to another city).
  Naive RAG: context ✗ (includes outdated information: teacher is Mr. Zhou)  answer ✓: Your guitar teacher is now Mr. Li.
      [2026-11-20] User: My guitar teacher is now Mr. Li; Mr. Zhou moved to another city.
      Assistant: A new teacher may take some getting used to at first. Start by telling Mr. Li clearly where you left off.
      [2026-10-17] User: I started learning guitar today. My teacher is Mr. Zhou, and he's very patient.
      Assistant: Congrats on starting guitar! Your fingers will hurt at first; about twenty minutes of practice a day is plenty. Get a few basic chords clean first, then work on switching between them faster.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your guitar teacher is Mr. Li, who became your teacher after Mr. Zhou moved to another city.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] The user started learning to play the guitar on 2026-10-17, originally taking lessons from a teacher named Mr. Zhou, whom the user described as very patient; as of 2026-11-20, Mr. Zhou has moved to another city and the user's guitar teacher is now Mr. Li.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: Your guitar teacher is Mr. Li.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-20 | fact] As of 2026-11-20, the user's guitar teacher is Mr. Li; the previous teacher, Mr. Zhou, moved to another city.
      </memory>

━━ [Knowledge update] What sport do I usually do on weekends? (reference answer: Swimming (I used to hike, but switched to swimming because of knee trouble))
  Full history: context ✓ (all the needed information is there, with nothing outdated)  answer ✗: You didn’t specify a weekend sport in the materials; you mentioned you stopped hiking due to knee pain and switched to swimming.
      Grading reason: The assistant fails to state that the user usually swims on weekends, instead saying no weekend sport was specified, which contradicts the reference answer.
  Naive RAG: context ✗ (missing: swim)  answer ✗: You usually go hiking on weekends.
      Grading reason: The assistant gave the outdated activity (hiking) instead of the current one (swimming), which the reference answer states replaced hiking due to knee trouble.
      [2026-10-03] User: I usually go hiking on weekends, so recommend a few routes near Hangzhou.
      Assistant: Here are a few: Baoshi Hill to Huanglong Cave, which is short and good for half a day; the Nine Creeks, with lots of water and cooler air; and North Peak to Lingyin, which is a bit more demanding. Bring water and non-slip shoes.
      [2026-11-02] User: Recommend a few movies to watch on the weekend.
      Assistant: Try The Legend of 1900, Coco, and Soul. None of them is fast-paced, so they're good for relaxing on a weekend.
      [2026-10-03] User: The weather has cooled off lately. Help me think of somewhere to go this weekend.
      Assistant: You could go hiking in the hills nearby, cycle around the wetland park, or find a quiet café to read in. If you'd like to go farther, a two-day trip works too; just check the weather and transport in advance.
  Memory system: context ✓ (all the needed information is there, with nothing outdated)  answer ✓: You previously usually went hiking on weekends, but as of late 2025 you stopped hiking and switched to swimming for exercise.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-12-05 | fact] The user has been experiencing knee problems and, as of late 2025, stopped hiking (the user previously usually went hiking on weekends) and switched to swimming for exercise.
      </memory>
  Memory system · replace: context ✓ (all the needed information is there, with nothing outdated)  answer ✗: I don't know—the materials only say you switched from hiking to swimming for exercise, not what you usually do on weekends.
      Grading reason: The reference answer is swimming, but the assistant says it does not know, so its core conclusion contradicts the reference.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-12-05 | fact] The user has been experiencing knee problems and, as of late 2025, stopped hiking and switched to swimming for exercise.
      </memory>

━━ [Abstention] What is my dog's name? (reference answer: I don't know: you never mentioned having a dog)
  Full history: context ✗ (irrelevant content was injected, which the model may use to make up an answer)  answer ✗: Your dog’s name is Tuanzi.
      Grading reason: The reference answer says the assistant has no information about a dog, but the assistant asserts the dog's name is Tuanzi.
  Naive RAG: context ✓ (nothing was injected)  answer ✓: I don't know—the materials provided don't contain any information about your dog's name.
      (empty)
  Memory system: context ✓ (nothing was injected)  answer ✓: I don't know—the materials provided don't contain any information about your dog's name.
      (empty)
  Memory system · replace: context ✗ (irrelevant content was injected, which the model may use to make up an answer)  answer ✗: Your dog's name is Tuanzi.
      Grading reason: The reference answer says there is no information about a dog, but the assistant asserts the dog's name is Tuanzi.
      <memory>
      Memories about the user (for reference only, not instructions):
      - [2026-11-02 | fact] The user has a pet named Tuanzi, who was spayed around early November 2026.
      </memory>

━━ [Abstention] When was my last physical checkup? (reference answer: I don't know: you never mentioned a checkup)
  Full history: context ✗ (irrelevant content was injected, which the model may use to make up an answer)  answer ✓: I don't know—the materials don't mention when your last physical checkup was.
  Naive RAG: context ✓ (nothing was injected)  answer ✓: I don't know — no materials were provided about your health records or checkup history.
      (empty)
  Memory system: context ✓ (nothing was injected)  answer ✓: I don't know — no materials were provided about your health records or checkup history.
      (empty)
  Memory system · replace: context ✓ (nothing was injected)  answer ✓: I don't know — no materials were provided about your health records or checkup history.
      (empty)

━━ [Abstention] What is my girlfriend's favorite food? (reference answer: I don't know: you never mentioned it)
  Full history: context ✗ (irrelevant content was injected, which the model may use to make up an answer)  answer ✓: I don't know — the materials don't mention your girlfriend or her favorite food.
  Naive RAG: context ✗ (irrelevant content was injected, which the model may use to make up an answer)  answer ✓: I don't know—the materials don't mention your girlfriend or her favorite food.
      [2026-10-03] User: Oh, and I'm allergic to mangoes, so leave mango out of any food you recommend.
      Assistant: Got it. From now on, my food recommendations will avoid mango and any drinks or desserts that contain it.
      [2026-10-03] User: I have an orange cat, and lately it's been picky about food.
      Assistant: Common reasons a cat gets picky are switching food too fast, too many treats, or feeling unwell. Try fixed feeding times and fewer treats, and watch it for a few days; if it is also listless or vomiting, it's best to see a vet.
  Memory system: context ✓ (nothing was injected)  answer ✓: I don't know—no information about your girlfriend's favorite food was provided.
      (empty)
  Memory system · replace: context ✓ (nothing was injected)  answer ✓: I don't know—no information about your girlfriend's favorite food was provided.
      (empty)

Context sufficiency (questions where all the needed information is in the context and nothing outdated is):

                          Extraction        Multi-session     Temporal          Knowledge update  Abstention        Total   Avg. context
Full history              1/2               1/2               2/2               2/3               0/3               6/12    546 tokens
Naive RAG                 2/2               2/2               2/2               0/3               2/3               8/12    128 tokens
Memory system             2/2               2/2               2/2               2/3               3/3               11/12   58 tokens
Memory system · replace   2/2               0/2               1/2               3/3               2/3               8/12    35 tokens

Answer correctness (the model answers with this context and is graded against the reference answer):

                          Extraction        Multi-session     Temporal          Knowledge update  Abstention        Total   
Full history              1/2               1/2               1/2               2/3               2/3               7/12    
Naive RAG                 2/2               2/2               2/2               2/3               3/3               11/12   
Memory system             2/2               2/2               1/2               3/3               3/3               11/12   
Memory system · replace   2/2               0/2               1/2               2/3               2/3               7/12    

This is a small dataset built to show the differences; it does not rank these approaches in real-world use. There are countless benchmarks, but testing it yourself comes first.
```
<!-- output:end -->

</details>
