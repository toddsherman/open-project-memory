"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ruamel.yaml.error import YAMLError

from .bundle import Bundle
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="project-memory", description="Maintain a per-project OKF handoff"
    )
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.3")
    commands = parser.add_subparsers(dest="cmd", required=True)
    for name, help in {
        "init": "Initialize or migrate existing files in place",
        "start": "Initialize if necessary and refresh structural metadata",
        "check": "Check structure and the ID ledger (read only)",
        "reconcile": "Check structure, content and supplied evidence (read only)",
        "finish": "Refresh and reconcile the snapshot before saving",
        "add": "Allocate an ID for a new requirement, decision or question",
        "resolve": "Retire an answered question and redirect its links",
    }.items():
        c = commands.add_parser(name, help=help)
        if name == "add":
            c.add_argument("letter", choices=list("RDQ"))
            c.add_argument("--text", required=True)
        if name == "resolve":
            c.add_argument("question")
            c.add_argument("--to", required=True)
        c.add_argument("root", nargs="?", default=".")
        c.add_argument("--json", action="store_true")
        if name in ("init", "start"):
            c.add_argument("--title")
            c.add_argument("--description")
            c.add_argument(
                "--instructions",
                action="store_true",
                help="Install or refresh the stock workflow in AGENTS.md",
            )
        if name == "finish":
            c.add_argument(
                "--accept-next",
                action="store_true",
                help="Acknowledge a reviewed change to the first roadmap task",
            )
        if name in ("reconcile", "finish"):
            c.add_argument("--expect", type=Path)
        if name not in ("check", "reconcile"):
            c.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    outcome = {
        "command": args.cmd,
        "changed": [],
        "errors": [],
        "dry_run": getattr(args, "dry_run", False),
    }
    try:
        store = Store(args.root)
        with store.lock():
            migrate = args.cmd in ("init", "start")
            write = args.cmd not in ("check", "reconcile")
            b = Bundle(store, migrate)
            if write and not b.errors:
                b.prepare(getattr(args, "title", None), getattr(args, "description", None))
                if args.cmd == "add":
                    outcome["id"] = b.create_entry(args.letter, args.text)
                if args.cmd == "resolve":
                    b.close(args.question, args.to)
                b.refresh()
            state = b.evaluate(
                fix=write,
                review=args.cmd in ("finish", "reconcile"),
                expect=getattr(args, "expect", None),
                accept_next=getattr(args, "accept_next", False),
            )
            outcome.update(
                documents=len(b.documents),
                links=b.links,
                active=state["active"],
                errors=b.errors,
                evidence_checks=b.evidence_checks,
            )
            if write and not b.errors:
                changes = store.changes(b.edits(state, getattr(args, "instructions", False)))
                if not args.dry_run:
                    store.save(changes)
                outcome["changed"] = list(changes)
    except (OSError, ValueError, YAMLError, RecursionError, OverflowError) as e:
        outcome["errors"] = [str(e)]
    outcome["ok"] = not outcome["errors"]
    if args.json:
        print(json.dumps(outcome, ensure_ascii=False))
    elif not outcome["ok"]:
        for message in outcome["errors"]:
            print(f"ERROR  {message}", file=sys.stderr)
    else:
        if "id" in outcome:
            print(outcome["id"])
        print(
            f"OK  {args.cmd} | {outcome['documents']} documents | {outcome['links']} links | {len(outcome['active'])} active IDs"
        )
        if args.cmd in ("finish", "reconcile"):
            count = outcome["evidence_checks"]
            print(
                f"{count} supplied checks. Review claims against their sources."
                if count
                else "No external checks supplied. Review claims against their sources."
            )
        if outcome["changed"]:
            print(
                "Would update" if outcome["dry_run"] else "Updated", ", ".join(outcome["changed"])
            )
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
