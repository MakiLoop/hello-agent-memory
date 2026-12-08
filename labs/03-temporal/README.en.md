[简体中文](README.md) | **English**

# Lab 3: Time-Aware Facts

> Corresponds to [Chapter 7, Section 3: The Knowledge Graph Approach — Zep](https://makiloop.github.io/hello-agent-memory/part2/c7#p2-c5-s3) and [Chapter 4, Section 2: Maintenance Flow](https://makiloop.github.io/hello-agent-memory/part2/c4#p2-c2-s2).

On September 1, Xiaolin says he works at Company A. On November 20, he says, "I moved to Company B last month." If the memory store keeps only the latest value, the assistant has no evidence for answering "Where did Xiaolin work in mid-September 2026?" Consider a second question. On October 20, Xiaolin already worked at Company B, but the assistant did not know that yet. How should the system record what the assistant believed at the time? This lab follows Zep's bi-temporal approach (two timelines) for each fact and compares it with an overwrite store that keeps only the latest value.

## Experiment Design

### Input

| Date | Xiaolin says |
| --- | --- |
| 2026-09-01 | I work on frontend development at Company A. |
| 2026-11-20 | Just so you know, I moved to Company B last month. |
| 2026-12-01 | Company B's online store project uses pnpm to install dependencies. |
| 2026-12-03 | Starting today, the online store project uses bun. |

### Writing Facts

Each statement goes through two steps.

1. **Extraction** (`EXTRACT_PROMPT`). The model extracts (subject, relation, object) triples and their effective dates, `valid_at`. The prompt provides the date of the statement and asks the model to convert relative expressions such as "last month" (上个月) and "today" (今天) to specific dates. If only the month is known, the model uses the 1st of that month. The prompt also supplies existing subject and relation names and asks the model to reuse them for the same entities and relations.
2. **Invalidation** (`INVALIDATE_PROMPT`). For each new fact, the model sees the currently valid facts and identifies any that contradict the new fact. The system retains those old facts and records two dates. It sets `invalid_at` to the new fact's effective date, when the old fact ceased to hold in reality, and `expired_at` to the date of the statement, when the system learned that the old fact had expired.

Each fact has four timestamps.

| Field | Timeline | Meaning |
| --- | --- | --- |
| `valid_at` | Valid time | Date when the fact became true in reality |
| `invalid_at` | Valid time | Date when the fact ceased to be true in reality |
| `created_at` | Record (transaction) time | Date when the system recorded the fact |
| `expired_at` | Record (transaction) time | Date when the system learned that the fact had expired |

The overwrite store (control group) uses the same extraction results and stores facts by (subject, relation). Each new value overwrites the old one. The store keeps no timestamps.

### Questions

Both stores receive the four questions. The bi-temporal store uses `as_of(t)` to retrieve facts valid on day t and includes their effective dates. The overwrite store provides all current values. The answer prompt supplies today's date (2026-12-09) and instructs the model to answer "I don't know" (不知道) if the facts contain no relevant information.

| Question | Date used to retrieve facts | Required in a correct answer |
| --- | --- | --- |
| Where does Xiaolin work now? | 2026-12-09 | Company B |
| Where did Xiaolin work in mid-September 2026? | 2026-09-15 | Company A |
| Where did Xiaolin work on October 20, 2026? | 2026-10-20 | Company B |
| What did the online store project use to install dependencies on December 2? | 2026-12-02 | pnpm |

The lab also answers "Where did Xiaolin work on October 20, 2026?" using two queries. `as_of("2026-10-20")` retrieves facts by valid time. `believed_at("2026-10-20")` retrieves only facts the system had recorded by that date and did not yet know had expired.

## Running the Lab

```bash
python labs/03-temporal/run.py
```

The lab uses replay mode when no model is configured. See [the lab overview](../README.en.md#configure-a-model) for setup instructions. One run in live mode takes about 17 model calls, including 4 for extraction, 3 for invalidation, 8 to answer the four questions with both stores, and 2 to compare the timelines.

## Recorded Results

Recorded on 2026-12-08 with deepseek-v4.1-flash.

**Writing facts.** The model extracted five facts from the four statements. It converted "last month" (上个月) in the November 20 statement to 2026-10-01. It determined that "works at Company B" contradicted "works at Company A," so the Company A fact received `invalid_at` of 2026-10-01 and `expired_at` of 2026-11-20. The December 3 statement about switching to bun invalidated the pnpm fact on 2026-12-03. The model found no contradiction for "role: frontend" (职位：前端), so that fact stayed valid.

```text
  (小林, 就职于, A公司)  事实时间 2026-09-01 ~ 2026-10-01  记录于 2026-09-01，2026-11-20 发现过时  来源 对话 1
  (小林, 职位, 前端)  事实时间 2026-09-01 ~ 至今  记录于 2026-09-01  来源 对话 1
  (小林, 就职于, B公司)  事实时间 2026-10-01 ~ 至今  记录于 2026-11-20  来源 对话 2
  (B 公司的商城项目, 使用, pnpm)  事实时间 2026-12-01 ~ 2026-12-03  记录于 2026-12-01，2026-12-03 发现过时  来源 对话 3
  (B 公司的商城项目, 使用, bun)  事实时间 2026-12-03 ~ 至今  记录于 2026-12-03  来源 对话 4
```

**Answers.** For the question about the present, both stores yielded Company B. The bi-temporal store yielded correct answers to all three questions about the past. For the company and package manager, the overwrite store retained only the current values, Company B and bun, so the model answered "I don't know" (不知道) to all three. One example follows.

```text
  问：2026 年 9 月中旬，小林在哪工作？
    双时间线（取 2026-09-15 那天成立的事实）：2026年9月中旬，小林在A公司工作。  ✓
    覆盖写（只剩最新的值）：          不知道，事实中没有提供小林在2026年9月中旬的工作信息。  ✗
```

**Two timelines.** For the same question, the answer based on valid time was Company B. The answer based on record time was Company A.

```text
  问：2026 年 10 月 20 日那天，小林在哪工作？
    按事实时间（现实中是什么）：小林于2026年10月20日在B公司工作。
    按记录时间（系统当时以为是什么）：2026年10月20日那天，小林在A公司工作。
```

On October 20, the system had yet to record "works at Company B" (it did so on November 20) and still believed "works at Company A" was current. A query by record time therefore returned Company A. This timeline lets you verify after the fact which facts the assistant used to answer on a given date.

## Verifying the Results

1. In "All facts" (全部事实) at the end of the full run log, find the two facts marked "found to be outdated" (发现过时). Check that each fact's `invalid_at` matches the corresponding new fact's `valid_at`.
2. Use the effective dates in the table above to work out which facts `as_of()` and `believed_at()` should each return for 2026-10-20, then compare with the output.
3. The overwrite store yields "I don't know" (不知道) instead of Company B. Check the instruction in `ANSWER_PROMPT` to "answer 'I don't know' if there is no relevant information." Without that instruction, the model may use a current value to answer a question about the past.

## Metrics and Limitations

- An answer counts as correct if it contains the expected term after spaces are removed. The rest of the answer does not affect the score.
- The effective date depends entirely on how the model converts "last month" (上个月). A conversion error produces an incorrect `as_of()` result, and the output does not reveal the error.
- The model checks for contradictions only among currently valid facts. The statements do not say whether "role: frontend" (职位：前端) still applies after the job change. The model kept the fact, but that decision may be wrong in reality.

## Implementation

| Concept in the book | Code location |
| --- | --- |
| Facts are stored as (subject, relation, object) triples and can be traced back to the source conversation | `Edge` and its `source` field in [`run.py`](run.py) |
| Extract facts from conversations and resolve their effective dates | `EXTRACT_PROMPT` and `TemporalFacts.ingest()` |
| Invalidate and retain an older fact when a new fact contradicts it | `INVALIDATE_PROMPT` and `TemporalFacts.ingest()` |
| Query which facts were true in reality at a given time | `TemporalFacts.as_of()` |
| Query which facts the system believed at a given time | `TemporalFacts.believed_at()` |

## Extension Exercises

These changes require live mode. The recordings contain no matching requests once you change the data or prompts.

1. Add the following statement to the end of `EPISODES`: "I stayed at Company B for only two weeks. I've actually gone back to Company A now." Inspect the extraction results and invalidation records.
2. Add "I can also write Python" and check whether the model treats it as contradicting "role: frontend" (职位：前端).
3. Remove the line in `EXTRACT_PROMPT` that instructs the model to convert relative times. Record the effective date it assigns to "last month" (上个月) and the answer to the October 20 question.
4. Add an effective-date field to Lab 2's `memlab` so a question can specify a date in the past.

## Discussion Questions

- If the effective date is incorrect, can the system detect the error? What information could it retain for later verification?
- Retaining invalidated facts indefinitely increases storage use. Under what conditions can the system delete them?

<details>
<summary>Full run log (program output, in Chinese)</summary>

<!-- output:start -->
```text
━━━━ 依次写入四段对话（由模型抽取事实、判断新旧是否矛盾） ━━━━

  [2026-09-01] 对话 1：我在 A 公司做前端。
    新事实：(小林, 就职于, A公司)，从 2026-09-01 起成立
    新事实：(小林, 职位, 前端)，从 2026-09-01 起成立

  [2026-11-20] 对话 2：跟你说一下，我上个月已经跳槽到 B 公司了。
    旧事实失效（不删除）：(小林, 就职于, A公司) 的失效时间设为 2026-10-01
    新事实：(小林, 就职于, B公司)，从 2026-10-01 起成立

  [2026-12-01] 对话 3：B 公司的商城项目用 pnpm 装依赖。
    新事实：(B 公司的商城项目, 使用, pnpm)，从 2026-12-01 起成立

  [2026-12-03] 对话 4：从今天起商城项目改用 bun 了。
    旧事实失效（不删除）：(B 公司的商城项目, 使用, pnpm) 的失效时间设为 2026-12-03
    新事实：(B 公司的商城项目, 使用, bun)，从 2026-12-03 起成立

━━━━ 提问：同一个问题，交给两种存储方式找来的事实，由模型作答 ━━━━

  问：小林现在在哪工作？
    双时间线（取 2026-12-09 那天成立的事实）：小林现在在B公司工作。  ✓
    覆盖写（只剩最新的值）：          小林现在在B公司工作。  ✓

  问：2026 年 9 月中旬，小林在哪工作？
    双时间线（取 2026-09-15 那天成立的事实）：2026年9月中旬，小林在A公司工作。  ✓
    覆盖写（只剩最新的值）：          不知道，事实中没有提供小林在2026年9月中旬的工作信息。  ✗

  问：2026 年 10 月 20 日，小林在哪工作？
    双时间线（取 2026-10-20 那天成立的事实）：2026年10月20日，小林在B公司工作。  ✓
    覆盖写（只剩最新的值）：          不知道，因为事实中没有提供小林在2026年10月20日的工作信息。  ✗

  问：12 月 2 日，商城项目用什么装依赖？
    双时间线（取 2026-12-02 那天成立的事实）：12 月 2 日，B 公司的商城项目使用 pnpm 装依赖。  ✓
    覆盖写（只剩最新的值）：          不知道。  ✗

━━━━ 两条时间线不一样的时候 ━━━━
  问：2026 年 10 月 20 日那天，小林在哪工作？
    按事实时间（现实中是什么）：小林于2026年10月20日在B公司工作。
    按记录时间（系统当时以为是什么）：2026年10月20日那天，小林在A公司工作。
    小林 10 月就换了工作，但直到 11 月 20 日才告诉助手。所以 10 月 20 日那天助手若回答 A 公司，
    并不是系统出错，而是当时还不知道。记录时间这条线就是为了事后能核对“系统当时是怎么认为的”。

━━━━ 全部事实（失效的也都还在，每条都能追溯到来源对话） ━━━━
  (小林, 就职于, A公司)  事实时间 2026-09-01 ~ 2026-10-01  记录于 2026-09-01，2026-11-20 发现过时  来源 对话 1
  (小林, 职位, 前端)  事实时间 2026-09-01 ~ 至今  记录于 2026-09-01  来源 对话 1
  (小林, 就职于, B公司)  事实时间 2026-10-01 ~ 至今  记录于 2026-11-20  来源 对话 2
  (B 公司的商城项目, 使用, pnpm)  事实时间 2026-12-01 ~ 2026-12-03  记录于 2026-12-01，2026-12-03 发现过时  来源 对话 3
  (B 公司的商城项目, 使用, bun)  事实时间 2026-12-03 ~ 至今  记录于 2026-12-03  来源 对话 4
```
<!-- output:end -->

</details>
