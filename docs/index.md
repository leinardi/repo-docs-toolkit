---
title: Home
template: home.html
hide: [navigation, toc]
home:
  text: Docs, website and README, done by your agent
  tagline: Repository docs that stay true to the code.
  actions:
    - { text: Get started, link: getting-started/, primary: true }
    - { text: GitHub, link: https://github.com/leinardi/repo-docs-toolkit }
---

<div class="rdt-showcase" markdown>

**Four requests, one real project: [Runhold](https://leinardi.github.io/runhold/)**

| You ask | Runhold got |
| --- | --- |
| Audit the docs | 24 wrong claims found and corrected |
| Clean up the docs folder | 22 files moved or archived, every paragraph accounted for |
| Publish them as a site | A documentation site with its own homepage |
| Rewrite the README | A short front page that matches the site |

</div>

<div class="rdt-install" markdown>

<!-- Content tabs indent their fenced blocks, which markdownlint reads as indented code. -->
<!-- markdownlint-disable MD046 -->

=== "Claude Code"

    ```text
    /plugin marketplace add leinardi/repo-docs-toolkit
    /plugin install repo-docs-toolkit@repo-docs-toolkit
    ```

=== "npx skills"

    ```sh
    npx skills add leinardi/repo-docs-toolkit
    ```

=== "OpenCode"

    ```sh
    npx skills add leinardi/repo-docs-toolkit -a opencode
    ```

<!-- markdownlint-enable MD046 -->

Needs Python 3.11 or newer. Using another agent? See [Getting started](getting-started.md).

</div>

## Wrong claims, caught in the code

Your agent checks what the docs say against the code. These three claims were in Runhold's docs:

| The docs said | The code said |
| --- | --- |
| Set `auth.mode: oidc` to sign in with OIDC | There is no such mode |
| Run `runhold prune plan node-1` | There is no `runhold` command |
| The agent listens on port 8090 | The agent opens no port |

What it cannot confirm, it marks for you to check. [See how an audit works](guides/write-and-audit.md).

## Clean up without losing a paragraph

1. **You approve the plan.** It lists every move, and no file moves before you say yes.
2. **It applies as one change.** Links are rewritten, and the planned references in code and CI are
   updated. If a step fails, everything goes back.
3. **Every block is accounted for.** Each paragraph, list item, table row and code block is still
   there, or you signed off its change.

[See a restructure step by step](guides/restructure.md)

## A website and a README that belong together

Start from plain Markdown or move over from MkDocs. You get search, light and dark mode, a GitHub Pages
workflow and a homepage built around your project.

<div class="rdt-gallery" markdown>

![Runhold's homepage: its name and tagline beside a screenshot of the
dashboard](assets/runhold-light.png){ .only-light }
![Runhold's homepage: its name and tagline beside a screenshot of the dashboard, dark
theme](assets/runhold-dark.png){ .only-dark }
[Runhold](https://leinardi.github.io/runhold/) opens with its dashboard.

![BitGauge's homepage: its name and tagline beside a table of measured
speeds](assets/bitgauge-light.png){ .only-light }
![BitGauge's homepage: its name and tagline beside a table of measured speeds, dark
theme](assets/bitgauge-dark.png){ .only-dark }
[BitGauge](https://leinardi.github.io/bitgauge/) opens with its accuracy.

</div>

The README gets the same tagline and install command, and a check tells you when the two drift apart.
[See the README guide](guides/readme.md).
