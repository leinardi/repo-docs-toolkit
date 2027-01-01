# Writing rules

Read this when you draft or edit prose in someone's docs. These are the rules whose breach changes
what a reader does; general style is the repository's own, found with the probes at the end.

## Contents

- Rules that change meaning
- Commands and code
- Diagrams
- Local style probes
- What not to do

## Rules that change meaning

| # | Rule | Why |
| --- | --- | --- |
| W1 | Put a warning before the step it guards, in the same section | A reader stops reading once the step works |
| W2 | Keep "must", "never", "do not" and "only" exactly as strong as the source | Softening a requirement changes behaviour |
| W3 | One term per concept, the one the code and UI use | A synonym reads as a different thing |
| W4 | State conditions before the action: "On macOS, run ..." | Readers act on the first clause |
| W5 | Name versions, platforms and limits explicitly; no "recent", "modern", "fast" | Vague qualifiers cannot be verified |
| W6 | Write the default value, not "the default" | Readers need the value to decide |
| W7 | Say what happens on failure when the code defines it (exit code, message) | Readers need to recognise the failure |
| W8 | Use the present tense for current behaviour; date anything historical | Mixed tense reads as current |
| W9 | Make every link text say where it goes; no "here" or "this page" | Links are scanned, not read |
| W10 | Give every image alt text that says what it shows | Screen readers, and the image may not load |
| W11 | Use numbered lists for ordered steps, bullets only when order does not matter | Order is an instruction |
| W12 | Keep one action per numbered step | Combined steps get half-done |
| W13 | Quote UI labels and messages exactly, in the case the program uses | Readers search for the exact text |
| W14 | Do not promise what the code does not enforce ("safe", "always", "guaranteed") | It becomes a false claim |
| W15 | Mark unknowns as `TODO(verify: ...)`, never paper over them | See evidence.md |
| W16 | Draw diagrams of boxes and arrows in Mermaid, never in ASCII or box-drawing characters (see Diagrams) | Text art falls out of line at the first rename, and then shows wrong relations |
| W17 | Take a screenshot in both the light and the dark theme when the project has both and the docs are a site with a theme toggle; the zensical-site skill's screenshots reference has the markup | One image looks wrong in the other scheme |

## Commands and code

- Shell examples use the fence info string the repository already uses (`sh`, `bash`, `console`).
  When a block shows a prompt (`$`), output lines carry none.
- Placeholders follow the repository's existing form (`<name>`, `NAME`, `{name}`). When it has none,
  use `<name>` and say what to put there the first time it appears.
- Every command is copy-pasteable: no smart quotes, no trailing prompts, line continuations that
  work in the shell named in the fence.
- Commands that change the system (install, delete, flash, publish) are preceded by what they
  change.
- Code blocks are byte-exact copies of the repository file or the program's output when they claim
  to be one. When a block shows a file the repository has, prefer including it with the site's
  snippet syntax over pasting a copy that will drift.

## Diagrams

Write every new diagram (architecture, data flow, sequence, states, entities) as a `mermaid`
fence. GitHub renders it in Markdown files, and a Zensical site does with its default
`markdown_extensions`:

````markdown
```mermaid
flowchart TB
    app["<b>app</b><br>views, settings"]
    engine["<b>engine</b><br>scheduler, records"]
    app -- commands --> engine
    engine -- events --> app
```
````

- ASCII diagrams already in the docs are not a house style to match. When your task changes what one
  shows, redraw it in Mermaid; otherwise leave it and name it in the report.
- A redraw keeps every box, label, arrow and arrow direction that the change does not affect, and the
  report lists what was added, removed or corrected. Each box and arrow is a claim, like a sentence:
  check it against the code.
- Prefer flowchart, sequence, class, state and entity-relationship diagrams: Zensical themes only
  these. Set no colours of your own, so that the light and dark schemes both work.
- Put labels in double quotes when they hold punctuation such as `(`, `:` or `/`.
- Say in the text next to the diagram what the reader should take from it.
- Before you add the first one to a Zensical site, read its config. An explicit
  `markdown_extensions` replaces the defaults, so it must list `pymdownx.superfences` with the
  `mermaid` custom fence, or readers see the source; `docstool site-audit` (zensical-site skill)
  reports `extension-missing`, and you propose adding the fence. When the config sets no
  `markdown_extensions`, add nothing: a list with only that entry turns off admonitions, tabs and
  task lists, and a strict build does not notice.
- On a site that another generator builds (MkDocs, Docusaurus, Sphinx), confirm in its config or in a
  page that already has a diagram that it renders Mermaid. MkDocs does not by default, even when
  `mkdocs.yml` sets no `markdown_extensions`. When the site does not render it, propose the setup
  before you add or redraw a diagram.
- Text stays text when it does not show relations between boxes: directory trees, program output,
  the layout of a user interface (window, page or terminal mockups), byte or bit layouts, and any
  drawing whose meaning is position or scale, such as a pinout or a plot. A diagram inside a source
  comment, or in a file whose reader shows no Mermaid, stays as it is too.
- When a written style guide or the user asks for another format, use that one.

## Local style probes

Run these before your first edit and match what wins. A habit that is inconsistent across the
docs is not a rule; follow the file you are editing, and mention the inconsistency in the report.

| Question | How to find out |
| --- | --- |
| Line wrap | `house_style.wrap_p95` in the inventory, the markdownlint `line-length` setting in `doc_tooling` |
| List marker, fence style, heading case | `house_style` in the inventory |
| Spelling (US or UK), product names, terms | Count variants across the docs, for example `grep -rio "colou\?r" docs \| sort \| uniq -c` |
| Admonition syntax | The site config's extensions; existing `!!! note` or `> [!NOTE]` blocks |
| Second person or "we" | The first paragraphs of the three most-linked pages |
| A style guide | `CONTRIBUTING.md`, `STYLE.md`, `docs/style*`, `.vale.ini` |

A written style guide in the repository outranks this file.

## What not to do

- Do not add marketing words (powerful, seamless, blazing), emoji or exclamation marks the
  repository does not already use.
- Do not reflow paragraphs you did not change, and do not "tidy" tables, headings or lists outside
  the task.
- Do not translate or change the language of a page.
- Do not turn a reference table into prose, or prose into bullets, unless that is the task.
