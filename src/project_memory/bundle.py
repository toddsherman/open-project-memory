"""Project-local lifecycle. Compute a proposed snapshot before writing any files."""

from __future__ import annotations

import hashlib
import json
import re
from importlib.resources import files

from .document import ID, LAST, LEGACY, PREFIX, ROLES, Document, Problem, rel, resolve, slug
from .reconcile import assertions, consistency, decode, next_fingerprint

STATE = ".project-memory/state.json"
# Only upgrade an intact, previously distributed workflow when --instructions is requested.
WORKFLOW_011 = "b72d199f7df28c2d98fbe1b5d765be16b23794b3827ab47957cfb9f29c319820"


class Bundle:
    def __init__(self, store, initialize=False):
        self.store = store
        self.paths = store.discover()
        self.documents = {}
        self.entries = {}
        self.errors = []
        self.links = 0
        self.evidence_checks = 0
        self.previous = None
        if store.file(STATE).exists():
            self.previous = decode(store.obtain(STATE))
            self.validate_state()
        for role, path in list(self.paths.items()) + [("note", p) for p in store.notes()]:
            present = store.file(path).exists()
            if not present and (not initialize or self.previous):
                self.errors.append(f"Missing {path}. Restore it or initialize the project.")
            text = store.obtain(path)
            if not present and initialize:
                title = ROLES[role][0] if role != "index" else store.root.name
                text = f"# {title}\n"
            try:
                self.documents[path] = Document(path, role, text)
            except ValueError as e:
                raise Problem(f"{path}: {e}") from e

    def validate_state(self):
        s = self.previous
        if (
            not isinstance(s, dict)
            or s.get("version") != 1
            or set(s) - {"next"} != {"version", "active", "high"}
            or not isinstance(s.get("next", ""), str)
            or not re.fullmatch(r"(?:[0-9a-f]{64})?", s.get("next", ""))
        ):
            raise Problem(f"Invalid {STATE}. Restore it from a trusted copy.")
        a = s["active"]
        h = s["high"]
        if (
            not isinstance(h, dict)
            or sorted(h) != ["D", "Q", "R"]
            or not all(type(v) == int and 0 <= v < 10**12 for v in h.values())
            or not isinstance(a, list)
            or not all(isinstance(i, str) and ID.fullmatch(i) and int(i[1:]) <= h[i[0]] for i in a)
            or len(set(a)) != len(a)
        ):
            raise Problem(f"Invalid ID ledger in {STATE}")

    def collect(self):
        self.entries = {}
        for path, d in self.documents.items():
            for e in d.entries():
                if PREFIX.get(d.role) != e.id[0]:
                    self.errors.append(f"{path}: wrong home for {e.id}")
                if e.id in self.entries:
                    self.errors.append(f"{path}: duplicate {e.id}")
                if not e.text:
                    self.errors.append(f"{path}: empty {e.id}")
                self.entries[e.id] = (d, e)

    def next_ids(self, fix):
        high = {}
        for role, letter in PREFIX.items():
            doc = self.documents[self.paths[role]]
            current = doc.meta.get(LAST, letter + "0")
            if not isinstance(current, str) or not re.fullmatch(
                letter + r"(?:0|[1-9]\d{0,11})", current
            ):
                raise Problem(f"{doc.path}: invalid {LAST}")
            prior = self.previous["high"][letter] if self.previous else 0
            issued = max([0] + [int(i[1:]) for i in self.entries if i.startswith(letter)])
            high[letter] = max(prior, int(current[1:]), issued)
            desired = letter + str(high[letter])
            if fix:
                doc.set(LAST, desired)
            elif doc.meta.get(LAST) != desired:
                self.errors.append(f"{doc.path}: expected {LAST} {desired}. Run finish.")
        if self.previous:
            old = set(self.previous["active"])
            for key in self.entries.keys() - old:
                if int(key[1:]) <= self.previous["high"][key[0]]:
                    self.errors.append(
                        f"{key}: retired ID. Use {key[0]}{high[key[0]] + 1} or higher."
                    )
        return {"version": 1, "active": sorted(self.entries), "high": high}

    def create_entry(self, letter, text):
        if not text or not text.strip() or re.search(r"(?m)^#{1,2}\s", text):
            raise Problem("Expected nonempty text without a new section")
        role = next(r for r, l in PREFIX.items() if l == letter)
        file = self.documents[self.paths[role]]
        number = self.next_ids(True)["high"][letter] + 1
        ident = letter + str(number)
        file.body = re.sub(
            r"(?im)^(?:None(?: currently| outstanding)?|No (?:open|outstanding) questions(?: currently)?)\.?[ \t]*$",
            "",
            file.body,
        ).rstrip()
        file.body += f"\n\n## {ident}\n\n{text.strip()}\n"
        self.collect()
        return ident

    def close(self, question, target):
        if not question.startswith("Q") or question not in self.entries:
            raise Problem("Unknown open question")
        if target not in self.entries or target[0] not in ("R", "D"):
            raise Problem("Provide an existing requirement or decision")
        d, e = self.entries[question]
        # Only authorize the link retargeting caused by this explicit resolution.
        road = self.documents[self.paths["roadmap"]]
        unchanged = self.previous and self.previous.get("next") == next_fingerprint(road)
        lines = d.body.splitlines(keepends=True)
        d.body = "".join(lines[: e.start] + lines[e.end :])
        for doc in self.documents.values():
            doc.edit_refs(
                {question: self.entries[target][0].path}, {question: target, "_from": d.path}
            )
        if unchanged:
            self.previous["next"] = next_fingerprint(road)
        self.collect()

    def index(self):
        idx = self.documents[self.paths["index"]]
        reached = set()
        for _, link in idx.outline()[1]:
            ref = resolve(idx.path, link)
            if ref:
                reached.add(ref[0])
        additional = []
        for path, d in self.documents.items():
            if path in reached or path == idx.path:
                continue
            label = str(d.meta.get("title", d.role)).replace("[", r"\[").replace("]", r"\]")
            label = " ".join(label.split())
            additional.append(f"- [{label}]({rel(idx.path, path)})")
        if additional:
            header = (
                ""
                if idx.body.rstrip().splitlines()[-1:]
                and idx.body.rstrip().splitlines()[-1].startswith("- [")
                else "\n## Project documents\n"
            )
            idx.body = idx.body.rstrip() + "\n" + header + "\n".join(additional) + "\n"

    def prepare(self, title=None, description=None):
        for d in self.documents.values():
            if d.role == "index" and title and self.store.reads[d.path] is None:
                d.body = f"# {title}\n"
            d.metadata(title or self.store.root.name, description)
            d.migrate()
        self.collect()

    def refresh(self):
        refs = {key: d.path for key, (d, e) in self.entries.items()}
        for d in self.documents.values():
            d.edit_refs(refs)
        self.index()

    def structure(self):
        refs = {k: d.path for k, (d, e) in self.entries.items()}
        heads = {}
        edges = {}
        for p, d in self.documents.items():
            if d.edit_refs(refs, check=True):
                self.errors.append(f"{p}: cross-file IDs need links. Run finish.")
            required = ["title", "description", "okf_version" if d.role == "index" else "type"]
            for k in required:
                v = d.meta.get(k)
                if not isinstance(v, str) or not v.strip() or (k == "okf_version" and v != "0.3"):
                    self.errors.append(f"{p}: missing or invalid {k}")
            headings, edges[p] = d.outline()
            heads[p] = {slug(h) for n, tag, h in headings}
            if d.role in PREFIX:
                protected = d.protected()
                for i, line in enumerate(d.body.splitlines()):
                    if (
                        i not in protected
                        and LEGACY.match(line)
                        and not re.fullmatch(r"## [RDQ][1-9]\d*\s*", line)
                    ):
                        self.errors.append(
                            f"{p}:{i + 1}: use an ID heading, e.g. ## {PREFIX[d.role]}1"
                        )
        reached = set()
        for name, items in edges.items():
            for line, href in items:
                try:
                    ref = resolve(name, href)
                    if not ref:
                        continue
                    path, fragment = ref
                    self.links += 1
                    if path not in heads:
                        dest = self.store.file(path, strict=True)
                        if fragment and dest.is_file() and dest.suffix.lower() == ".md":
                            other = Document(path, "other", self.store.obtain(path))
                            heads[path] = {slug(h) for n, tag, h in other.outline()[0]}
                    if fragment and path in heads and fragment not in heads[path]:
                        raise Problem(f"Missing anchor {href}")
                    if path == self.paths["index"] and name == path:
                        continue
                    if name == self.paths["index"]:
                        reached.add(path)
                except ValueError as e:
                    self.errors.append(f"{name}:{line}: {e}")
        for name in self.documents:
            if name != self.paths["index"] and name not in reached:
                self.errors.append(f"Unindexed {name}")

    def evaluate(self, fix=False, review=True, expect=None, accept_next=False):
        self.collect()
        next_state = self.next_ids(fix)
        top = next_fingerprint(self.documents[self.paths["roadmap"]])
        prior = (self.previous or {}).get("next")
        if prior and prior != top and not accept_next:
            self.errors.append(
                "First roadmap priority changed. Restore the user's next task. If completed, intentionally reworded or reprioritized, review the evidence and run finish --accept-next."
            )
        next_state["next"] = top
        if not fix and (
            not self.previous
            or any(self.previous.get(k) != next_state[k] for k in ("high", "active", "next"))
        ):
            self.errors.append("Unrecorded ID or priority changes. Run finish.")
        self.structure()
        if review:
            self.errors.extend(consistency(self))
            self.errors.extend(assertions(self, expect))
            if expect and self.store.file(".project-memory/expect.json").exists():
                self.errors.extend(assertions(self))
        self.errors = list(dict.fromkeys(self.errors))
        return next_state

    def edits(self, state, instructions=False):
        out = {d.path: d.render() for d in self.documents.values()}
        out[STATE] = json.dumps(state, indent=2, sort_keys=True) + "\n"
        if instructions:
            name = "AGENTS.md"
            old = self.store.obtain(name)
            block = files("project_memory").joinpath("workflow.md").read_text().strip()
            start = "<!-- project-memory:start -->"
            end = "<!-- project-memory:end -->"
            if start in old or end in old:
                if (
                    old.count(start) != 1
                    or old.count(end) != 1
                    or old.index(start) > old.index(end)
                ):
                    raise Problem("Ambiguous Project Memory markers. Review them manually.")
                prior = old[old.index(start) : old.index(end) + len(end)]
                if prior != block:
                    if hashlib.sha256(prior.encode()).hexdigest() != WORKFLOW_011:
                        raise Problem("Existing Project Memory block differs. Review it manually.")
                    out[name] = old.replace(prior, block, 1)
            else:
                extra = ""
                if not re.search(r"(?im)^## Project files\s*$", old):
                    bundled = files("project_memory").joinpath("guide.md")
                    if bundled.is_file():
                        guide = bundled.read_text()
                    else:
                        # Editable source checkout.
                        from pathlib import Path

                        guide = (Path(__file__).resolve().parents[2] / "AGENTS.md").read_text()
                    extra = guide.split("<!-- project-memory:start -->")[0].strip() + "\n\n"
                out[name] = (old.rstrip() + "\n\n" if old else "") + extra + block + "\n"
        return out
