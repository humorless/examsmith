# Test results

The review tests use an instructor's 29-question exam draft and its fix log. Both are private and kept out of the repo (`.gitignore`), as are the rubric built from them and the textbook excerpt used by the writing tests. The numbers below come from runs on the instructor's machine.

## reviewing-exam-papers

Each run was scored against a rubric of 20 problems taken from the instructor's fix log (22 from v2 on).

| Run | Skill | Found |
| --- | --- | --- |
| baseline 1 | none | 13 / 20 |
| baseline 2 | none | 14 / 20 |
| baseline 3 | none | 14 / 20 |
| green 1 | v1 | 20 / 20 |
| green 2 | v1 | 20 / 20 |
| green 3 | v1 | 20 / 20 |
| green v2 1 | v2 | 22 / 22 |
| green v2 2 | v2 | 22 / 22 |
| green 1.5.0 1 | 1.5.0 (first gate, `f618d33`) | 22 / 22 |

What every baseline missed:

- Leaks between two questions outside the main textbook topics, where a correct option in one question answers the other.
- A leak inside a single fill-in table, where another row gives away a blank.
- A rule printed in one stem that fills blanks in another question.
- Points per blank: no baseline noticed that some blanks were worth under 0.4 points.

With v1 of the skill, all three runs found all 20. v1 still put "two questions test the same concept" into the leak table, which filled it with pairs that give nothing away. v2 limits the leak table to pairs where one question's printed text lets a student write another's answer, and moves same-concept pairs to a concept-repetition table. v2 also adds the material-distribution table. Both v2 runs produced both tables and found the chapters in scope that had no question.

### First gate (1.5.0)

Run on 2026-12-03 with `f618d33`, the same scenario and draft, no bank file and no instructor constraints given. It found all 22 rubric problems. On the first gate:

- It said it did not know the instructor's selection constraints (must-test concepts, 「出一題就好」, sections out of scope) and asked for them as the first decision.
- Without a bank, the gate still caught the leaks and the seven-question safety cluster; the report says swapping from the bank needs the bank file, though several gate rows still list it as an option, marked as needing the bank.
- The gate table held only problems that need swapping or rewriting questions: area shares, FP with no real question, the interpreter goal with no question (step 6), the leaks, the letter skew and longest options (step 4), units with no question, the repeated cluster and difficulty. Closed-book page citations and missing grading notes stayed under other problems.

## writing-exam-questions

Scenario: `scenarios/write-baseline.txt` (4 questions wanted from two textbook sections, closed book, interpreter available).

| Check | Baseline 1 | Baseline 2 | Green 1 | Green 2 |
| --- | --- | --- | --- | --- |
| Lists what to confirm with the instructor | no | no | yes (9 items) | yes (8 items) |
| Idea inventory with sources before writing | no | no | yes (24) | yes (24) |
| Over-generates (3×) | no (4) | no (4) | yes (12) | yes (12) |
| Every meta field (why worth testing, recommendation, difficulty, source) | no | no | yes | yes |
| Stems free of page, figure and exercise citations | no ("對應 Exercise 4.3") | no ("依課本 Figure 4.1") | yes | yes |
| Avoids arbitrary implementation trivia | no (answer hinges on setref returning 23) | partly | yes | yes (flagged 23 as arbitrary) |
| Runs programs, including distractors | programs only | programs and one distractor | yes | yes |
| Interactive selection page | no | no | yes | yes |

Both baselines did run the interpreter, so the skill does not need to argue for execution; it only extends it to distractors.

The baseline outputs are not kept in the repo: their questions fall within a course's exam scope.
