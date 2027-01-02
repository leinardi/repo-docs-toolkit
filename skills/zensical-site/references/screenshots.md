# Screenshots that follow the theme

Read this when a page of the site, the homepage included, shows a screenshot of the project: a new
one, one to retake, or one that exists in a single theme. The reader switches the site between light
and dark, and the screenshot should switch with it. Facts are checked on Zensical 0.1.7.

## Take both themes

- **When the project has a light and a dark theme, take every screenshot in both.** Check that it
  does in the code or the running app: a theme setting, `prefers-color-scheme` rules, a toolkit that
  follows the system style.
- **Only the theme differs.** Same screen, state, sample data, window size, scale and language, so
  that nothing moves when the reader switches. Take the two right after each other.
- **Switch the theme the way the project does**: its own setting, the system style, or for a web app
  the browser's emulated colour scheme (Playwright: `color_scheme="dark"` on the context). Look at
  both images before using them: an app that stores its own choice can ignore the system.
- **Never make the second one up.** Do not invert, recolour or redraw the first. A screenshot is a
  claim about the real interface.
- Name them as a pair: `<screen>-light.png` and `<screen>-dark.png`, in `docs/assets/` or where the
  project keeps its images.

When both are not possible, use one image **without a marker**, so that it shows in both schemes, and
say why in the report:

| Case | What to do |
| --- | --- |
| The project has one theme | One unmarked image; nothing is missing |
| You cannot run the project, or reach that screen | Keep the image that exists, unmarked, and ask the user for the other one |
| Command output | A code block instead of a screenshot: it follows the theme by itself |

A marked image without its partner leaves a gap in the other scheme.

## Show the one that matches

Write the two images one after the other, each with its marker:

```markdown
![Main window](assets/main-light.png){ .only-light }
![Main window, dark style](assets/main-dark.png){ .only-dark }
```

The image follows the site's palette toggle. Do not use `<picture>` with `prefers-color-scheme` on
the site: it follows the system setting and ignores the toggle. It is the right form in a README,
where GitHub drops classes.

The classes need `attr_list` (the template has it) and the current `home.css`, and then work on every
page. In a copy from an older version of this skill they work on the homepage only, or not at all, and
both images show: replace it first
([upgrade-and-audit.md](upgrade-and-audit.md), "Refresh the landing page files").

An image that is itself a link keeps its marker on the image, inside the link, with no text beside it:
`home.css` hides the whole link together with its image.

A site without `home.css` uses the theme's own marker, at the end of the address:

```markdown
![Main window](assets/main-light.png#only-light){ .off-glb }
![Main window, dark style](assets/main-dark.png#only-dark){ .off-glb }
```

`.off-glb` matters only with the `glightbox` plugin: without it, the hidden image leaves an empty link
that the Tab key still reaches. Some link checkers report the `#only-...` ending as a broken fragment.

A promo video in place of the main screenshot is one file for both schemes: [video.md](video.md).

GitHub knows neither marker and shows both images when somebody reads the page there.

## Check

Build the site, open each page that has a pair, and switch the palette toggle: exactly one image of
each pair shows, and it matches the page. `scripts/screenshots.py` covers the homepage only. Neither
`docstool check` nor the strict build notices a missing partner or two swapped files.
