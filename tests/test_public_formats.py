"""Regression cases for patterns found in the public handoff trials."""

import hashlib
import json
import runpy
import shutil
import zipapp
from pathlib import Path

import pytest

from project_memory.cli import main
from project_memory.reconcile import has_recommendation


@pytest.mark.parametrize(
    "proposal",
    [
        "Compare two independent reviews.",
        "Start with a small batch.",
        "Validate the totals.",
        "For [R2](requirements.md#r2), check the label.",
        "Recommendation — wait for more samples.",
    ],
)
def test_concrete_advice(proposal):
    assert has_recommendation(f"Which sample? {proposal}")


@pytest.mark.parametrize(
    "question",
    [
        "Which one would you recommend?",
        "Which? No recommendation yet.",
        "Which? Recommendation:",
        "Compare the runs?",
        "Which? Check later?",
        "Which? There are three samples.",
    ],
)
def test_still_unanswered(question):
    assert not has_recommendation(question)


def test_section_priorities(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = Path("ROADMAP.md")
    body = """# Plan

## Done
- High — Completed task

## Now: accuracy
- [x] Review old evidence
- **Compare the reports** with a new example.
  - Sample sizes

## Next — reliability
- Repeat the comparison.

## Later
- Assemble the report.

## Not planned
- Automatic updates
- A second app
"""
    path.write_text(body)
    assert main(["init"]) == main(["reconcile"]) == 0
    assert path.read_text().endswith(body)
    assert "ROADMAP.md" in Path("index.md").read_text()
    assert json.loads(Path(".project-memory/state.json").read_text())["next"]
    path.write_text(path.read_text().replace("Automatic updates", "Something else"))
    assert main(["reconcile"]) == 0
    path.write_text(path.read_text().replace("- **Compare", "- Bump the release.\n- **Compare"))
    assert main(["finish"]) == 1
    assert "First roadmap priority changed" in capsys.readouterr().err


def test_unlabeled_list_and_out_of_scope_boundary(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("roadmap.md").write_text(
        "# Roadmap\n## Not planned\n- Other\n## Next\n- Decide where to begin.\n"
    )
    assert main(["init"]) == 0
    assert main(["reconcile"]) == 1
    assert capsys.readouterr().err.count("give this roadmap item a priority") == 1


def test_unrecorded_priority_and_evidence(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["init"]) == 0
    path = Path("roadmap.md")
    path.write_text(path.read_text() + "\n1. Check ordering. Priority: medium.\n")
    assert main(["check"]) == 1
    assert main(["finish"]) == main(["check"]) == 0
    path.write_text(path.read_text() + "\n## Current state\n- Verified the build.\n")
    assert main(["reconcile"]) == 1
    assert "link the evidence" in capsys.readouterr().err


def test_interrupted_packaging_never_replaces_working_tool(tmp_path, monkeypatch):
    src = Path(__file__).resolve().parents[1]
    for name in ("scripts/build.py", "AGENTS.md", "src/project_memory/__init__.py"):
        (tmp_path / name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src / name, tmp_path / name)
    archive = tmp_path / "dist/project-memory"
    archive.parent.mkdir()
    archive.write_bytes(b"working archive")

    def interrupted(tree, target, **kwargs):
        target.write_bytes(b"partial")
        assert archive.read_bytes() == b"working archive"
        raise OSError("interrupted")

    monkeypatch.setattr(zipapp, "create_archive", interrupted)
    with pytest.raises(OSError, match="interrupted"):
        runpy.run_path(str(tmp_path / "scripts/build.py"))
    assert list(archive.parent.iterdir()) == [archive]
    assert archive.read_bytes() == b"working archive"


def test_original_snapshots_use_case_numbers(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    match = runpy.run_path(str(root / "scripts/check_public.py"))["original_sources"]
    cases = json.loads((root / "knowledge/public-projects.json").read_text())["projects"]
    assert set(cases) == {f"case-{i:02d}" for i in range(1, 11)}
    assert all("commit" not in row for row in cases.values())
    assert len({row["snapshot_sha256"] for row in cases.values()}) == 10

    repo = tmp_path / "arbitrary-folder"
    (repo / ".git").mkdir(parents=True)
    commit = "a" * 40
    row = {"snapshot_sha256": hashlib.sha256(commit.encode("ascii")).hexdigest()}
    monkeypatch.setattr("subprocess.check_output", lambda *a, **k: (commit + "\n").encode())
    assert match(tmp_path, {"case-01": row}) == {"case-01": (repo, commit)}
    with pytest.raises(ValueError, match="Missing local snapshots for case-02") as error:
        match(tmp_path, {"case-02": {"snapshot_sha256": "0" * 64}})
    assert repo.name not in str(error.value)


def test_readme_links_every_external_snapshot():
    root = Path(__file__).resolve().parents[1]
    projects = json.loads((root / "knowledge/external-projects.json").read_text())["projects"]
    readme = (root / "README.md").read_text()
    for repo, row in projects.items():
        assert f"](https://github.com/{repo}/tree/{row['commit']})" in readme
