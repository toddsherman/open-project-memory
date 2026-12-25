"""Replay the deterministic part of the public handoff evaluation on local Git objects."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import tarfile
from contextlib import chdir, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from project_memory.cli import main

MANIFEST = Path(__file__).resolve().parents[1] / "knowledge/public-projects.json"


def snapshot(repo, commit, destination):
    """Read one pinned commit. Never check out, import or run the public project."""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Expected a full commit ID")
    data = subprocess.check_output(["git", "-C", str(repo), "archive", "--format=tar", commit])
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for item in archive:
            if item.isdir():
                continue
            if not item.isfile() or Path(item.name).is_absolute() or ".." in Path(item.name).parts:
                raise ValueError(f"Unexpected archive member {item.name}")
            path = destination / item.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(item).read())


def files():
    return {
        str(p): hashlib.sha256(p.read_bytes()).digest() for p in Path(".").rglob("*") if p.is_file()
    }


def cli(*args, error=None):
    with redirect_stdout(io.StringIO()) as out:
        status = main([*args, "--json"])
    result = json.loads(out.getvalue())
    if error is None:
        assert status == 0, (args, result)
    else:
        assert status == 1 and error in str(result["errors"]), (args, error, result)
    return result


def exercise(record):
    readme = Path("README.md").read_bytes()
    counts = {
        "bytes": len(readme),
        "headings": len(re.findall(rb"^##[ \t]+", readme, re.MULTILINE)),
    }
    assert all(counts[k] == record[k] for k in counts)
    before = files()
    agents = Path("AGENTS.md")
    instructions = agents.read_text() if agents.exists() else ""
    core = {
        p: p.read_text()
        for p in Path(".").glob("*.md")
        if p.stem.lower() in ("requirements", "decisions", "open_questions", "roadmap")
    }
    cli("init", "--instructions", "--dry-run")
    assert before == files()
    cli("init", "--instructions")
    assert not cli("init", "--instructions")["changed"]
    assert instructions.rstrip() in agents.read_text()
    for p, original in core.items():
        # Strip only the known ID formatting and generated links.
        updated = re.sub(r"\[([RDQ]\d+)\]\([^)]+\)", r"\1", p.read_text())
        for line in original.splitlines():
            if m := re.match(r"^- \*\*([RDQ]\d+)\*\* (.+)$", line):
                assert f"## {m[1]}\n\n{m[2]}" in updated, (p, line)
            else:
                assert line in updated, (p, line)
    cli("reconcile")
    road = next(p for p in Path(".").glob("*.md") if p.stem.lower() == "roadmap")
    ledger = Path(".project-memory/state.json")
    prior = json.loads(ledger.read_text())["next"]
    req = cli("add", "R", "--text", "Prepare an offline quick guide.")["id"]
    cli("add", "D", "--text", f"AI chose Markdown for {req} over PDF for readable diffs.")
    old = cli("add", "Q", "--text", "Glossary? Recommendation — include it.")["id"]
    note = Path("knowledge/guide-check.md")
    note.parent.mkdir(exist_ok=True)
    note.write_text(
        f"# Guide check\n\nREADME size was {counts['bytes']} bytes. "
        f"Counted {counts['headings']} headings. See {old}.\n"
    )
    road.write_text(
        road.read_text().rstrip() + f"\n\n## Guide\n\n1. High — Review wording for {req}.\n"
    )
    cli("finish")
    if prior:
        assert json.loads(ledger.read_text())["next"] == prior
    answer = cli("add", "R", "--text", f"Include a glossary in {req}.")["id"]
    cli("resolve", old, "--to", answer)
    assert f"requirements.md#{answer.lower()}" in note.read_text()
    new = cli("add", "Q", "--text", "Add examples? Recommendation — wait for review.")["id"]
    assert int(new[1:]) > int(old[1:])
    Path("counts.json").write_text(json.dumps(counts))
    checks = [
        {
            "target": str(note),
            "contains": "{value} " + k,
            "source": "counts.json",
            "pointer": "/" + k,
        }
        for k in counts
    ]
    Path(".project-memory/expect.json").write_text(json.dumps({"checks": checks}))
    cli("finish")
    assert cli("reconcile")["evidence_checks"] == 2
    assert not cli("finish")["changed"]
    questions = Path("open_questions.md")
    text = questions.read_text()
    roadmap = road.read_text()
    faults = [
        (note, note.read_text().replace(f"{counts['bytes']} bytes", "0 bytes"), "measurement"),
        (
            note,
            note.read_text().replace(f"{counts['headings']} headings", "0 headings"),
            "measurement",
        ),
        (note, note.read_text() + "\n[Missing](missing-file.md)\n", "Missing"),
        (road, "1. High — Jump the queue.\n\n" + roadmap, "First roadmap priority changed"),
        (road, roadmap + f"2. Low — Implement examples per {new}.\n", "cannot authorize"),
        (road, roadmap + "2. Low — Verified everything.\n", "link the evidence"),
        (questions, text.replace("Recommendation — wait for review.", ""), "recommendation"),
        (questions, text.replace(f"## {new}\n", f"## {old}\n"), "retired ID"),
    ]
    for path, broken, message in faults:
        original = path.read_bytes()
        path.write_text(broken)
        state = files()
        cli("finish", error=message)
        assert files() == state
        path.write_bytes(original)
        cli("reconcile")
    after = files()
    for name, digest in before.items():
        if name != "AGENTS.md" and Path(name) not in core:
            assert after[name] == digest, name
    return len(faults)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clones", type=Path, help="Directory containing the ten public clones")
    args = parser.parse_args()
    for name, record in json.loads(MANIFEST.read_text())["projects"].items():
        with TemporaryDirectory() as folder:
            snapshot(args.clones / name, record["commit"], Path(folder))
            with chdir(folder):
                count = exercise(record)
            print(f"{name} {record['commit'][:8]} passed, {count} faults detected", flush=True)
