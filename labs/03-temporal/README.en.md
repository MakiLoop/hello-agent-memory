[简体中文](README.md) | **English**

# Lab 3: Time-Aware Facts

> Corresponds to [Section 7.3: The knowledge graph approach — Zep (Graphiti)](https://makiloop.github.io/hello-agent-memory/en/part2/c7#p2-c5-s3) and [Section 4.2: Maintenance flow — managing memories](https://makiloop.github.io/hello-agent-memory/en/part2/c4#p2-c2-s2).

On September 1, Lin says he works at Company A. On November 20, he says, "I moved to Company B last month." If the memory store keeps only the latest value, the assistant has no evidence for answering "Where did Lin work in mid-September 2026?" Consider a second question. On October 20, Lin already worked at Company B, but the assistant did not know that yet. How should the system record what the assistant believed at the time? This lab follows Zep's bi-temporal approach (two timelines) for each fact and compares it with an overwrite store that keeps only the latest value.

## Experiment Design

### Input

| Date | Lin says |
| --- | --- |
| 2026-09-01 | I work on the frontend at Company A. |
| 2026-11-20 | Just so you know, I moved to Company B last month. |
| 2026-12-01 | Company B's shop project installs dependencies with pnpm. |
| 2026-12-03 | Starting today, the shop project uses bun instead. |

### Writing Facts

Each statement goes through two steps.

1. **Extraction** (`EXTRACT_PROMPT`). The model extracts (subject, relation, object) triples and their effective dates, `valid_at`. The prompt provides the date of the statement and asks the model to convert relative expressions such as "last month" and "today" to specific dates. If only the month is known, the model uses the 1st of that month. The prompt also supplies existing subject and relation names and asks the model to reuse them for the same entities and relations.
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

Both stores receive the four questions. The bi-temporal store uses `as_of(t)` to retrieve facts valid on day t and includes their effective dates. The overwrite store provides all current values. The answer prompt supplies today's date (2026-12-09) and instructs the model to answer "I don't know" if the facts contain no relevant information.

| Question | Date used to retrieve facts | Required in a correct answer |
| --- | --- | --- |
| Where does Lin work now? | 2026-12-09 | Company B |
| Where did Lin work in mid-September 2026? | 2026-09-15 | Company A |
| Where did Lin work on October 20, 2026? | 2026-10-20 | Company B |
| On December 2, what did the shop project use to install dependencies? | 2026-12-02 | pnpm |

The lab also answers "Where did Lin work on October 20, 2026?" using two queries. `as_of("2026-10-20")` retrieves facts by valid time. `believed_at("2026-10-20")` retrieves only facts the system had recorded by that date and did not yet know had expired.

## Running the Lab

```bash
python labs/03-temporal/run.py --lang en
```

Without `--lang en`, the lab runs in Chinese, with the Chinese statements and prompts.

The lab uses replay mode when no model is configured. See [the lab overview](../README.en.md#configure-a-model) for setup instructions. One run in live mode takes about 17 model calls, including 4 for extraction, 3 for invalidation, 8 to answer the four questions with both stores, and 2 to compare the timelines.

## Recorded Results

The English run was recorded on 2026-12-10 with deepseek-v4.1-flash. The [Chinese guide](README.md) describes the Chinese run, recorded on 2026-12-08.

**Writing facts.** The model extracted five facts from the four statements. It converted "last month" in the November 20 statement to 2026-10-01. It judged that "works at Company B" contradicted "works at Company A", so the Company A fact received an `invalid_at` of 2026-10-01 and an `expired_at` of 2026-11-20. The December 3 statement about switching to bun invalidated the pnpm fact on 2026-12-03. The model found no contradiction for "works on frontend", so that fact stayed valid.

```text
  (Lin, works at, Company A)  valid 2026-09-01 ~ 2026-10-01  recorded 2026-09-01, found outdated 2026-11-20  source Conversation 1
  (Lin, works on, frontend)  valid 2026-09-01 ~ now  recorded 2026-09-01  source Conversation 1
  (Lin, works at, Company B)  valid 2026-10-01 ~ now  recorded 2026-11-20  source Conversation 2
  (Company B's shop project, installs dependencies with, pnpm)  valid 2026-12-01 ~ 2026-12-03  recorded 2026-12-01, found outdated 2026-12-03  source Conversation 3
  (Company B's shop project, installs dependencies with, bun)  valid 2026-12-03 ~ now  recorded 2026-12-03  source Conversation 4
```

**Answers.** For the question about the present, both stores answered Company B. The bi-temporal store answered all three questions about the past correctly. The overwrite store kept only the current values, Company B and bun, and got all three wrong: it answered "I don't know" to the two questions about where Lin worked, and "bun" to the question about December 2. One example follows.

```text
  Q: Where did Lin work in mid-September 2026?
    Two timelines (facts that held on 2026-09-15): Lin worked at Company A in mid-September 2026.  ✓
    Overwrite (only the latest values remain): I don't know.  ✗
```

**Two timelines.** For the same question, the answer based on valid time was Company B, and the answer based on record time was Company A.

```text
  Q: Where did Lin work on October 20, 2026?
    By valid time (what was true in reality): Lin worked at Company B on October 20, 2026.
    By record time (what the system believed then): Lin worked at Company A on October 20, 2026.
```

On October 20, the system had yet to record "works at Company B" (it did so on November 20) and still believed "works at Company A" was current. A query by record time therefore returned Company A. This timeline lets you verify after the fact which facts the assistant used to answer on a given date.

## Verifying the Results

1. In "All facts" at the end of the full run log, find the two facts marked "found outdated". Check that each fact's `invalid_at` matches the corresponding new fact's `valid_at`.
2. Use the effective dates in the table above to work out which facts `as_of()` and `believed_at()` should each return for 2026-10-20, then compare with the output.
3. For the two questions about where Lin worked, the overwrite store answers "I don't know" instead of Company B. Check the instruction in `ANSWER_PROMPT` to "answer 'I don't know' if there is no relevant information." Without that instruction, the model may use a current value to answer a question about the past.

## Metrics and Limitations

- An answer counts as correct if it contains the expected term after spaces are removed. The rest of the answer does not affect the score.
- The effective date depends entirely on how the model converts "last month". A conversion error produces an incorrect `as_of()` result, and the output does not reveal the error.
- The model checks for contradictions only among currently valid facts. The statements do not say whether "works on frontend" still applies after the job change. The model kept the fact, but that decision may be wrong in reality.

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
2. Add "I can also write Python" and check whether the model treats it as contradicting "works on frontend".
3. Remove the line in `EXTRACT_PROMPT` that instructs the model to convert relative times. Record the effective date it assigns to "last month" and the answer to the October 20 question.
4. Add an effective-date field to Lab 2's `memlab` so a question can specify a date in the past.

## Discussion Questions

- If the effective date is incorrect, can the system detect the error? What information could it retain for later verification?
- Retaining invalidated facts indefinitely increases storage use. Under what conditions can the system delete them?

<details>
<summary>Full run log (program output)</summary>

<!-- output:start -->
```text
━━━━ Write the four conversations in order (the model extracts facts and judges whether new and old facts conflict) ━━━━

  [2026-09-01] Conversation 1: I work on the frontend at Company A.
    New fact: (Lin, works at, Company A), holds from 2026-09-01
    New fact: (Lin, works on, frontend), holds from 2026-09-01

  [2026-11-20] Conversation 2: Just so you know, I moved to Company B last month.
    Old fact invalidated (not deleted): invalid_at of (Lin, works at, Company A) set to 2026-10-01
    New fact: (Lin, works at, Company B), holds from 2026-10-01

  [2026-12-01] Conversation 3: Company B's shop project installs dependencies with pnpm.
    New fact: (Company B's shop project, installs dependencies with, pnpm), holds from 2026-12-01

  [2026-12-03] Conversation 4: Starting today, the shop project uses bun instead.
    Old fact invalidated (not deleted): invalid_at of (Company B's shop project, installs dependencies with, pnpm) set to 2026-12-03
    New fact: (Company B's shop project, installs dependencies with, bun), holds from 2026-12-03

━━━━ Questions: the model answers each question from the facts that each kind of storage finds ━━━━

  Q: Where does Lin work now?
    Two timelines (facts that held on 2026-12-09): Lin works at Company B.  ✓
    Overwrite (only the latest values remain): Lin works at Company B.  ✓

  Q: Where did Lin work in mid-September 2026?
    Two timelines (facts that held on 2026-09-15): Lin worked at Company A in mid-September 2026.  ✓
    Overwrite (only the latest values remain): I don't know.  ✗

  Q: Where did Lin work on October 20, 2026?
    Two timelines (facts that held on 2026-10-20): Lin worked at Company B on October 20, 2026.  ✓
    Overwrite (only the latest values remain): I don't know.  ✗

  Q: On December 2, what did the shop project use to install dependencies?
    Two timelines (facts that held on 2026-12-02): The shop project used pnpm to install dependencies.  ✓
    Overwrite (only the latest values remain): The shop project used bun to install dependencies.  ✗

━━━━ When the two timelines differ ━━━━
  Q: Where did Lin work on October 20, 2026?
    By valid time (what was true in reality): Lin worked at Company B on October 20, 2026.
    By record time (what the system believed then): Lin worked at Company A on October 20, 2026.
    Lin changed jobs in October but did not tell the assistant until November 20. So if the assistant answered Company A on October 20,
    the system was not wrong; it simply did not know yet. The record-time timeline lets you check afterwards what the system believed at the time.

━━━━ All facts (invalidated ones are still here, and each traces back to its source conversation) ━━━━
  (Lin, works at, Company A)  valid 2026-09-01 ~ 2026-10-01  recorded 2026-09-01, found outdated 2026-11-20  source Conversation 1
  (Lin, works on, frontend)  valid 2026-09-01 ~ now  recorded 2026-09-01  source Conversation 1
  (Lin, works at, Company B)  valid 2026-10-01 ~ now  recorded 2026-11-20  source Conversation 2
  (Company B's shop project, installs dependencies with, pnpm)  valid 2026-12-01 ~ 2026-12-03  recorded 2026-12-01, found outdated 2026-12-03  source Conversation 3
  (Company B's shop project, installs dependencies with, bun)  valid 2026-12-03 ~ now  recorded 2026-12-03  source Conversation 4
```
<!-- output:end -->

</details>
