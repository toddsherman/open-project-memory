import json
from pathlib import Path

import pytest

from project_memory.cli import main
from project_memory.document import Problem
from project_memory.store import Store


def snapshot(root):
    return {f.relative_to(root).as_posix(): f.read_bytes() for f in root.rglob("*") if f.is_file()}


@pytest.fixture
def pm(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def run(*args, ok=True):
        code = main([*args, "--json"])
        out = json.loads(capsys.readouterr().out)
        assert code == (0 if ok else 1), out
        assert out["ok"] is ok
        return out

    return run


def append(name, text):
    with Path(name).open("a") as f:
        f.write("\n" + text + "\n")


def test_clean_start_and_dry_run(pm, tmp_path):
    Path("AGENTS.md").write_text("Keep these instructions.\n")
    original = snapshot(tmp_path)
    assert pm("init", "--dry-run", "--instructions")["changed"]
    assert snapshot(tmp_path) == original
    pm("init", "--instructions", "--title", "My Gallery")
    assert "My Gallery" in Path("index.md").read_text()
    after = snapshot(tmp_path)
    assert b"Keep these instructions." in after["AGENTS.md"]
    assert not pm("init", "--instructions")["changed"]
    pm("reconcile")
    assert after == snapshot(tmp_path)


def test_migrate_in_place(pm, tmp_path):
    Path("docs").mkdir()
    Path("docs/REQUIREMENTS.md").write_bytes(
        b"---\r\ncustom: [alpha, beta] # retain\r\n---\r\n# Requirements\r\n- **R1** Keep me.\r\n"
    )
    Path("DECISIONS.md").write_text(
        "# Decisions\n- D1 (Codex) — Support R1.\n\n```md\n- D3 ignored\n[is code](missing.md)\n```\n"
    )
    Path("open-questions.md").write_text("# Questions\n- Q2 — Who? Recommendation: ask.\n")
    Path("roadmap.md").write_text("# Roadmap\n\n1. High — Decide Q2.\n")
    assert set(pm("init")["active"]) == {"R1", "D1", "Q2"}
    assert not Path("requirements.md").exists()
    assert b"# retain\r\n" in Path("docs/REQUIREMENTS.md").read_bytes()
    assert "[R1](docs/REQUIREMENTS.md#r1)." in Path("DECISIONS.md").read_text()
    assert "```md\n- D3 ignored" in Path("DECISIONS.md").read_text()
    assert not pm("finish")["changed"]
    assert pm("add", "Q", "--text", "What? Recommendation — wait.")["id"] == "Q3"
    pm("resolve", "Q2", "--to", "R1")
    assert "[R1](docs/REQUIREMENTS.md#r1)" in Path("roadmap.md").read_text()
    pm("reconcile")


def test_resolution_retirement(pm, tmp_path):
    pm("start")
    pm("add", "Q", "--text", "Persist? Recommendation — no.")
    pm("add", "R", "--text", "Fresh visits.")
    Path("knowledge").mkdir()
    Path("knowledge/Test note.md").write_text("# Evidence\nSee Q1.")
    pm("finish")
    assert "Test%20note.md" in Path("index.md").read_text()
    pm("resolve", "Q1", "--to", "R1")
    assert "[R1](../requirements.md#r1)" in Path("knowledge/Test note.md").read_text()
    assert pm("add", "Q", "--text", "Filters? Recommendation — yes.")["id"] == "Q2"
    append("open_questions.md", "## Q1\n\nOther question? Recommendation — yes.")
    before = snapshot(tmp_path)
    assert "retired" in str(pm("finish", ok=False))
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize(
    "edit,err",
    [
        ("## R1\n\nDuplicate", "duplicate"),
        ("## D2\n\nWrong file", "wrong home"),
        ("[link](roadmap.md#bad)", "Missing anchor"),
        ("[link](../outside)", "project-relative"),
        ("[link](%2e%2e/outside)", "project-relative"),
        ("[link](Roadmap.md)", "mis-cased"),
        ("[link](unknown.md)", "Missing"),
        ("## R2\n", "empty"),
    ],
)
def test_broken_structure(pm, edit, err):
    pm("init")
    pm("add", "R", "--text", "Plain.")
    append("requirements.md", edit)
    assert err in str(pm("check", ok=False))


@pytest.mark.parametrize(
    "raw",
    ["---\ntitle: A\ntitle: B\n---\n", "---\nbad\n", "---\n[1,2]\n---\n", "---\ntype: [x]\n---\n"],
)
def test_invalid_frontmatter_no_partial_writes(pm, tmp_path, raw):
    Path("requirements.md").write_text(raw)
    before = snapshot(tmp_path)
    pm("init", ok=False)
    assert before == snapshot(tmp_path)


def test_docs_and_symlinks(pm, tmp_path):
    Path("docs").mkdir()
    Path("docs/requirements.md").write_text("A")
    Path("Requirements.md").write_text("B")
    assert "Ambiguous" in str(pm("init", ok=False))
    Path("Requirements.md").unlink()
    Path("index.md").symlink_to("docs/requirements.md")
    pm("init", ok=False)
    assert Path("docs/requirements.md").read_text() == "A"


def test_question_conflicts(pm):
    pm("init")
    pm("add", "Q", "--text", "Which?")
    assert "recommendation" in str(pm("reconcile", ok=False))
    append("open_questions.md", "Recommendation — defer.")
    pm("finish")
    append("roadmap.md", "1. **High** — Implement support (Q1).")
    assert "cannot authorize" in str(pm("finish", ok=False))
    append("open_questions.md", "Status — resolved.")
    assert "answered question" in str(pm("reconcile", ok=False))


def test_rule_values(pm, tmp_path):
    pm("init")
    pm("add", "R", "--text", "Lowest first.")
    Path("knowledge").mkdir()
    append("knowledge/results.md", "All 590 destinations checked.")
    pm("finish")
    spec = {
        "checks": [
            {
                "target": "knowledge/results.md",
                "contains": "All {value} destinations",
                "source": "observations.json",
                "pointer": "/navigation/0",
            },
            {"target": "R1", "contains": "Lowest first", "excludes": "Highest first"},
            {"absent": "Q1"},
        ]
    }
    Path(".project-memory/expect.json").write_text(json.dumps(spec))
    assert "unavailable evidence" in str(pm("reconcile", ok=False))
    Path("observations.json").write_text('{"navigation":[590]}')
    before = snapshot(tmp_path)
    pm("reconcile")
    assert snapshot(tmp_path) == before
    Path("observations.json").write_text('{"navigation":[0]}')
    assert "measurement" in str(pm("reconcile", ok=False))
    pm("add", "Q", "--text", "Should we do this? Recommendation — no.")
    append("requirements.md", "Highest first")
    assert len(pm("reconcile", ok=False)["errors"]) == 3


def test_lock_and_concurrent_changes(pm, tmp_path):
    pm("init")
    s = Store(tmp_path)
    with s.lock():
        pm("start", ok=False)
    s.obtain("index.md")
    append("index.md", "Concurrent change")
    with pytest.raises(Problem):
        s.save({"index.md": b"lost data"})
    assert "Concurrent change" in Path("index.md").read_text()


def test_write_rollback(pm, tmp_path, monkeypatch):
    pm("init")
    s = Store(tmp_path)
    before = snapshot(tmp_path)
    changes = s.changes({"requirements.md": "test", "decisions.md": "fail"})
    atomic = s.atomic

    def interrupted(path, body):
        if path == "decisions.md":
            raise OSError("simulated write failure")
        atomic(path, body)

    monkeypatch.setattr(s, "atomic", interrupted)
    with pytest.raises(OSError):
        s.save(changes)
    assert before == snapshot(tmp_path)


def test_installs_portable_instructions(pm):
    pm("init", "--instructions", "--title", "Alternate name")
    assert "# Alternate name" in Path("index.md").read_text()
    text = Path("AGENTS.md").read_text()
    assert text.count("## Project files") == 1
    assert text.count("<!-- project-memory:start -->") == 1
    assert "okf_version" in text and "project-memory finish" in text
    assert pm("start", "--instructions")["changed"] == []


def test_empty_question_label_removed(pm):
    pm("init")
    append("open_questions.md", "No open questions.")
    pm("add", "Q", "--text", "What? Recommendation — ask.")
    assert "No open questions." not in Path("open_questions.md").read_text()
    pm("finish")


def test_link_repair_and_code_example(pm):
    pm("init")
    pm("add", "R", "--text", "User request.")
    append("roadmap.md", "See R1. Example `R1`.")
    assert "cross-file IDs" in str(pm("check", ok=False))
    pm("finish")
    assert "See [R1](requirements.md#r1). Example `R1`." in Path("roadmap.md").read_text()
    assert pm("finish")["changed"] == []


def test_knowledge_source_pointer_and_boundaries(pm):
    pm("init")
    Path("knowledge").mkdir()
    note = Path("knowledge/check.md")
    note.write_text("After testing, 590 matched.")
    pm("finish")
    Path("observations.json").write_text('{"count":590}')
    Path("expect.json").write_text(
        json.dumps(
            {
                "checks": [
                    {
                        "target": "knowledge/*",
                        "source": "observations.json",
                        "pointer": "/count",
                        "contains": "{value}",
                    }
                ]
            }
        )
    )
    assert pm("reconcile", "--expect", "expect.json")["evidence_checks"] == 1
    for x in ["1590", "5900", "590.1", "-590", "1,590"]:
        note.write_text(
            note.read_text().split("After testing,")[0] + f"After testing, {x} matched."
        )
        pm("reconcile", "--expect", "expect.json", ok=False)


def test_duplicate_content_and_false_approval(pm):
    pm("init")
    pm("add", "R", "--text", "Ship red.")
    pm("add", "D", "--text", "Ship red.")
    assert "single authoritative" in str(pm("finish", ok=False))
    pm("add", "Q", "--text", "Should the app autosave? Recommendation — yes.")
    append("roadmap.md", "1. High — Build [autosave](open_questions.md#q1).")
    assert "cannot authorize" in str(pm("reconcile", ok=False))


def test_respect_real_filename_case_and_missing_core(pm, tmp_path):
    pm("init")
    Path("roadmap.md").unlink()
    before = snapshot(tmp_path)
    pm("start", ok=False)
    assert snapshot(tmp_path) == before


def test_bad_ledger(pm, tmp_path):
    pm("init")
    Path(".project-memory/state.json").write_text('{"version":1,"high":{},"active":[]}')
    before = snapshot(tmp_path)
    pm("start", ok=False)
    assert snapshot(tmp_path) == before


def test_preserve_next_task_across_turns(pm, tmp_path):
    pm("init")
    append("roadmap.md", "1. **High** — Test Reset in the browser.")
    pm("finish")
    road = Path("roadmap.md")
    previous = road.read_text()
    road.write_text(
        previous.replace("1. **High**", "1. **High** — Verify preferences.\n2. **High**")
    )
    before = snapshot(tmp_path)
    for cmd in ["check", "start", "finish", "init", "reconcile"]:
        assert "First roadmap priority changed" in str(pm(cmd, ok=False))
        assert snapshot(tmp_path) == before
    pm("finish", "--accept-next")
    pm("reconcile")
    Path("criteria.json").write_text('{"checks":[{"target":"roadmap:first","contains":"Reset"}]}')
    pm("reconcile", "--expect", "criteria.json", ok=False)
    road.write_text(previous)
    pm("finish", "--accept-next", "--expect", "criteria.json")
    pm("check")


def test_packaged_smoke(tmp_path):
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, str(root / "scripts/build.py")], check=True)

    def call(*args, expected=0):
        out = subprocess.run(
            [sys.executable, "-I", "-S", str(root / "dist/project-memory"), *args, "--json"],
            capture_output=True,
            check=False,
            text=True,
        )
        assert out.returncode == expected, out
        assert json.loads(out.stdout)["ok"] == (expected == 0)

    with pytest.MonkeyPatch.context() as change:
        change.chdir(tmp_path)
        call("check", expected=1)
        call("init", "--instructions")
        call("add", "R", "--text", "Fresh visits.")
        call("reconcile")
        append("roadmap.md", "[Link](gone.md)")
        call("reconcile", expected=1)
        call("finish", expected=1)


def test_observation_directly_conflicts_with_requirement(pm):
    pm("init")
    pm("add", "R", "--text", "Keep the control direction unchanged.")
    p = Path("observed.json")
    spec = {
        "checks": [
            {"target": "R1", "source": "observed.json", "pointer": "/direction", "equals": "desc"}
        ]
    }
    Path(".project-memory/expect.json").write_text(json.dumps(spec))
    p.write_text('{"direction":"asc"}')
    assert "R1 disagrees" in str(pm("reconcile", ok=False))
    p.write_text('{"direction":"desc"}')
    assert pm("finish")["evidence_checks"] == 1
    p.write_text('{"direction":"desc","direction":"desc"}')
    pm("reconcile", ok=False)
