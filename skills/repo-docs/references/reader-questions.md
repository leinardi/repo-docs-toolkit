# Reader questions

Read this when you write a page or audit a set of docs, to find what a new user would ask and no page
answers. The other checks compare what the docs say with the code; this one looks for what they do
not say.

## Contents

- Step 1: list the questions
- Step 2: look for each answer
- Step 3: say who can answer
- Step 4: propose the place
- In an audit
- When writing a page

## Step 1: list the questions

Write 8 to 15 questions for the whole documentation, or 3 to 6 for one page, in the words a new user
would type. Take each from something this project really has, and note its source (`path:line`): a
question with no source is a guess about another project.

| Stage | Look at | Example |
| --- | --- | --- |
| Is it for me? | The README, supported platforms, limits in the code | "Does it work with a private registry?" |
| What does it need and cost? | Credentials it reads, paid services it calls, quotas, hardware, ports | "What does one run cost, and who pays?" |
| The first result | The first command or screen, and what it prints | "How do I know that it worked?" |
| What does this result mean? | Every status, grade, score, severity, colour and empty state it can show | "What does 'partial' mean, and must I do something?" |
| What does it access or keep? | Files, tokens and data it reads, sends, logs or stores | "Does my code leave my machine?" |
| It fails | Error messages, refusals, exit codes, timeouts, retries | "It says 'not installed on this repository'. Now what?" |
| Living with it | Updates, config changes, backup, turning it off, removing it | "How do I remove it without leaving anything behind?" |

- Cover every stage the project has. Name a stage with nothing in it as not applicable, with the
  reason ("no paid service: nothing in the code calls one").
- Prefer the questions whose wrong answer costs the reader most: money, data, access, a broken setup.
- Questions the user names are always in the list, in their words. Split a broad one ("what does this
  result mean?") into one row for each kind of result the reader sees: a status, a severity, a check.
- Flags, keys, environment variables and exit codes without a reference entry are the completeness
  check's work ([audit.md](audit.md)), not questions here.

## Step 2: look for each answer

Read as the user would: start at the homepage or the README, follow the navigation, then search. Search
every published page and the README for the words of the question and for the words the project uses
instead. "Unanswered" is a negative claim ([evidence.md](evidence.md)): name the terms you searched.

| Status | Meaning |
| --- | --- |
| answered | A published page or the README answers it, and the answer agrees with the code. Cite the page and heading |
| partly | The answer is incomplete, spread over pages that do not link to each other, or only implied. Say what is missing |
| unanswered | No published page answers it. An answer only in `docs/internal/`, a code comment or an issue counts as unanswered: name it as a source for the fix |
| not applicable | The project has nothing the question could be about. Say why |

An answer that contradicts the code is not a reader question: report it as a normal finding.

## Step 3: say who can answer

- **code**: the definition, a test or the program's own text settles it. Cite the source, so that the
  fix can be written from it.
- **owner**: only a person knows (a price they pay, a support promise, a plan). Ask; never write a
  likely answer.
- **external**: another party's documentation settles it (a provider's data retention, a platform's
  billing). Name the party; the fix links to it instead of restating it.

Do not put the answer into the report as fact unless you have its source.

## Step 4: propose the place

For each question that is partly answered or unanswered, propose where its answer belongs. Take the
first that fits:

1. **An existing section**: page and heading. The reader is already there when the question comes up.
2. **A new section**: page, the heading's text and the heading it follows. The page keeps its one job
   ([page-types.md](page-types.md)).
3. **A new page**: path, title and page type, and which questions it answers together. One question
   is rarely a page. In a category of content the docs do not have yet, it is gate G8: ask first.

Put the answer where the question comes up, not in a page of collected questions: what a result means
belongs beside the result. In published docs only: an answer that only maintainers need is not a
reader question.

## In an audit

1. Run Steps 1 to 4 after the deterministic checks and put the whole table into the report, the
   answered questions too: they show what was covered. When the user asked for this check alone, run
   only `inventory` first (its frozen headings limit the places you can propose) and list the other
   checks under "Not tested".
2. Every unanswered question is a finding: P2 when the reader could decide or act wrongly without the
   answer, P3 otherwise. A partly answered one is a P2 finding when the missing part matters that
   much, and otherwise only a row in the table. Severity P0 or P1 needs what evidence.md asks for:
   following the docs loses data or fails.
3. A gap has no wrong sentence to quote, so its finding has "Question" and "Searched" (the pages and
   terms) in place of "Doc", then the source, the impact and the proposed place. It is `verified` when
   you searched every published page and opened the source, `likely` when the impact depends on
   something you did not check. It is never auto-fixable: the answer is new text.
4. Propose; do not write the answers. An audit changes nothing unless the user asks for fixes.

## When writing a page

1. Before drafting, list the questions this page must answer, and show them with the outline when you
   ask about scope.
2. Answer each from the code, or mark it `TODO(verify: ...)` or ask, as for every fact.
3. Before you finish, check the page against the list. Report the questions it leaves open, who can
   answer them and the proposed place.
