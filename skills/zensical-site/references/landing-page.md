# The landing page

Read this when a Zensical site needs a homepage: a new site, a migrated one, or a homepage that is
a plain list of links. The landing page ("Minimal Developer Showcase") is a hero and a few sections
chosen for this project's readers, on Zensical's own header, search, tabs and palette toggle. It is
configured through front matter and one colour; its template and stylesheet are used as shipped.

## Contents

- [What ships](#what-ships)
- [Step 1: Write the brief](#step-1-write-the-brief)
- [Step 2: Choose the sections](#step-2-choose-the-sections)
- [Step 3: Copy the assets](#step-3-copy-the-assets)
- [Step 4: Write docs/index.md](#step-4-write-docsindexmd)
- [Step 5: Set the brand colour](#step-5-set-the-brand-colour)
- [Step 6: Build and check](#step-6-build-and-check)
- [Step 7: The manual review](#step-7-the-manual-review)
- [Front matter reference](#front-matter-reference)
- [Rules](#rules)

## What ships

| File | Goes to | Edited per project |
| --- | --- | --- |
| `assets/overrides/home.html` | `overrides/home.html` | Never |
| `assets/stylesheets/home.css` | `docs/stylesheets/home.css` | Never |
| `assets/stylesheets/brand.css` | `docs/stylesheets/brand.css` | The colour values only |
| `docs/index.md`, written in Step 4 | `docs/index.md` | Yes: it is the content |

`home.html` overrides only the content block, so the header, search, navigation tabs and palette
toggle stay the theme's. The rules in `home.css` style only the homepage
(`.rdt-home`), including after instant navigation; the one exception is the `.only-light` and
`.only-dark` image classes, which work on every page. Both files need
`custom_dir = "overrides"` and the two `extra_css` entries from `assets/zensical.toml`
([config.md](config.md)).

## Step 1: Write the brief

Before any page text, answer five questions about this project. Each answer cites its source (a
`path:line`, a command's real output) or says "stated by the user". Read the code, the docs, the
README and the changelog (when there is one) first; ask the user what they cannot tell you. A
repository rarely records what readers doubt: cite the fact behind a doubt and mark its wording
`(inferred)`.

| Question | A useful answer |
| --- | --- |
| Who is it for? | The person and the situation that brings them here, not "developers" |
| What is its main job? | What it does for that reader every day, in one sentence |
| What would they doubt? | The one to three reasons this reader would close the page, in their words |
| What is unusual? | What this project does that the reader would not expect from others of its kind |
| What is the best real proof? | The one thing that exists today and shows the project doing its main job: an output, a screen, a measured number, a before and after |

Then list the sections (Step 2) in order, and next to each the answer it comes from:

```markdown
# Homepage brief: <project>

- **Tagline:** <one sentence; "unchanged", or the proposed new one> (<source>)
- **For:** <who, in which situation> (<source>)
- **Main job:** <what it does for them every day> (<source>)
- **Doubts:** 1. <doubt> (<source>) 2. ...
- **Unusual:** <what> (<source>)
- **Proof:** <what, and where it comes from>; on the first screen as <section>

| # | Section | Comes from | Shows |
| --- | --- | --- | --- |
| 1 | <section> | <for, main job, doubt 1, unusual or proof> | <the content, with its source> |

<Below the table: the content of a section that needs its own table or list, with sources>

Left out: <a section the reader might expect, and why it is not needed; every caveat known about the
proof or a claim that the page does not mention, and why that does not mislead>
Open: <what only the user can answer>
```

- A section that comes from none of the answers is dropped.
- An existing homepage is a source of facts, not of structure: its sections earn their place again.
- For an application, look for a promo video before you choose the proof ([video.md](video.md)). A
  published one takes the place of the main screenshot.
- Proof that needs new work (a screenshot to retake, an output to capture) goes under "Open", with
  what the page uses until then.
- When writing the page shows that an approved section, tagline or claim does not hold up, change the
  brief and ask again; do not publish wording that the code contradicts because it was approved.
- Show the brief to the user and wait for their approval before writing the page (gate Z7). When the
  site already has a homepage, say so in the brief: the approval then also covers replacing it. The
  brief stays in the conversation or in `<scratch>`; it is not committed.

## Step 2: Choose the sections

The hero is always first. Every other section is optional, and the brief decides which ones the page
has and in which order: first the main job, shown at work, then the biggest doubt.

| Section | Use it when | Written as |
| --- | --- | --- |
| Showcase | One output, one screen, one small table of real values or the project's promo video proves the claim | `<div class="rdt-showcase" markdown>` |
| Install | A short, real command exists. High on the page when trying it is cheap; lower when the reader has to be convinced first | `<div class="rdt-install" markdown>` |
| Step-by-step example | The value shows over several steps, not in one output | A numbered list, each step with its real output |
| Before and after | It replaces something the reader does by hand or with other code today | `<div class="rdt-pair" markdown>` around two blocks |
| How it works | The doubt is about trust, safety or architecture | A short numbered list, or a diagram the project already has (in Mermaid or as an image, never ASCII art) |
| Comparison | Readers already know an alternative, and every cell has a source | A table |
| Gallery | A visual product with three or more screens that show different things, or one screen that supports a section lower on the page (a wide close-up is a plain image instead: the frame crops it) | `<div class="rdt-gallery" markdown>`, one paragraph per screen |
| Limits | A wrong assumption would cost the reader time, money or data, and no other section can say it in passing | At most three lines: what it needs, what it does not do. The rest belongs in the docs |
| Links by goal | Several kinds of reader need different pages next | A plain list, "To do X: page" |
| Cards | Three to six independent capabilities that no other section shows | `<div class="grid cards" markdown>` |

- **Three to five sections** after the hero, showcase and install included. More needs a reason in
  the brief.
- **Proof on the first screen**: at 1440 x 900 the reader sees real proof without scrolling, so the
  section that holds it comes right after the hero.
- **The first screen stands for the whole project.** A reader who sees only that must be able to say
  what the project does for them every day. An unusual detail or an edge case it handles well, however
  impressive, reads as its only feature there: give it a section lower on the page, or one line in a
  section about the main job. For a visual product that is usually its main screen; for a tool that
  measures or reports, a table of its real results is the main job at work.
- Do not say the same thing twice: a capability that an example, a table or the limits already show
  gets no card.
- A section the table does not list is fine when the brief needs one, in plain Markdown.

What directly follows the hero sets the layout on wide screens (60em and up). A showcase stands
beside the hero, and an install block right after it goes under the hero. An install block right
after the hero is centred with it. Anything else gives one left-aligned column. Everywhere else a
section stays where it is written, at full width.

Three complete example sites show three structures. They come from three different briefs, not from
three project types: read the one whose doubt is closest to yours, for its markup, and keep your own
brief's order.

| Example | The doubt it answers | After the hero |
| --- | --- | --- |
| `assets/landing-examples/cli` | "Will it wreck my files?" | Step-by-step example, limits, install |
| `assets/landing-examples/gtk-app` | "What does it look like, and who owns my notes?" | Showcase, install, gallery, cards |
| `assets/landing-examples/library` | "Why not the library I know?" | Before and after, how it works, comparison, install, links by goal |

## Step 3: Copy the assets

Copy `home.html`, `home.css` and `brand.css` to the paths in the table, unchanged. On a site that
already has them, keep its `brand.css`, replace an older `home.css` or `home.html` as
[upgrade-and-audit.md](upgrade-and-audit.md) describes ("Refresh the landing page files"), and remove
project CSS that only the replaced homepage used. If the
project already has `overrides/home.html` or a `docs/index.md` with content, stop and ask: the
existing content moves to a page of its own, or into the new homepage's body. A brief the user
approved as the replacement of that homepage (Step 1) already settles this.

## Step 4: Write docs/index.md

Write the sections of the approved brief, in its order. Every word on the page is a claim (repo-docs'
facts gate applies):

- **Tagline**: what the project does, for whom, in one sentence. Take it from the README or the
  repository description; the README carries the same sentence, in bold (`docstool readme --home`
  checks, and reads only a bold one).
- **Actions**: one primary (getting started, or the store listing for an app) and at most one
  secondary (GitHub, the guide or the API reference); a link to live proof may be one more.
  Each `link` is a page path relative to the site root (`getting-started/`) or a full URL.
- **Showcase**: real output. A terminal session is copied from a real run, a screenshot is of
  the real app, in both themes when it has them ([screenshots.md](screenshots.md)), a promo video has a
  poster and never starts by itself ([video.md](video.md)), a code example runs against the current API, a table holds at most three columns and
  five rows of real values. Never draw a mock-up. Where the
  proof comes from stays in the brief ("Sell it, truthfully" below). Check in the code that the
  product can reach the state a demo screen shows: fixtures can show an action that the product
  refuses. Demo numbers are never presented as a measurement. A long file (a
  service's compose file) is shown as an excerpt through a snippet section (below). When there
  is nothing short enough to show, drop the showcase and its wrapper.
- **Install**: the commands from the project's own install docs, at most four tabs. A service
  pulls its compose file in with `--8<-- "compose.yaml"` instead of copying it.
- **Comparison and limits**: each cell and each limit has a source in the brief, for the other tool
  too: its docs at a stated version. No source, no row.
- **Cards**: three to six, 15 to 25 words each, each one a capability the code has. Icons are
  `:lucide-<name>:{ .lg }`. Use `grid cards` for capabilities only: docstool compares their titles
  with the README's features.

### Sell it, truthfully

The homepage persuades; the docs explain; the brief holds the evidence. A reader gives it a minute, so
each line earns the next one.

- **Lead with what the reader gets.** Headings state a benefit or a result ("Alerts that stay quiet
  when nothing is wrong"), not a topic ("Alerting"), and the text speaks to "you". Implementation
  appears only when it is the reason to believe the benefit.
- **Keep it short.** One or two sentences introduce a section, and a list item is one line or two.
  What needs more goes to the docs, behind one link.
- **Keep the evidence off the page.** No test names, run counts, fixtures, commit or file references,
  and no sentence about how a value was obtained. The brief has the source of every claim; the page
  may have one link such as "See the full results".
- **Word the claim so that it is true without a footnote.** When a claim needs a disclaimer, narrow
  the claim, or use other proof. "Within 5 % of iperf3" is complete when it is the speeds that were
  compared; a separate check that failed belongs on the page only if the page claims what it tested.
- **Keep a caveat only when its absence would mislead**: the reader would decide otherwise, or lose
  data, money or security. Say it once, plainly, where the decision is made ("Needs access to the
  Docker socket"). Limits that belong to installing can stand beside the install block instead of in a
  section of their own. A screenshot of the real interface with sample data needs no label.
- **Never** invent, exaggerate, or hide something that passes the test above. List what you left off
  the page in the brief under "Left out", so that the owner sees it.

Keep the `<div ... markdown>` wrappers of Step 2: the layout works by their classes, and docstool finds
the install command by `rdt-install`. A blank line after the opening tag and before the closing one
is required.

The heading of a section goes above its wrapper. A showcase beside the hero is the exception: a
heading and a sentence of context, when it needs them, go inside its wrapper, above or below the
output. One screen lower on the page is a gallery of one: a showcase there would show it at its full
height.

A pair holds two code blocks, each with a title. A gallery holds one paragraph per screen: the light
image, the dark image, then a caption:

````markdown
<div class="rdt-pair" markdown>

```sh title="Before"
<what the reader does today>
```

```sh title="After"
<the same with this project>
```

</div>

<div class="rdt-gallery" markdown>

![Search results for "tide"](assets/search-light.png){ .only-light }
![Search results for "tide", dark style](assets/search-dark.png){ .only-dark }
Search: title matches come first.

</div>
````

### A long file: show a section of it

A snippet section includes part of a repository file, so the excerpt stays the file's own text.
Mark the part in the file with two comments:

```yaml
# --8<-- [start:service]
services:
  app:
    image: ghcr.io/<owner>/<repo>:<tag>
    ports: ["8080:8080"]
# --8<-- [end:service]
volumes:
  data: {}
```

and include the section by name in the showcase:

````markdown
```yaml
--8<-- "compose.yaml:service"
```
````

The marker lines do not appear on the page. With the template's `check_paths = true`, a section
name the file does not have fails the build; a missing end marker does not: the excerpt then runs
to the end of the file (checked on Zensical 0.1.7 with pymdown-extensions 13.1.2). Formatters and
linters see the markers as ordinary comments and can move or delete them. Put the end marker
before the next top-level key, and after formatting the file rebuild with `--strict` and look at
the excerpt on the built page.

## Step 5: Set the brand colour

Use the project's colour: its logo, its app icon (`data/icons/`), or an accent already in its
CSS. When there is none, propose one and let the user choose (gate Z3). Put the light value and a
lighter dark-scheme value into `brand.css` and check them:

```sh
python3 -I <skill-dir>/scripts/docstool.py contrast '<light>' --slate '<dark>'
```

Every row must be `ok`.

## Step 6: Build and check

```sh
export UV_PROJECT_ENVIRONMENT=<scratch>/venv
uv run --locked --project <repo>/tools/docs \
  python3 -I <skill-dir>/scripts/docstool.py site-build --root <repo> --out <scratch>/site
python3 -I <skill-dir>/scripts/docstool.py check --root <repo> --built <scratch>/site
```

Then open `<scratch>/site/index.html` and confirm: one `h1` (the project name), both sidebars
hidden, the tabs, search and palette toggle present, and no hero on any other page.

## Step 7: The manual review

The toolkit's automated tests cover contrast, keyboard order, reduced motion, rendering without
JavaScript and phone width for its own examples; a project's page still needs a person. Take the
screenshots with the bundled script, from the Step 6 build:

```sh
uv run --no-project --with playwright==1.65.2 \
  python3 -I <skill-dir>/scripts/screenshots.py <scratch>/site <scratch>/shots --prefix /<repo>/
```

`--prefix` is the path of `site_url` (`/` for a site at the root of its domain). The script
serves the build on 127.0.0.1 and writes six full-page PNGs into `<scratch>/shots`:
`home-<scheme>-<width>.png` at 1440, 768 and 390 pixels, in the light and the dark scheme. It
refuses an output directory inside the build, which would break the `site-build` stamp. It needs
Playwright's Chromium once (`uv run --no-project --with playwright==1.65.2 playwright install
chromium`), or `--browser <path>` to a local Chrome or Chromium. The browser is told to load
nothing but the served site (no fonts or scripts from other origins, no service workers); this is
not a network sandbox. Exit 1 means the page is wider than the window at a width and scheme it
names: fix that first. Exit 3 means the browser failed (Chromium not installed, a wrong
`--browser`, a page that timed out), not the page; exit 2 is a wrong argument or a homepage that
did not load under `--prefix`. Then ask the user to review the six images for:

- the first screen: the proof the brief names is visible in the top 900 pixels at 1440;
- the layout at each width: nothing cut off, a showcase beside the hero only on wide screens;
- both schemes: the accent readable, the screenshots or logo matching the scheme;
- keyboard use in a real browser: Tab reaches the buttons, the install tabs and every link in the
  order of the page, and the focus ring is always visible;
- a video, when there is one: the script shows only its poster, so it has to be played on the page, with
  the sound on;
- a screen reader pass (Orca, VoiceOver or NVDA) over the hero and the sections;
- the motion: a short fade of the hero, nothing else.

Report these as reviewed by the user, never as automated.

## Front matter reference

```yaml
---
title: Home                 # the navigation label and the browser title
template: home.html
hide: [navigation, toc]
home:
  name: ferrule             # optional; default site_name
  text: Batch renames you can review   # optional second line of the h1
  tagline: Rename thousands of files safely, with a preview of every change.
  logo: assets/logo.svg     # optional, relative to docs/
  logo_dark: assets/logo-dark.svg      # optional; default logo
  actions:
    - { text: Get started, link: getting-started/, primary: true }
    - { text: GitHub, link: https://github.com/<owner>/<repo> }
---
```

Take screenshots in the light and the dark theme when the project has both
([screenshots.md](screenshots.md)): one image each, marked with a class `home.css` reads:

```markdown
![Main window](assets/shot-light.png){ .only-light }
![Main window, dark style](assets/shot-dark.png){ .only-dark }
```

The classes need the current `home.css`: on a site whose copy has no `img.only-light` rule, replace
that copy with the shipped file first, or both images show. The theme's own marker, `#only-light` or
`#only-dark` at the end of the address, works too, but link checkers read it as a broken fragment.
Every image needs alt text; the logo's is empty because the name follows it. The template's
`glightbox` plugin opens a screenshot full size on a click ([config.md](config.md)), so use the
original resolution, not a thumbnail.

## Rules

- Never edit `home.html` or `home.css` for one project, and never add `<style>` to the page.
  A layout need they do not meet is a change to the toolkit.
- One accent colour, from `brand.css` or the palette. No gradients, no second accent.
- No JavaScript of the project's own on the page. Install tabs are the theme's content tabs and
  screenshots are links the theme's lightbox enhances: both work without it.
- The hero is first; the approved brief sets the other sections and their order.
- The tagline, the card titles (when there are cards) and the first install command stay in step with
  the README (`docstool readme --home
  docs/index.md`, repo-readme skill).
