"""Accessibility checks on the built landing examples, in a real browser (Playwright + Chromium).

Every colour pair is read from the computed style of the rendered page, with translucent colours
composited over the background they sit on, in both schemes. These checks back the automated half of
the landing page's accessibility list; the visual review, the screen-reader pass and the feel of the
keyboard and the motion stay a manual checklist (skills/zensical-site/references/landing-page.md).
"""

#
# MIT License
#
# Copyright (c) 2026 Roberto Leinardi
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#

from __future__ import annotations

import functools
import itertools
import os
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from conftest import LANDING_EXAMPLES, LANDING_PAGES, VIDEO_PAGE, require_or_skip

try:
    from playwright.sync_api import Browser, Page, sync_playwright
except ImportError:  # pragma: no cover - the a11y job installs it
    sync_playwright = None

pytestmark = pytest.mark.a11y

SCHEMES = ("light", "dark")

# Reads the colour pair an element shows: its text (or a given CSS property) and the opaque
# background under it, with every translucent layer composited in. Returns the WCAG ratio.
CONTRAST_JS = """
([el, prop]) => {
  const parse = (s) => {
    let m = s.match(/^rgba?\\(([^)]+)\\)/);
    if (m) {
      const p = m[1].split(/[\\s,\\/]+/).filter(Boolean).map(Number);
      return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
    }
    m = s.match(/^color\\(srgb ([^)]+)\\)/);
    if (m) {
      const p = m[1].split(/[\\s\\/]+/).filter(Boolean).map(Number);
      return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1];
    }
    throw new Error("unparsed colour " + s);
  };
  const over = (top, under) => {
    const a = top[3] + under[3] * (1 - top[3]);
    if (a === 0) return [0, 0, 0, 0];
    const mix = (i) => (top[i] * top[3] + under[i] * under[3] * (1 - top[3])) / a;
    return [mix(0), mix(1), mix(2), a];
  };
  const layers = [];
  for (let node = el; node; node = node.parentElement) {
    const bg = parse(getComputedStyle(node).backgroundColor);
    if (bg[3] > 0) layers.push(bg);
    if (bg[3] >= 1) break;
  }
  let bg = [255, 255, 255, 1];
  for (const layer of layers.reverse()) bg = over(layer, bg);
  const style = getComputedStyle(el);
  let fgText = prop === "box-shadow" ? (style.boxShadow.match(/(rgba?\\([^)]+\\)|color\\([^)]+\\))/) || [""])[0] : style.getPropertyValue(prop);
  const fg = over(parse(fgText), bg);
  const lum = (c) => {
    const ch = c.slice(0, 3).map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const [hi, lo] = [lum(fg), lum(bg)].sort((a, b) => b - a);
  const size = parseFloat(style.fontSize), weight = parseInt(style.fontWeight, 10);
  return { ratio: (hi + 0.05) / (lo + 0.05), large: size >= 24 || (size >= 18.66 && weight >= 700), fg: fgText };
}
"""

EVERY = tuple(LANDING_EXAMPLES)
# Text pairs: selector, what it is, the examples that have it. Each needs 4.5:1, or 3:1 as large text.
# An element that is missing where it is listed, or present where it is not, fails: a section that
# moves out of the examples cannot leave its check behind without anyone noticing.
TEXT_PAIRS = (
    (".rdt-hero__name", "project name", EVERY),
    (".rdt-hero__text", "second line of the name", ("cli", "library")),
    (".rdt-hero__tagline", "tagline", EVERY),
    (".rdt-hero__actions .md-button--primary", "primary button text", EVERY),
    (".rdt-hero__actions .md-button:not(.md-button--primary)", "secondary button text", EVERY),
    (".rdt-install .tabbed-labels > label:nth-child(1)", "selected install tab", ("cli", "library")),
    (".rdt-install .tabbed-labels > label:nth-child(2)", "unselected install tab", ("cli", "library")),
    (".rdt-install code", "install command", EVERY),
    (".rdt-home .grid.cards li strong", "feature card title", ("gtk-app",)),
    (".rdt-home .grid.cards li p:last-child", "feature card text", ("gtk-app",)),
    (".rdt-gallery > p", "gallery caption", ("gtk-app",)),
    (".rdt-home > h2", "section heading", EVERY),
    (".rdt-home > ol > li", "numbered step", ("cli", "library")),
    (".rdt-home > ul > li", "list item", ("cli", "library")),
    (".rdt-home > ul > li a", "link in a list", ("library",)),
    (".rdt-pair .filename", "title of a paired block", ("library",)),
    (".rdt-home table th", "table heading", ("library",)),
    (".rdt-home table td", "table cell", ("library",)),
)
# Non-text pairs (WCAG 1.4.11, 3:1): selector, CSS property, what it is, the examples that have it.
GRAPHIC_PAIRS = (
    (".rdt-install .tabbed-labels > label:nth-child(1)", "box-shadow", "selected tab marker", ("cli", "library")),
    (".rdt-home .grid.cards .lg", "color", "feature icon on its tile", ("gtk-app",)),
    (".rdt-home .md-code__button", "color", "copy button", EVERY),
)


@pytest.fixture(scope="module")
def served(landing_sites: dict[str, Path]) -> Iterator[dict[str, str]]:
    """Each built example over HTTP on localhost, as instant navigation needs."""
    servers = []
    urls = {}
    for name, site in landing_sites.items():
        handler = functools.partial(_QuietHandler, directory=str(site))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        urls[name] = f"http://127.0.0.1:{server.server_address[1]}/"
    yield urls
    for server in servers:
        server.shutdown()
        server.server_close()


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    require_or_skip(sync_playwright is not None, "playwright", "DOCSTOOL_REQUIRE_A11Y")
    assert sync_playwright is not None
    with sync_playwright() as playwright:
        # A11Y_CHROME points at a local Chrome when Playwright's own build is not downloaded.
        executable = os.environ.get("A11Y_CHROME") or None
        launched = playwright.chromium.launch(executable_path=executable)
        yield launched
        launched.close()


def open_page(browser: Browser, url: str, **context: Any) -> Page:
    options = {"viewport": {"width": 1440, "height": 900}, **context}
    page = browser.new_context(**options).new_page()
    # The theme loads its fonts from Google; the tests never leave localhost.
    page.route("**/*", lambda route: route.abort() if not route.request.url.startswith("http://127.0.0.1") else route.continue_())
    page.goto(url)
    page.wait_for_load_state("load")
    return page


def ratio(page: Page, selector: str, prop: str = "color") -> dict[str, Any]:
    element = page.locator(selector).first
    result: dict[str, Any] = element.evaluate(f"(el) => ({CONTRAST_JS})([el, {prop!r}])")
    return result


def present(page: Page, selector: str) -> bool:
    count: int = page.locator(selector).count()
    return count > 0


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("name", LANDING_EXAMPLES)
def test_text_contrast(browser: Browser, served: dict[str, str], name: str, scheme: str) -> None:
    page = open_page(browser, served[name], color_scheme=scheme)
    failures = []
    for selector, what, examples in TEXT_PAIRS:
        assert present(page, selector) == (name in examples), f"{what} ({selector})"
        if name not in examples:
            continue
        result = ratio(page, selector)
        minimum = 3.0 if result["large"] else 4.5
        if result["ratio"] < minimum:
            failures.append(f"{what}: {result['ratio']:.2f} < {minimum} ({result['fg']})")
    # The theme's link colour, on the page and on a feature card (probe links: not
    # every example has prose links on the homepage).
    hosts = [(".rdt-home", "link on the page")]
    if name == "gtk-app":
        hosts.append((".rdt-home .grid.cards li", "link on a feature card"))
    for host, what in hosts:
        result = page.locator(host).first.evaluate(
            f"(host) => {{ const a = document.createElement('a'); a.href = '#'; a.textContent = 'link'; host.append(a);"
            f" const r = ({CONTRAST_JS})([a, 'color']); a.remove(); return r; }}"
        )
        if result["ratio"] < 4.5:
            failures.append(f"{what}: {result['ratio']:.2f} < 4.5 ({result['fg']})")
    assert not failures, failures


def ring_ratio(page: Page, colour: str) -> dict[str, Any]:
    """A focus ring's colour against the homepage background behind the hero."""
    result: dict[str, Any] = page.evaluate(
        f"([c]) => {{ const probe = document.createElement('span'); probe.style.color = c; document.querySelector('.rdt-hero').append(probe);"
        f" const r = ({CONTRAST_JS})([probe, 'color']); probe.remove(); return r; }}",
        [colour],
    )
    return result


def keyboard_focus(page: Page, locator: Any) -> None:
    """Focus an element the way a keyboard does, so :focus-visible applies."""
    locator.focus()
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Tab")


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("name", LANDING_EXAMPLES)
def test_graphics_and_states_contrast(browser: Browser, served: dict[str, str], name: str, scheme: str) -> None:
    page = open_page(browser, served[name], color_scheme=scheme)
    failures = []
    for selector, prop, what, examples in GRAPHIC_PAIRS:
        assert present(page, selector) == (name in examples), f"{what} ({selector})"
        if name not in examples:
            continue
        result = ratio(page, selector, prop)
        if result["ratio"] < 3.0:
            failures.append(f"{what}: {result['ratio']:.2f} < 3 ({result['fg']})")
    # Hover: text stays readable, and the card border and copy button stay visible.
    hovers = [
        (".rdt-hero__actions .md-button--primary", "color", 4.5, "primary button on hover"),
        (".rdt-hero__actions .md-button:not(.md-button--primary)", "color", 4.5, "secondary button on hover"),
        (".rdt-home .md-code__button", "color", 3.0, "copy button on hover"),
    ]
    if name == "gtk-app":
        hovers.append((".rdt-home .grid.cards li", "border-top-color", 3.0, "feature card border on hover"))
    if present(page, ".rdt-install .tabbed-labels"):
        hovers.append((".rdt-install .tabbed-labels > label:nth-child(2)", "color", 4.5, "unselected install tab on hover"))
    for selector, prop, minimum, what in hovers:
        page.locator(selector).first.hover()
        page.wait_for_timeout(400)
        result = ratio(page, selector, prop)
        if result["ratio"] < minimum:
            failures.append(f"{what}: {result['ratio']:.2f} < {minimum} ({result['fg']})")
    page.mouse.move(0, 0)
    # Focus: each call to action keeps readable text inside a ring that holds 3:1 against the page.
    buttons = page.locator(".rdt-hero__actions .md-button")
    for index in range(buttons.count()):
        button = buttons.nth(index)
        keyboard_focus(page, button)
        text: dict[str, Any] = button.evaluate(f"(el) => ({CONTRAST_JS})([el, 'color'])")
        minimum = 3.0 if text["large"] else 4.5
        if text["ratio"] < minimum:
            failures.append(f"button {index} text when focused: {text['ratio']:.2f} < {minimum} ({text['fg']})")
        outline = button.evaluate("(el) => getComputedStyle(el).outlineColor")
        ring = ring_ratio(page, outline)
        if ring["ratio"] < 3.0:
            failures.append(f"focus ring on button {index}: {ring['ratio']:.2f} < 3 ({outline})")
    # Focus on an install tab: the ring is drawn on its label.
    if present(page, ".rdt-install .tabbed-set"):
        keyboard_focus(page, page.locator(".rdt-install .tabbed-set > input").first)
        outline = page.locator(".rdt-install .tabbed-labels > label").first.evaluate("(el) => getComputedStyle(el).outlineColor")
        ring = ring_ratio(page, outline)
        if ring["ratio"] < 3.0:
            failures.append(f"focus ring on the install tab: {ring['ratio']:.2f} < 3 ({outline})")
    assert not failures, failures


@pytest.mark.parametrize("name", LANDING_PAGES)
def test_keyboard_reaches_everything_in_order_with_a_visible_focus(browser: Browser, served: dict[str, str], name: str) -> None:
    page = open_page(browser, served[name])
    seen: list[dict[str, Any]] = []
    for _ in range(80):
        page.keyboard.press("Tab")
        seen.append(
            page.evaluate(
                """() => {
                  const el = document.activeElement;
                  let shown = el;
                  if (el.matches('.tabbed-set > input')) {
                    const index = [...el.parentElement.querySelectorAll(':scope > input')].indexOf(el);
                    shown = el.parentElement.querySelectorAll('.tabbed-labels > label')[index];
                  }
                  const s = getComputedStyle(shown);
                  const ring = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none';
                  return {
                    key: el.className + '|' + (el.getAttribute('href') || el.id || el.textContent.trim().slice(0, 20)),
                    home: !!el.closest('.rdt-home'),
                    skip: el.matches('.md-skip'),
                    palette: !!el.closest('[data-md-component="palette"]'),
                    search: !!el.closest('[data-md-component="search"]'),
                    cta: el.matches('.rdt-hero__actions a'),
                    copy: el.matches('.rdt-home .md-code__button'),
                    tab: el.matches('.rdt-install .tabbed-set > input'),
                    card: el.matches('.rdt-home .grid.cards a'),
                    ring,
                  };
                }"""
            )
        )
        if seen[-1]["key"] == seen[0]["key"] and len(seen) > 1:
            break
    keys = [entry["key"] for entry in seen]

    def indexes(flag: str) -> list[int]:
        return [i for i, entry in enumerate(seen) if entry[flag]]

    # Skip link first, then the theme's palette toggle and search, then the calls to action.
    order = [indexes(flag)[:1] for flag in ("skip", "palette", "search", "cta")]
    assert all(order), (order, keys)
    assert [i[0] for i in order] == sorted(i[0] for i in order), keys
    assert order[0] == [0], keys[:5]
    ctas = indexes("cta")
    assert len(ctas) == page.locator(".rdt-hero__actions a").count()
    # Every visible copy button and card link is reached, after the calls to action.
    copies = indexes("copy")
    assert len(copies) == page.locator(".rdt-home .md-code__button:visible").count() > 0, keys
    assert len(indexes("card")) == page.locator(".rdt-home .grid.cards a").count(), keys
    assert min(copies) > ctas[-1], keys
    if present(page, ".rdt-install .tabbed-set"):
        assert indexes("tab") and indexes("tab")[0] > ctas[-1], keys
    # Focus leaves the homepage content again: no trap.
    assert any(not entry["home"] for entry in seen[ctas[-1] + 1 :]), keys
    missing = [entry["key"] for entry in seen if entry["home"] and not entry["ring"]]
    assert not missing, missing


@pytest.mark.parametrize("marker", ["class", "fragment"])
@pytest.mark.parametrize("scheme", SCHEMES)
def test_only_the_shown_screenshot_is_a_link(browser: Browser, served: dict[str, str], scheme: str, marker: str) -> None:
    page = open_page(browser, served["gtk-app"], color_scheme=scheme)
    links = page.locator(".rdt-showcase .glightbox")
    assert links.count() == 2
    if marker == "fragment":  # the theme's own marker, which pages written before the classes still use
        page.locator(".rdt-showcase img").evaluate_all(
            """(els) => els.forEach((el) => {
              const name = el.classList.contains('only-light') ? 'only-light' : 'only-dark';
              el.classList.remove(name);
              el.setAttribute('src', el.getAttribute('src') + '#' + name);
            })"""
        )
    # the hidden variant's link is no tab stop: it would have no name and nothing to see
    focusable = links.evaluate_all("(els) => els.filter((el) => { el.focus(); return document.activeElement === el; }).map((el) => el.href)")
    assert len(focusable) == 1
    assert focusable[0].endswith(f"/screenshot-{scheme}.svg")
    # the image itself is hidden too: that is how the lightbox leaves it out of the gallery
    shown = links.evaluate_all("(els) => els.map((el) => getComputedStyle(el.querySelector('img')).display !== 'none')")
    assert shown == [scheme == "light", scheme == "dark"]
    # the wrapped image keeps the window card
    assert page.locator(".rdt-showcase .glightbox > img:visible").evaluate("(el) => getComputedStyle(el).boxShadow") != "none"
    # the lightbox script is blocked here, so the click falls back to the image itself
    page.locator(".rdt-showcase .glightbox:visible").click()
    page.wait_for_url(f"**/assets/screenshot-{scheme}.svg*")


@pytest.mark.parametrize("marker", ["class", "fragment", "plain link"])
@pytest.mark.parametrize("scheme", SCHEMES)
def test_screenshot_pair_follows_the_scheme_outside_the_homepage(browser: Browser, served: dict[str, str], scheme: str, marker: str) -> None:
    page = open_page(browser, served["gtk-app"] + "guide/", color_scheme=scheme)
    assert not present(page, ".rdt-home")
    links = page.locator("article .glightbox")
    assert links.count() == 2
    if marker == "fragment":
        page.locator("article .glightbox > img").evaluate_all(
            """(els) => els.forEach((el) => {
              const name = el.classList.contains('only-light') ? 'only-light' : 'only-dark';
              el.classList.remove(name);
              el.setAttribute('src', el.getAttribute('src') + '#' + name);
            })"""
        )
    links = page.locator("article a:has(> img)")
    if marker == "plain link":  # a site without the glightbox plugin, where the link is written in Markdown
        links.evaluate_all("(els) => els.forEach((el) => el.classList.remove('glightbox'))")
    shown = "(els) => els.filter((el) => getComputedStyle(el.querySelector('img')).display !== 'none').map((el) => el.href)"
    focusable = "(els) => els.filter((el) => { el.focus(); return document.activeElement === el; }).map((el) => el.href)"
    for probe in (shown, focusable):
        hrefs = links.evaluate_all(probe)
        assert [href.rsplit("/", 1)[1] for href in hrefs] == [f"search-{scheme}.svg"]


def test_arrow_keys_switch_install_tabs(browser: Browser, served: dict[str, str]) -> None:
    page = open_page(browser, served["cli"])
    page.locator(".rdt-install .tabbed-set > input").first.focus()
    page.keyboard.press("ArrowRight")
    assert page.locator(".rdt-install .tabbed-set > input").nth(1).is_checked()
    assert page.locator(".rdt-install .tabbed-block").nth(1).is_visible()


@pytest.mark.parametrize("name", LANDING_EXAMPLES)
def test_reduced_motion_stops_the_animation(browser: Browser, served: dict[str, str], name: str) -> None:
    page = open_page(browser, served[name], reduced_motion="reduce")
    hero = page.locator(".rdt-hero").evaluate("(el) => getComputedStyle(el).animationName")
    assert hero == "none"
    cards = page.locator(".rdt-home .grid.cards li")
    assert (cards.count() > 0) == (name == "gtk-app")
    for durations in cards.evaluate_all("(els) => els.map((el) => getComputedStyle(el).transitionDuration)"):
        assert all(float(value.strip().rstrip("s")) <= 0.01 for value in durations.split(","))


# The real proof each example leads with, and what else it shows.
PROOF = {
    "cli": (".rdt-home > ol pre",),
    "gtk-app": (".rdt-showcase img:visible",),
    "library": (".rdt-pair pre",),
    VIDEO_PAGE: (".rdt-showcase video",),
}
AFTER_PROOF = {
    "cli": (".rdt-home > ul > li", ".rdt-install pre"),
    "gtk-app": (".rdt-gallery img:visible", ".rdt-home .grid.cards li"),
    "library": (".rdt-home > ol > li", ".rdt-home table", ".rdt-home > ul a"),
    VIDEO_PAGE: (".rdt-gallery img:visible", ".rdt-home .grid.cards li"),
}


@pytest.mark.parametrize("name", LANDING_PAGES)
def test_works_without_javascript(browser: Browser, served: dict[str, str], name: str) -> None:
    page = open_page(browser, served[name], java_script_enabled=False)
    for selector in (".rdt-hero__name", ".rdt-hero__tagline", ".rdt-hero__actions a", *PROOF[name], *AFTER_PROOF[name]):
        assert page.locator(selector).first.is_visible(), selector
    labels = page.locator(".rdt-install .tabbed-labels > label")
    for index in range(labels.count()):
        labels.nth(index).click()
        assert page.locator(".rdt-install .tabbed-block").nth(index).is_visible()


# Where the hero and the install block sit, relative to the page column: the gap on each side.
LAYOUT_JS = """
() => {
  const home = document.querySelector('.rdt-home').getBoundingClientRect();
  const gaps = (selector) => {
    const box = document.querySelector(selector).getBoundingClientRect();
    return { left: box.left - home.left, right: home.right - box.right, width: box.width };
  };
  return {
    align: getComputedStyle(document.querySelector('.rdt-hero')).textAlign,
    tagline: gaps('.rdt-hero__tagline'),
    install: gaps('.rdt-install'),
    rem: parseFloat(getComputedStyle(document.documentElement).fontSize),
  };
}
"""


def test_an_install_block_right_after_the_hero_is_centred_with_it(browser: Browser, served: dict[str, str]) -> None:
    page = open_page(browser, served["gtk-app"])
    page.locator(".rdt-showcase").evaluate("(el) => el.remove()")
    layout = page.evaluate(LAYOUT_JS)
    assert layout["align"] == "center", layout
    for part in ("tagline", "install"):
        assert abs(layout[part]["left"] - layout[part]["right"]) <= 1, (part, layout)
    assert layout["install"]["width"] <= 36 * layout["rem"] + 1, layout
    # Below the two-column width the page keeps its single left-aligned column.
    page.set_viewport_size({"width": 768, "height": 900})
    narrow = page.evaluate(LAYOUT_JS)
    assert narrow["align"] in ("start", "left"), narrow
    assert abs(narrow["install"]["left"]) <= 1, narrow


# The visible children of the homepage wrapper in source order, with their boxes.
SECTIONS_JS = """
() => {
  const home = document.querySelector('.rdt-home').getBoundingClientRect();
  return [...document.querySelector('.rdt-home').children]
    .filter((el) => el.getBoundingClientRect().height > 0)
    .map((el) => {
      const box = el.getBoundingClientRect();
      const name = [...el.classList].find((c) => c.startsWith('rdt-')) || el.tagName.toLowerCase();
      return { name, left: box.left - home.left, right: home.right - box.right, top: box.top, bottom: box.bottom };
    });
}
"""


def assert_in_source_order(boxes: list[dict[str, Any]]) -> None:
    for above, below in itertools.pairwise(boxes):
        assert below["top"] >= above["bottom"] - 1, (above, below)


@pytest.mark.parametrize("name", ["cli", "library"])
def test_text_after_the_hero_gives_one_left_aligned_column(browser: Browser, served: dict[str, str], name: str) -> None:
    page = open_page(browser, served[name], viewport={"width": 1440, "height": 900})
    assert page.evaluate(LAYOUT_JS)["align"] in ("start", "left")
    boxes = page.evaluate(SECTIONS_JS)
    # lists are indented by the theme, and the script-made table wrapper reaches into the margin
    assert all(abs(box["left"]) <= 1 for box in boxes if box["name"].startswith(("rdt-", "h2"))), boxes
    install = next(box for box in boxes if box["name"] == "rdt-install")
    assert abs(install["right"]) <= 1, install
    assert_in_source_order(boxes)


@pytest.mark.parametrize("width", [1440, 768, 390])
def test_a_showcase_and_an_install_block_lower_on_the_page_stay_there(browser: Browser, served: dict[str, str], width: int) -> None:
    page = open_page(browser, served["gtk-app"], viewport={"width": width, "height": 900})
    page.evaluate(
        """() => {
          const home = document.querySelector('.rdt-home');
          home.append(home.querySelector('.rdt-showcase'), home.querySelector('.rdt-install'));
        }"""
    )
    boxes = page.evaluate(SECTIONS_JS)
    assert [box["name"] for box in boxes][-2:] == ["rdt-showcase", "rdt-install"]
    assert all(abs(box["left"]) <= 1 and abs(box["right"]) <= 1 for box in boxes[-2:]), boxes
    assert_in_source_order(boxes)


@pytest.mark.parametrize("width", [1440, 768, 390])
def test_a_showcase_right_after_the_hero_stands_beside_it_on_wide_screens(browser: Browser, served: dict[str, str], width: int) -> None:
    page = open_page(browser, served["gtk-app"], viewport={"width": width, "height": 900})
    hero, showcase, install, *rest = page.evaluate(SECTIONS_JS)
    assert [hero["name"], showcase["name"], install["name"]] == ["rdt-hero", "rdt-showcase", "rdt-install"]
    if width == 1440:
        assert showcase["left"] > 0 and showcase["top"] < hero["bottom"], (hero, showcase)
        assert install["top"] >= hero["bottom"] - 1 and abs(install["left"]) <= 1, (hero, install)
        assert_in_source_order([install, *rest])
        assert rest[0]["top"] >= showcase["bottom"] - 1
    else:
        assert_in_source_order([hero, showcase, install, *rest])


@pytest.mark.parametrize("width", [1440, 768, 390])
@pytest.mark.parametrize("name", LANDING_PAGES)
def test_tab_moves_through_the_sections_in_page_order(browser: Browser, served: dict[str, str], name: str, width: int) -> None:
    page = open_page(browser, served[name], viewport={"width": width, "height": 900})
    visited: list[int] = []
    for _ in range(80):
        page.keyboard.press("Tab")
        index = page.evaluate(
            """() => {
              const home = document.querySelector('.rdt-home');
              return [...home.children].findIndex((el) => el.contains(document.activeElement));
            }"""
        )
        if index >= 0:
            visited.append(index)
        elif visited:
            break
    assert len(set(visited)) >= 3, visited
    assert visited == sorted(visited), visited


@pytest.mark.parametrize("name", LANDING_PAGES)
def test_the_proof_is_on_the_first_screen(browser: Browser, served: dict[str, str], name: str) -> None:
    page = open_page(browser, served[name], viewport={"width": 1440, "height": 900})
    box = page.locator(PROOF[name][0]).first.bounding_box()
    assert box is not None
    assert box["y"] + min(box["height"], 200) <= 900, box


@pytest.mark.parametrize(
    ("count", "wide", "medium"),
    [(3, [3], [2, 1]), (4, [4], [2, 2]), (5, [3, 2], [2, 2, 1]), (6, [3, 3], [2, 2, 2])],
)
def test_three_to_six_cards_fill_their_rows(browser: Browser, served: dict[str, str], count: int, wide: list[int], medium: list[int]) -> None:
    page = open_page(browser, served["gtk-app"])
    page.locator(".grid.cards > ul").evaluate(
        """(list, count) => {
          const card = list.children[0];
          list.replaceChildren(...Array.from({ length: count }, () => card.cloneNode(true)));
        }""",
        count,
    )
    for width, rows in ((1440, wide), (768, medium), (390, [1] * count)):
        page.set_viewport_size({"width": width, "height": 900})
        boxes = page.locator(".grid.cards > ul > li").evaluate_all(
            "(els) => els.map((el) => { const b = el.getBoundingClientRect(); return [Math.round(b.top), b.left, b.right]; })"
        )
        grid = page.locator(".grid.cards").bounding_box()
        assert grid is not None
        tops = [top for top, _, _ in boxes]
        assert [tops.count(top) for top in sorted(set(tops))] == rows, (width, boxes)
        # every row starts and ends with the grid: no gap where a card is missing
        for top in set(tops):
            row = [box for box in boxes if box[0] == top]
            assert abs(row[0][1] - grid["x"]) <= 1 and abs(row[-1][2] - grid["x"] - grid["width"]) <= 1, (width, row)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_gallery_screens_share_one_frame_and_show_one_scheme(browser: Browser, served: dict[str, str], scheme: str) -> None:
    page = open_page(browser, served["gtk-app"], color_scheme=scheme, viewport={"width": 1440, "height": 900})
    images = page.locator(".rdt-gallery img:visible")
    # the theme's script makes the addresses absolute
    assert images.evaluate_all("(els) => els.map((el) => el.src.split('/').pop())") == [
        f"{shot}-{scheme}.svg" for shot in ("search", "shortcuts", "narrow")
    ]
    sizes = images.evaluate_all("(els) => els.map((el) => [Math.round(el.clientWidth), Math.round(el.clientHeight)].join())")
    assert len(set(sizes)) == 1, sizes
    # a 16:9 screenshot fits whole, and a crop never takes the start of a line
    width, height = map(int, sizes[0].split(","))
    assert abs(width / height - 16 / 9) < 0.02
    assert images.first.evaluate("(el) => getComputedStyle(el).objectPosition") == "0% 0%"
    assert page.locator(".rdt-gallery .glightbox:visible").count() == 3


@pytest.mark.parametrize("scheme", SCHEMES)
def test_a_gallery_without_the_lightbox_hides_the_theme_marked_scheme(browser: Browser, served: dict[str, str], scheme: str) -> None:
    # An older site: no glightbox plugin, and the theme's #only-light and #only-dark instead of the classes.
    page = open_page(browser, served["gtk-app"], color_scheme=scheme)
    page.locator(".rdt-gallery img").evaluate_all(
        """(els) => els.forEach((el) => {
          const name = el.classList.contains('only-light') ? 'only-light' : 'only-dark';
          el.classList.remove(name);
          el.setAttribute('src', el.getAttribute('src') + '#' + name);
          el.closest('a').replaceWith(el);
        })"""
    )
    shown = page.locator(".rdt-gallery img:visible").evaluate_all("(els) => els.map((el) => el.src.split('#').pop())")
    assert shown == [f"only-{scheme}"] * 3


@pytest.mark.parametrize("scheme", SCHEMES)
def test_a_showcase_video_is_framed_like_a_showcase_screenshot(browser: Browser, served: dict[str, str], scheme: str) -> None:
    frame = "(el) => { const s = getComputedStyle(el); return [s.display, s.borderTopLeftRadius, s.boxShadow]; }"
    screenshot = open_page(browser, served["gtk-app"], color_scheme=scheme).locator(".rdt-showcase img:visible").evaluate(frame)
    assert screenshot[2] != "none"
    for width in (1440, 768, 390):
        page = open_page(browser, served[VIDEO_PAGE], color_scheme=scheme, viewport={"width": width, "height": 900})
        video = page.locator(".rdt-showcase video")
        assert video.evaluate(frame) == screenshot
        # the full column, in the shape of the poster (8:5 here), which the browser prefers to the attributes'
        box, column = video.bounding_box(), page.locator(".rdt-showcase").bounding_box()
        assert box is not None and column is not None
        assert abs(box["width"] - column["width"]) <= 1, (width, box, column)
        assert abs(box["width"] / box["height"] - 8 / 5) < 0.02, (width, box)


def test_a_showcase_video_has_a_name_a_focus_ring_and_asks_its_host_for_nothing(browser: Browser, served: dict[str, str]) -> None:
    page = open_page(browser, served[VIDEO_PAGE])
    video = page.locator(".rdt-showcase video")
    assert video.get_attribute("aria-label")
    # the shadow of the frame is no focus ring: the outline has to be there, in the ring colour
    keyboard_focus(page, video)
    assert video.evaluate("(el) => document.activeElement === el")
    style, width, colour = video.evaluate(
        "(el) => { const s = getComputedStyle(el); return [s.outlineStyle, parseFloat(s.outlineWidth), s.outlineColor]; }"
    )
    assert style == "solid" and width > 0
    assert ring_ratio(page, colour)["ratio"] >= 3.0
    # preload="none": the video's host hears from the page only when somebody plays it
    asked: list[str] = []
    page.on("request", lambda request: asked.append(request.url))
    page.reload(wait_until="load")
    page.wait_for_timeout(500)
    assert any(url.endswith("/screenshot-light.svg") for url in asked), asked
    assert not [url for url in asked if url.startswith("https://github.com/")], asked


def test_the_line_length_is_for_text_only(browser: Browser, served: dict[str, str]) -> None:
    page = open_page(browser, served["library"], viewport={"width": 1440, "height": 900})
    widths = page.evaluate(
        """() => {
          const home = document.querySelector('.rdt-home');
          const add = (html) => { home.insertAdjacentHTML('beforeend', html); return home.lastElementChild.getBoundingClientRect().width; };
          return {
            home: home.getBoundingClientRect().width,
            text: add('<p>' + 'word '.repeat(80) + '</p>'),
            image: add('<p><img alt="" width="1000" height="10" src="data:image/gif;base64,R0lGODlhAQABAAAAACw="></p>'),
            centred: add('<p align="center">badges</p>'),
          };
        }"""
    )
    assert widths["text"] < widths["home"] * 0.75, widths
    assert widths["image"] == widths["centred"] == widths["home"], widths


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("name", LANDING_PAGES)
def test_phone_width_has_no_overflow(browser: Browser, served: dict[str, str], name: str, scheme: str) -> None:
    page = open_page(browser, served[name], viewport={"width": 390, "height": 844}, color_scheme=scheme)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert page.locator("h1").count() == 1
    assert page.locator("img:not([alt])").count() == 0
