# Build a Zensical site

The zensical-site skill sets up, migrates, audits, upgrades and deploys
[Zensical](https://zensical.org/) documentation sites. Everything it says about Zensical is
written for and tested with Zensical 0.1.7, which it pins.

## A new site

```text
Publish docs/ as a Zensical site on GitHub Pages, with a landing page.
```

The skill starts from a template `zensical.toml` that sets:

- GitHub-compatible anchors, so `#a-heading` works the same on GitHub and on the site;
- `exclude_docs = "internal/"`, so maintainer pages in `docs/internal/` are never published;
- the full Markdown extension list (setting any extension replaces Zensical's defaults);
- GitHub alerts (`> [!NOTE]`) rendered as admonitions;
- a three-entry palette (system, light, dark) with one brand colour.

Zensical is pinned in a small uv project (`tools/docs/pyproject.toml` and its committed
`uv.lock`) and runs through `uv run --locked`, locally and in CI, so nothing is installed into the
system Python. A Dependabot `uv` entry proposes Zensical upgrades. The skill adds a Pages workflow
that builds every pull request and deploys from the default branch. Turning on Pages (Settings,
Pages, Source "GitHub Actions") is yours to do.

## Migrating from MkDocs

The skill first builds the current site with MkDocs and records every URL and anchor it produces,
then audits `mkdocs.yml` for what Zensical ignores or does differently: hooks, unsupported plugins,
`!ENV` tags, features that do nothing. After the change it builds with Zensical and checks the new
output against the recorded URLs, so a moved page gets a redirect instead of a 404. When MkDocs
cannot be installed, the report says the URL preservation was only partly verified.

## Migrating from another generator

The skill can also move a site from Sphinx, Docusaurus, Jekyll, Hugo or VitePress, but this is a
bigger job. Plain Markdown pages and images carry over. MDX components, shortcodes, Liquid tags and
reStructuredText have to be converted.

The skill lists what needs converting before you decide. It cannot build the old site with docstool,
so the report says that the old URLs were only partly verified.

## Checks after every change

A strict build is not enough: it does not catch an unsupported plugin, a raw HTML image with no
file or a feature flag that does nothing. Every change ends with:

```sh
python3 -I <skill-dir>/scripts/docstool.py site-audit
python3 -I <skill-dir>/scripts/docstool.py check
python3 -I <skill-dir>/scripts/docstool.py contrast '#0f766e' --slate '#5eead4'
```

## Screenshots

When your project has a light and a dark theme, the skill takes each screenshot in both, with the
same content, and marks the pair so that the page shows the one that matches the reader's choice:

```markdown
![Main window](assets/main-light.png){ .only-light }
![Main window, dark style](assets/main-dark.png){ .only-dark }
```

A project with one theme gets one image, without a marker. When the skill cannot run the project, it
asks you for the missing image.

## A promo video

A published promo video of an application can take the place of the main screenshot on the landing
page. One video serves both themes. The skill writes it with a poster image and without autoplay, so
the page asks the video's host for nothing until a visitor presses play:

```html
<div class="rdt-showcase" markdown>

<video controls playsinline preload="none" width="1920" height="1080" poster="assets/promo-poster.jpg"
  aria-label="A tour of the app, with music"
  src="https://github.com/user-attachments/assets/<uuid>"></video>

</div>
```

Uploading makes the file public, so the skill asks you first. `docstool check` reports a poster, a
video or a captions file that is missing from the repository, which the strict build does not.

## The landing page

The landing page starts with a short brief: who the project is for, its main job, what they would
doubt, what is unusual about it and the best real proof, each with its source in the project or
from you. The brief decides which sections the page has and in which order, normally three to
five, with the proof on the first screen. You approve it before the page is written.

The template is configured, never edited. The skill copies `home.html` and `home.css` as shipped,
writes `docs/index.md` from the brief and sets one brand colour in `brand.css`. The header, search,
tabs and palette toggle stay Zensical's own. The page needs no JavaScript: the install tabs fall
back to stacked blocks. This site's own home page is built that way; its front matter is described
in [Landing page front matter](../reference/front-matter.md).

The skill leaves the final look to you. Its screenshot script,
`skills/zensical-site/scripts/screenshots.py` (Playwright, run through `uv`), serves the built
site on 127.0.0.1 and takes full-page screenshots of the homepage at 1440, 768 and 390 pixels in
both schemes, and fails when the page is wider than the window.

The skill's references cover the details:
[config][zensical-site-config],
[migrate][zensical-site-migrate],
[deploy][zensical-site-deploy],
[upgrade and audit][zensical-site-upgrade-and-audit],
[screenshots][zensical-site-screenshots],
[video][zensical-site-video] and
[landing page][zensical-site-landing-page].

[zensical-site-config]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/config.md
[zensical-site-migrate]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/migrate.md
[zensical-site-deploy]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/deploy.md
[zensical-site-upgrade-and-audit]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/upgrade-and-audit.md
[zensical-site-screenshots]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/screenshots.md
[zensical-site-video]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/video.md
[zensical-site-landing-page]: https://github.com/leinardi/repo-docs-toolkit/blob/main/skills/zensical-site/references/landing-page.md
