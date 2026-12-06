"""Every place that names the Zensical version the toolkit is tested with agrees on it.

Dependabot bumps tools/docs; this test then fails until docstool's KNOWN_ZENSICAL, the skill's
shipped asset and its text move with it (the zensical-upgrade skill in .agents/skills/).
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

import re
import tomllib

import pytest
from conftest import DOCSTOOL, REPO_ROOT, load_module

docstool = load_module("docstool_pins", DOCSTOOL)
KNOWN = docstool.KNOWN_ZENSICAL


def _pyproject_pin(rel: str) -> str:
    data = tomllib.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
    pins = [str(d).split("==", 1)[1] for d in data["project"]["dependencies"] if str(d).startswith("zensical==")]
    assert len(pins) == 1, f"{rel} must pin zensical with == exactly once"
    return pins[0]


def test_the_docs_project_and_the_shipped_asset_pin_known_zensical() -> None:
    assert _pyproject_pin("tools/docs/pyproject.toml") == KNOWN
    assert _pyproject_pin("skills/zensical-site/assets/tools/docs/pyproject.toml") == KNOWN


def test_the_lock_resolves_known_zensical() -> None:
    lock = tomllib.loads((REPO_ROOT / "tools/docs/uv.lock").read_text(encoding="utf-8"))
    versions = [p["version"] for p in lock["package"] if p["name"] == "zensical"]
    assert versions == [KNOWN]


def _lock_versions(name: str) -> set[str]:
    lock = tomllib.loads((REPO_ROOT / "tools/docs/uv.lock").read_text(encoding="utf-8"))
    versions = {str(p["version"]) for p in lock["package"] if p["name"] == name}
    assert versions, f"tools/docs/uv.lock does not resolve {name}"
    return versions


# What ships and the plugin's own site; docs/internal/ holds dated records of older versions.
NAMED_VERSION_FILES = ("skills/**/*", "docs/**/*", "zensical.toml", "README.md")
NAMED_VERSION_SUFFIXES = {".md", ".toml", ".html", ".css", ".py", ".yaml"}
# A statement of a tested version: "Zensical 0.1.3", "zensical-ui 0.0.43", "zensical==0.1.3" or
# "pymdown-extensions 13.1.2", in any Markdown form ("`Zensical` 0.1.3", "**Zensical 0.1.3**") and
# across a soft line break, also inside a wrapped comment or quote. Markup and the comment or quote
# marker that opens a line are stripped first; they never hold a newline, so line numbers hold.
# The whole version is compared: "1.2.3.1" or "1.2.3rc1" is not "1.2.3", a full stop after one is.
NAMED_VERSION = re.compile(
    r"\b(zensical(?:-ui)?|pymdown-extensions)(?:\s+v?|\s*==\s*)(\d+(?:\.\d+)+(?:(?:a|b|rc|\.post|\.dev)\d+)?)(?!\.?\w)", re.IGNORECASE
)
# History, not a claim about the tested version: "since Zensical 0.1.4", "added in Zensical 0.1.5".
HISTORY = re.compile(
    r"\b(?:since|before|until|prior to|older than|(?:added|changed|removed|deprecated|introduced|fixed|renamed) in)\s+$", re.IGNORECASE
)
MARKUP = re.compile(r"[`*_]")
LINE_MARKER = re.compile(r"^[ \t]*(?:#+|>+|//)[ \t]?", re.MULTILINE)


def stale_mentions(text: str, expected: dict[str, set[str]]) -> list[str]:
    """The version statements in text that name something other than the expected versions."""
    plain = MARKUP.sub("", LINE_MARKER.sub("", text))
    stale = []
    for match in NAMED_VERSION.finditer(plain):
        name, version = match.group(1).lower(), match.group(2)
        if version not in expected[name] and not HISTORY.search(plain[: match.start()]):
            stale.append(f"{plain.count(chr(10), 0, match.start()) + 1}: {' '.join(match.group(0).split())}")
    return stale


EXPECTED_SAMPLE = {"zensical": {"1.2.3"}, "zensical-ui": {"0.0.9"}, "pymdown-extensions": {"10.1", "11.0.1"}}


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Tested with Zensical 1.2.2.", "1: Zensical 1.2.2"),
        ("Tested with `Zensical` `1.2.2`.", "1: Zensical 1.2.2"),
        ("Tested with **Zensical 1.2.2**.", "1: Zensical 1.2.2"),
        ("pin `zensical==1.2.2`", "1: zensical==1.2.2"),
        ('dependencies = ["zensical == 1.2.2"]', "1: zensical == 1.2.2"),
        ("theme from zensical-ui 0.0.8", "1: zensical-ui 0.0.8"),
        ("Zensical v1.2.2 renamed the key", "1: Zensical v1.2.2"),
        ("checked with pymdown-extensions 11.0", "1: pymdown-extensions 11.0"),
        ("Intro.\n\nThis page is tested with Zensical\n1.2.2 and nothing else.", "3: Zensical 1.2.2"),
        ("# Plugins Zensical\n# 1.2.2 implements", "1: Zensical 1.2.2"),
        ("> Tested with `Zensical`\n> 1.2.2.", "1: Zensical 1.2.2"),
        ("Tested with _Zensical_ 1.2.2.", "1: Zensical 1.2.2"),
        ("Tested with __Zensical 1.2.2__.", "1: Zensical 1.2.2"),
        ("pin zensical==1.2.3.1", "1: zensical==1.2.3.1"),
        ("Tested with Zensical 1.2.3rc1.", "1: Zensical 1.2.3rc1"),
    ],
)
def test_a_stale_version_statement_is_found(text: str, found: str) -> None:
    assert stale_mentions(text, EXPECTED_SAMPLE) == [found]


@pytest.mark.parametrize(
    "text",
    [
        "Tested with `Zensical` 1.2.3, zensical-ui 0.0.9 and pymdown-extensions 11.0.1.",
        "Supported since Zensical 1.2.0.",
        "Supported since\nZensical 1.2.0.",
        "Tested with _Zensical_ 1.2.3 and __zensical-ui 0.0.9__.",
        "Supported since _Zensical 1.2.0_.",
        "Tested with Zensical 1.2.3. Nothing else.",
        "The key was renamed in Zensical 1.1.0; before `Zensical 1.0.0` it did not exist.",
        "Deprecated in zensical-ui 0.0.5.",
        "zensical>=1.0.0 is a range, not a pin",
    ],
)
def test_the_current_version_and_explicit_history_pass(text: str) -> None:
    assert stale_mentions(text, EXPECTED_SAMPLE) == []


def test_every_named_zensical_version_is_the_known_one() -> None:
    """A bump that leaves "Zensical <old>" in a reference, asset comment or page fails here."""
    expected = {name: _lock_versions(name) for name in ("zensical-ui", "pymdown-extensions")} | {"zensical": {KNOWN}}
    stale = []
    for pattern in NAMED_VERSION_FILES:
        for path in sorted(REPO_ROOT.glob(pattern)):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if path.is_file() and not rel.startswith("docs/internal/") and path.suffix in NAMED_VERSION_SUFFIXES:
                stale += [f"{rel}:{hit}" for hit in stale_mentions(path.read_text(encoding="utf-8"), expected)]
    assert not stale, f"expected {expected}: {stale}"


def test_the_skill_text_names_known_zensical() -> None:
    for rel in ("skills/zensical-site/SKILL.md", "skills/zensical-site/references/config.md"):
        pins = set(re.findall(r"zensical==([\w.]+)", (REPO_ROOT / rel).read_text(encoding="utf-8")))
        assert pins == {KNOWN}, f"{rel} names zensical {sorted(pins)}, docstool knows {KNOWN}"
