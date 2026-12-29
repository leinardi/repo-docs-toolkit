---
title: Home
template: home.html
hide: [navigation, toc]
home:
  text: Batch renames you can review
  tagline: Rename thousands of files safely, with a preview of every change.
  actions:
    - { text: Get started, link: getting-started/, primary: true }
    - { text: GitHub, link: https://github.com/example/ferrule }
---

## Preview, apply, undo

1. **Preview.** Every run prints the full plan first. Nothing has moved yet.

    ```console
    $ ferrule 's/IMG_(\d+)/holiday-$1/' photos/
    photos/IMG_0001.jpg  ->  photos/holiday-0001.jpg
    photos/IMG_0002.jpg  ->  photos/holiday-0002.jpg
    2 files to rename. Apply? [y/N]
    ```

2. **Apply.** Answer `y`. The run writes a journal next to the files.

    ```console
    2 files to rename. Apply? [y/N] y
    Renamed 2 files.
    ```

3. **Undo.** Changed your mind? The journal puts every name back.

    ```console
    $ ferrule undo photos/
    Restored 2 names.
    ```

## What it does not do

- It renames files; it never moves them to another directory.
- `undo` covers the last run in a directory, not the ones before it.
- Two files that would get the same name stop the run before anything is renamed.

## Install

<div class="rdt-install" markdown>

=== "cargo"

    ```sh
    cargo install ferrule
    ```

=== "brew"

    ```sh
    brew install ferrule
    ```

=== "binary"

    ```sh
    curl -fsSLO https://github.com/example/ferrule/releases/latest/download/ferrule-x86_64-linux.tar.gz
    ```

</div>
