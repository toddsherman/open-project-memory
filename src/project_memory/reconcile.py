"""Semantic guardrails and optional independently supplied acceptance criteria."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .document import ID, LAST, Problem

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


# Some existing projects organize tasks under headings instead of repeating a label.
# Preserve the author's wording and order. These are groups, not inferred approvals.
GROUP = re.compile(
    r"^(high|medium|low|now|next|later)(?: priority)?(?:\s*[:—–-].*)?$", re.IGNORECASE
)
INACTIVE = re.compile(
    r"^(?:not planned|out of scope|done|completed|shipped|what works(?: now)?|"
    r"current (?:state|status)|history)(?:\s*[:—–-].*)?$",
    re.IGNORECASE,
)
LABEL = re.compile(r"^(?:next\s+)?\[?(?:high|medium|low)\b", re.IGNORECASE)
SUFFIX = re.compile(r"(?:\bpriority\s*[:—–-]?\s*|[([])(?:high|medium|low)\b", re.IGNORECASE)
BULLET = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+")


def roadmap_lines(road):
    """Yield (line number, raw line, cleaned task, priority, needs priority).

    Only the first list level introduces tasks. Track heading scope, including
    subsections, without treating examples, checked items or exclusions as work.
    """
    tokens = road.tokens()
    headings = {}
    items = set()
    for i, t in enumerate(tokens):
        if t.type == "heading_open" and t.level == 0:
            title = tokens[i + 1].content.strip().strip("*")
            headings[t.map[0]] = (int(t.tag[1]), title)
        elif t.type == "list_item_open" and t.level == 1:
            items.add(t.map[0])
    # A lone “Next” heading often just introduces an unprioritized list.
    timeline = any(
        GROUP.fullmatch(title) and title.lower().startswith(("now", "later"))
        for _, title in headings.values()
    )
    protected = road.protected()
    scope = {}
    for n, line in enumerate(road.body.splitlines()):
        if n in headings:
            level, title = headings[n]
            scope = {k: v for k, v in scope.items() if k < level}
            if INACTIVE.fullmatch(title):
                scope[level] = None
            elif (match := GROUP.fullmatch(title)) and (timeline or match[1].lower() != "next"):
                scope[level] = match[1]
            continue
        if n in protected or not line.strip():
            continue
        group = scope[max(scope)] if scope else ""
        raw = BULLET.sub("", line, count=1).strip()
        if re.match(r"^\[[xX]\]\s", raw):
            continue
        raw = re.sub(r"^\[ \]\s+", "", raw)
        clean = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", raw).replace("*", "")
        clean = " ".join(clean.split())
        if None in scope.values():
            # Keep checking evidence for past claims even outside the task list.
            if re.match(
                r"^(verified|tested|deployed|released|passed|implemented)\b", clean, re.IGNORECASE
            ):
                yield n + 1, line, clean, "", False
            continue
        priority = ""
        if LABEL.match(clean) or (n in items and SUFFIX.search(clean)):
            priority = clean
        elif n in items and group:
            priority = f"{group} — {clean}"
        yield n + 1, line, clean, priority, n in items and not priority


def next_action(road):
    """Use the same interpretation of task order for checks and stored priorities."""
    return next((priority for _, _, _, priority, _ in roadmap_lines(road) if priority), "")


def has_recommendation(text):
    """Accept a labeled recommendation or a concrete imperative after a question."""
    _, mark, advice = text.rpartition("?")
    # A question like “Which would you recommend?” supplies no advice.
    if re.search(
        r"\b(?:recommend\w*|suggest\w*|propos\w*|prefer\w*)\b\s*[:.—–-]?\s*\w",
        advice,
        re.IGNORECASE,
    ) and not re.search(r"\bno recommendation\b", advice, re.IGNORECASE):
        return True
    if not mark:
        return False
    advice = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", advice).strip()
    return bool(
        re.match(
            r"^(?:For [RDQ]\d+,\s+)?(?:compare|start with|validate|check|confirm|"
            r"defer|wait for|use|keep|test|verify|try)\s+\S",
            advice,
            re.IGNORECASE,
        )
    )


def next_fingerprint(road):
    text = next_action(road)
    return hashlib.sha256(text.casefold().encode()).hexdigest() if text else ""


QUESTION_TOKEN = re.compile(r"(?<![\w/.-])Q[1-9][0-9]{0,11}(?![\w/-]|\.\w)")
QUARTER = re.compile(
    r"\b(?:Q[1-4]\s+(?:FY\s*)?[12]\d{3}|(?:FY\s*)?[12]\d{3}\s+Q[1-4])\b", re.IGNORECASE
)


def retired_questions(doc, entries):
    """Find stale IDs in visible prose, including notes outside an ID heading."""
    last = int(doc.meta.get(LAST, "Q0")[1:])
    for token in doc.tokens():
        if token.type != "inline":
            continue
        for child in token.children or ():
            if child.type != "text":
                continue
            # Skip code samples, link destinations and filename-like tokens.
            for q in QUESTION_TOKEN.findall(QUARTER.sub(" ", child.content)):
                if q not in entries and int(q[1:]) <= last:
                    yield q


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
        elif not has_recommendation(txt):
            yield f"{ident}: include an explicit recommendation"
    road = bundle.documents[bundle.paths["roadmap"]]
    questions = bundle.documents[bundle.paths["open_questions"]]
    for ident in sorted(set(retired_questions(questions, bundle.entries))):
        yield (
            f"{questions.path}: retired question {ident} remains in the text. "
            "Remove the historical note. Keep the answer in requirements or decisions."
        )
    if any(i.startswith("Q") for i in bundle.entries) and re.search(
        r"(?im)^(?:none(?: currently| outstanding)?|no (?:open|outstanding) questions)\.?\s*$",
        questions.body,
    ):
        yield "Remove the empty-state message from the open questions file."
    for n, line, clean, _, needs_priority in roadmap_lines(road):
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
        if needs_priority:
            yield f"{road.path}:{n}: give this roadmap item a priority"
        if re.match(
            r"^(?:verified|tested|deployed|released|passed|implemented)\b", work, re.IGNORECASE
        ) and not re.search(r"\[[^]]+\]\([^)]+\)", line):
            yield f"{road.path}:{n}: link the evidence for a completed claim"
