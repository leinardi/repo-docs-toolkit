---
title: Home
template: home.html
hide: [navigation, toc]
home:
  tagline: A calm notes app for GNOME that keeps every note as plain Markdown.
  logo: assets/logo.svg
  actions:
    - { text: Get it on Flathub, link: https://flathub.org/apps/io.example.Driftwood, primary: true }
    - { text: User guide, link: guide/ }
---

<div class="rdt-showcase" markdown>

![Driftwood's main window with a note open](assets/screenshot-light.svg){ .only-light }
![Driftwood's main window with a note open, dark style](assets/screenshot-dark.svg){ .only-dark }

</div>

<div class="rdt-install" markdown>

```sh
flatpak install flathub io.example.Driftwood
```

</div>

## Features

<div class="grid cards" markdown>

- :lucide-file-text:{ .lg }

    **Plain files**

    Notes are Markdown files in a folder you choose, so any editor, sync tool or backup can read them.

- :lucide-search:{ .lg }

    **Instant search**

    Type a few letters and every matching note appears, ranked by title first and then by content.

- :lucide-moon:{ .lg }

    **Light and dark**

    Follows the system style and accent colour, and adapts its layout from a phone to a wide desktop.

- :lucide-keyboard:{ .lg }

    **Keyboard first**

    Every action has a shortcut, listed in the shortcuts window, and focus never gets lost between panes.

</div>
