"""docstool plan, drift and inventory: the fixes from a restructure of a large repository."""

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

import hashlib
import json
import tomllib
from pathlib import Path
from typing import Any

import pytest
from conftest import DOCSTOOL, REPO_ROOT, docstool_json, git, load_module, make_repo, run_script
from test_plan import ART, MESSY_PLAN, MESSY_SOURCES, approve, write_plan

PLAN_META = '[meta]\nschema = 2\nbase_commit = "0000000"\n'


def plan_meta(directory: str = ART, **records: str) -> str:
    """A schema 2 [meta] that declares every required record in directory, with these overrides."""

    def at(name: str) -> str:
        return f"{directory}/{name}" if directory != "." else name

    fields = {
        "blocks": at("blocks.json"),
        "mappings": at("mappings.toml"),
        "receipts": at("review-receipts.json"),
        "apply_log": at("apply-log.json"),
        **records,
    }
    return PLAN_META + "".join(f'{key} = "{value}"\n' for key, value in fields.items())


KEEP: dict[str, list[dict[str, Any]]] = {"keep": [{"paths": ["docs/index.md", "docs/guide.md", "docs/reference.md", "docs/internal/"]}]}


def repo_with(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = make_repo("clean", tmp_path)
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "files")
    return repo


def checks(report: dict[str, Any]) -> set[str]:
    return {f["check"] for f in report["findings"]}


# --- several splits of one file ----------------------------------------------------------------

BIG = "# Big\n\n## Alpha\n\nA text, see [gamma](#gamma).\n\n## Beta\n\nB text.\n\n## Gamma\n\nC text.\n\n- one\n- two\n"


def test_every_split_of_one_file_is_applied(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": BIG})
    splits = [
        {"from": "docs/big.md", "heading": "Alpha", "to": "docs/alpha.md"},
        {"from": "docs/big.md", "heading": "Gamma", "to": "docs/gamma.md"},
    ]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    alpha = (repo / "docs" / "alpha.md").read_text(encoding="utf-8")
    assert alpha.startswith("# Alpha")
    # a same-page anchor into the other split follows its heading there
    assert "[gamma](gamma.md#gamma)" in alpha
    assert (repo / "docs" / "gamma.md").read_text(encoding="utf-8").startswith("# Gamma\n\nC text.")
    rest = (repo / "docs" / "big.md").read_text(encoding="utf-8")
    assert "Moved to [Alpha](alpha.md)." in rest
    assert "Moved to [Gamma](gamma.md)." in rest
    assert "B text." in rest
    assert "A text" not in rest
    assert "C text" not in rest
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_splits_of_one_file_can_gather_into_one_page(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": BIG})
    status = "Historical: kept as written."
    splits = [
        {"from": "docs/big.md", "heading": "Gamma", "to": "docs/history.md", "status": status},
        {"from": "docs/big.md", "heading": "Alpha", "to": "docs/history.md", "status": status},
    ]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    history = (repo / "docs" / "history.md").read_text(encoding="utf-8")
    # in source order, under the source's title; the anchor between them stays on the page
    assert history == (
        "# Big\n\n> **Status:** Historical: kept as written.\n\n## Alpha\n\nA text, see [gamma](#gamma).\n\n## Gamma\n\nC text.\n\n- one\n- two\n"
    )
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_splits_into_one_page_must_agree_on_the_status(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": BIG})
    splits = [
        {"from": "docs/big.md", "heading": "Alpha", "to": "docs/history.md", "status": "Old."},
        {"from": "docs/big.md", "heading": "Gamma", "to": "docs/history.md"},
    ]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any("same status" in f["message"] for f in report["findings"]), report["findings"]


def test_split_anchors_are_the_ones_the_new_pages_render(tmp_path: Path) -> None:
    big = "# Big\n\n## A\n\n### Repeat\n\nx\n\n## B\n\n### Repeat\n\ny [me](#repeat-1)\n\n## Tail\n\nkept\n"
    index = "# Home\n\n[a](big.md#repeat) [b](big.md#repeat-1)\n"
    repo = repo_with(tmp_path, {"docs/big.md": big, "docs/index.md": index})
    splits = [{"from": "docs/big.md", "heading": "A", "to": "docs/a.md"}, {"from": "docs/big.md", "heading": "B", "to": "docs/b.md"}]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    # each page renders its own first "Repeat" as #repeat
    assert "[a](a.md#repeat) [b](b.md#repeat)" in (repo / "docs" / "index.md").read_text(encoding="utf-8")
    assert "[me](#repeat)" in (repo / "docs" / "b.md").read_text(encoding="utf-8")
    assert '"big.md#repeat_1" = "b.md#repeat"' in (repo / "zensical.toml").read_text(encoding="utf-8")
    _, report = docstool_json(repo, "check")
    assert [f for f in report["findings"] if f["check"].startswith("broken")] == []


def test_a_split_that_hands_a_kept_heading_a_moved_anchor_is_refused(tmp_path: Path) -> None:
    # the Repeat left behind would render #repeat, which old links (and a redirect) use for the moved one
    repo = repo_with(tmp_path, {"docs/big.md": "# Big\n\n## A\n\n### Repeat\n\nx\n\n## Repeat\n\nkept\n"})
    write_plan(repo, {"split": [{"from": "docs/big.md", "heading": "A", "to": "docs/a.md"}], **KEEP}, ["docs/big.md"])
    for action in ("validate", "apply"):
        code, report = docstool_json(repo, "plan", action)
        assert code == 1, action
        assert any("would change its anchor from #repeat-1 to #repeat" in f["message"] for f in report["findings"]), report["findings"]


def test_an_h1_cannot_be_gathered(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": "# Big\n\nIntro.\n\n# One\n\n1.\n\n# Two\n\n2.\n"})
    splits = [{"from": "docs/big.md", "heading": h, "to": "docs/history.md"} for h in ("One", "Two")]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any("is an H1" in f["message"] for f in report["findings"]), report["findings"]


def test_overlapping_splits_are_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": "# Big\n\n## Outer\n\nO.\n\n### Inner\n\nI.\n"})
    splits = [
        {"from": "docs/big.md", "heading": "Outer", "to": "docs/outer.md"},
        {"from": "docs/big.md", "heading": "Inner", "to": "docs/inner.md"},
    ]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any("overlap" in f["message"] for f in report["findings"]), report["findings"]


# --- each plan has its own mappings and receipts -------------------------------------------------


# --- order changes, the mappings skeleton -----------------------------------------------------


def test_a_reviewed_mapping_excuses_a_reorder_and_the_skeleton_lists_it(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n## Steps\n\n- one\n- two\n- three\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "list.md").write_text("# List\n\n## Steps\n\n- two\n- one\n- three\n", encoding="utf-8")
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert "order-changed" in checks(report)
    skeleton = run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout
    entries = tomllib.loads(skeleton)["rewritten"]
    assert [(e["to"], e["heading"]) for e in entries] == [("docs/list.md", "Steps")]
    (repo / ART / "mappings.toml").write_text(skeleton, encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_a_mapping_of_other_rows_does_not_excuse_a_reorder(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n- one\n- two\n- three\n- four\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    four = next(b["hash"] for b in blocks if b["text"] == "four")
    (repo / "docs" / "list.md").write_text("# List\n\n- three\n- two\n- one\n- four\n", encoding="utf-8")
    mapping = f'[[rewritten]]\nid = "m1"\nblocks = ["{four}"]\nto = "docs/list.md"\nheading = "List"\n'
    (repo / ART / "mappings.toml").write_text(mapping, encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert "order-changed" in checks(report)


def test_a_mapping_excuses_a_reorder_only_where_it_sends_the_block(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/a.md": "# A\n\n- same\n- other a\n", "docs/b.md": "# B\n\n- same\n- other b\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    same = next(b["hash"] for b in blocks if b["text"] == "same")
    (repo / "docs" / "a.md").write_text("# A\n\n- other a\n- same\n", encoding="utf-8")
    (repo / "docs" / "b.md").write_text("# B\n\n- other b\n- same\n", encoding="utf-8")
    (repo / ART / "mappings.toml").write_text(f'[[rewritten]]\nid = "m1"\nblocks = ["{same}"]\nto = "docs/a.md"\nheading = "A"\n', encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert [f["file"] for f in report["findings"] if f["check"] == "order-changed"] == ["docs/b.md"]


def test_a_reorder_mapping_excuses_the_identical_row_that_moved(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n- same\n- first\n- same\n- last\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    same = next(b["hash"] for b in blocks if b["text"] == "same")
    (repo / "docs" / "list.md").write_text("# List\n\n- same\n- first\n- last\n- same\n", encoding="utf-8")
    (repo / ART / "mappings.toml").write_text(f'[[rewritten]]\nid = "m1"\nblocks = ["{same}"]\nto = "docs/list.md"\n', encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_reorder_receipts_are_counted_per_row(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n- a\n- a\n- b\n- b\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    a, b = (next(x["hash"] for x in blocks if x["text"] == t) for t in ("a", "b"))
    (repo / "docs" / "list.md").write_text("# List\n\n- b\n- a\n- b\n- a\n", encoding="utf-8")
    mappings = f'[[rewritten]]\nid = "m1"\nblocks = ["{a}"]\nto = "docs/list.md"\n\n[[rewritten]]\nid = "m2"\nblocks = ["{b}"]\nto = "docs/list.md"\n'
    (repo / ART / "mappings.toml").write_text(mappings, encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]
    # one receipt is not enough for two rows out of order
    (repo / ART / "mappings.toml").write_text(mappings.split("\n\n", maxsplit=1)[0] + "\n", encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    assert "order-changed" in checks(docstool_json(repo, "plan", "verify")[1])


def test_one_receipt_excuses_one_problem(tmp_path: Path) -> None:
    # a missing a and a reordered b: one approved a covers the missing row, not the reorder too
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n- a\n- a\n- b\n- c\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    a = next(x["hash"] for x in blocks if x["text"] == "a")
    (repo / "docs" / "list.md").write_text("# List\n\n- b\n- a\n- c\n", encoding="utf-8")
    (repo / ART / "mappings.toml").write_text(f'[[rewritten]]\nid = "m1"\nblocks = ["{a}"]\nto = "docs/list.md"\n', encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert "order-changed" in checks(report)


def test_the_order_search_stays_small_and_says_when_it_gives_up() -> None:
    module = load_module("docstool_order", DOCSTOOL)
    # 18 swapped pairs of identical rows, one receipt each, then 18 rows in place
    values = [v for k in range(18) for v in (2 * k + 1, 2 * k)] + list(range(36, 54))
    kinds = [f"p{i // 2}" if i < 36 else f"r{i}" for i in range(54)]
    chain = module._ordered_run(values, [False] * 36 + [True] * 18, kinds, {f"p{k}": 1 for k in range(18)})
    assert chain is not None
    assert len(chain) == 36
    with pytest.raises(module._SearchLimitError):
        module._ordered_run(values, [False] * 54, kinds, {f"p{k}": 1 for k in range(18)}, limit=10)


def test_the_skeleton_lists_a_block_that_left_its_section(tmp_path: Path) -> None:
    text = "# Setup\n\n## Linux\n\nNever run it as root.\n\n## Windows\n\nPlain.\n"
    repo = repo_with(tmp_path, {"docs/setup.md": text})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    moved = text.replace("Never run it as root.\n\n", "").replace("Plain.\n", "Plain.\n\nNever run it as root.\n")
    (repo / "docs" / "setup.md").write_text(moved, encoding="utf-8")
    entries = tomllib.loads(run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout)["rewritten"]
    assert [(e["to"], e["heading"]) for e in entries] == [("docs/setup.md", "Windows")]


def test_a_new_page_title_keeps_its_blocks_in_place(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Old Title\n\nNever do this.\n\n## Use\n\nYou must not do that.\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    page = repo / "docs" / "page.md"
    page.write_text(page.read_text(encoding="utf-8").replace("# Old Title", "# New Title"), encoding="utf-8")
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]
    # a change below the title is still one
    page.write_text("# New Title\n\n## Other\n\nNever do this.\n\n## Use\n\nYou must not do that.\n", encoding="utf-8")
    assert "context-lost" in checks(docstool_json(repo, "plan", "verify")[1])


# --- freeze ------------------------------------------------------------------------------------


def test_a_frozen_file_that_apply_would_rewrite_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n\nBody.\n", "docs/snapshot.md": "# Snapshot\n\nSee [old](old.md).\n"})
    plan: dict[str, list[dict[str, Any]]] = {
        "move": [{"from": "docs/old.md", "to": "docs/new.md"}],
        "freeze": [{"paths": ["docs/snapshot.md"]}],
        **KEEP,
    }
    write_plan(repo, plan, ["docs/old.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    frozen = [f for f in report["findings"] if f["check"] == "plan-frozen"]
    assert [f["file"] for f in frozen] == ["docs/snapshot.md"], report["findings"]
    plan["keep"] = [{"paths": [*KEEP["keep"][0]["paths"], "docs/snapshot.md"]}]
    del plan["freeze"]
    write_plan(repo, plan, ["docs/old.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 0, report["findings"]


def test_a_move_into_a_frozen_directory_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n", "docs/frozen/x.md": "# X\n"})
    plan: dict[str, list[dict[str, Any]]] = {
        "move": [{"from": "docs/old.md", "to": "docs/frozen/new.md"}],
        "freeze": [{"paths": ["docs/frozen/"]}],
        **KEEP,
    }
    write_plan(repo, plan, ["docs/old.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any(f["check"] == "plan-frozen" and "docs/frozen/new.md" in f["message"] for f in report["findings"]), report["findings"]


def test_a_reference_edit_of_a_frozen_file_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n", "src/main.rs": "// see docs/old.md\nfn main() {}\n"})
    plan: dict[str, list[dict[str, Any]]] = {
        "move": [{"from": "docs/old.md", "to": "docs/new.md"}],
        "reference": [{"file": "src/main.rs", "line": 1, "old": "docs/old.md", "new": "docs/new.md"}],
        "freeze": [{"paths": ["src/"]}],
        **KEEP,
    }
    write_plan(repo, plan, ["docs/old.md", "src/main.rs"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any(f["check"] == "plan-frozen" and f["file"] == "src/main.rs" for f in report["findings"]), report["findings"]


# --- citations ---------------------------------------------------------------------------------

QA = {"docs/qa/r1.md": "# Round 1\n", "docs/qa/r2.md": "# Round 2\n"}
QA_MOVES = [{"from": "docs/qa/r1.md", "to": "docs/rounds/r1.md"}, {"from": "docs/qa/r2.md", "to": "docs/rounds/r2.md"}]


def test_a_mention_of_a_directory_the_plan_empties_is_a_citation(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {**QA, "src/main.rs": "// rounds live in docs/qa/, one per release\nfn main() {}\n"})
    write_plan(repo, {"move": QA_MOVES, **KEEP}, ["docs/qa/r1.md", "docs/qa/r2.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert [(f["check"], f["file"], f["line"]) for f in report["findings"]] == [("plan-frozen", "src/main.rs", 1)]
    reference = [{"file": "src/main.rs", "line": 1, "old": "docs/qa/", "new": "docs/rounds/"}]
    write_plan(repo, {"move": QA_MOVES, "reference": reference, **KEEP}, ["docs/qa/r1.md", "docs/qa/r2.md", "src/main.rs"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 0, report["findings"]


def test_a_directory_that_keeps_a_file_is_not_a_broken_citation(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {**QA, "src/main.rs": "// rounds live in docs/qa/\nfn main() {}\n"})
    write_plan(repo, {"move": QA_MOVES[:1], "keep": [{"paths": [*KEEP["keep"][0]["paths"], "docs/qa/r2.md"]}]}, ["docs/qa/r1.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 0, report["findings"]


def test_a_bare_file_name_in_prose_follows_its_move(tmp_path: Path) -> None:
    files = {"docs/runbook.md": "# Runbook\n\n## 5. Steps\n", ".agents/skills/ops/SKILL.md": "Follow runbook.md section 5 for it.\n"}
    repo = repo_with(tmp_path, files)
    write_plan(repo, {"move": [{"from": "docs/runbook.md", "to": "docs/ops/runbook.md"}], **KEEP}, ["docs/runbook.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 0, report["findings"]


def test_a_bare_file_name_in_code_still_needs_a_reference(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/runbook.md": "# Runbook\n", "src/main.rs": "// see runbook.md\nfn main() {}\n"})
    write_plan(repo, {"move": [{"from": "docs/runbook.md", "to": "docs/ops/runbook.md"}], **KEEP}, ["docs/runbook.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert ("plan-frozen", "src/main.rs") in {(f["check"], f["file"]) for f in report["findings"]}


def test_a_renamed_file_is_not_followed_by_its_old_name(tmp_path: Path) -> None:
    files = {"docs/runbook.md": "# Runbook\n", ".agents/skills/ops/SKILL.md": "Follow runbook.md for it.\n"}
    repo = repo_with(tmp_path, files)
    write_plan(repo, {"move": [{"from": "docs/runbook.md", "to": "docs/ops/ops.md"}], **KEEP}, ["docs/runbook.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert "plan-inbound" in checks(report)


# --- delete --------------------------------------------------------------------------------------


def test_a_refused_delete_names_the_blocks_it_would_lose(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/a.md": "# A\n\nShared line.\n\nOnly here.\n", "docs/b.md": "# B\n\nShared line.\n\nOnly here, reworded.\n"})
    plan: dict[str, list[dict[str, Any]]] = {
        "delete": [{"path": "docs/a.md", "approved": True, "proof": "merged into b.md"}],
        "keep": [{"paths": ["docs/"]}],
    }
    write_plan(repo, plan, ["docs/a.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    [finding] = [f for f in report["findings"] if f["check"] == "plan-delete"]
    assert "1 blocks exist nowhere else" in finding["message"]
    assert "'Only here.'" in finding["message"]
    assert "archive it instead" in finding["suggestion"]


# --- labels, wrap warnings -----------------------------------------------------------------------


def test_labels_spelling_an_old_file_name_are_respelled_or_listed(tmp_path: Path) -> None:
    page = "# Page\n\nSee [old.md](./old.md) and [docs/old.md\nsection Intro](old.md#intro) and [the old.md notes](old.md).\n"
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n\n## Intro\n", "docs/page.md": page})
    write_plan(repo, {"move": [{"from": "docs/old.md", "to": "docs/guide/new.md"}], "keep": [{"paths": ["docs/"]}]}, ["docs/old.md"])
    code, report = docstool_json(repo, "plan", "apply")
    assert code == 0, report["findings"]
    held = report["data"]["held_labels"]
    # a label with more than the path, wrapped or not, is the author's prose: listed, never rewritten
    assert [h.split(" ", 1)[0] for h in held] == ["docs/page.md:3", "docs/page.md:4"], held
    approve(repo)
    assert docstool_json(repo, "plan", "apply", "--write")[0] == 0
    text = (repo / "docs" / "page.md").read_text(encoding="utf-8")
    assert "[new.md](guide/new.md)" in text  # a bare file name stays one


def test_wrap_warnings_cover_reference_edits_outside_markdown(tmp_path: Path) -> None:
    line = "// " + "x" * 80 + " docs/old.md"
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n", "src/main.rs": line + "\nfn main() {}\n"})
    target = "docs/some/much/deeper/place/new.md"
    reference = [{"file": "src/main.rs", "line": 1, "old": "docs/old.md", "new": target}]
    write_plan(repo, {"move": [{"from": "docs/old.md", "to": target}], "reference": reference, **KEEP}, ["docs/old.md", "src/main.rs"])
    code, report = docstool_json(repo, "plan", "apply")
    assert code == 0, report["findings"]
    [warning] = [w for w in report["data"]["wrap_warnings"] if w["path"] == "src/main.rs"]
    assert (warning["line"], warning["length"]) == (1, len(line) - len("docs/old.md") + len(target))
    assert len(line) <= warning["limit"] < warning["length"]


# --- drift and inventory false positives ---------------------------------------------------------


LOADER = (
    'pub const ENV_PREFIX: &str = "APP_";\n'
    'const NESTING: &str = "__";\n'
    "pub fn key(name: &str) -> Option<String> {\n"
    '    name.strip_prefix(ENV_PREFIX).map(|rest| rest.to_lowercase().replace(NESTING, "."))\n'
    "}\n"
)
ENV_DOC = "# Config\n\nSet `APP_SERVER__LISTEN=:80` or `APP_LOG__LEVEL=debug`, never `APP_SERVER__NOPE=1`.\n"


def env_leads(repo: Path) -> dict[str, str]:
    _, report = docstool_json(repo, "drift")
    return {f["message"].split(" ", 1)[0]: f["severity"] for f in report["findings"] if f["check"] == "env-unknown"}


def test_derived_env_vars_of_a_prefix_loader_are_read(tmp_path: Path) -> None:
    fields = 'pub const FIELDS: &[&str] = &["server.listen", "log.level", "log.format"];\n'
    repo = repo_with(tmp_path, {"src/config/load.rs": LOADER, "src/config/fields.rs": fields, "docs/config.md": ENV_DOC})
    assert env_leads(repo) == {"APP_SERVER__NOPE": "P3"}


GO_LOADER = (
    'package config\n\nimport "strings"\n\nconst envPrefix = "APP_"\n\n'
    "func key(name string) string {\n"
    "\trest := strings.TrimPrefix(name, envPrefix)\n"
    '\treturn strings.ToLower(strings.ReplaceAll(rest, "__", "."))\n'
    "}\n"
)


@pytest.mark.parametrize(
    "files",
    [
        {"config/load.go": GO_LOADER, "config/keys.go": 'package config\n\nvar keys = []string{"server.listen", "log.level", "log.format"}\n'},
        # another loader declares the same prefix first; the one that maps the keys still counts
        {
            "src/admin/load.rs": 'pub const ENV_PREFIX: &str = "APP_";\n',
            "src/config/load.rs": LOADER,
            "src/config/fields.rs": 'pub const FIELDS: &[&str] = &["server.listen", "log.level", "log.format"];\n',
        },
    ],
)
def test_more_loaders_that_map_derived_env_vars(tmp_path: Path, files: dict[str, str]) -> None:
    repo = repo_with(tmp_path, {**files, "docs/config.md": ENV_DOC})
    assert env_leads(repo) == {"APP_SERVER__NOPE": "P3"}


@pytest.mark.parametrize(
    "files",
    [
        # a printed string is not a config key
        {"src/config/load.rs": LOADER + 'fn main() { println!("server.listen"); println!("log.level"); println!("log.format"); }\n'},
        # a key in another module is not the loader's
        {"src/config/load.rs": LOADER, "src/other/fields.rs": 'const F: &[&str] = &["server.listen", "log.level", "log.format"];\n'},
        # a prefix check, a separator never used and a key outside any key table prove no conversion
        {
            "src/config/load.rs": 'pub const ENV_PREFIX: &str = "APP_";\nconst SEP: &str = "__";\n'
            "fn ours(n: &str) -> bool { n.starts_with(ENV_PREFIX) }\n",
            "src/config/other.rs": 'const A: &str = "server.listen";\nconst B: &str = "log.level";\n',
        },
        # a conversion to another separator does not name section.key
        {
            "src/config/load.rs": LOADER.replace('"."', '"-"'),
            "src/config/fields.rs": 'const F: &[&str] = &["server.listen", "log.level", "log.format"];\n',
        },
        # a loader that keeps the case names SERVER.LISTEN, not server.listen
        {
            "src/config/load.rs": LOADER.replace("rest.to_lowercase()", "rest"),
            "src/config/fields.rs": 'const F: &[&str] = &["server.listen", "log.level", "log.format"];\n',
        },
        # a lowercase applied to the value, not to the key, leaves SERVER.LISTEN
        {
            "src/config/load.rs": 'pub const ENV_PREFIX: &str = "APP_";\nconst NESTING: &str = "__";\n'
            "pub fn pair(name: &str, value: &str) -> Option<(String, String)> {\n"
            '    name.strip_prefix(ENV_PREFIX).map(|key| (key.replace(NESTING, "."), value.to_lowercase()))\n'
            "}\n",
            "src/config/fields.rs": 'const F: &[&str] = &["server.listen", "log.level", "log.format"];\n',
        },
        # a call docstool cannot account for (a trim) may change the key
        {
            "src/config/load.rs": LOADER.replace("rest.to_lowercase()", 'rest.trim_end_matches("LISTEN").to_lowercase()'),
            "src/config/fields.rs": 'const F: &[&str] = &["server.listen", "log.level", "log.format"];\n',
        },
        # a prefix constant the code never strips proves no mapping
        {"src/config/load.rs": 'pub const ENV_PREFIX: &str = "APP_";\nconst F: &[&str] = &["server.listen", "log.level", "__"];\n'},
    ],
)
def test_derived_env_vars_need_the_loader_to_connect_them(tmp_path: Path, files: dict[str, str]) -> None:
    repo = repo_with(tmp_path, {**files, "docs/config.md": ENV_DOC})
    assert set(env_leads(repo)) == {"APP_SERVER__LISTEN", "APP_LOG__LEVEL", "APP_SERVER__NOPE"}


@pytest.mark.parametrize("span", ["application/json", "10.0.0.0/8", "http/1.1", "@playwright/test", "@/demo/"])
def test_tokens_that_are_not_paths(tmp_path: Path, span: str) -> None:
    repo = repo_with(tmp_path, {"docs/notes.md": f"# Notes\n\nIt sends `{span}`.\n"})
    _, report = docstool_json(repo, "drift", "--paths")
    assert [f for f in report["findings"] if f["check"] == "path-missing" and f["file"] == "docs/notes.md"] == []


def test_a_subtree_cites_paths_from_its_own_root(tmp_path: Path) -> None:
    files = {
        "docs/ds/docs/components/tiles.md": "# Tiles\n",
        "docs/ds/components/Tile/Tile.d.ts": "/** docs/components/tiles.md */\nexport {};\n",
    }
    repo = repo_with(tmp_path, files)
    _, report = docstool_json(repo, "inventory")
    assert [f for f in report["findings"] if f["check"] == "coupling-missing"] == []
    cited = [c for c in report["data"]["couplings"] if c["source"] == "docs/ds/components/Tile/Tile.d.ts" and c["ref"] == "path"]
    assert [(c["target"], c["status"]) for c in cited] == [("docs/ds/docs/components/tiles.md", "ok")]


def test_restructure_records_stay_records_without_their_baseline(tmp_path: Path) -> None:
    repo = repo_with(
        tmp_path,
        {
            f"{ART}/plan.toml": plan_meta(),
            f"{ART}/mappings.toml": '[[rewritten]]\nid = "m1"\nblocks = []\nto = "docs/gone.md"  # from docs/gone.md\n',
            "src/main.rs": "fn main() {}\n",
        },
    )
    _, report = docstool_json(repo, "inventory")
    assert [f for f in report["findings"] if f["check"] == "coupling-missing"] == []


def test_a_live_file_beside_the_plan_is_still_a_citation(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n", f"{ART}/generator.py": "# writes docs/old.md and docs/qa/\n", "docs/qa/r.md": "# R\n"})
    moves = [{"from": "docs/old.md", "to": "docs/new.md"}, {"from": "docs/qa/r.md", "to": "docs/rounds/r.md"}]
    write_plan(repo, {"move": moves, **KEEP}, ["docs/old.md", "docs/qa/r.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    found = {(f["file"], "directory" in f["message"]) for f in report["findings"] if f["check"].startswith("plan-")}
    assert found == {(f"{ART}/generator.py", False), (f"{ART}/generator.py", True)}, report["findings"]


def test_a_toml_file_that_is_not_a_plan_hides_nothing(tmp_path: Path) -> None:
    files = {"pyproject.toml": "[project]\nname = 'x'\n", "blocks.json": "{}\n", "main.go": "// see docs/gone.md\npackage main\n"}
    repo = repo_with(tmp_path, files)
    _, report = docstool_json(repo, "inventory")
    assert [(f["check"], f["file"]) for f in report["findings"] if f["check"] == "coupling-missing"] == [("coupling-missing", "main.go")]


def test_the_version_is_the_plugin_version() -> None:
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert load_module("docstool_version", DOCSTOOL).__version__ == plugin["version"]


# --- review of PR 20 ------------------------------------------------------------------------------


def test_a_declared_inventory_that_is_not_one_is_scanned() -> None:
    module = load_module("docstool_meta_artifacts", DOCSTOOL)
    repo = make_repo("clean", Path(__import__("tempfile").mkdtemp()))
    (repo / "plan.toml").write_text(plan_meta(".", inventory="gen.py"), encoding="utf-8")
    (repo / "gen.py").write_text("# docs/old.md\n", encoding="utf-8")
    assert "gen.py" not in module.plan_artifacts(module.Repo(repo))


def test_a_directory_named_like_a_plan_is_not_a_plan(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n", f"{ART}/cache.toml/x": "x\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / ART / "plan.toml").rename(repo / ART / "plan-2.toml")
    (repo / ART / "mappings.toml").write_text("", encoding="utf-8")
    code, report = docstool_json(repo, "plan", "verify", "--plan", f"{ART}/plan-2.toml")
    assert code == 0, report["findings"]


def test_a_published_page_does_not_link_to_its_unpublished_split(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": BIG})
    write_plan(repo, {"split": [{"from": "docs/big.md", "heading": "Alpha", "to": "docs/internal/alpha.md"}], **KEEP}, ["docs/big.md"])
    approve(repo)
    assert docstool_json(repo, "plan", "apply", "--write")[0] == 0
    assert "Moved to `docs/internal/alpha.md`, outside the published site." in (repo / "docs" / "big.md").read_text(encoding="utf-8")
    assert "big.md#alpha" not in (repo / "zensical.toml").read_text(encoding="utf-8")
    _, report = docstool_json(repo, "check")
    assert "links-unpublished" not in checks(report)


def test_deletions_cannot_prove_each_other(tmp_path: Path) -> None:
    files = {"docs/a.md": "# A\n\nX.\n\nY.\n", "docs/b.md": "# A\n\nX.\n", "docs/c.md": "# A\n\nY.\n"}
    repo = repo_with(tmp_path, files)
    deletes = [{"path": p, "approved": True, "proof": "duplicates"} for p in files]
    write_plan(repo, {"delete": deletes, "keep": [{"paths": ["docs/"]}]}, list(files))
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert "plan-delete" in checks(report)


def test_a_split_follows_reference_edits_of_its_source(tmp_path: Path) -> None:
    big = "# Big\n\nIntro.\n\n## Alpha\n\n### Setup\n\nA text.\n\n## Beta\n\nB text.\n"
    repo = repo_with(tmp_path, {"docs/big.md": big, "docs/index.md": "# Home\n\n[s](big.md#setup)\n"})
    reference = [
        {"file": "docs/big.md", "line": 3, "old": "Intro.", "new": "Intro.\n\nMore intro."},
        {"file": "docs/big.md", "line": 7, "old": "Setup", "new": "Installation"},
    ]
    write_plan(repo, {"split": [{"from": "docs/big.md", "heading": "Alpha", "to": "docs/alpha.md"}], "reference": reference, **KEEP}, ["docs/big.md"])
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    assert (repo / "docs" / "alpha.md").read_text(encoding="utf-8") == "# Alpha\n\n## Installation\n\nA text.\n"
    rest = (repo / "docs" / "big.md").read_text(encoding="utf-8")
    assert "More intro." in rest
    assert "A text." not in rest
    assert "[s](alpha.md#installation)" in (repo / "docs" / "index.md").read_text(encoding="utf-8")


def test_indented_headings_are_promoted_with_their_section(tmp_path: Path) -> None:
    big = "# Big\n\n## One\n\n### Setup\n\n  #### Options\n\nx\n\n## Two\n\n### Run\n\ny\n"
    repo = repo_with(tmp_path, {"docs/big.md": big})
    splits = [{"from": "docs/big.md", "heading": h, "to": "docs/history.md"} for h in ("Setup", "Run")]
    write_plan(repo, {"split": splits, **KEEP}, ["docs/big.md"])
    approve(repo)
    assert docstool_json(repo, "plan", "apply", "--write")[0] == 0
    assert "\n  ### Options\n" in (repo / "docs" / "history.md").read_text(encoding="utf-8")


def test_a_stub_keeps_its_directory(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/qa/r.md": "# R\n", "src/main.rs": "// rounds in docs/qa/\nfn main() {}\n"})
    plan: dict[str, list[dict[str, Any]]] = {
        "move": [{"from": "docs/qa/r.md", "to": "docs/rounds/r.md"}],
        "stub": [{"path": "docs/qa/r.md", "target": "docs/rounds/r.md"}],
        **KEEP,
    }
    write_plan(repo, plan, ["docs/qa/r.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 0, report["findings"]


def test_an_explicit_relative_path_is_never_a_media_type(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/image/other.svg": "<svg/>\n", "docs/notes.md": "# Notes\n\nSee `./image/logo.png` and `image/logo.png`.\n"})
    _, report = docstool_json(repo, "drift", "--paths")
    found = {f["message"] for f in report["findings"] if f["check"] == "path-missing" and f["file"] == "docs/notes.md"}
    # the path scanner itself reports both: an image/ directory sits where the doc points
    assert {"./image/logo.png: no such path in the repository", "image/logo.png: no such path in the repository"} <= found


def test_a_media_type_is_not_a_path_without_its_directory(tmp_path: Path) -> None:
    text = "# Notes\n\nServe it as `image/png` or `application/vnd.api+json`, from `./image/logo.png`.\n"
    repo = repo_with(tmp_path, {"docs/notes.md": text})
    _, report = docstool_json(repo, "drift", "--paths")
    found = {f["message"].split(":")[0] for f in report["findings"] if f["check"] == "path-missing"}
    # with no image/ directory anywhere, only the explicit ./ path is checked
    assert found == {"./image/logo.png"}


def test_wrap_warnings_survive_inserted_lines(tmp_path: Path) -> None:
    line = "// " + "x" * 80 + " docs/old.md"
    repo = repo_with(tmp_path, {"docs/old.md": "# Old\n", "src/main.rs": line + "\nfn main() {}\n"})
    target = "docs/some/much/deeper/place/new.md"
    reference = [{"file": "src/main.rs", "line": 1, "old": "docs/old.md", "new": target + "\n// and a second line"}]
    write_plan(repo, {"move": [{"from": "docs/old.md", "to": target}], "reference": reference, **KEEP}, ["docs/old.md", "src/main.rs"])
    code, report = docstool_json(repo, "plan", "apply")
    assert code == 0, report["findings"]
    assert [w["line"] for w in report["data"]["wrap_warnings"] if w["path"] == "src/main.rs"] == [1]


def test_a_dropped_mapping_does_not_hide_a_reorder_from_the_skeleton(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/list.md": "# List\n\n- a\n- b\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    a = next(x["hash"] for x in blocks if x["text"] == "a")
    (repo / "docs" / "list.md").write_text("# List\n\n- b\n- a\n", encoding="utf-8")
    (repo / ART / "mappings.toml").write_text(f'[[dropped]]\nid = "m1"\nblocks = ["{a}"]\nproof = "x"\n', encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0
    skeleton = tomllib.loads(run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout)
    assert [e["to"] for e in skeleton.get("rewritten", [])] == ["docs/list.md"]


def approved(repo: Path, entries: list[tuple[str, str, str | None]]) -> None:
    """Write and approve rewritten mappings: (block text, to, heading)."""
    blocks = json.loads((repo / ART / "blocks.json").read_text(encoding="utf-8"))["blocks"]
    text = ""
    for number, (block, to, heading) in enumerate(entries, 1):
        digest = next(x["hash"] for x in blocks if x["text"] == block)
        text += f'[[rewritten]]\nid = "m{number}"\nblocks = ["{digest}"]\nto = "{to}"\n' + (f'heading = "{heading}"\n' if heading else "") + "\n"
    (repo / ART / "mappings.toml").write_text(text, encoding="utf-8")
    assert docstool_json(repo, "plan", "approve", "--mappings", "--by", "Owner")[0] == 0


def test_receipts_are_matched_not_taken_first_come(tmp_path: Path) -> None:
    # a page-wide receipt and one scoped to B: B's row takes the scoped one so C's can take the other
    repo = repo_with(tmp_path, {"docs/p.md": "# P\n\n## B\n\n- x\n- y\n\n## C\n\n- x\n- z\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "p.md").write_text("# P\n\n## B\n\n- y\n- x\n\n## C\n\n- z\n- x\n", encoding="utf-8")
    approved(repo, [("x", "docs/p.md", None), ("x", "docs/p.md", "B")])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_a_missing_row_leaves_the_receipt_a_reorder_needs(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/b.md": "# B\n\n- same\n- other\n", "docs/z.md": "# Z\n\n- same\n- keep\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "b.md").write_text("# B\n\n- other\n- same\n", encoding="utf-8")
    (repo / "docs" / "z.md").write_text("# Z\n\n- keep\n", encoding="utf-8")
    (repo / "docs" / "c.md").write_text("# C\n\n- the same, reworded\n", encoding="utf-8")
    approved(repo, [("same", "docs/b.md", None), ("same", "docs/c.md", None)])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


# --- second review of PR 20 -----------------------------------------------------------------------


def test_the_apply_log_a_root_plan_writes_is_a_record(tmp_path: Path) -> None:
    log = json.dumps({"status": "completed", "plan_sha256": "x", "paths": {"docs/gone.md": {"pre": "a", "post": None}}})
    repo = repo_with(tmp_path, {"plan-2.toml": plan_meta("."), "apply-log.json": log, "src/main.rs": "fn main() {}\n"})
    _, report = docstool_json(repo, "inventory")
    assert [f for f in report["findings"] if f["check"] == "coupling-missing"] == []


def test_a_live_file_named_like_a_record_beside_a_plan_is_scanned(tmp_path: Path) -> None:
    files = {
        "docs/team/plan.toml": plan_meta("docs/team", urls="docs/team/urls.json"),
        "docs/team/urls.json": '{"links": ["docs/gone.md"]}\n',
        "docs/index.md": "# Home\n",
    }
    repo = repo_with(tmp_path, files)
    module = load_module("docstool_live_records", DOCSTOOL)
    artifacts = module.plan_artifacts(module.Repo(repo))
    assert "docs/team/urls.json" not in artifacts
    assert "docs/team/plan.toml" in artifacts


def test_a_declared_baseline_outside_the_checkout_is_not_read(tmp_path: Path) -> None:
    module = load_module("docstool_inside", DOCSTOOL)
    repo = repo_with(tmp_path / "r", {"docs/index.md": "# Home\n"})
    (tmp_path / "outside.json").write_text('{"tool": "docstool"}', encoding="utf-8")
    (repo / "link.json").symlink_to(tmp_path / "outside.json")
    checkout = module.Repo(repo)
    assert not module._inside(checkout, "../outside.json")
    assert not module._inside(checkout, "link.json")
    assert module._inside(checkout, "docs/index.md")


@pytest.mark.parametrize(
    "conversion",
    [
        # a slice after the conversion: APP_SERVER__LISTEN reads server.l
        'rest.to_lowercase().replace(NESTING, ".")[..8].to_string()',
        # a call the chain cannot read to its end may change the key
        'rest.to_lowercase().replace(NESTING, ".").trim_end_matches(suffix_for(mode())).to_string()',
        # the conversion is only part of the key the loader returns
        'format!("prefix.{}", rest.to_lowercase().replace(NESTING, "."))',
    ],
)
def test_derived_env_vars_need_the_whole_key_expression(tmp_path: Path, conversion: str) -> None:
    loader = LOADER.replace('rest.to_lowercase().replace(NESTING, ".")', conversion)
    fields = 'pub const FIELDS: &[&str] = &["server.listen", "log.level", "log.format"];\n'
    repo = repo_with(tmp_path, {"src/config/load.rs": loader, "src/config/fields.rs": fields, "docs/config.md": ENV_DOC})
    assert "APP_SERVER__LISTEN" in env_leads(repo)


def test_a_file_markdown_does_not_parse_is_not_empty_to_delete(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/settings.txt": "retries = 3\n"})
    write_plan(
        repo, {"delete": [{"path": "docs/settings.txt", "approved": True, "proof": "unused"}], "keep": [{"paths": ["docs/"]}]}, ["docs/settings.txt"]
    )
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert "plan-delete" in checks(report)


def test_a_file_markdown_does_not_parse_can_go_when_a_copy_stays(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/settings.txt": "retries = 3\n", "config/settings.txt": "retries = 3\n"})
    write_plan(
        repo, {"delete": [{"path": "docs/settings.txt", "approved": True, "proof": "a copy"}], "keep": [{"paths": ["docs/"]}]}, ["docs/settings.txt"]
    )
    _, report = docstool_json(repo, "plan", "validate")
    assert "plan-delete" not in checks(report), report["findings"]


def test_a_deletion_is_proved_against_the_edited_copies(tmp_path: Path) -> None:
    files = {"docs/a.md": "# A\n\nX text.\n\nY text.\n", "docs/b.md": "# B\n\nX text.\n", "docs/c.md": "# C\n\nY text.\n"}
    repo = repo_with(tmp_path, files)
    entries: dict[str, list[dict[str, Any]]] = {
        "delete": [{"path": "docs/a.md", "approved": True, "proof": "b and c hold it"}],
        "reference": [{"file": "docs/b.md", "line": 3, "old": "X text.", "new": "Other text."}],
        "keep": [{"paths": ["docs/"]}],
    }
    write_plan(repo, entries, ["docs/a.md", "docs/b.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any(f["check"] == "plan-delete" and "after the plan's other edits" in f["message"] for f in report["findings"])


def test_an_anchor_entry_without_its_keys_is_a_finding(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n\n## Old\n"})
    write_plan(repo, {"anchor": [{"file": "docs/page.md", "from": "old"}], "keep": [{"paths": ["docs/"]}]})
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert "plan-entry" in checks(report)


def test_splits_that_overlap_after_a_reference_edit_are_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/big.md": BIG})
    entries: dict[str, list[dict[str, Any]]] = {
        "split": [
            {"from": "docs/big.md", "heading": "Alpha", "to": "docs/alpha.md"},
            {"from": "docs/big.md", "heading": "Beta", "to": "docs/beta.md"},
        ],
        "reference": [{"file": "docs/big.md", "line": 7, "old": "## Beta", "new": "### Beta"}],
        **KEEP,
    }
    write_plan(repo, entries, ["docs/big.md"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any("overlaps another split section" in f["message"] for f in report["findings"])


def test_the_skeleton_spends_a_mapping_once(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/b.md": "# B\n\n- same\n- other\n", "docs/z.md": "# Z\n\n- same\n- keep\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "b.md").write_text("# B\n\n- other\n- same\n", encoding="utf-8")
    (repo / "docs" / "z.md").write_text("# Z\n\n- keep\n", encoding="utf-8")
    approved(repo, [("same", "docs/b.md", None)])
    assert docstool_json(repo, "plan", "verify")[0] == 1
    skeleton = tomllib.loads(run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout)
    assert len(skeleton.get("rewritten", [])) == 1


def test_receipts_are_matched_across_reordered_groups(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/p.md": "# P\n\n## B\n\n- x\n- y\n\n## C\n\n- x\n- z\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "p.md").write_text("# P\n\n## B\n\n- y\n- x\n\n## C\n\n- z\n- x\n", encoding="utf-8")
    # y's receipt fits only section B; x's fits either, and section C needs it
    approved(repo, [("x", "docs/p.md", None), ("y", "docs/p.md", "B")])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_a_long_receipt_chain_does_not_recurse() -> None:
    module = load_module("docstool_matcher", DOCSTOOL)
    rows = 5000
    matcher = module._ReceiptMatcher(__import__("collections").Counter({("k", i): 1 for i in range(rows + 1)}))
    for j in range(rows):
        assert matcher.add([(("row", j), [("k", j), ("k", j + 1)])])
    # every receipt but the last is taken: the new row moves all of them along by one
    assert matcher.add([(("new",), [("k", 0)])])


# --- third review of PR 20 ------------------------------------------------------------------------


def test_a_record_candidate_outside_the_checkout_is_not_read(tmp_path: Path) -> None:
    module = load_module("docstool_record_symlink", DOCSTOOL)
    repo = repo_with(tmp_path / "r", {f"{ART}/plan.toml": plan_meta()})
    (tmp_path / "outside.json").write_text('{"tool": "docstool"}', encoding="utf-8")
    (repo / ART / "blocks.json").symlink_to(tmp_path / "outside.json")
    assert f"{ART}/blocks.json" not in module.plan_artifacts(module.Repo(repo))


def test_a_symlink_loop_is_not_inside(tmp_path: Path) -> None:
    module = load_module("docstool_symlink_loop", DOCSTOOL)
    repo = repo_with(tmp_path, {"docs/index.md": "# Home\n"})
    (repo / "a.json").symlink_to(repo / "b.json")
    (repo / "b.json").symlink_to(repo / "a.json")
    assert not module._inside(module.Repo(repo), "a.json")


def test_a_url_baseline_is_a_record(tmp_path: Path) -> None:
    module = load_module("docstool_url_baseline", DOCSTOOL)
    urls = json.dumps({"kind": "source", "routes": {"guide/": "docs/guide.md"}, "github": {}})
    repo = repo_with(tmp_path, {f"{ART}/plan.toml": plan_meta(urls=f"{ART}/urls.json"), f"{ART}/urls.json": urls})
    assert f"{ART}/urls.json" in module.plan_artifacts(module.Repo(repo))


def test_a_deletion_is_proved_after_the_redirects_are_written(tmp_path: Path) -> None:
    repo = make_repo("clean", tmp_path)
    config = (repo / "zensical.toml").read_text(encoding="utf-8")
    (repo / "docs" / "old-config.txt").write_text(config, encoding="utf-8")
    (repo / "docs" / "extra.md").write_text("# Extra\n\nText.\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "copy")
    entries: dict[str, list[dict[str, Any]]] = {
        "move": [{"from": "docs/extra.md", "to": "docs/more.md"}],
        "delete": [{"path": "docs/old-config.txt", "approved": True, "proof": "a copy of zensical.toml"}],
        **KEEP,
    }
    write_plan(repo, entries, ["docs/extra.md", "docs/old-config.txt"])
    code, report = docstool_json(repo, "plan", "validate")
    assert code == 1
    assert any(f["check"] == "plan-delete" and "after the plan's other edits" in f["message"] for f in report["findings"]), [
        (f["check"], f["message"]) for f in report["findings"]
    ]


def test_the_skeleton_leaves_receipts_verify_spent_on_a_reorder(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/p.md": "# P\n\n## L1\n\n- x\n- y\n\n## L2\n\n- x\n- z\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "p.md").write_text("# P\n\n## L1\n\n- y\n- x\n\n## L2\n\n- z\n- x\n", encoding="utf-8")
    approved(repo, [("x", "docs/p.md", None)])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert [f["check"] for f in report["findings"]].count("order-changed") == 1
    skeleton = tomllib.loads(run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout)
    assert len(skeleton.get("rewritten", [])) == 1


def test_the_order_search_refuses_what_it_cannot_search_safely() -> None:
    module = load_module("docstool_order_bounds", DOCSTOOL)
    group: tuple[Any, ...] = ([(0, 0)], [0], [False], ["h"], [[]], __import__("collections").Counter())
    with pytest.raises(module._SearchLimitError):
        module._order_receipts(module._ReceiptMatcher(__import__("collections").Counter()), [group] * 201)


def test_a_receipt_from_another_plan_is_invalid(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/b.md": "# B\n\n- same\n- other\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "b.md").write_text("# B\n\n- other\n- same\n", encoding="utf-8")
    approved(repo, [("same", "docs/b.md", None)])
    for name, other in (("plan.toml", "plan-2.toml"), ("mappings.toml", "mappings-2.toml"), ("review-receipts.json", "review-receipts-2.json")):
        (repo / ART / name).rename(repo / ART / other)
    plan = repo / ART / "plan-2.toml"
    plan.write_text(
        plan.read_text(encoding="utf-8").replace("mappings.toml", "mappings-2.toml").replace("review-receipts.json", "review-receipts-2.json"),
        encoding="utf-8",
    )
    code, report = docstool_json(repo, "plan", "verify", "--plan", f"{ART}/plan-2.toml")
    assert code == 1
    assert "receipt-invalid" in checks(report)


def test_a_plan_must_be_a_toml_file(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / ART / "plan.toml").rename(repo / ART / "plan-2.txt")
    result = run_script(DOCSTOOL, "plan", "validate", "--plan", f"{ART}/plan-2.txt", "--root", str(repo))
    assert result.returncode == 2
    assert "a plan is a .toml file" in result.stderr


# --- fourth review of PR 20 -----------------------------------------------------------------------


def test_a_plan_with_an_upper_case_extension_is_a_plan_artifact(tmp_path: Path) -> None:
    module = load_module("docstool_upper_toml", DOCSTOOL)
    repo = repo_with(tmp_path, {f"{ART}/plan-2.TOML": plan_meta() + '\n[[move]]\nfrom = "docs/a.md"\nto = "docs/b.md"\n'})
    assert f"{ART}/plan-2.TOML" in module.plan_artifacts(module.Repo(repo))


def test_a_receipt_is_bound_to_where_its_blocks_were(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/b.md": "# B\n\n- same\n- other\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "b.md").write_text("# B\n\n- other\n- same\n", encoding="utf-8")
    approved(repo, [("same", "docs/b.md", None)])
    blocks_path = repo / ART / "blocks.json"
    data = json.loads(blocks_path.read_text(encoding="utf-8"))
    for block in data["blocks"]:
        block["heading_path"] = ["Elsewhere"]  # the same hashes, reviewed for another place
    blocks_path.write_text(json.dumps(data), encoding="utf-8")
    _, report = docstool_json(repo, "plan", "verify")
    assert "receipt-invalid" in checks(report)


def test_one_mapping_excuses_one_relocated_warning(tmp_path: Path) -> None:
    warning = "Warning: never run this twice."
    repo = repo_with(
        tmp_path, {"docs/src.md": f"# Src\n\n## A\n\n{warning}\n\n## B\n\n{warning}\n", "docs/dest.md": "# Dest\n\n## S1\n\nOne.\n\n## S2\n\nTwo.\n"}
    )
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "src.md").write_text("# Src\n\n## A\n\n## B\n", encoding="utf-8")
    (repo / "docs" / "dest.md").write_text(f"# Dest\n\n## S1\n\nOne.\n\n{warning}\n\n## S2\n\nTwo.\n\n{warning}\n", encoding="utf-8")
    approved(repo, [(warning, "docs/dest.md", "S1")])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 1
    assert [f["check"] for f in report["findings"]].count("context-lost") == 1
    skeleton = tomllib.loads(run_script(DOCSTOOL, "plan", "mappings", "--root", str(repo)).stdout)
    assert [(e["to"], e.get("heading")) for e in skeleton.get("rewritten", [])] == [("docs/dest.md", "S2")]


def test_a_symlink_inventory_cannot_follow_is_incomplete_coverage(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/index.md": "# Home\n"})
    (repo / "docs" / "loop.md").symlink_to(repo / "docs" / "loop.md")
    code, report = docstool_json(repo, "inventory")
    assert code == 3
    assert "symlinks" in report["summary"]["incomplete"]


def test_a_declared_baseline_must_have_the_shape_of_one() -> None:
    module = load_module("docstool_declared_shape", DOCSTOOL)
    repo = make_repo("clean", Path(__import__("tempfile").mkdtemp()))
    (repo / "plan.toml").write_text(plan_meta(".", blocks="live.json"), encoding="utf-8")
    (repo / "live.json").write_text('{"tool": "docstool", "links": ["docs/old.md"]}', encoding="utf-8")
    assert "live.json" not in module.plan_artifacts(module.Repo(repo))


def test_a_mappings_file_that_leads_outside_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (tmp_path / "outside.toml").write_text("", encoding="utf-8")
    (repo / ART / "mappings.toml").symlink_to(tmp_path / "outside.toml")
    result = run_script(DOCSTOOL, "plan", "verify", "--root", str(repo))
    assert result.returncode == 2
    assert f"[meta] mappings '{ART}/mappings.toml': {ART}/mappings.toml is a symlink" in result.stderr


def test_receipts_of_another_plan_are_never_overwritten(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    # receipts that name another plan, here one that is gone, are never overwritten
    receipts = {"receipts": [{"id": "m1", "plan": f"{ART}/archive.toml"}]}
    (repo / ART / "review-receipts.json").write_text(json.dumps(receipts), encoding="utf-8")
    approve_mappings = run_script(DOCSTOOL, "plan", "approve", "--mappings", "--by", "Owner", "--root", str(repo))
    assert approve_mappings.returncode == 2
    assert f"holds receipts of {ART}/archive.toml" in approve_mappings.stderr
    assert json.loads((repo / ART / "review-receipts.json").read_text(encoding="utf-8")) == receipts


@pytest.mark.parametrize(
    ("log", "reported"),
    [
        (json.dumps({"status": "completed", "plan_sha256": "x", "paths": {"docs/gone.md": {"pre": "a", "post": None}}}), False),
        (json.dumps({"links": ["docs/gone.md"]}), True),
    ],
)
def test_inventory_skips_only_a_real_apply_log(tmp_path: Path, log: str, reported: bool) -> None:
    repo = repo_with(tmp_path, {"plan-2.toml": plan_meta("."), "apply-log.json": log + "\n"})
    _, report = docstool_json(repo, "inventory")
    missing = [f for f in report["findings"] if f["check"] == "coupling-missing" and f["file"] == "apply-log.json"]
    assert bool(missing) is reported, report["findings"]


def test_a_symlink_inside_the_checkout_keeps_coverage_complete(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/index.md": "# Home\n"})
    (repo / "docs" / "alias.md").symlink_to("index.md")
    code, report = docstool_json(repo, "inventory")
    assert code != 3
    assert next(r for r in report["coverage"] if r["input"] == "symlinks")["state"] == "complete"


def test_a_fixed_name_record_must_have_its_shape() -> None:
    module = load_module("docstool_fixed_shape", DOCSTOOL)
    repo = make_repo("clean", Path(__import__("tempfile").mkdtemp()))
    (repo / ART).mkdir(parents=True, exist_ok=True)
    (repo / ART / "plan.toml").write_text(plan_meta(), encoding="utf-8")
    (repo / ART / "blocks.json").write_text('{"tool": "docstool", "links": ["docs/old.md"]}', encoding="utf-8")
    assert f"{ART}/blocks.json" not in module.plan_artifacts(module.Repo(repo))


# --- fifth review of PR 20 ------------------------------------------------------------------------


def test_a_declared_baseline_is_excluded_under_the_scan_spelling() -> None:
    module = load_module("docstool_declared_spelling", DOCSTOOL)
    repo = make_repo("clean", Path(__import__("tempfile").mkdtemp()))
    (repo / "plan.toml").write_text(plan_meta(".", blocks="snapshots/base.json"), encoding="utf-8")
    (repo / "snapshots").mkdir()
    (repo / "snapshots" / "base.json").write_text('{"tool": "docstool", "blocks": []}', encoding="utf-8")
    assert "snapshots/base.json" in module.plan_artifacts(module.Repo(repo))
    # a declaration is a normalised path: ./snapshots/base.json makes the plan unsound, so it hides nothing
    (repo / "plan.toml").write_text(plan_meta(".", blocks="./snapshots/base.json"), encoding="utf-8")
    assert "snapshots/base.json" not in module.plan_artifacts(module.Repo(repo))


def test_a_malformed_receipts_file_is_a_usage_error(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / ART / "review-receipts.json").write_text('{"receipts": 1}', encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "approve", "--mappings", "--by", "Owner", "--root", str(repo))
    assert result.returncode == 2
    assert "is not the receipts file plan approve --mappings writes" in result.stderr


def test_one_receipt_covers_a_moved_warning_that_is_also_out_of_order(tmp_path: Path) -> None:
    warning = "Warning: never do this."
    repo = repo_with(tmp_path, {"docs/a.md": f"# A\n\n- {warning}\n- plain\n", "docs/z.md": "# Z\n\nZ text.\n"})
    write_plan(repo, {"keep": [{"paths": ["docs/"]}]})
    (repo / "docs" / "a.md").write_text("# A\n\n- plain\n", encoding="utf-8")
    (repo / "docs" / "z.md").write_text(f"# Z\n\nZ text.\n\n- {warning}\n", encoding="utf-8")
    approved(repo, [(warning, "docs/z.md", None)])
    code, report = docstool_json(repo, "plan", "verify")
    assert code == 0, report["findings"]


def test_a_symlink_to_a_file_the_scan_skips_is_incomplete_coverage(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/index.md": "# Home\n", ".gitignore": "private/\n"})
    (repo / "private").mkdir()
    (repo / "private" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    (repo / "docs" / "alias.md").symlink_to("../private/notes.md")
    code, report = docstool_json(repo, "inventory")
    assert code == 3
    assert "symlinks" in report["summary"]["incomplete"]


# --- schema 2: [meta] declares the plan's records ------------------------------------------------

DOCS_KEPT: dict[str, list[dict[str, Any]]] = {"keep": [{"paths": ["docs/"]}]}


def declare(plan: Path, **records: str | None) -> None:
    """Point [meta] record keys of a plan at other files; None drops the key."""
    lines = plan.read_text(encoding="utf-8").split("\n")
    for key, value in records.items():
        lines = [line for line in lines if not line.startswith(f"{key} = ")]
        if value is not None:
            lines.insert(lines.index("[meta]") + 1, f'{key} = "{value}"')
    plan.write_text("\n".join(lines), encoding="utf-8")


def plan_findings(repo: Path, plan: str) -> list[str]:
    _, report = docstool_json(repo, "plan", "validate", "--plan", plan)
    return [f["message"] for f in report["findings"] if f["check"] == "plan-schema"]


def test_a_schema_1_plan_is_told_what_to_declare(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"schema": 1})
    (repo / ART / "plan.toml").rename(repo / ART / "plan-2.toml")
    declare(repo / ART / "plan-2.toml", mappings=None, receipts=None, apply_log=None, report=None)
    (repo / ART / "report.md").write_text("# Report\n", encoding="utf-8")
    hint = (
        f'schema = 2; mappings = "{ART}/mappings-2.toml"; receipts = "{ART}/review-receipts-2.json";'
        f' apply_log = "{ART}/apply-log.json"; report = "{ART}/report.md"'
    )
    assert [m for m in plan_findings(repo, f"{ART}/plan-2.toml") if hint in m], plan_findings(repo, f"{ART}/plan-2.toml")
    result = run_script(DOCSTOOL, "plan", "verify", "--plan", f"{ART}/plan-2.toml", "--root", str(repo))
    assert result.returncode == 2, result.stdout
    assert hint in result.stderr


def test_a_plan_declares_every_required_record(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    assert plan_findings(repo, f"{ART}/plan.toml") == []
    declare(repo / ART / "plan.toml", receipts=None)
    assert plan_findings(repo, f"{ART}/plan.toml") == ["[meta] receipts must name the receipts file plan approve --mappings writes"]
    result = run_script(DOCSTOOL, "plan", "approve", "--mappings", "--by", "Owner", "--root", str(repo))
    assert result.returncode == 2
    assert "[meta] receipts must name" in result.stderr


@pytest.mark.parametrize("mappings", [f"{ART}/mappings.toml", f"{ART}/Mappings.toml"])
def test_two_plans_never_share_their_own_records(tmp_path: Path, mappings: str) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    second = repo / ART / "plan-2.toml"
    second.write_text((repo / ART / "plan.toml").read_text(encoding="utf-8"), encoding="utf-8")
    declare(second, mappings=mappings, receipts=f"{ART}/review-receipts-2.json", apply_log=f"{ART}/apply-log-2.json")
    # untracked and ignored by nothing: the first plan is seen wherever it is
    result = run_script(DOCSTOOL, "plan", "verify", "--plan", f"{ART}/plan-2.toml", "--root", str(repo))
    assert result.returncode == 2, result.stdout
    assert f"[meta] mappings {mappings} is also {ART}/plan.toml's mappings" in result.stderr


def test_plans_in_sequence_may_share_a_baseline_and_a_report(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    second = repo / ART / "plan-2.toml"
    second.write_text((repo / ART / "plan.toml").read_text(encoding="utf-8"), encoding="utf-8")
    declare(second, mappings=f"{ART}/mappings-2.toml", receipts=f"{ART}/review-receipts-2.json", apply_log=f"{ART}/apply-log-2.json")
    (repo / ART / "mappings.toml").write_text('[[dropped]]\nid = "first"\nblocks = ["0123456789abcdef"]\nproof = "x"\n', encoding="utf-8")
    code, report = docstool_json(repo, "plan", "verify", "--plan", f"{ART}/plan-2.toml")
    # the first plan's mappings are not read: they name a block no baseline has
    assert code == 0, report["findings"]


def test_one_file_in_two_roles_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    declare(repo / ART / "plan.toml", apply_log=f"{ART}/review-receipts.json")
    assert plan_findings(repo, f"{ART}/plan.toml") == [f"[meta] apply_log and [meta] receipts name one file, {ART}/review-receipts.json"]


def test_a_record_that_holds_something_else_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n", "notes.json": '{"keep": true}\n'})
    write_plan(repo, DOCS_KEPT)
    declare(repo / ART / "plan.toml", apply_log="notes.json")
    messages = plan_findings(repo, f"{ART}/plan.toml")
    assert messages == ["[meta] apply_log notes.json is not the log plan apply --write writes: a plan never reads or overwrites another file"]


def test_a_record_the_plan_changes_or_publishes_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n", "docs/old.md": "# Old\n"})
    write_plan(repo, {"move": [{"from": "docs/old.md", "to": f"{ART}/old.md"}], **DOCS_KEPT}, ["docs/old.md"])
    declare(repo / ART / "plan.toml", report="docs/page.md")
    assert "[meta] report docs/page.md must sit in the plan's directory, and a plan at the repository root has none" in plan_findings(
        repo, f"{ART}/plan.toml"
    )
    declare(repo / ART / "plan.toml", report=f"{ART}/old.md")
    assert f"[meta] report {ART}/old.md is a file the plan itself moves or edits" in plan_findings(repo, f"{ART}/plan.toml")


def test_the_apply_log_goes_where_the_plan_declares(tmp_path: Path) -> None:
    repo = make_repo("messy-docs", tmp_path)
    write_plan(repo, MESSY_PLAN, MESSY_SOURCES, meta={"apply_log": f"{ART}/logs/first.json"})
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    log = json.loads((repo / ART / "logs" / "first.json").read_text(encoding="utf-8"))
    assert log["status"] == "completed"
    assert not (repo / ART / "apply-log.json").exists()
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert report["data"]["state"] == "already applied, nothing to do"
    module = load_module("docstool_declared_log", DOCSTOOL)
    assert f"{ART}/logs/first.json" in module.plan_artifacts(module.Repo(repo))


def test_only_declared_records_are_skipped(tmp_path: Path) -> None:
    mappings = '[[rewritten]]\nid = "m1"\nblocks = []\nto = "docs/gone.md"  # from docs/gone.md\n'
    repo = repo_with(tmp_path, {f"{ART}/plan.toml": PLAN_META, f"{ART}/mappings.toml": mappings, "src/main.rs": "fn main() {}\n"})
    _, report = docstool_json(repo, "inventory")
    assert [f["file"] for f in report["findings"] if f["check"] == "coupling-missing"] == [f"{ART}/mappings.toml"]


# --- review of the schema 2 redesign ---------------------------------------------------------------


def second_plan(repo: Path) -> Path:
    """plan-2.toml beside plan.toml, with records of its own."""
    second = repo / ART / "plan-2.toml"
    second.write_text((repo / ART / "plan.toml").read_text(encoding="utf-8"), encoding="utf-8")
    declare(second, mappings=f"{ART}/mappings-2.toml", receipts=f"{ART}/review-receipts-2.json", apply_log=f"{ART}/apply-log-2.json")
    return second


def journal_of(plan: str | None) -> str:
    journal: dict[str, Any] = {"plan_sha256": "x", "new_dirs": [], "ops": []}
    if plan is not None:
        journal.update(plan=plan, log=f"{ART}/apply-log.json", log_tmp=f"{ART}/.0a1b2c3d4e5f.docstool-tmp")
    return json.dumps(journal)


def test_recovery_refuses_the_journal_of_another_plan(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    second_plan(repo)
    journal = repo / ART / ".apply-journal.json"
    journal.write_text(journal_of(f"{ART}/plan.toml"), encoding="utf-8")
    for action in ("resume", "rollback"):
        result = run_script(DOCSTOOL, "plan", action, "--plan", f"{ART}/plan-2.toml", "--root", str(repo))
        assert result.returncode == 2, result.stdout
        assert f"is the interrupted apply of {ART}/plan.toml: run plan resume or plan rollback with --plan {ART}/plan.toml" in result.stderr
    assert journal.read_text(encoding="utf-8") == journal_of(f"{ART}/plan.toml")
    assert not (repo / ART / "apply-log-2.json").exists()
    _, report = docstool_json(repo, "plan", "apply", "--write", "--plan", f"{ART}/plan-2.toml")
    assert [f["message"] for f in report["findings"] if f["check"] == "plan-journal"] == [
        f"{ART}/.apply-journal.json exists: an earlier apply of {ART}/plan.toml did not finish"
    ]


def test_recovery_refuses_a_journal_from_before_schema_2(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / ART / ".apply-journal.json").write_text(journal_of(None), encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "resume", "--root", str(repo))
    assert result.returncode == 2
    assert "written by a docstool from before schema 2 plans" in result.stderr
    assert (repo / ART / ".apply-journal.json").exists()


def test_recovery_refuses_a_journal_for_another_apply_log(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / ART / ".apply-journal.json").write_text(journal_of(f"{ART}/plan.toml"), encoding="utf-8")
    declare(repo / ART / "plan.toml", apply_log=f"{ART}/other-log.json")
    result = run_script(DOCSTOOL, "plan", "rollback", "--root", str(repo))
    assert result.returncode == 2
    assert f"writes the apply log {ART}/apply-log.json, but [meta] apply_log is {ART}/other-log.json" in result.stderr


def test_apply_never_touches_a_tmp_file_beside_its_log(tmp_path: Path) -> None:
    repo = make_repo("messy-docs", tmp_path)
    write_plan(repo, MESSY_PLAN, MESSY_SOURCES, meta={"apply_log": f"{ART}/log.json"})
    (repo / ART / "log.json.tmp").write_text("my notes\n", encoding="utf-8")
    approve(repo)
    code, report = docstool_json(repo, "plan", "apply", "--write")
    assert code == 0, report["findings"]
    assert (repo / ART / "log.json.tmp").read_text(encoding="utf-8") == "my notes\n"
    assert json.loads((repo / ART / "log.json").read_text(encoding="utf-8"))["status"] == "completed"
    assert not [p.name for p in (repo / ART).iterdir() if p.name.endswith(".docstool-tmp")]


def test_an_unsound_plan_hides_no_live_file(tmp_path: Path) -> None:
    module = load_module("docstool_unsound_hides", DOCSTOOL)
    files = {
        "docs/guide.md": "See [old](old.md).\n",
        # incomplete: no mappings, receipts or apply log
        "team/plan.toml": PLAN_META + 'report = "docs/guide.md"\n',
        # complete, but its report is not beside it
        f"{ART}/plan.toml": plan_meta(report="docs/guide.md"),
    }
    repo = repo_with(tmp_path, files)
    artifacts = module.plan_artifacts(module.Repo(repo))
    assert "docs/guide.md" not in artifacts
    assert {"team/plan.toml", f"{ART}/plan.toml"} <= artifacts


@pytest.mark.parametrize("name", [".apply-journal.json", ".apply-journal.json.tmp", ".staging/0", ".backups/log.json", ".log.json.1a2b.docstool-tmp"])
def test_a_record_is_never_a_file_of_the_transaction(tmp_path: Path, name: str) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    declare(repo / ART / "plan.toml", apply_log=f"{ART}/{name}")
    assert plan_findings(repo, f"{ART}/plan.toml") == [f"[meta] apply_log {ART}/{name} is a file of apply's own transaction"]


def test_a_record_that_apply_would_rewrite_is_refused(tmp_path: Path) -> None:
    repo = make_repo("messy-docs", tmp_path)
    (repo / ART).mkdir(parents=True, exist_ok=True)
    (repo / ART / "report.md").write_text("# Report\n\nThe [runbook](../../release.md) moves.\n", encoding="utf-8")
    write_plan(repo, MESSY_PLAN, MESSY_SOURCES, meta={"report": f"{ART}/report.md"})
    _, report = docstool_json(repo, "plan", "validate")
    assert [f["message"] for f in report["findings"] if f["check"] == "plan-schema"] == [
        f"apply would change [meta] report {ART}/report.md: a record is never rewritten"
    ]


def test_a_plan_git_ignores_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    hidden = second_plan(repo)
    declare(hidden, mappings=f"{ART}/mappings.toml")  # shares the visible plan's mappings
    (repo / ".git" / "info" / "exclude").write_text(f"{ART}/plan-2.toml\n", encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "verify", "--plan", f"{ART}/plan-2.toml", "--root", str(repo))
    assert result.returncode == 2
    assert f"{ART}/plan-2.toml is ignored by git" in result.stderr


def test_the_declared_url_baseline_drives_verify(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"urls": f"{ART}/urls.json"})

    def url_row() -> str:
        code, report = docstool_json(repo, "plan", "verify")
        assert code == 3, report  # a declared baseline left uncompared is incomplete coverage
        return str(next(row["reason"] for row in report["coverage"] if row["input"] == "url_baseline"))

    assert url_row() == f"not checked: [meta] urls {ART}/urls.json does not exist yet"
    urls = {"kind": "source", "routes": {"page/": "docs/page.md"}, "github": {}}
    (repo / ART / "urls.json").write_text(json.dumps(urls), encoding="utf-8")
    assert url_row() == f"not checked: pass --built to compare the new site with [meta] urls {ART}/urls.json"
    (repo / "other.json").write_text(json.dumps(urls), encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "verify", "--urls", "other.json", "--root", str(repo))
    assert result.returncode == 2
    assert f"--urls other.json is not the URL baseline the plan declares ([meta] urls {ART}/urls.json)" in result.stderr


# --- second review of the schema 2 redesign -----------------------------------------------------


def test_a_plan_that_moves_its_own_report_hides_nothing(tmp_path: Path) -> None:
    module = load_module("docstool_moved_report", DOCSTOOL)
    plan = plan_meta(report=f"{ART}/report.md") + f'\n[[move]]\nfrom = "{ART}/report.md"\nto = "docs/report.md"\n'
    repo = repo_with(tmp_path, {f"{ART}/plan.toml": plan, f"{ART}/report.md": "See [the guide](../../guide.md).\n"})
    assert f"{ART}/report.md" not in module.plan_artifacts(module.Repo(repo))


def test_a_record_under_a_file_apply_writes_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n", "docs/old.md": "# Old\n"})
    write_plan(
        repo, {"move": [{"from": "docs/old.md", "to": "docs/new.md"}], **DOCS_KEPT}, ["docs/old.md"], meta={"apply_log": "docs/new.md/log.json"}
    )
    assert plan_findings(repo, f"{ART}/plan.toml") == ["[meta] apply_log docs/new.md/log.json lies under docs/new.md, a file apply writes"]


def test_recovery_ignores_record_problems_that_appear_after_the_interruption(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / ART / ".apply-journal.json").write_text(journal_of(f"{ART}/plan.toml"), encoding="utf-8")
    # another plan now claims this plan's mappings: approval and apply refuse, recovery does not
    declare(second_plan(repo), mappings=f"{ART}/mappings.toml")
    code, report = docstool_json(repo, "plan", "resume")
    assert code == 0, report
    assert not (repo / ART / ".apply-journal.json").exists()
    assert json.loads((repo / ART / "apply-log.json").read_text(encoding="utf-8"))["status"] == "completed"


# --- third review of the schema 2 redesign ------------------------------------------------------


def test_a_record_under_an_existing_file_is_refused(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"apply_log": "docs/page.md/log.json"})
    assert plan_findings(repo, f"{ART}/plan.toml") == ["[meta] apply_log docs/page.md/log.json lies under docs/page.md, which is not a directory"]
    # a nested log under a directory is fine
    declare(repo / ART / "plan.toml", apply_log=f"{ART}/logs/apply.json")
    assert plan_findings(repo, f"{ART}/plan.toml") == []


@pytest.mark.parametrize(
    "mappings", ['rewritten = ["docs/old.md"]\n', '[[dropped]]\nid = "m1"\nblocks = "abc"\n', '[[dropped]]\nid = "m1"\nblocks = [1]\n']
)
def test_a_malformed_mappings_file_is_not_a_record(tmp_path: Path, mappings: str) -> None:
    module = load_module("docstool_malformed_mappings", DOCSTOOL)
    repo = repo_with(tmp_path, {f"{ART}/plan.toml": plan_meta(), f"{ART}/mappings.toml": mappings})
    assert f"{ART}/mappings.toml" not in module.plan_artifacts(module.Repo(repo))


def test_an_ignored_plan_can_still_recover_its_own_journal(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / ART / ".apply-journal.json").write_text(journal_of(f"{ART}/plan.toml"), encoding="utf-8")
    (repo / ".git" / "info" / "exclude").write_text(f"{ART}/plan.toml\n", encoding="utf-8")
    assert run_script(DOCSTOOL, "plan", "verify", "--root", str(repo)).returncode == 2
    code, report = docstool_json(repo, "plan", "rollback")
    assert code == 0, report
    assert not (repo / ART / ".apply-journal.json").exists()


def test_rollback_clears_the_journal_when_its_log_path_is_unusable(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"apply_log": f"{ART}/logs/apply.json"})
    journal = json.loads(journal_of(f"{ART}/plan.toml"))
    journal.update(log=f"{ART}/logs/apply.json", log_tmp=f"{ART}/logs/.0a1b2c3d4e5f.docstool-tmp")
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    (repo / ART / "logs").write_text("now a file\n", encoding="utf-8")  # the log's directory became a file
    code, report = docstool_json(repo, "plan", "rollback")
    assert code == 0, report
    assert not (repo / ART / ".apply-journal.json").exists()


# --- fourth review of the schema 2 redesign -----------------------------------------------------


def test_an_interrupted_apply_keeps_its_log_reserved(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    # the owner, interrupted, is no longer seen by discovery; its journal still reserves the log
    (repo / ART / ".apply-journal.json").write_text(journal_of(f"{ART}/plan.toml"), encoding="utf-8")
    (repo / ".git" / "info" / "exclude").write_text(f"{ART}/plan.toml\n{ART}/.apply-journal.json\n", encoding="utf-8")
    other = repo / "team" / "plan.toml"
    other.parent.mkdir()
    other.write_text((repo / ART / "plan.toml").read_text(encoding="utf-8"), encoding="utf-8")
    declare(other, mappings="team/mappings.toml", receipts="team/receipts.json")
    assert (
        f"[meta] apply_log {ART}/apply-log.json is the apply log of an interrupted apply of {ART}/plan.toml ({ART}/.apply-journal.json)"
        in plan_findings(repo, "team/plan.toml")
    )


def test_rollback_restores_files_when_the_log_path_became_a_symlink(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"apply_log": "logs/apply.json"})
    page = repo / "docs" / "page.md"
    before = page.read_bytes()
    (repo / ART / ".backups").mkdir()
    (repo / ART / ".backups" / "0").write_bytes(before)
    page.write_text("# Page\n\nApplied.\n", encoding="utf-8")
    entry = {
        "path": "docs/page.md",
        "pre": hashlib.sha256(before).hexdigest(),
        "post": hashlib.sha256(page.read_bytes()).hexdigest(),
        "status": "done",
    }
    journal = {
        "plan": f"{ART}/plan.toml",
        "log": "logs/apply.json",
        "log_tmp": "logs/.0a1b2c3d4e5f.docstool-tmp",
        "finalising": False,
        "plan_sha256": "x",
        "new_dirs": [],
        "ops": [entry],
    }
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "apply.json").write_text("precious\n", encoding="utf-8")
    (repo / "logs").symlink_to(outside)
    resume = run_script(DOCSTOOL, "plan", "resume", "--root", str(repo))
    assert resume.returncode == 2
    assert "or plan rollback, which does not need it" in resume.stderr
    code, report = docstool_json(repo, "plan", "rollback")
    assert code == 0, report
    assert page.read_bytes() == before
    assert (outside / "apply.json").read_text(encoding="utf-8") == "precious\n"
    assert not (repo / ART / ".apply-journal.json").exists()


def test_the_temporary_log_name_does_not_grow_with_the_declared_name(tmp_path: Path) -> None:
    module = load_module("docstool_temp_name", DOCSTOOL)
    name = module._temporary_name(tmp_path / ("x" * 240 + ".json")).name
    assert len(name) == len(".0a1b2c3d4e5f.docstool-tmp")


# --- review of the journal follow-ups -------------------------------------------------------------


@pytest.mark.parametrize("content", [b'{"plan": "docs/internal/restruc', b"\xff\xfe{}"])
def test_an_unreadable_journal_leaves_reservations_unknown(tmp_path: Path, content: bytes) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / "team").mkdir()
    (repo / "team" / ".apply-journal.json").write_bytes(content)
    assert "team/.apply-journal.json is not a readable apply journal: the apply log it reserves is unknown" in plan_findings(repo, f"{ART}/plan.toml")


def test_a_journal_no_plan_could_have_written_reserves_nothing(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / "team").mkdir()
    # a journal naming a plan that does not exist
    (repo / "team" / ".apply-journal.json").write_text(json.dumps({"plan": "team/plan.toml", "log": f"{ART}/apply-log.json"}), encoding="utf-8")
    assert plan_findings(repo, f"{ART}/plan.toml") == []
    # a journal reached through a symlink is never read
    outside = tmp_path / "outside.json"
    outside.write_text("\xff", encoding="latin-1")
    (repo / "team" / ".apply-journal.json").unlink()
    (repo / "team" / ".apply-journal.json").symlink_to(outside)
    assert plan_findings(repo, f"{ART}/plan.toml") == []


def test_recovery_accepts_the_first_schema_2_temporary_name(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    journal = json.loads(journal_of(f"{ART}/plan.toml"))
    journal["log_tmp"] = f"{ART}/.apply-log.json.0a1b2c3d4e5f.docstool-tmp"
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    code, report = docstool_json(repo, "plan", "rollback")
    assert code == 0, report
    journal["log_tmp"] = f"{ART}/notes.txt"
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "rollback", "--root", str(repo))
    assert result.returncode == 2
    assert f"names a temporary log {ART}/notes.txt that docstool did not choose" in result.stderr


def test_rollback_refuses_once_finalising_began_behind_a_symlink(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"apply_log": "logs/apply.json"})
    journal = {
        "plan": f"{ART}/plan.toml",
        "log": "logs/apply.json",
        "log_tmp": "logs/.0a1b2c3d4e5f.docstool-tmp",
        "plan_sha256": "x",
        "new_dirs": [],
        "ops": [],
        "finalising": True,
    }
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    (tmp_path / "outside").mkdir()
    (repo / "logs").symlink_to(tmp_path / "outside")
    result = run_script(DOCSTOOL, "plan", "rollback", "--root", str(repo))
    assert result.returncode == 2
    assert "now leads through a symlink: restore that path, then run plan rollback" in result.stderr
    assert (repo / ART / ".apply-journal.json").exists()


def test_rollback_refuses_an_unmarked_journal_behind_a_symlink(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT, meta={"apply_log": "logs/apply.json"})
    # written before docstool marked finalisation: its completion log may already exist
    journal = {
        "plan": f"{ART}/plan.toml",
        "log": "logs/apply.json",
        "log_tmp": "logs/.apply.json.0a1b2c3d4e5f.docstool-tmp",
        "plan_sha256": "x",
        "new_dirs": [],
        "ops": [],
    }
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    (tmp_path / "outside").mkdir()
    (repo / "logs").symlink_to(tmp_path / "outside")
    result = run_script(DOCSTOOL, "plan", "rollback", "--root", str(repo))
    assert result.returncode == 2
    assert "restore that path, then run plan rollback" in result.stderr


def test_a_failed_journal_listing_leaves_reservations_unknown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    module = load_module("docstool_journal_listing", DOCSTOOL)
    real_git = module.git

    def failing_git(root: Path, *args: str) -> str | None:
        return None if "--ignored" in args else real_git(root, *args)

    monkeypatch.setattr(module, "git", failing_git)
    checkout = module.Repo(repo)
    plan = module.load_plan(checkout, f"{ART}/plan.toml")
    assert (
        "the git-ignored journals (git ls-files failed) is not a readable apply journal: the apply log it reserves is unknown"
        in module._record_problems(checkout, plan, None)
    )


def test_recovery_refuses_an_operation_path_through_a_symlink(tmp_path: Path) -> None:
    repo = repo_with(tmp_path / "r", {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (tmp_path / "outside").mkdir()
    (repo / "docs" / "linked").symlink_to(tmp_path / "outside")
    (repo / ART / ".backups").mkdir()
    (repo / ART / ".backups" / "0").write_text("planted\n", encoding="utf-8")
    entry = {"path": "docs/linked/page.md", "pre": "0" * 64, "post": None, "status": "done"}
    journal = json.loads(journal_of(f"{ART}/plan.toml"))
    journal.update(ops=[entry], finalising=False)
    (repo / ART / ".apply-journal.json").write_text(json.dumps(journal), encoding="utf-8")
    result = run_script(DOCSTOOL, "plan", "rollback", "--root", str(repo))
    assert result.returncode == 2
    assert "docs/linked is a symlink: refusing to recover through it" in result.stderr
    assert list((tmp_path / "outside").iterdir()) == []


def test_an_unreadable_owner_leaves_its_reservation_unknown(tmp_path: Path) -> None:
    repo = repo_with(tmp_path, {"docs/page.md": "# Page\n"})
    write_plan(repo, DOCS_KEPT)
    (repo / "team").mkdir()
    (repo / "team" / "plan.toml").write_bytes(b"[meta\n\xff")
    (repo / "team" / ".apply-journal.json").write_text(json.dumps({"plan": "team/plan.toml", "log": f"{ART}/apply-log.json"}), encoding="utf-8")
    assert "team/plan.toml, the plan of team/.apply-journal.json, cannot be read: the apply log it reserves is unknown" in plan_findings(
        repo, f"{ART}/plan.toml"
    )
