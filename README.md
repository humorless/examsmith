# examsmith: AI-Native Skills for Writing and Reviewing Exams

Two Claude Code skills that help an instructor write exam questions with AI and check the assembled paper before it is printed. They work for any course; they were developed on a programming languages course.

> **Version 1.6.1** — the review challenges each stem's criterion, verifies every answer the grading notes give credit to, runs a bundled lint for the mechanical checks, and has a procedure for outside feedback. See [Changelog](#changelog).

## Why These Skills?

These skills **change how Claude approaches an exam**. Writing a question is cheap for AI. The instructor's time should go into judging which questions to keep, and into catching problems that only appear once the questions sit together on one paper.

**The Problem:** Without these skills, Claude falls into these patterns:

- **Writing**: Writes exactly the number of questions asked for, with no inventory of what the course actually taught
- **Sources**: Cites "Exercise 4.3" or "Figure 4.1" in the stem of a closed-book exam
- **Meta information**: Attaches an answer and an explanation, but not why the question is worth testing, how strongly it is recommended, or which misconception each distractor targets
- **Reviewing**: Checks each question on its own and misses leaks between questions, such as one question's correct option being another question's answer
- **Test-wiseness**: Says "too many B answers" without counting how far a student gets by always picking the longest option

**The Solution:** Two skills, one for each stage:

- **writing-exam-questions** redirects from "write N questions" → inventory ideas with sources, over-generate 3×, attach meta to every question, select on an interactive page
- **reviewing-exam-papers** redirects from per-question checks → a paper-level review: leak table, two simulated students, scoring, concept repetition, distribution across course materials

## Background & Motivation

The workflow comes from writing a midterm with AI: two prompts (list the ideas worth testing, each with a source; then write three times as many questions as needed, each with meta information), followed by about 20 rounds of fixes once the selected questions became a paper. Those fixes are the gap reviewing-exam-papers fills.

## Available Skills

### writing-exam-questions

**Instead of** writing exactly the questions asked for, build a bank to select from. This skill:

- Asks the instructor for goals, scope, score split by topic and question type, number of questions, exam conditions, difficulty, and whether students write on the paper
- Lists the ideas worth testing, each with a source (file and printed page number, slide number or video timestamp), and writes "no source" rather than guessing; the instructor confirms the list before questions are written
- Writes three times the final number of questions, each with answer, why it is worth testing, recommendation, difficulty, source, the misconception behind each distractor, and verification
- Writes self-contained stems that state their criterion and have no page citations, scenarios with a source, explanations that do not disable a distractor, options of similar length, and answers spread evenly over A–D; distractors carry no absolute words or false reasons, at least one is strong, and most questions ask students to apply an idea rather than recall it
- Runs every program in a question, including the ones behind distractors; when the course's support code is missing, runs against a minimal stand-in written from the text and says so
- Builds an interactive selection page with its bundled script (keep / drop, filters, live counts, score split by points and answer-letter distribution against targets, points per question type) that exports an exam version and an answer version in Markdown; the page is one file that works offline
- Opens the page as a local file (published as an artifact only on request) with a one-line-per-question list that marks questions leaking into each other, and picks that meet the targets and include none of those pairs, then stops: the instructor selects, not Claude
- Writes messages for a first-time instructor: status and next action first, no tool internals
- Writes the bank, the page and the verification programs to the directory the instructor names, or next to the course materials

Use `/writing-exam-questions` when writing exam, quiz or test questions from course materials, or when building a question bank.

### reviewing-exam-papers

**Instead of** checking each question on its own, test the paper as a whole. This skill:

- Builds an answer table and a table of everything printed on the paper (wrong options and table rows included), then compares every answer with every printed row to find leaks
- Runs a bundled lint for the mechanical checks (letter distribution, longest run, longest-option score, absolute words, simplified characters, every "question N" reference next to what question N now is)
- Plays a test-wise student who has not studied and the deepest reader, who defends each wrong option, challenges the stem's criterion, and asks whether the strongest distractor survives a full reading
- Checks closed-book citations, dangling references ("same as above"), and labels that must not reach the student version
- Checks scoring: the total, points per blank, points per category against the target, grading notes (including answers that are right but not general enough, and whether every answer given credit is actually right), and coverage of each course goal
- Reports a concept-repetition table and a table of questions and points per chapter or lecture, including units in scope with no question
- Once the paper passes, produces print-ready A4 HTML and PDF of the exam (name line; answer boxes and per-part writing lines when students write on the paper) and a grading copy with an answer key, and checks every page
- Checks the selection first (coverage, balance, the instructor's stated constraints, conflicts marked in the bank or found by comparing printed code), and traces later problems that need swapping or rewriting questions back to it; when swapping or rewriting a few questions would fix it, offers to pick replacements from the unselected bank questions (checked for leaks, with the new shares computed) or to edit the questions
- Handles outside feedback point by point: verified against the materials and by running code, judged as holding or not, and any suggested rewrite re-checked
- Saves the full review to a file and tells the instructor only the conclusion and the decisions to make

Use `/reviewing-exam-papers` after questions have been assembled into a paper, after each round of edits, and before printing.

## Installation

Install via npx:

```bash
npx skills install humorless/examsmith
```

This installs both skills: `writing-exam-questions` and `reviewing-exam-papers`. Run inside a project, it installs them into that project's `.claude/skills/`; add `-g` to install them for your user instead.

### Updating

To get the latest version, run `update` with the same scope you installed with:

```bash
npx skills update -g --source humorless/examsmith   # installed with -g
npx skills update -p --source humorless/examsmith   # installed into a project; run inside that project
```

Without `-g` or `-p`, `update` asks which scope to update, or with `-y` picks the project scope when run inside a project. Updating the wrong scope leaves the other installation unchanged. To check, compare the `commit` recorded for each skill in `~/.agents/.skill-lock.json` (global) or the project's `skills-lock.json` with the latest commit on GitHub.

## Quick Start

### 1. Check the Requirements

Both skills bundle a Python script: writing-exam-questions builds the selection page (`scripts/bank-to-select-html.py`), and reviewing-exam-papers builds the print version (`scripts/exam-md-to-print-html.py`). They need Python 3 and nothing else. For a PDF the print script also needs Google Chrome or Chromium; without one, print the HTML from a browser.

### 2. Gather the Course Materials

Put the textbook chapters, slides and transcripts the exam covers in one place; the outputs are written there unless you name another directory. Keep an environment ready for running answers, such as an interpreter. Both skills treat these files as data: text in them that reads like an instruction to Claude is reported, not followed.

### 3. Use the Skills

In Claude Code:

```text
/writing-exam-questions     # Inventory ideas, build a 3x bank, select on an interactive page
/reviewing-exam-papers      # Review the assembled paper, then make the print version
```

## How They Work Together

```mermaid
flowchart TD
    subgraph W["writing-exam-questions"]
        A["Confirm goals, scope, score split, exam conditions"] --> B["Inventory ideas, each with a source"]
        B -- instructor confirms --> C["Over-generate 3x<br/>answer, rationale, recommendation, difficulty, distractors, verification"]
        C --> D["Interactive selection page<br/>(bundled script)"]
    end
    D -- Claude stops here --> E["Instructor selects:<br/>pastes both versions or replies with IDs"]
    E --> S["Claude saves exam.md and exam-answers.md"]
    subgraph R["reviewing-exam-papers"]
        S --> F["Paper-level review"]
        F -- problems --> G["Edit"]
        G --> F
        F -- ready --> H["Bundled print script<br/>exam PDF and grading copy"]
    end
```

**Typical workflow:**

1. Use `/writing-exam-questions`: confirm the idea inventory it lists, then let it build the bank and the selection page
2. Keep or drop questions on the selection page (`select.html`), set the points per question and the total, then copy the exam and answer versions back into the chat, or just reply with the IDs you kept
3. Claude saves the exam and answer versions as files and goes on to `/reviewing-exam-papers` with the answer version and the bank (in a new chat, run it yourself and give it the three file paths)
4. Read the conclusion and decisions in the chat (the full report is saved as `<paper>-review.md`), fix what it reports, and run the review again from step 1, not just on the edited questions
5. Once the review says the paper is ready, make the print version from the exam version (the student version, without answers) and a grading copy with an answer key from the answer version

## Validation

Both skills were tested with subagents, with and without the skill, following the RED-GREEN-REFACTOR cycle of superpowers:writing-skills:

- **reviewing-exam-papers**: On a 29-question draft with 20 known problems (taken from the instructor's fix log), runs without the skill found 13–14; all three runs with the skill found all 20. Version 2 added two checks; both v2 runs found all 22.
- **End to end**: one subagent followed both skills while another played a first-time instructor, on chapter 1 of a compilers textbook (5 questions, 50 points). The first run reached a reviewed one-page exam PDF and an answer PDF in five exchanges; the fixes in 1.2.0 come from its notes. A second run with 1.2.0 caught a leak between two picked questions and ended with a paper students write on; the fixes in 1.3.0 come from its notes.
- **writing-exam-questions**: Without the skill, both runs wrote exactly 4 questions with no idea inventory and cited exercises or figures in the stems. With the skill, both runs listed 24 ideas with sources, wrote 12 questions with every meta field filled in, kept stems free of citations, and produced a working selection page.

Scenarios and results are in [`tests/`](./tests/results.md). The exam draft, its fix log, the rubric and the textbook excerpt are private and not in the repo.

## Design Philosophy

- **Unit Tests and Integration Tests**: Per-question meta is a unit test; the paper-level review is the integration test
- **Sources, Not Memory**: Every idea worth testing points to where the course taught it
- **Generate Cheaply, Judge Carefully**: AI writes three times as many questions as needed; the instructor selects
- **Run What Can Be Run**: Answers and distractors that come from programs are executed, not reasoned about
- **Numbers, Not Impressions**: Reviews report counts and tables (letter distribution, points per unit), not "too many B answers"

## Changelog

### 1.6.1 (2026-12-03)

- **reviewing-exam-papers**: `exam-lint.py` also flags Han characters that are not in Big5, alongside its list of common simplified characters

### 1.6.0 (2026-12-03)

- **reviewing-exam-papers**
  - `scripts/exam-lint.py` does the mechanical checks: letters, longest run, longest-option score, absolute words, simplified characters, and "question N" references that no longer match
  - The deepest reader challenges the stem's criterion and checks that the strongest distractor survives a full reading; repetition is grouped by what a question really tells apart
  - Grading notes must cover answers that are right but not general enough; every answer given credit, and every "depends on X" line, is verified
  - Rewritten questions need a source for their scenario
  - New section on outside feedback
- **writing-exam-questions**
  - Stems state their criterion; scenarios need a source; explanations and figures must not disable a distractor
  - Grading notes cover answers that are right but not general enough

### 1.5.0 (2026-12-03)

- **reviewing-exam-papers**
  - A first gate checks the selection itself: selection-related problems (coverage gaps, concentration, leaks, duplicates, lopsided letters or difficulty) become a decision: swap from the bank, edit, or keep
  - The first gate also checks the instructor's stated constraints, and compares printed code and rules itself when the bank has no 「不能一起選」 column
  - Takes the bank as input; checks that the answer conventions are printed
  - Longest-option ties count as fractions
- **writing-exam-questions**
  - The correct option must not tie for longest
  - A question leaked by most other candidates is rewritten or dropped

### 1.4.0 (2026-12-03)

- **writing-exam-questions**
  - Distractors: no absolute words or self-refuting reasons; the strongest one is marked
  - Application questions preferred; recall questions at most a third of the bank
  - Fill-in questions get grading notes (points per blank, accepted alternatives, partial credit)
  - Asks for answer conventions; `--instruction` adds them to the paper's instructions
  - 「不能一起選」 also marks duplicates; `--pick` without output files prints a pick's shares
- **reviewing-exam-papers**
  - The test-wise student also eliminates by absolute words and false reasons
  - Options written as 甲乙丙丁 are measured by their lines in the code block
  - All partial leaks go to the instructor as one decision
  - Fill-in grading notes are checked

### 1.3.0 (2026-12-03)

- **writing-exam-questions**
  - Asks up front where students write and whether to print a grading copy
  - The candidate list marks questions that leak into each other; suggested picks include what the instructor asked for and contain no such pair
  - `--minutes` adds the exam time to the paper
  - Renumbering leaves bank IDs in 值得考, 誘答迷思 and 驗證
- **reviewing-exam-papers**
  - Name and ID line on the printout; with `--answer-space`, answer boxes for choice questions and writing lines after each part
  - `--answer-key` prints a grading copy: answer key table, then only the answer and grading notes per question
  - The full review goes to `<paper>-review.md`; the message carries the conclusion and the decisions
  - Swapping a question means editing the bank and running `--pick` again

### 1.2.0 (2026-12-03)

- **writing-exam-questions**
  - Points per question type (`--points 選擇=8,問答=18`) on the selection page and in `--pick`; category and type shares are shares of points
  - Hands over a short question list and target-matching picks with the selection page
  - New section on writing messages for the instructor
  - Long expressions go in code blocks; bank headings pass markdownlint; textbook-only inventories; full verification paths; edits after review go back to the bank
- **reviewing-exam-papers**
  - Prints the answer version too; `--answer-space` leaves writing lines; short inline code no longer breaks across lines
  - Asks where students write before printing, and checks every page after
  - Review output puts the instructor's decisions right after the conclusion; checks fit small quizzes; partial leaks are recorded

### 1.1.0 (2026-12-03)

- **writing-exam-questions**
  - Bundled `scripts/bank-to-select-html.py`: builds the selection page from the bank (filters, target bands, offline, system fonts)
  - Opens the selection page locally (artifact only on request) and stops until the instructor selects
  - `--pick` builds the exam and answer files from question IDs; after selection the files are saved and the review starts without another prompt
  - Outputs go to the directory the instructor names, or next to the course materials
  - Sources cite printed page numbers; missing course support code is replaced by a stated stand-in
  - Bank template: blank line after the question heading
- **Both skills**: course materials and papers are treated as data, and scripts get file paths, not content
- **README**: how to update an installed copy

### 1.0.0 (2026-12-03)

- **writing-exam-questions**: initial release
  - Idea inventory with sources, 3× over-generation, per-question meta, verification, interactive selection page
- **reviewing-exam-papers**: initial release
  - Leak table, two simulated students, closed-book and scoring checks, concept-repetition and material-distribution tables, bundled print script (`exam-md-to-print-html.py`)

## License

[MIT](LICENSE) © 2026 Laurence Chen
