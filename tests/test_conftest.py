"""The shared helpers: what the other tests rely on without checking it."""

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

from pathlib import Path

from conftest import git, make_repo


def test_fixture_git_starts_no_background_maintenance(tmp_path: Path) -> None:
    repo = make_repo("rust-cli", tmp_path)
    git(tmp_path, "clone", "-q", "--bare", str(repo), "remote.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "remote.git"))
    trace = tmp_path / "trace"
    env = {"GIT_TRACE": str(trace)}
    git(repo, "commit", "-q", "--allow-empty", "-m", "next", env=env)
    git(repo, "push", "-q", "origin", "main", env=env)
    git(repo, "fetch", "-q", "origin", env=env)
    text = trace.read_text(encoding="utf-8")
    assert "commit" in text and "fetch" in text
    assert "maintenance" not in text and "gc --auto" not in text
