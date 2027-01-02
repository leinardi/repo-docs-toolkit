# Landing page front matter

The landing page template, `home.html`, reads everything it shows from the front matter of
`docs/index.md`. Nothing in the template or its stylesheet changes per project.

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

| Key | Required | What it does |
| --- | --- | --- |
| `template` | yes | Must be `home.html` |
| `hide` | yes | `[navigation, toc]` hides both sidebars |
| `home.name` | no | The big name in the hero; defaults to `site_name` |
| `home.text` | no | A second line of the heading |
| `home.tagline` | no | One sentence under the heading; the README's tagline must match it |
| `home.logo`, `home.logo_dark` | no | The hero image for the light and dark schemes |
| `home.actions` | no | Buttons: `text`, `link`, and `primary: true` for the filled one |

## The page body

The body is plain Markdown: normally three to five sections, in the order the page's readers need.
Every section is optional. These wrappers have a style of their own:

| Wrapper | Holds |
| --- | --- |
| `<div class="rdt-showcase" markdown>` | A code block, a terminal session, a small table, a `<video>` with a poster, or a screenshot for each scheme (`{ .only-light }` and `{ .only-dark }` after the images) |
| `<div class="rdt-install" markdown>` | Content tabs, at most four, or a single code block |
| `<div class="rdt-pair" markdown>` | Two blocks side by side, such as a before and an after |
| `<div class="rdt-gallery" markdown>` | One paragraph per screen: the light image, the dark image, a caption |
| `<div class="grid cards" markdown>` | Three to six cards, each a bold title and one or two sentences. Each title must be one of the README's feature bullets |

Headings, lists and tables need no wrapper. `{ .only-light }` and `{ .only-dark }` also work on the
site's other pages.

What directly follows the hero sets the layout on wide screens:

| After the hero | Layout |
| --- | --- |
| A showcase | It stands beside the hero, and an install block right after it goes under the hero |
| An install block | The hero and the install block are centred |
| Anything else | One left-aligned column |

Everywhere else, a section stays where it is written, at full width.
