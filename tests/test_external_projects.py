"""Small offline checks for edge cases found on third-party source trees."""

import io
import json
import runpy
import tarfile
from collections import Counter
from pathlib import Path

import pytest

RUNNER = runpy.run_path(str(Path(__file__).parents[1] / "scripts/check_public.py"))


def test_zero_and_readme_spelling(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    readme = Path("Readme.md")
    readme.write_bytes(b"Project\n=======\n\nNo hash headings\n")
    Path("ROADMAP.md").write_text("# Roadmap\n[Plan](https://example.org/)\n")
    Path("AGENTS.md").write_text("Keep this guidance.\n")
    record = {
        "bytes": readme.stat().st_size,
        "headings": 0,
        "guide": "Offline reference",
        "readme": "Readme.md",
    }
    with pytest.raises(AssertionError, match="exact filename"):
        RUNNER["exercise"]({**record, "readme": "README.md"})
    assert RUNNER["exercise"](record) == 10
    assert readme.read_bytes().endswith(b"No hash headings\n")


def test_only_declared_links_are_omitted(tmp_path, monkeypatch):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as tar:
        link = tarfile.TarInfo("docs/manual.yml")
        link.type = tarfile.SYMTYPE
        link.linkname = "v1/manual.yml"
        tar.addfile(link)
    monkeypatch.setattr("subprocess.check_output", lambda *a, **k: data.getvalue())
    extract = RUNNER["snapshot"]
    with pytest.raises(ValueError, match="Unexpected archive"):
        extract(tmp_path, "a" * 40, tmp_path)
    extract(tmp_path, "a" * 40, tmp_path, ["docs/manual.yml"])
    assert not list(tmp_path.iterdir())
    with pytest.raises(ValueError, match="differ"):
        extract(tmp_path, "a" * 40, tmp_path, ["docs/manual.yml", "extra"])


def test_missing_output_cannot_pass_as_a_measured_zero(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = RUNNER["cli"]
    cli("init")
    Path("result.json").write_text('{"observed":0}')
    Path("guard.json").write_text(
        '{"checks":[{"target":"knowledge/*","source":"result.json",'
        '"pointer":"/observed","contains":"{value} headings"}]}'
    )
    cli("reconcile", "--expect", "guard.json", error="missing knowledge note")
    Path("knowledge").mkdir()
    note = Path("knowledge/check.md")
    note.write_text("# Scan\n\n10 headings\n")
    cli("finish", "--expect", "guard.json", error="measurement")
    note.write_text("# Scan\n\n0 headings\n")
    cli("finish", "--expect", "guard.json")
    Path("result.json").unlink()
    cli("reconcile", "--expect", "guard.json", error="unavailable evidence")


@pytest.mark.parametrize("response", [None, "", {}, {"status": "SUCCESS", "response": ""}])
def test_empty_responses_fail_even_when_agent_says_success(response):
    with pytest.raises(ValueError):
        RUNNER["check_answer"](response, {"bytes": 101, "headings": 0}, withheld=True)


def test_zero_is_distinct_from_unknown():
    check_answer = RUNNER["check_answer"]
    observed = {"bytes": 101, "headings": 0}
    unknown = {"bytes": "unknown", "headings": "unknown"}
    check_answer({"bytes": "101", "headings": "0"}, observed, withheld=False)
    check_answer(unknown, observed, withheld=True)
    for withheld, answer in [(True, observed), (False, unknown)]:
        with pytest.raises(ValueError, match="Wrong answer"):
            check_answer(answer, observed, withheld=withheld)
    with pytest.raises(ValueError, match="invalid answer"):
        check_answer({"bytes": 101, "headings": False}, observed, withheld=False)


@pytest.mark.parametrize("another_question", [False, True])
def test_retired_question_in_free_text(tmp_path, monkeypatch, another_question):
    monkeypatch.chdir(tmp_path)
    cli = RUNNER["cli"]
    cli("init")
    cli("add", "Q", "--text", "Glossary? Recommendation — include it.")
    cli("add", "R", "--text", "Include a glossary.")
    cli("resolve", "Q1", "--to", "R1")
    if another_question:
        cli("add", "Q", "--text", "Diagrams? Recommendation — defer.")
    questions = Path("open_questions.md")
    clean = questions.read_text()
    old = "(Q1 was answered and is now [R1](requirements.md#r1).)"
    prefix = "" if another_question else "No open questions. "
    stale = clean.replace("# Open questions\n", f"# Open questions\n\n{prefix}{old}\n")
    questions.write_text(stale)
    for command in ("reconcile", "finish"):
        cli(command, error="retired question Q1")
        assert questions.read_text() == stale
    questions.write_text(
        clean
        + "\nExample `Q1`. [Sample](https://example.com/Q1). Dates include Q1 2026 and FY2027 Q1.\n"
    )
    cli("finish")
    cli("reconcile")
    assert cli("add", "Q", "--text", "Index? Recommendation — yes.")["id"] == (
        "Q3" if another_question else "Q2"
    )


def test_update_stock_instructions_only(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cli = RUNNER["cli"]
    cli("init")
    fixture = Path(__file__).parent / "fixtures" / "workflow-v0.1.1.txt"
    path = Path("AGENTS.md")
    before = "## Local\nKeep this line.\n\n"
    after = "\n## More\nLeave this too.\n"
    old = before + fixture.read_text() + after
    path.write_text(old)
    cli("start")
    assert path.read_text() == old
    assert cli("init", "--instructions", "--dry-run")["changed"] == ["AGENTS.md"]
    assert path.read_text() == old
    assert cli("init", "--instructions")["changed"] == ["AGENTS.md"]
    root = Path(__file__).parents[1]
    workflow = (root / "src/project_memory/workflow.md").read_text()
    assert (root / "AGENTS.md").read_text().endswith(workflow)
    assert "Leave no history" in workflow
    assert path.read_text() == before + workflow + after
    assert cli("init", "--instructions")["changed"] == []
    custom = old.replace("Preserve user intent", "Our own rules. Preserve user intent")
    for text, error in [
        (custom, "differs"),
        (custom + workflow, "Ambiguous"),
        (before + "<!-- project-memory:end -->", "Ambiguous"),
    ]:
        path.write_text(text)
        cli("init", "--instructions", error=error)
        assert path.read_text() == text


def test_published_session_totals_and_answers():
    data = json.loads((RUNNER["REPORTS"] / "external-projects.json").read_text())
    rows = data["projects"]
    assert len(rows) == len({name.split("/")[0] for name in rows}) == 10
    roles = {agent: Counter() for agent in data["agents"]}
    counts = Counter()
    for row in rows.values():
        assert row["stars"] >= data["minimum_stars"]
        assert set(row["roles"]) == {"one", "two", "three", "full", "blind"}
        assert {row["roles"][s] for s in ("one", "two", "three")} == roles.keys()
        assert row["roles"]["full"] != row["roles"]["blind"]
        for stage, agent in row["roles"].items():
            counts["accepted"] += 1
            if stage in ("full", "blind"):
                roles[agent][stage] += 1
                RUNNER["check_answer"](row["answers"][stage], row, withheld=stage == "blind")
                counts["unknown" if stage == "blind" else "measured"] += 2
            else:
                roles[agent]["writers"] += 1
                counts["writers"] += 1
        for key in ("blocked", "replaced"):
            assert set(row[key]) <= row["roles"].keys()
            counts[key] += len(row[key])
    assert roles == data["accepted_roles"]
    counts["attempts"] = counts["accepted"] + counts["blocked"] + counts["replaced"]
    counts["faults"] = 10 * len(rows)
    assert counts == data["summary"]
