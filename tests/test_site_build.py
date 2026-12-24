"""docstool site-build: fresh output, a stamp of the inputs, staleness, and one real Zensical build."""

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

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import DOCSTOOL, docstool_code, docstool_json, git, load_module, make_repo, run_script

FAKEGEN = Path(__file__).parent / "fakegen.py"
GEN = f"{sys.executable} {FAKEGEN}"


def prebuilt(repo: Path, pages: dict[str, str]) -> None:
    for rel, text in pages.items():
        path = repo / "prebuilt" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def build(repo: Path, out: Path, *extra: str) -> tuple[int, dict[str, Any]]:
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", GEN, "--format", "json", *extra)
    return result.returncode, json.loads(result.stdout) if result.stdout else {"stderr": result.stderr}


def site_repo(tmp_path: Path) -> Path:
    repo = make_repo("clean", tmp_path)
    prebuilt(repo, {"index.html": "<h1 id='clean'>Clean</h1>"})
    config = repo / "zensical.toml"
    config.write_text(
        config.read_text(encoding="utf-8").replace(
            "[project.markdown_extensions.attr_list]", 'extra_css = ["assets/extra.css"]\n\n[project.markdown_extensions.attr_list]'
        )
        + '\n[project.markdown_extensions."pymdownx.snippets"]\nbase_path = ["."]\n',
        encoding="utf-8",
    )
    (repo / "docs" / "assets" / "extra.css").write_text("a {}\n", encoding="utf-8")
    (repo / "includes").mkdir()
    (repo / "includes" / "outer.md").write_text('--8<-- "includes/inner.md"\n', encoding="utf-8")
    (repo / "includes" / "inner.md").write_text("inner\n", encoding="utf-8")
    guide = repo / "docs" / "guide.md"
    guide.write_text(guide.read_text(encoding="utf-8") + '\n--8<-- "README.md"\n\n--8<-- "includes/outer.md"\n', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "site")
    return repo


def test_build_writes_a_stamp_with_every_input(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    code, report = build(repo, tmp_path / "out")
    assert code == 0, report
    stamp = json.loads((tmp_path / "out" / ".docstool-build.json").read_text(encoding="utf-8"))
    assert {"zensical.toml", "docs/guide.md", "docs/assets/extra.css", "README.md", "includes/outer.md", "includes/inner.md"} <= set(stamp["inputs"])
    assert not any(k.startswith("docs/internal/") for k in stamp["inputs"])
    assert stamp["dependencies"] == "complete"
    assert (tmp_path / "out" / "index.html").is_file()
    assert not (repo / "site").exists()


@pytest.mark.parametrize(
    ("rel", "stale"),
    [
        ("README.md", True),
        ("includes/inner.md", True),
        ("docs/assets/extra.css", True),
        ("docs/internal/receipts.json", False),
        ("docs/internal/README.md", True),
    ],
)
def test_stamp_staleness(tmp_path: Path, rel: str, stale: bool) -> None:
    repo = site_repo(tmp_path)
    if rel == "docs/internal/README.md":
        # without exclude_docs, docs/internal/ is published and so a build input
        config = repo / "zensical.toml"
        config.write_text(config.read_text(encoding="utf-8").replace('exclude_docs = """\ninternal/\n"""\n', ""), encoding="utf-8")
    assert build(repo, tmp_path / "out")[0] == 0
    path = repo / rel
    path.write_text((path.read_text(encoding="utf-8") if path.exists() else "") + "changed\n", encoding="utf-8")
    assert (docstool_code(repo, "check", "--built", str(tmp_path / "out")) == 2) is stale


def test_ref_build_leaves_the_working_tree_alone(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (repo / "docs" / "guide.md").write_text("# Uncommitted\n", encoding="utf-8")
    before = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts}
    code, report = build(repo, tmp_path / "out", "--ref", "HEAD")
    assert code == 0, report
    assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.parts} == before
    stamp = json.loads((tmp_path / "out" / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["commit"] and stamp["ref"] == "HEAD"
    assert "Uncommitted" not in json.dumps(stamp)


def test_failures_leave_no_stamp(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (repo / "FAIL").write_text("", encoding="utf-8")
    code, _ = build(repo, tmp_path / "out")
    assert code == 2
    assert not (tmp_path / "out" / ".docstool-build.json").exists()
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "x").write_text("", encoding="utf-8")
    assert build(repo, tmp_path / "busy")[0] == 2


def test_missing_generator_gives_the_install_hint(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    repo = site_repo(tmp_path)
    module = load_module("docstool_nogen", DOCSTOOL)
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    code = module.main(["site-build", "--root", str(repo), "--out", str(tmp_path / "out")])
    assert code == 2
    assert f"pip install zensical=={module.KNOWN_ZENSICAL}" in capsys.readouterr().err


def test_check_refuses_unstamped_or_edited_output(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (tmp_path / "plain").mkdir()
    assert docstool_code(repo, "check", "--built", str(tmp_path / "plain")) == 2
    assert build(repo, tmp_path / "out")[0] == 0
    (tmp_path / "out" / "index.html").write_text("edited", encoding="utf-8")
    assert docstool_code(repo, "check", "--built", str(tmp_path / "out")) == 2


def test_unknown_plugin_or_hooks_make_dependencies_partial(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.some-plugin]\n", encoding="utf-8")
    code, report = build(repo, tmp_path / "out")
    assert code == 0, report
    assert report["data"]["dependencies"] == "partial"


def test_mkdocs_hooks_make_dependencies_partial(tmp_path: Path) -> None:
    repo = make_repo("mkdocs-site", tmp_path)
    assert "hooks:" in (repo / "mkdocs.yml").read_text(encoding="utf-8")
    prebuilt(repo, {"index.html": "<h1 id='home'>Home</h1>"})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "prebuilt")
    code, report = build(repo, tmp_path / "out", "--generator", "mkdocs")
    assert code == 0, report
    stamp = json.loads((tmp_path / "out" / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] == "partial"
    assert any(d.startswith("hooks") for d in stamp["unknown_dependencies"])


@pytest.mark.zensical
def test_a_real_zensical_build(tmp_path: Path) -> None:
    if shutil.which("zensical") is None:
        if os.environ.get("DOCSTOOL_REQUIRE_ZENSICAL"):
            pytest.fail("zensical is not installed but DOCSTOOL_REQUIRE_ZENSICAL is set")
        pytest.skip("zensical is not installed")
    repo = make_repo("clean", tmp_path)
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(tmp_path / "out"), "--format", "json")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "out" / "guide" / "index.html").is_file()
    code, report = docstool_json(repo, "check", "--built", str(tmp_path / "out"), "--save-baseline", str(tmp_path / "urls.json"))
    assert code == 0, report["findings"]
    routes = json.loads((tmp_path / "urls.json").read_text(encoding="utf-8"))["routes"]
    assert "install" in routes["guide/"]["ids"]


@pytest.mark.zensical
def test_a_real_zensical_build_with_git_authors(tmp_path: Path) -> None:
    if shutil.which("zensical") is None:
        if os.environ.get("DOCSTOOL_REQUIRE_ZENSICAL"):
            pytest.fail("zensical is not installed but DOCSTOOL_REQUIRE_ZENSICAL is set")
        pytest.skip("zensical is not installed")
    repo = make_repo("clean", tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    # git-authors asks git whether each page is committed: the staged index must say so
    for extra in ((), ("--ref", "HEAD")):
        out = tmp_path / f"out{len(extra)}"
        result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--format", "json", *extra)
        assert result.returncode == 0, result.stderr
        assert (out / "guide" / "index.html").is_file()


def _real_build(repo: Path, out: Path) -> None:
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--format", "json")
    assert result.returncode == 0, result.stderr


@pytest.mark.zensical
def test_real_zensical_anchor_redirects_preserve_fragments(tmp_path: Path) -> None:
    # Zensical 0.1.5 writes anchor redirects only to redirect.json, keyed "page/#anchor"; check follows them
    if shutil.which("zensical") is None:
        if os.environ.get("DOCSTOOL_REQUIRE_ZENSICAL"):
            pytest.fail("zensical is not installed but DOCSTOOL_REQUIRE_ZENSICAL is set")
        pytest.skip("zensical is not installed")
    repo = make_repo("clean", tmp_path)
    _real_build(repo, tmp_path / "old")
    assert docstool_json(repo, "check", "--built", str(tmp_path / "old"), "--save-baseline", str(tmp_path / "urls.json"))[0] == 0
    guide = repo / "docs" / "guide.md"
    guide.write_text(guide.read_text(encoding="utf-8").replace("## Install", "## Setup"), encoding="utf-8")
    config = repo / "zensical.toml"
    plain = config.read_text(encoding="utf-8")
    config.write_text(plain + '\n[project.plugins.redirects.redirect_maps]\n"guide.md#install" = "guide.md#setup"\n', encoding="utf-8")
    _real_build(repo, tmp_path / "new")
    assert json.loads((tmp_path / "new" / "redirect.json").read_text(encoding="utf-8")) == {"guide/#install": "guide/#setup"}
    _, report = docstool_json(repo, "check", "--built", str(tmp_path / "new"), "--baseline", str(tmp_path / "urls.json"))
    # README.md still links the old anchor (a source finding); the built site loses no URL or fragment
    assert [f for f in report["findings"] if f["file"].endswith("urls.json")] == []
    assert {r["input"]: r["state"] for r in report["coverage"]}["url_baseline"] == "complete"
    config.write_text(plain, encoding="utf-8")
    _real_build(repo, tmp_path / "bare")
    _, report = docstool_json(repo, "check", "--built", str(tmp_path / "bare"), "--baseline", str(tmp_path / "urls.json"))
    assert "fragment-lost" in {f["check"] for f in report["findings"]}


def script_generator(tmp_path: Path, body: str) -> str:
    """A one-off generator: a Python script run in the staged tree, as --generator-cmd."""
    script = tmp_path / "gen.py"
    script.write_text(
        "import pathlib, subprocess, sys\nif sys.argv[1:2] == ['--version']:\n    print('gen 1.0')\n    sys.exit(0)\n" + body,
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


def test_mkdocs_generator_reads_mkdocs_yml_when_both_configs_exist(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (repo / "mkdocs.yml").write_text("site_name: Clean\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "both configs")
    gen = script_generator(
        tmp_path, "assert sys.argv[-1] == 'mkdocs.yml', sys.argv\npathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n"
    )
    for extra in ((), ("--ref", "HEAD")):
        out = tmp_path / f"out{len(extra)}"
        result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator", "mkdocs", "--generator-cmd", gen, *extra)
        assert result.returncode == 0, result.stderr
        stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
        assert stamp["command"].endswith("-f mkdocs.yml")
        assert "mkdocs.yml" in stamp["inputs"]
        # check reads the stamp against mkdocs.yml too: the build is not stale
        assert docstool_code(repo, "check", "--built", str(out)) in (0, 1)


def test_git_plugins_get_the_history_without_touching_the_repository(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-revision-date-localized]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "dates")
    last_change = git(repo, "log", "-1", "--format=%H", "--", "docs/guide.md").strip()
    before = sorted(p.relative_to(repo / ".git").as_posix() for p in (repo / ".git").rglob("*"))
    gen = script_generator(
        tmp_path,
        "log = subprocess.run(['git', 'log', '-1', '--format=%H', '--', 'docs/guide.md'], capture_output=True, text=True)\n"
        "assert log.returncode == 0 and log.stdout.strip(), log.stderr\n"
        "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text(log.stdout)\n",
    )
    for extra in ((), ("--ref", "HEAD")):
        out = tmp_path / f"out{len(extra)}"
        result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen, *extra)
        assert result.returncode == 0, result.stderr
        assert (out / "index.html").read_text(encoding="utf-8").strip() == last_change
    assert sorted(p.relative_to(repo / ".git").as_posix() for p in (repo / ".git").rglob("*")) == before
    assert git(repo, "status", "--porcelain") == ""


def test_git_authors_records_the_mailmap_and_the_ignore_commits_file(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + '\n[project.plugins.git-authors]\nignore_commits = ".git-blame-ignore-revs"\n', encoding="utf-8"
    )
    (repo / ".mailmap").write_text("Jane Doe <jane@example.org> <old@example.org>\n", encoding="utf-8")
    (repo / ".git-blame-ignore-revs").write_text("# formatting\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert {".mailmap", ".git-blame-ignore-revs", "git:HEAD"} <= set(stamp["inputs"])
    assert stamp["dependencies"] == "complete"


def test_git_authors_with_a_missing_ignore_commits_file_is_incomplete(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + '\n[project.plugins.git-authors]\nignore_commits = "missing-revs"\n', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] != "complete", result.stdout


def test_a_disabled_git_authors_plugin_reads_no_ignore_commits_file(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + '\n[project.plugins.git-authors]\nenabled = false\nignore_commits = "missing-revs"\n', encoding="utf-8"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors off")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] == "complete"


def test_an_absolute_ignore_commits_path_inside_the_repository_is_recorded(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    revs = repo / "revs"
    revs.write_text("# formatting\n", encoding="utf-8")
    config = repo / "zensical.toml"
    config.write_text(
        config.read_text(encoding="utf-8") + f'\n[project.plugins.git-authors]\nignore_commits = "{revs.as_posix()}"\n', encoding="utf-8"
    )
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert "revs" in stamp["inputs"]
    assert stamp["dependencies"] == "complete"


def test_an_ignored_mailmap_the_build_does_not_see_is_incomplete(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    (repo / ".gitignore").write_text(".mailmap\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    (repo / ".mailmap").write_text("Jane Doe <jane@example.org> <old@example.org>\n", encoding="utf-8")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert ".mailmap" not in stamp["inputs"]
    assert stamp["dependencies"] != "complete"


def test_a_shallow_checkout_stays_shallow_for_the_generator(tmp_path: Path) -> None:
    origin = site_repo(tmp_path)
    config = origin / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-revision-date-localized]\n", encoding="utf-8")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "dates")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--depth", "1", origin.resolve().as_uri(), str(clone)], check=True, capture_output=True)
    gen = script_generator(
        tmp_path,
        "shallow = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'], capture_output=True, text=True)\n"
        "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text(shallow.stdout)\n",
    )
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(clone), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    assert (out / "index.html").read_text(encoding="utf-8").strip() == "true"
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["inputs"]["git:shallow"].startswith("true:")
    # the same commit with its full history is another build: the shallow one is stale
    assert docstool_code(clone, "check", "--built", str(out)) in (0, 1)
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--unshallow"], check=True, capture_output=True)
    assert docstool_code(clone, "check", "--built", str(out)) not in (0, 1)


def test_an_unreadable_mailmap_is_incomplete(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    (repo / ".mailmap").write_text("Jane Doe <jane@example.org> <old@example.org>\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    module = load_module("docstool_mailmap", DOCSTOOL)
    real_sha256 = module.file_sha256
    monkeypatch.setattr(module, "file_sha256", lambda path: None if Path(path).name == ".mailmap" else real_sha256(path))
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    module.main(["site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen])
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert ".mailmap" not in stamp["inputs"]
    assert stamp["dependencies"] != "complete"


def test_a_ref_build_records_the_shallow_state_of_the_repository(tmp_path: Path) -> None:
    origin = site_repo(tmp_path)
    config = origin / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-revision-date-localized]\n", encoding="utf-8")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "dates")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--depth", "1", origin.resolve().as_uri(), str(clone)], check=True, capture_output=True)
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(clone), "--out", str(out), "--generator-cmd", gen, "--ref", "HEAD")
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["inputs"]["git:shallow"].startswith("true:")
    assert docstool_code(clone, "check", "--built", str(out)) in (0, 1)
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--unshallow"], check=True, capture_output=True)
    assert docstool_code(clone, "check", "--built", str(out)) not in (0, 1)


@pytest.mark.skipif(os.name != "posix", reason="needs symlinks")
def test_ignore_commits_follows_a_symlink_before_a_parent_segment(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (repo / "sub" / "dir").mkdir(parents=True)
    (repo / "sub" / "revs").write_text("# the file git opens\n", encoding="utf-8")
    (repo / "revs").write_text("# the file a lexical join names\n", encoding="utf-8")
    (repo / "link").symlink_to("sub/dir")
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + '\n[project.plugins.git-authors]\nignore_commits = "link/../revs"\n', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert "sub/revs" in stamp["inputs"]
    assert "revs" not in stamp["inputs"]


def test_deepening_a_shallow_checkout_makes_its_build_stale(tmp_path: Path) -> None:
    origin = site_repo(tmp_path)
    config = origin / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    for index in range(3):
        git(origin, "add", "-A")
        git(origin, "commit", "-q", "--allow-empty", "-m", f"step {index}")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", "--depth", "1", origin.resolve().as_uri(), str(clone)], check=True, capture_output=True)
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(clone), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    assert docstool_code(clone, "check", "--built", str(out)) in (0, 1)
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--deepen", "1"], check=True, capture_output=True)
    assert git(clone, "rev-parse", "--is-shallow-repository").strip() == "true"
    assert docstool_code(clone, "check", "--built", str(out)) not in (0, 1)


@pytest.mark.parametrize(("options", "reads"), [("", True), ("use_git = false", False), ("enabled = false", False)])
def test_an_rss_feed_dated_from_git_gets_and_records_the_history(tmp_path: Path, options: str, reads: bool) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + f"\n[project.plugins.rss]\n{options}\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feed")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text(str(pathlib.Path('.git').is_dir()))\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    assert (out / "index.html").read_text(encoding="utf-8") == str(reads)
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert ({"git:HEAD", "git:shallow"} <= set(stamp["inputs"])) is reads
    # a new commit changes the feed's dates, so the build is stale
    git(repo, "commit", "-q", "--allow-empty", "-m", "later")
    assert (docstool_code(repo, "check", "--built", str(out)) == 2) is reads


def test_a_disabled_git_plugin_does_not_record_the_shallow_state(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\nenabled = false\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors off")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert "git:shallow" not in stamp["inputs"]


@pytest.mark.skipif(os.name != "posix", reason="needs symlinks")
def test_an_ignore_commits_symlink_loop_is_incomplete_not_a_crash(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    (repo / "loop").symlink_to("loop")
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + '\n[project.plugins.git-authors]\nignore_commits = "loop/revs"\n', encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert "Traceback" not in result.stderr, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] != "complete"


def test_a_shallow_boundary_on_unrelated_history_keeps_the_build_fresh(tmp_path: Path) -> None:
    origin = site_repo(tmp_path)
    config = origin / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "authors")
    git(origin, "switch", "-q", "-c", "other")
    for index in range(3):
        git(origin, "commit", "-q", "--allow-empty", "-m", f"other {index}")
    git(origin, "switch", "-q", "-")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", "--no-single-branch", origin.resolve().as_uri(), str(clone)], check=True, capture_output=True
    )
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(clone), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    shallow_before = (clone / ".git" / "shallow").read_text(encoding="ascii")
    subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--depth", "3", "origin", "other"], check=True, capture_output=True)
    assert (clone / ".git" / "shallow").read_text(encoding="ascii") != shallow_before
    assert docstool_code(clone, "check", "--built", str(out)) in (0, 1)


def test_an_unreadable_shallow_boundary_is_incomplete(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    module = load_module("docstool_shallow_unknown", DOCSTOOL)
    monkeypatch.setattr(module, "_shallow_state", lambda repo, commit=None: "unknown")
    monkeypatch.setattr(module, "_history_state", lambda root, commit=None, git_dir=None: "unknown")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    module.main(["site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen])
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] != "complete"


def test_history_that_changes_during_the_build_writes_no_stamp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    module = load_module("docstool_shallow_race", DOCSTOOL)
    # the staged copy saw one boundary, the repository names another after the build
    monkeypatch.setattr(module, "_history_state", lambda root, commit=None, git_dir=None: "true:" + "a" * 64)
    monkeypatch.setattr(module, "_shallow_state", lambda repo, commit=None: "true:" + "b" * 64)
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    code = module.main(["site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen])
    assert code == 2
    assert not (out / ".docstool-build.json").exists()


def test_a_git_plugin_zensical_ignores_records_no_history(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-committers]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "committers")
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 0, result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert "git:shallow" not in stamp["inputs"]


def test_a_configured_mailmap_file_is_incomplete(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    outside = tmp_path / "people.mailmap"
    outside.write_text("Jane Doe <jane@example.org> <old@example.org>\n", encoding="utf-8")
    git(repo, "config", "mailmap.file", str(outside))
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode in (0, 3), result.stderr
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert stamp["dependencies"] != "complete"
    assert any("mailmap.file" in reason for reason in stamp["unknown_dependencies"])


def test_head_that_moves_during_the_build_writes_no_stamp(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(
        tmp_path,
        "if sys.argv[1:2] == ['build']:\n"
        f"    subprocess.run(['git', '-C', {str(repo)!r}, '-c', 'user.name=T', '-c', 'user.email=t@example.org', 'commit', '-q', '--allow-empty', '-m', 'moved'], check=True)\n"
        "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n",
    )
    out = tmp_path / "out"
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen)
    assert result.returncode == 2, result.stdout
    assert "HEAD moved" in result.stderr
    assert not (out / ".docstool-build.json").exists()


def test_the_generator_does_not_inherit_a_git_dir(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-authors]\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "authors")
    gen = script_generator(
        tmp_path,
        "import os\nleaked = sorted(k for k in os.environ if k.startswith('GIT_'))\n"
        "top = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()\n"
        "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text(repr(leaked) + '|' + str(pathlib.Path(top).resolve() == pathlib.Path.cwd().resolve()))\n",
    )
    out = tmp_path / "out"
    command = [sys.executable, "-I", str(DOCSTOOL), "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen, "--ref", "HEAD"]
    environment = {**os.environ, "GIT_DIR": str(repo / ".git"), "GIT_WORK_TREE": str(repo)}
    result = subprocess.run(command, capture_output=True, text=True, check=False, env=environment)
    assert result.returncode == 0, result.stderr
    assert (out / "index.html").read_text(encoding="utf-8") == "[]|True"


def test_lent_history_ignores_an_inherited_git_dir_and_keeps_ignored_committed_inputs(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    config = repo / "zensical.toml"
    config.write_text(config.read_text(encoding="utf-8") + "\n[project.plugins.git-revision-date-localized]\n", encoding="utf-8")
    (repo / ".gitignore").write_text("*.css\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "dates, and a committed file that .gitignore matches")
    assert "docs/assets/extra.css" in git(repo, "ls-files")
    before = sorted(p.relative_to(repo / ".git").as_posix() for p in (repo / ".git").rglob("*"))
    gen = script_generator(tmp_path, "pathlib.Path('site').mkdir()\npathlib.Path('site/index.html').write_text('x')\n")
    out = tmp_path / "out"
    command = [sys.executable, "-I", str(DOCSTOOL), "site-build", "--root", str(repo), "--out", str(out), "--generator-cmd", gen, "--ref", "HEAD"]
    environment = {**os.environ, "GIT_DIR": str(repo / ".git"), "GIT_WORK_TREE": str(repo)}
    result = subprocess.run(command, capture_output=True, text=True, check=False, env=environment)
    assert result.returncode == 0, result.stderr
    assert sorted(p.relative_to(repo / ".git").as_posix() for p in (repo / ".git").rglob("*")) == before
    stamp = json.loads((out / ".docstool-build.json").read_text(encoding="utf-8"))
    assert "docs/assets/extra.css" in stamp["inputs"]


def test_a_failed_build_keeps_the_location_lines(tmp_path: Path) -> None:
    repo = site_repo(tmp_path)
    gen = script_generator(
        tmp_path,
        "print('Warning: anchor does not exist')\nprint('   --> index.md:3:27')\nprint('Aborted because --strict flag is set')\nsys.exit(1)\n",
    )
    result = run_script(DOCSTOOL, "site-build", "--root", str(repo), "--out", str(tmp_path / "out"), "--generator-cmd", gen)
    assert result.returncode == 2
    assert "index.md:3:27" in result.stderr
