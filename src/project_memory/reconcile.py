"""Semantic guardrails and optional independently supplied acceptance criteria."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .document import ID, Problem

RULES = ".project-memory/expect.json"


def unique(items):
    result = {}
    for k, v in items:
        if k in result:
            raise Problem(f"Duplicate JSON key {k}")
        result[k] = v
    return result


def decode(text):
    return json.loads(text, object_pairs_hook=unique)


def lookup(data, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise Problem("Use a JSON Pointer starting with /")
    for step in pointer[1:].split("/"):
        step = step.replace("~1", "/").replace("~0", "~")
        if isinstance(data, list):
            if not step.isdecimal():
                raise Problem("Invalid array index in evidence")
            data = data[int(step)]
        elif isinstance(data, dict):
            data = data[step]
        else:
            raise Problem(f"Missing evidence at {pointer}")
    if not isinstance(data, (str, int, float, bool)) or data == "":
        raise Problem("Expected a scalar measurement")
    return str(data) if isinstance(data, str) else json.dumps(data, allow_nan=False)


def contains(text, phrase):
    """Don't count partial numbers, e.g. 590 in 1590 or 590.5."""
    needle = " ".join(phrase.split())
    expr = re.escape(needle)
    if needle[0].isdigit():
        expr = r"(?<![\w.+-])(?<!\d,)" + expr
    if needle[-1].isdigit():
        expr += r"(?!\w|[.,]\d)"
    return bool(re.search(expr, " ".join(text.split())))


def assertions(bundle, path=None):
    """Literal evidence checks. Never execute a project script or fetch a remote source."""
    s = bundle.store
    if path is None and not s.file(RULES).exists():
        return
    rules = decode(Path(path).read_text() if path else s.obtain(RULES))
    if (
        not isinstance(rules, dict)
        or set(rules) != {"checks"}
        or not isinstance(rules["checks"], list)
        or not rules["checks"]
    ):
        raise Problem("Expected a nonempty checks array")
    for i, rule in enumerate(rules["checks"], 1):
        if not isinstance(rule, dict) or any(
            not isinstance(v, str) or not v.strip() for v in rule.values()
        ):
            raise Problem(f"Check {i} must contain nonempty string fields")
        bundle.evidence_checks += 1
        if set(rule) == {"absent"}:
            if not ID.fullmatch(rule["absent"]):
                raise Problem(f"Invalid absent ID in check {i}")
            if rule["absent"] in bundle.entries:
                yield f"check {i}: {rule['absent']} should have been removed"
            continue
        target = rule.get("target", "")
        if (
            not target
            or set(rule) - {"target", "contains", "excludes", "source", "pointer", "equals"}
            or not ({"contains", "excludes", "equals"} & set(rule))
        ):
            raise Problem(f"Invalid check {i}")
        if target in bundle.entries:
            text = bundle.entries[target][1].text
        elif target == "roadmap:first":
            text = next_action(bundle.documents[bundle.paths["roadmap"]])
            if not text:
                yield f"check {i}: missing first priority"
                continue
        elif target == "knowledge/*":
            notes = [d.body for d in bundle.documents.values() if d.role == "note"]
            if not notes:
                yield f"check {i}: missing knowledge note"
                continue
            text = "\n".join(notes)
        elif target in bundle.documents:
            text = bundle.documents[target].body
        else:
            yield f"check {i}: missing {target}"
            continue
        required = rule.get("contains", "")
        if "equals" in rule or "source" in rule or "pointer" in rule or "{value}" in required:
            if not {"source", "pointer"} <= set(rule) or (
                required.count("{value}") != 1 and "equals" not in rule
            ):
                raise Problem(f"Check {i} needs source, pointer and a single {{value}}")
            try:
                s.file(rule["source"], strict=True)
                value = lookup(decode(s.obtain(rule["source"])), rule["pointer"])
            except (KeyError, IndexError, OSError, ValueError) as exc:
                yield f"check {i}: unavailable evidence in {rule['source']}: {exc}"
                continue
            if "equals" in rule and rule["equals"] != value:
                yield f"check {i}: {target} disagrees with {rule['source']} at {rule['pointer']}"
            required = required.replace("{value}", value)
        if required and not contains(text, required):
            yield f"check {i}: {target} missing required wording or measurement"
        if "excludes" in rule and contains(text, rule["excludes"]):
            yield f"check {i}: {target} contradicts an exclusion"


def next_action(road):
    """Extract the first prioritized task, independent of list numbering and link paths."""
    protected = road.protected()
    for n, line in enumerate(road.body.splitlines()):
        if n in protected:
            continue
        clean = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", line).replace("*", "")
        clean = re.sub(r"^\s*(?:[-+]|\d+[.)])?\s*(?:\[[ xX]\]\s*)?", "", clean)
        if re.match(r"(?i)^(?:next\s+)?\[?(?:high|medium|low)\b", clean) or (
            re.match(r"^\s*(?:[-+*]|\d+[.)])\s+", line)
            and re.search(r"(?i)\b(high|medium|low)\b", clean)
        ):
            return " ".join(clean.split())
    return ""


def next_fingerprint(road):
    text = next_action(road)
    return hashlib.sha256(text.casefold().encode()).hexdigest() if text else ""


def consistency(bundle):
    seen = {}
    for ident, (doc, entry) in bundle.entries.items():
        content = " ".join(entry.text.casefold().split())
        if content and content in seen:
            yield f"{ident}: repeats {seen[content]}. Keep a single authoritative entry."
        seen[content] = ident
        if not ident.startswith("Q"):
            continue
        txt = entry.text.replace("*", "")
        if re.search(
            r"(?im)^\s*(?:[-+]\s+)?(?:status\s*[:—-]\s*)?(?:resolved|closed|answered|decided)\b",
            txt,
        ):
            yield f"{ident}: remove the answered question and link its outcome"
        elif not re.search(
            r"\b(recommend\w*|suggest\w*|propos\w*|prefer\w*)\b", txt, re.IGNORECASE
        ):
            yield f"{ident}: include an explicit recommendation"
    road = bundle.documents[bundle.paths["roadmap"]]
    if any(i.startswith("Q") for i in bundle.entries):
        questions = bundle.documents[bundle.paths["open_questions"]]
        if re.search(
            r"(?im)^(?:none(?: currently| outstanding)?|no (?:open|outstanding) questions)\.?\s*$",
            questions.body,
        ):
            yield "Remove the empty-state message from the open questions file."
    protected = road.protected()
    for n, line in enumerate(road.body.splitlines(), 1):
        if n - 1 in protected:
            continue
        clean = re.sub(r"\[([^]]*)\]\([^)]+\)", r"\1", line).replace("*", "")
        work = re.sub(
            r"^\s*(?:[-+]|\d+[.)])?\s*(?:\[?(?:high|medium|low)(?: priority)?\]?\s*[:.—–-]?)?\s*",
            "",
            clean,
            flags=re.IGNORECASE,
        )
        if re.search(r"\bQ\d+\b", line, re.IGNORECASE) and re.search(
            r"^(?:implement|add|ship|deploy|build|enable|release|launch|publish|deliver|roll out|approved|completed?)\b",
            work,
            re.IGNORECASE,
        ):
            yield f"{road.path}:{n}: an open question cannot authorize work. Schedule a decision or resolve it first."
        if re.match(r"^\s*(?:[-+]|\d+[.)])\s+", clean) and not re.search(
            r"\b(high|medium|low)\b", clean, re.IGNORECASE
        ):
            yield f"{road.path}:{n}: give this roadmap item a priority"
        if re.match(
            r"^(?:verified|tested|deployed|released|passed|implemented)\b", work, re.IGNORECASE
        ) and not re.search(r"\[[^]]+\]\([^)]+\)", line):
            yield f"{road.path}:{n}: link the evidence for a completed claim"
