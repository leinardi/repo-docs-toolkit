# Upgrading and auditing a site

Read this when a project's Zensical version is bumped, when Dependabot or Renovate proposes a
new one, or when the user asks whether an existing site is set up well. Facts are for Zensical
0.1.7; `site-audit` reports a lock that pins another version (`zensical-version`).

## Contents

- [Auditing an existing site](#auditing-an-existing-site)
- [What site-audit reports](#what-site-audit-reports)
- [Upgrading Zensical](#upgrading-zensical)
- [Refresh the landing page files](#refresh-the-landing-page-files)
- [Changes to watch](#changes-to-watch)

## Auditing an existing site

An audit changes nothing; it ends with a report and offered fixes.

**Step 1: the read-only checks.** None of them builds anything:

```sh
python3 -I <skill-dir>/scripts/docstool.py site-audit --root <repo>
python3 -I <skill-dir>/scripts/docstool.py check --root <repo>
python3 -I <skill-dir>/scripts/docstool.py contrast '<brand colour>' --slate '<dark value>'
```

The brand colour is the palette's `primary`: a named colour, or with `primary = "custom"` the
`--md-primary-fg-color` value in the project's `extra_css` (the palette's `accent` key is a
different, secondary colour). Pass `--slate` only when the CSS sets a dark-scheme value; without
it, `contrast` checks the one colour on both backgrounds. The "white text on the accent fill" row
matters even without a landing page when the site uses `variant = "classic"`, whose header bar
is that fill. For a named
colour you cannot resolve to a value, skip `contrast` and say so under "Not tested".

**Step 2: one strict build**, with the user's agreement (Z6), into `<scratch>`:

```sh
python3 -I <skill-dir>/scripts/docstool.py site-build --root <repo> --out <scratch>/site
```

If it fails, read the generator's message. A site that fails here but builds in a plain clone
of the repository points at docstool, not the site: report it as a checker limitation, with
both results, never as a broken site.

**Step 3: what only you can check.** The commands do not see these; read the files:

- **Deployment.** Which workflow builds and publishes the site, from which branch; whether its
  upload path matches `site_dir`; whether it installs from the lock. No workflow and no
  `gh-pages` branch means the site is published from somewhere else: ask. [deploy.md](deploy.md)
  is the target state.
- **The lock.** Zensical pinned with `==`, the lock committed (an entry in `.gitignore` voids it),
  installed from it: `uv run --locked` with a `uv.lock`, or `pip install --require-hashes` with a
  hashed requirements file. A requirements lock still works; moving it to a uv project is a
  suggestion, not a fault.
- **Settings that are on but do nothing or claim too much.** Deprecated validation checks, a
  cookie consent dialog with no analytics behind it, Google Fonts where the project avoids
  third-party requests (`font = false`).
- **Custom CSS.** Overrides of theme colours (header, code highlighting) checked with
  `contrast` like the brand colour.
- **The rules of this skill.** `exclude_docs = "internal/"`, GitHub-compatible anchors, the
  native header and tabs kept.
- **In a browser** when one is available: the homepage and one deep page at 1440, 768 and 390
  pixels in both schemes. Otherwise list it under "Not tested".

**Step 4: the report.** Write it to the user (or to `<scratch>`; into the repository only when
asked), in this shape:

```markdown
# Site audit: <repository>

Scope: files read, commit, Zensical version (lock and installed). Coverage: the coverage
tables' state. Counts: Blocking, P0, P1, P2, P3.

### F1 [P1] <check>: <one-line title>
- Config: <path:line> (and the source of the evidence, path:line)
- Impact: what a reader or maintainer gets wrong, and when
- Fix: the change; the gate it needs, if any

## Fixes, grouped
Config, extensions, CI and lock, colour, landing page: finding numbers each.

## Checks run
Each command with its exit code and one-line result.

## Not tested
What was not checked and why (no browser, no deployment access, a build the checker could not run).

## Assumptions
What you took as given (the default branch, where the site is published).
```

Some fixes need a gate before anyone applies them: a slug style change renames anchors (Z5),
deployment and Pages settings (Z1, Z2), a darker or lighter brand colour (Z3). Name the gate in
the finding.

## What site-audit reports

| Check | Severity | Meaning |
| --- | --- | --- |
| `hooks` | P1 | `hooks:` in mkdocs.yml: not run by Zensical |
| `plugin-unsupported` | P1 | A plugin Zensical does not implement: its config is ignored |
| `plugin-native` | P3 | A plugin Zensical does natively; the entry is ignored |
| `docs-dir` | P1 | `docs_dir` is `.` |
| `internal-published` | P1 | `docs/internal/` exists but `exclude_docs` does not exclude it |
| `extension-missing` | P1 | The docs use syntax whose extension the explicit list lacks |
| `feature-noop` | P2 | `search.suggest` or `search.share`, which do nothing |
| `feature-conflict` | P2 | Two features the Zensical docs say do not work together; the owner picks the one to keep |
| `slugify` | P2 | Anchors differ from GitHub's |
| `site-url` | P2 | No `site_url`: instant navigation and the sitemap need it |
| `gh-admonitions` | P2 | The docs use GitHub alerts but the plugin is off |
| `validation` | P2 | `validation = false`, or every validation check set to false |
| `yaml-env` | P2 | `!ENV` in mkdocs.yml |
| `lock` | P2 | No committed hash-pinned lock pins Zensical; named at the requirement line when one exists |
| `ci-build` | P2 | No workflow builds the site |
| `validation-deprecated` | P3 | One of the six deprecated validation checks is on |
| `exclude-internal` | P3 | No `docs/internal/` yet, but `exclude_docs` would publish one |
| `search-option`, `yaml-python-name`, `codehilite` | P3 | Ignored options, legacy tags, a redundant extension |
| `zensical-version` | P3 | The lock pins a version other than 0.1.7: this skill's facts may not hold for it; say so in the report |

## Upgrading Zensical

1. Read the release notes for every version between the pinned one and the target
   (`https://github.com/zensical/zensical/releases`). List what touches this site: config keys,
   plugins, templates, the theme's HTML.
2. Baseline the current site, as in [migrate.md](migrate.md) Step 1, with the current lock
   installed: `site-build --ref HEAD`, then `check --save-baseline`.
3. Before building with the new version, look for a plugin entry the old version ignored and the
   new one runs. Since Zensical 0.1.7, `mkdocs-jupyter` with `execute = true` runs the code of the
   notebooks it includes, with the rights of whoever builds: you, or the CI runner. If the config
   has it, ask the user before the first build and before pushing the new pin, even when earlier
   builds were approved; set `execute = false` if they decline. A Dependabot pull request that
   moves the pin starts such a build in CI by itself.
4. Change the pin in `tools/docs/pyproject.toml` (or take the Dependabot pull request that did),
   run `uv lock --project tools/docs`, and build again into a new directory.
5. `check --baseline` the new build, `site-audit` the config, and compare both sites in a
   browser, landing page included, in both schemes.
6. If the theme's HTML changed under `home.html` or `home.css` (a broken layout, a missing hero),
   stop: the landing page assets need a toolkit release first. Report it rather than patching
   them in the project.
7. Check the changes below that landed after the version the site was pinned to:
   - **Missing images fail the build** (since Zensical 0.1.6). A Markdown image whose file does not
     exist is now a warning, so `--strict` exits 1. Run `docstool check` before the bump and fix
     every `broken-image` and `leaves-docs-dir` finding on an image.
   - **The header's drawer and search controls are buttons** (since zensical-ui 0.0.46, which
     Zensical 0.1.7 installs). A script replaces the two `<label for="__drawer">` and
     `<label for="__search">` elements with `<button>` when the page loads. Search the project's
     CSS, JavaScript and templates for `__drawer` and `__search`; a rule for the label must also
     match `[data-md-component="drawer"]` or `[data-md-component="search-toggle"]`.
   - **Posters are rewritten** (since Zensical 0.1.8). The build now adapts a relative `<video poster>` to
     the page's directory, as it does `src`. A path written to work around the old behaviour
     (`../../assets/poster.jpg` in `docs/guide/tour.md`) breaks: write it from the source file again.
     `docstool check` reports it once the lock has the new version.
   - **RSS excerpts change** (since Zensical 0.1.7). The `rss` plugin cuts them from the rendered
     page instead of the Markdown source, so subscribers may see new text. It also warns, without
     failing `--strict`, that dates taken from git may be wrong on a shallow clone: set
     `fetch-depth: 0` on `actions/checkout`.
   - **Icon-only links need a name** (since Zensical 0.1.4). Icon and emoji shortcodes render with
     `aria-hidden="true"`, so a link whose only content is a shortcode
     (`[:lucide-mail:](mailto:...)`) has no accessible name. Give it one with an attribute list,
     `[:lucide-mail:](mailto:...){ aria-label="Email the maintainers" }`, or add visible text. The
     attribute list needs `attr_list`: a `markdown_extensions` list replaces the defaults, so add
     `[project.markdown_extensions.attr_list]` when the list leaves it out (in `mkdocs.yml`,
     `- attr_list` under `markdown_extensions:`).

## Refresh the landing page files

A site holds its own copies of `home.html` and `home.css`, so an update of this skill does not change
them. Refresh them when the page needs something the copy lacks (three, five or six cards, an install
block lower on the page, a gallery, a pair, a video in the showcase, light and dark screenshots on a page
other than the homepage), or when an audit finds them out of date:

1. Compare the copies with the shipped files; no output means they are current:

   ```sh
   cmp <skill-dir>/assets/stylesheets/home.css <repo>/docs/stylesheets/home.css
   cmp <skill-dir>/assets/overrides/home.html <repo>/overrides/home.html
   ```

2. Build the site and take screenshots, then replace both copies. A copy that somebody edited by hand
   differs from every shipped version (`git log` on the file shows the edit): ask before replacing it.
3. Remove project CSS that worked around the old file, and its `extra_css` entry when the file ends up
   empty: a rule for the number of card columns, a style for a screenshot grid (use `rdt-gallery`),
   the width, corners and shadow of a `.rdt-showcase video`, often in `brand.css`.
   Wrap an install block that had lost its wrapper in `rdt-install` again.
4. Build, `check`, and compare new screenshots with the old ones.

Compared with a copy from before the brief-based landing page, a page whose Markdown stays the same
can change like this. Tell the owner which rows apply before you replace the file:

| The page has | What changes |
| --- | --- |
| Hero, then a showcase, then an install block or anything else | Nothing in the layout. This is the shape the earlier examples had |
| A showcase that does not directly follow the hero | From 60em up it is no longer beside the hero: it stays in place at full width. Move it right after the hero to keep it there |
| An install block that does not directly follow the hero or the showcase beside it | It stays where it is written, at full width, instead of under the hero |
| An install block right after the hero, with a showcase below it | The hero and the install block are centred, the showcase is below them |
| Neither right after the hero | The hero is left-aligned instead of centred |
| Three, five or six cards | Rows without gaps: 3, 3 + 2 or 3 + 3 on wide screens; an odd last card takes the row on medium ones |
| Images marked `.only-light` and `.only-dark`, on any page | Only the one that matches the scheme shows; older copies did this on the homepage only, or not at all |
| A video in a showcase | It gets the rounded corners and the shadow of a showcase screenshot, in both schemes, and the page's focus ring |
| Text between the sections | Paragraphs and lists get a readable line length; images, code, tables and a paragraph with an `align` attribute do not |

## Changes to watch

Zensical's published plans that affect a site built with this skill:

- Settings will move out of `[project]` into new scopes, with automatic refactorings, and the
  `plugins` scope will be replaced by a module system. Expect the config template to change.
- The six optional validation checks are deprecated in their current form.
- A new Markdown parser (Zensical Markdown) is in development. When it lands, re-check anchors:
  `check --baseline` against a pre-upgrade build shows any anchor that changed.
- Native versioning and i18n are on the roadmap; today they need the mike fork and separate sites.
