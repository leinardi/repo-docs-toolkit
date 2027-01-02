# A promo video as the main visual

Read this when a project has a promo, demo or trailer video, or the user asks to show one, on the
homepage of its site or in its README. Checked in January 2027 with Zensical 0.1.7, GitHub's Markdown
renderer and Chrome; `(verify)` marks what was seen in one project only.

## Contents

- [Is there a video?](#is-there-a-video)
- [Where the file lives](#where-the-file-lives)
- [Publish it](#publish-it)
- [On the homepage](#on-the-homepage)
- [In the README](#in-the-readme)
- [Captions and the text beside it](#captions-and-the-text-beside-it)
- [Check](#check)

## Is there a video?

Look before you choose the visual: a skill, make target or script of the project that makes one; a video
file; a published address already in the README, the docs or the store listing.

| You find | What to do |
| --- | --- |
| A published video | Use it in place of the main screenshot when the value shows in motion, as in an application. For a library or a tool whose output is text, the code or the output stays |
| Only a local file, or a way to make one | Propose it. Once the user agrees to publish it, run the project's own publish command, or ask them to upload it |
| Nothing | Use the screenshot. At most mention that a video is possible; never start building a recorder |

**Never upload on your own.** An upload makes the file public, and you cannot count on taking it back.

One video replaces the light and dark pair of the main screenshot: do not ask for a second one. Other
screenshots and the gallery stay. What the video shows is a claim like any other: watch it, or frames of
it (`ffmpeg -ss <seconds> -i <video> -frames:v 1 <scratch>/frame.png`), and compare it with the current
interface.

## Where the file lives

| Place | README | Site | Costs |
| --- | --- | --- | --- |
| GitHub attachment | A player | Plays in `<video>` | 10 MB at most when the repository's owner is on a free plan, 100 MB on a paid one. In a private repository only people with access can see it, so it does not suit a public site |
| The repository (`docs/assets/`) | No player: GitHub removes a `<video>` that points at a repository file | Plays in `<video>`, no other host involved | Every version stays in the git history; GitHub refuses files over 100 MiB; counts towards the 1 GB and 100 GB a month of GitHub Pages |
| YouTube or another video host | No player: GitHub shows an `<iframe>` as text. Link an image to it | Needs an `<iframe>`, which contacts that host when the page loads | An account there, and its player and tracking on the page |

An attachment is the one place that gives both pages a player, so prefer it when the file fits. GitHub
takes `.mp4`, `.mov` and `.webm`, and recommends H.264.

## Publish it

Only after the user agreed, in this order of preference:

1. The project's own publish command. Read what it does first.
2. The user drops the file into the description of a pull request or issue of the repository.
3. `gh pr edit <number> --attach <video>` (gh 2.99.0 or newer, with write access to the repository): it
   uploads the file and adds it to the description.

GitHub's player shows the file's name, so give the file a name that visitors may read.

- **Use the `https://github.com/user-attachments/assets/<uuid>` address**, never the one it redirects to:
  that one is signed and expires after five minutes.
- **Post the address in a pull request or issue.** One that was uploaded but not posted anywhere answered
  404 to visitors who were not logged in `(verify)`. Your own browser is logged in and hides this.

## On the homepage

The showcase right after the hero ([landing-page.md](landing-page.md)), with the current `home.css`:

```html
<div class="rdt-showcase" markdown>

<video controls playsinline preload="none" width="1920" height="1080" poster="assets/promo-poster.jpg"
  aria-label="<what the video shows>"
  src="https://github.com/user-attachments/assets/<uuid>"></video>

</div>
```

- **`poster`** is the image before the first play, committed in `docs/assets/`. Take the first frame, so
  that it has the video's shape and nothing jumps on the first play:
  `ffmpeg -i <video> -frames:v 1 -q:v 3 docs/assets/promo-poster.jpg`.
- **On a page other than an `index.md`, write the poster as an absolute URL.** Before Zensical 0.1.8 the
  build rewrites `src` for the page's directory and not `poster`, so a relative path that is right in the
  source is a 404 on the site. `docstool check` reads the pinned version and reports the wrong one.
- **`preload="none"`**: the browser asks the video's host for nothing until somebody plays it.
- **No `autoplay`**: it starts a download nobody asked for, and browsers block it for a video with sound.
- **`width` and `height`** are the video's own: they keep the space free until the poster has loaded.
- **`aria-label`** says what the video shows, like alt text, and that it has music or speech.

## In the README

The address, alone in its paragraph, in place of the first screenshot:

```markdown
<!-- markdownlint-disable-next-line no-bare-urls -->
https://github.com/user-attachments/assets/<uuid>
```

- With any other text in the paragraph, or directly inside `<p align="center">`, it stays a plain link.
- The player shows the video's own first frame: it ignores a poster. A video that opens on black looks
  broken there, and a finished title card works everywhere. Tell the user; do not recut the video.
- The player starts muted, so the first seconds have to work without sound.
- **Package registries have no player.** crates.io and PyPI show the address as a link, and their
  sanitisers drop `<video>`; for npm, look at a published page `(verify)`. When the README is also the
  package page, keep the screenshot as the visual, with an absolute URL, and link the video under it.
  `docstool readme --registry` does not report a bare address.

## Captions and the text beside it

- **Speech needs captions** (WCAG 2.2, 1.2.2, level A). Write a WebVTT file, commit it beside the poster
  and add it inside the element; it also works with a video on another host:
  `<track kind="captions" src="assets/promo.en.vtt" srclang="en" label="English">`.
- **Text drawn into the picture is not captions**: a screen reader cannot read it. With music only, say
  so in the `aria-label`, and say on the page, in text, what the video tells. The hero and the sections
  usually do; check it against the video.
- GitHub's player takes no captions file, so the README's features have to stand without the video.

Accessibility checkers ask for a manual review of every video without a `<track>`.

## Check

- `docstool check` reports a local poster, video or captions file that does not exist (`broken-image`,
  `broken-video`). The strict build reports none of them, and neither requests a remote address.
- A remote address, without a login; it has to print 200:

  ```sh
  curl -sSL -o /dev/null -w '%{http_code}\n' https://github.com/user-attachments/assets/<uuid>
  ```

- `scripts/screenshots.py` shows the poster, never the video: it loads nothing from other hosts. Ask the
  user to play the video on the built site and on the README, with the sound on, and to seek in it.
