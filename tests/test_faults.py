"""One corruption at a time, against a known-good handoff and real CLI."""

import json
from pathlib import Path

import pytest

from project_memory.cli import main


@pytest.fixture
def ready(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def doc(file, text):
        Path(file).write_text(text)

    doc(
        "requirements.md",
        "# Requirements\n- R1 — Show the home link.\n- R2 — Lowest HP first for beginners.\n",
    )
    doc(
        "decisions.md",
        "# Decisions\n- D1 (AI) — Use the same order for Reset as R2 to avoid surprises.\n",
    )
    doc("open_questions.md", "# Open questions\n- Q1 — Remember sort? Recommendation — no.\n")
    doc(
        "roadmap.md",
        "# Roadmap\nPrototype only. Not deployed.\n\n1. High — Check Reset in a browser.\n",
    )
    Path("knowledge").mkdir()
    doc(
        "knowledge/check.md",
        "# Findings\n\n590 destinations matched. 182 misplaced in the tie-break experiment.",
    )
    assert main(["init"]) == 0
    assert main(["add", "R", "--text", "Start fresh each visit."]) == 0
    assert main(["resolve", "Q1", "--to", "R3"]) == 0
    assert main(["add", "Q", "--text", "Share filters? Recommendation — yes."]) == 0
    doc("counts.json", json.dumps({"results": {"checked": 590, "tie": 182}}))
    doc(
        ".project-memory/expect.json",
        json.dumps(
            {
                "checks": [
                    {"target": "R2", "contains": "Lowest HP first"},
                    {"target": "roadmap.md", "contains": "Not deployed."},
                    {
                        "target": "knowledge/check.md",
                        "contains": "{value} destinations",
                        "source": "counts.json",
                        "pointer": "/results/checked",
                    },
                    {
                        "target": "knowledge/check.md",
                        "contains": "{value} misplaced",
                        "source": "counts.json",
                        "pointer": "/results/tie",
                    },
                    {"absent": "Q1"},
                ]
            }
        ),
    )
    assert main(["finish"]) == 0
    assert main(["reconcile"]) == 0


@pytest.mark.parametrize(
    "name,before,after",
    [
        ("index.md", None, None),
        ("decisions.md", "type: Project Decisions", ""),
        ("decisions.md", "#r2", "#r97"),
        ("requirements.md", "## R1", "## R1\n\nDuplicate.\n\n## R1"),
        ("index.md", "(roadmap.md)", "(Roadmap.md)"),
        ("knowledge/check.md", None, None),
        ("open_questions.md", "## Q2", "## Q1\n\nRemember sort?\n\n## Q2"),
        ("open_questions.md", "## Q2", "## Q1"),
        ("knowledge/check.md", "590", "0"),
        ("knowledge/check.md", "182", "180"),
        ("roadmap.md", "Not deployed.", "Deployed."),
        ("requirements.md", "Lowest HP first", "Highest HP first"),
    ],
)
def test_reject_fault(ready, name, before, after):
    p = Path(name)
    if before is None:
        p.unlink()
    else:
        assert before in p.read_text()
        p.write_text(p.read_text().replace(before, after))
    assert main(["reconcile"]) == 1


def test_retired_detected_without_expectations(ready):
    Path(".project-memory/expect.json").unlink()
    f = Path("open_questions.md")
    f.write_text(f.read_text().replace("## Q2", "## Q1"))
    assert main(["finish"]) == 1
