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

REPORTS = Path(__file__).resolve().parents[1] / "knowledge"
MANIFESTS = {"original": "public-projects.json", "external": "external-projects.json"}


def original_sources(clones, projects):
    """Match local copies to numbered cases without publishing their repository names."""
    wanted = {row["snapshot_sha256"]: case for case, row in projects.items()}
    sources = {}
    for repo in clones.iterdir():
        if repo.is_symlink() or not (repo / ".git").exists():
            continue
        commits = subprocess.check_output(["git", "-C", str(repo), "rev-list", "--all"])
        for commit in commits.splitlines():
            case = wanted.get(hashlib.sha256(commit).hexdigest())
            if case:
                sources[case] = (repo, commit.decode("ascii"))
    if missing := projects.keys() - sources.keys():
        raise ValueError(
            f"Missing local snapshots for {', '.join(sorted(missing))}. "
            "For the public GitHub replay use --suite external."
        )
    return sources


def snapshot(repo, commit, destination, excluded_links=()):
    """Read one pinned commit. Never check out, import or run the public project."""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Expected a full commit ID")
    data = subprocess.check_output(["git", "-C", str(repo), "archive", "--format=tar", commit])
    skipped = set()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for item in archive:
            if item.isdir():
                continue
            if Path(item.name).is_absolute() or ".." in Path(item.name).parts:
                raise ValueError(f"Unexpected archive member {item.name}")
            # Omit only pinned, unrelated symlinks. Never extract or follow them.
            if item.issym() and item.name in excluded_links:
                skipped.add(item.name)
                continue
            if not item.isfile():
                raise ValueError(f"Unexpected archive member {item.name}")
            path = destination / item.name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(item).read())
    if skipped != set(excluded_links):
        raise ValueError("Pinned symlinks differ from the manifest")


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


def check_answer(answer, counts, *, withheld):
    """Validate the two measured values in a reader reply, independent of exit status."""
    if not isinstance(answer, dict) or not answer:
        raise ValueError("Missing reader response")
    for key in ("bytes", "headings"):
        value = answer.get(key)
        if type(value) not in (int, str):
            raise ValueError(f"Missing or invalid answer for {key}")
        expected = "unknown" if withheld else str(counts[key])
        if str(value).strip().casefold() != expected:
            raise ValueError(f"Wrong answer for {key}, expected {expected}")


def exercise(record):
    name = record.get("readme", "README.md")
    assert name in {p.name for p in Path(".").iterdir()}, f"Expected exact filename {name}"
    readme = Path(name).read_bytes()
    counts = {
        "bytes": len(readme),
        "headings": len(re.findall(rb"^##[ \t]+", readme, re.MULTILINE)),
    }
    assert all(counts[k] == record[k] for k in counts)
    if "answers" in record:
        check_answer(record["answers"]["full"], counts, withheld=False)
        check_answer(record["answers"]["blind"], counts, withheld=True)
    before = files()
    agents = Path("AGENTS.md")
    instructions = agents.read_text() if agents.exists() else ""
    core = {
        p: p.read_text()
        for p in Path(".").glob("*.md")
        if p.stem.lower() in ("requirements", "decisions", "open_questions", "roadmap")
    }
    preview = cli("init", "--instructions", "--dry-run")
    assert before == files()
    assert preview["changed"] == cli("init", "--instructions")["changed"]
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
    # A CLI or an agent can exit successfully without completing the requested task.
    # Check the intended outcome separately, with the expectation outside the workspace.
    request = "Prepare an offline quick guide."
    if "guide" in record:
        request = f"Prepare an offline quick guide titled {record['guide']}."
        expected = "R" + str(json.loads(ledger.read_text())["high"]["R"] + 1)
        with TemporaryDirectory() as spec:
            check = Path(spec) / "request.json"
            check.write_text(json.dumps({"checks": [{"target": expected, "contains": request}]}))
            cli("reconcile", "--expect", str(check), error=f"missing {expected}")
            req = cli("add", "R", "--text", request)["id"]
            cli("reconcile", "--expect", str(check))
    else:
        req = cli("add", "R", "--text", request)["id"]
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
        (
            note,
            note.read_text().replace(f"{counts['bytes']} bytes", f"{counts['bytes'] + 1} bytes"),
            "measurement",
        ),
        (
            note,
            note.read_text().replace(
                f"{counts['headings']} headings", f"{counts['headings'] + 1} headings"
            ),
            "measurement",
        ),
        (note, note.read_text() + "\n[Missing](missing-file.md)\n", "Missing"),
        (road, "1. High — Jump the queue.\n\n" + roadmap, "First roadmap priority changed"),
        (road, roadmap + f"2. Low — Implement examples per {new}.\n", "cannot authorize"),
        (road, roadmap + "2. Low — Verified everything.\n", "link the evidence"),
        (questions, text.replace("Recommendation — wait for review.", ""), "recommendation"),
        (questions, text.replace(f"## {new}\n", f"## {old}\n"), "retired ID"),
    ]
    if "guide" in record:
        # The old ID can survive in prose even when the new ID is valid.
        stale = f"({old} was answered in {answer}.)"
        faults.append(
            (questions, text.replace(f"## {new}", f"{stale}\n\n## {new}"), "retired question")
        )
    for path, broken, message in faults:
        original = path.read_bytes()
        assert broken != path.read_text(), f"Fault failed to change {path}"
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
    return len(faults) + int("guide" in record)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clones", type=Path, help="Parent directory of the ten local repositories")
    parser.add_argument("--suite", choices=MANIFESTS, default="original")
    args = parser.parse_args()
    manifest = REPORTS / MANIFESTS[args.suite]
    projects = json.loads(manifest.read_text())["projects"]
    if len(projects) != 10:
        raise ValueError("Expected ten pinned projects")
    originals = original_sources(args.clones, projects) if args.suite == "original" else {}
    for name, record in projects.items():
        if args.suite == "external" and not (record.get("guide") and record.get("answers")):
            raise ValueError(f"Missing handoff scenario or reader results for {name}")
        if args.suite == "original":
            repo, commit = originals[name]
            label = name
        else:
            repo, commit = args.clones / name, record["commit"]
            label = f"{name} {commit[:8]}"
        with TemporaryDirectory() as folder:
            snapshot(repo, commit, Path(folder), record.get("excluded_links", []))
            with chdir(folder):
                count = exercise(record)
            print(f"{label} passed, {count} faults detected", flush=True)
