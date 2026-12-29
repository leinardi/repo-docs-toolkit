"""docstool readme: the README rules and drift against the homepage."""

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
from pathlib import Path
from typing import Any

import pytest
from conftest import docstool_json, make_repo


def test_good_readme_passes_with_its_homepage(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert 50 <= report["data"]["readme"]["lines"] <= 150


def test_bad_readme_planted_faults(tmp_path: Path) -> None:
    repo = make_repo("readme-bad", tmp_path)
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 1
    got = {(f["check"], f["severity"]) for f in report["findings"]}
    assert got == {
        ("readme-picture", "P1"),
        ("broken-anchor", "P1"),
        ("readme-drift", "P2"),
        ("readme-h1", "P2"),
        ("readme-alt", "P2"),
        ("readme-registry-image", "P2"),
        ("readme-badges", "P2"),
        ("readme-length", "P3"),
        ("readme-badges", "P3"),
        ("readme-emoji", "P3"),
        ("readme-license", "P3"),
        ("readme-alerts", "P3"),
    }
    drift = sorted(f["message"] for f in report["findings"] if f["check"] == "readme-drift")
    assert len(drift) == 2


def test_a_card_the_readme_lacks_is_drift_and_the_reverse_is_a_note(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    home = repo / "docs" / "index.md"
    home.write_text(home.read_text(encoding="utf-8").replace("**Honest**", "**Careful**"), encoding="utf-8")
    _, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    drift = [(f["file"], f["message"].split("'")[1]) for f in report["findings"] if f["check"] == "readme-drift"]
    assert drift == [("README.md", "Careful")]
    # The other side is a note, not a fault: a capability may have a section of its own instead of a card.
    assert "'Honest'" in coverage(report)["home"][1]


def test_missing_readme_is_failed_coverage(tmp_path: Path) -> None:
    repo = make_repo("clean", tmp_path)
    code, _ = docstool_json(repo, "readme", "--file", "NOPE.md")
    assert code == 3


def test_wrapped_badges_count_and_the_flathub_button_does_not(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    readme = repo / "README.md"
    _, before = docstool_json(repo, "readme")
    text = readme.read_text(encoding="utf-8")
    wrapped = (
        '<p align="center">\n'
        '  <a href="https://example.org/ci"><img alt="Docs"\n'
        '    src="https://img.shields.io/badge/docs-site-blue?style=flat-square"></a>\n'
        '  <a href="https://flathub.org/apps/org.example.App"><img width="200" alt="Get it on Flathub"\n'
        '    src="https://flathub.org/api/badge?locale=en"></a>\n'
        "</p>\n"
    )
    head, sep, rest = text.partition("</p>\n")
    readme.write_text(head + sep + "\n" + wrapped + rest, encoding="utf-8")
    _, after = docstool_json(repo, "readme")
    assert after["data"]["readme"]["badges"] == before["data"]["readme"]["badges"] + 1
    images = [f for f in after["findings"] if f["check"] == "readme-alt"]
    assert images == []


INSTALL_WRAPPER = '<div class="rdt-install" markdown>\n\n```sh\npip install tool\n```\n\n</div>\n'


def edit_home(repo: Path, old: str, new: str) -> None:
    home = repo / "docs" / "index.md"
    text = home.read_text(encoding="utf-8")
    assert old in text
    home.write_text(text.replace(old, new), encoding="utf-8")


def coverage(report: dict[str, Any]) -> dict[str, tuple[str, str]]:
    return {row["input"]: (row["state"], row["reason"]) for row in report["coverage"]}


def test_an_install_block_under_a_heading_is_compared(tmp_path: Path) -> None:
    # No rdt-install wrapper: content tabs under "## Install", after an unrelated code block.
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, "```console\n$ tool check\n```\n")
    home = repo / "docs" / "index.md"
    home.write_text(home.read_text(encoding="utf-8") + '\n## Install\n\n=== "pip"\n\n    ```sh\n    pip install tool\n    ```\n', encoding="utf-8")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert report["data"]["home"]["install"] == "pip install tool"
    edit_home(repo, "    pip install tool", "    pip install other")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 1
    assert ["install block" in f["message"] for f in report["findings"]] == [True]


def test_the_install_wrapper_wins_over_a_heading(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, "## Get started\n\n```sh\ntool init\n```\n\n" + INSTALL_WRAPPER)
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert report["data"]["home"]["install"] == "pip install tool"


def test_an_install_block_on_one_side_only_is_named(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, "")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    state, reason = coverage(report)["home-install"]
    assert state == "partial"
    assert "docs/index.md" in reason and "not compared" in reason


def test_a_homepage_without_cards_says_features_are_not_compared(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    home = repo / "docs" / "index.md"
    home.write_text(home.read_text(encoding="utf-8").split("## Features")[0], encoding="utf-8")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert coverage(report)["home"] == ("complete", "docs/index.md; no feature cards, so the README's features are not compared")


@pytest.mark.parametrize(
    ("body", "install"),
    [
        # Building from source is not the command most readers need.
        ("## Install from the source\n\n```sh\nmake install\n```\n\n## Install\n\n```sh\npip install tool\n```\n", "pip install tool"),
        ("## Installing from source\n\n```sh\nmake install\n```\n", None),
        # "Uninstall" is not an install heading.
        ("## Uninstall\n\n```sh\npip uninstall tool\n```\n\n## Install\n\n```sh\npip install tool\n```\n", "pip install tool"),
        # A wrapper without a command is a gap to name, not a reason to take a block from elsewhere.
        ('<div class="rdt-install" markdown>\n\nSee the guide.\n\n</div>\n\n## Get started\n\n```sh\ntool init\n```\n', None),
        # A heading without a command does not hide the next one that has it.
        ("## Get started\n\nRead the guide.\n\n## Installation\n\n```sh\npip install tool\n```\n", "pip install tool"),
    ],
)
def test_which_block_is_the_install_block(tmp_path: Path, body: str, install: str | None) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, body)
    _, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert report["data"]["home"]["install"] == install
    assert ("home-install" in coverage(report)) == (install is None)


@pytest.mark.parametrize(
    "before",
    [
        "## Quick start\n\n```sh\ntool init\n```\n\n",
        "## Before you install\n\n```sh\npython3 --version\n```\n\n",
        "## No reinstall needed\n\n```sh\ntool init\n```\n\n",
    ],
)
def test_an_install_heading_wins_over_headings_that_only_mention_it(tmp_path: Path, before: str) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, before + "## \N{PACKAGE} Installation\n\n```sh\npip install tool\n```\n")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert report["data"]["home"]["install"] == "pip install tool"


@pytest.mark.parametrize(
    ("before", "install"),
    [
        ("## Getting started\n\n```sh\npip install tool\n```\n\n", "pip install tool"),
        # On its own it is still the README's install section.
        ("", "make install"),
    ],
)
def test_a_readme_section_on_building_from_source_does_not_win(tmp_path: Path, before: str, install: str) -> None:
    repo = make_repo("readme-good", tmp_path)
    readme = repo / "README.md"
    text = re.sub(r"(?m)^## .*(?:[Ii]nstall|[Ss]tart).*$", "## Setup", readme.read_text(encoding="utf-8"))
    readme.write_text(text + "\n" + before + "## Installing from source\n\n```sh\nmake install\n```\n", encoding="utf-8")
    _, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert report["data"]["readme"]["install"] == install


def test_a_get_started_block_is_not_taken_for_the_install_command(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, "## Get started\n\n```sh\ntool init\n```\n")
    code, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    assert code == 0, report["findings"]
    assert coverage(report)["home-install"][0] == "partial"


def test_no_install_block_on_either_side_is_named(tmp_path: Path) -> None:
    repo = make_repo("readme-good", tmp_path)
    edit_home(repo, INSTALL_WRAPPER, "## Setup\n\n```sh\npip install other\n```\n")
    readme = repo / "README.md"
    text = readme.read_text(encoding="utf-8")
    renamed = re.sub(r"(?m)^## .*(?:[Ii]nstall|[Ss]tart).*$", "## Setup", text)
    assert renamed != text
    readme.write_text(renamed, encoding="utf-8")
    _, report = docstool_json(repo, "readme", "--home", "docs/index.md")
    state, reason = coverage(report)["home-install"]
    assert state == "partial"
    assert "README.md" in reason and "docs/index.md" in reason
