"""Round-trip OKF metadata and parse links from Markdown, not code examples."""

from __future__ import annotations

import io
import posixpath
import re
from dataclasses import dataclass
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

ROLES = {
    "index": ("Index", "Project overview and links to project knowledge."),
    "requirements": ("Requirements", "Requested and approved project behavior."),
    "decisions": ("Decisions", "Implementation choices, rationale and alternatives."),
    "open_questions": ("Open questions", "Unanswered questions and recommendations."),
    "roadmap": ("Roadmap", "Current state and prioritized next steps."),
}
PREFIX = {"requirements": "R", "decisions": "D", "open_questions": "Q"}
LAST = "x-opm-last-issued-id"
ID = re.compile(r"[RDQ][1-9][0-9]{0,11}")
LEGACY = re.compile(
    r"^(?:[-+*]\s+|#{2,6}\s+)(?:\*\*)?([RDQ][1-9]\d*)\b(?:\*\*)?\s*(?:[—–:.-]\s*|\s+)?(.*)$"
)
MARKDOWN = MarkdownIt("commonmark").enable("table")
FRONT = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.DOTALL | re.MULTILINE)


class Problem(ValueError):
    pass


def yaml_parser():
    parser = YAML(typ="rt")
    parser.preserve_quotes = True
    parser.width = 1000
    return parser


def parse(text):
    if text.startswith("\ufeff"):
        raise Problem("UTF-8 BOM found. Remove it before editing.")
    match = FRONT.match(text)
    if not match:
        if text.startswith("---\n"):
            raise Problem("Unclosed YAML frontmatter")
        return {}, text
    meta = yaml_parser().load(match.group(1))
    if not isinstance(meta, dict) or not all(isinstance(k, str) for k in meta):
        raise Problem("Frontmatter must be a YAML mapping with string keys")
    return meta, text[match.end() :]


def rel(source, target):
    return quote(posixpath.relpath(target, posixpath.dirname(source) or "."), safe="/._-")


def resolve(source, href):
    u = urlsplit(href)
    if u.scheme or u.netloc:
        return None
    path = unquote(u.path)
    if "\\" in path or "\0" in path:
        raise Problem("Invalid local path")
    name = posixpath.normpath(posixpath.join(posixpath.dirname(source), path)) if path else source
    if name.startswith(("/", "../")) or name == "..":
        raise Problem("Use a project-relative path inside the project")
    return name, unquote(u.fragment)


def slug(text):
    return re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")


@dataclass
class Entry:
    id: str
    start: int
    end: int
    text: str


class Document:
    def __init__(self, path, role, text):
        self.path = path
        self.role = role
        self.original = text
        self.meta, self.body = parse(text)
        self.meta_dirty = False

    def set(self, key, value):
        if self.meta.get(key) != value:
            self.meta[key] = value
            self.meta_dirty = True

    def render(self):
        if not self.meta_dirty:
            m = FRONT.match(self.original)
            return (m.group() if m else "") + self.body
        out = io.StringIO()
        yaml_parser().dump(self.meta, out)
        return "---\n" + out.getvalue() + "---\n" + self.body

    def metadata(self, project, description=None):
        title, desc = ROLES.get(self.role, ("", ""))
        if self.role == "index":
            title = project
            desc = description or f"Project files and supporting knowledge for {project}."
            version = self.meta.get("okf_version")
            if version is not None and str(version) != "0.3":
                raise Problem(
                    f"{self.path}: review existing OKF version {version} before migration"
                )
            self.set("okf_version", DoubleQuotedScalarString("0.3"))
        else:
            if self.role == "note":
                title = (
                    posixpath.basename(self.path)[:-3]
                    .replace("-", " ")
                    .replace("_", " ")
                    .capitalize()
                )
                desc = f"Project knowledge about {title}."
            if "type" not in self.meta:
                self.set("type", "Project " + title if self.role != "note" else "Reference")
        for k, v in (("title", title), ("description", desc)):
            if k not in self.meta:
                self.set(k, v)

    def tokens(self):
        return MARKDOWN.parse(self.body)

    def outline(self):
        tokens = self.tokens()
        headings = []
        links = []
        for i, t in enumerate(tokens):
            if t.type == "heading_open":
                headings.append((t.map[0], t.tag, tokens[i + 1].content.strip()))
            if t.type == "inline":
                for child in t.children or []:
                    if child.type in ("link_open", "image"):
                        links.append(
                            (t.map[0] + 1, child.attrGet("href") or child.attrGet("src") or "")
                        )
        return headings, links

    def entries(self):
        headings, _ = self.outline()
        lines = self.body.splitlines(keepends=True)
        stops = [n for n, tag, h in headings if tag in ("h1", "h2")] + [len(lines)]
        for start, tag, h in headings:
            if tag == "h2" and ID.fullmatch(h):
                end = next(n for n in stops if n > start)
                yield Entry(h, start, end, "".join(lines[start + 1 : end]).strip())

    def protected(self):
        return {
            n
            for t in self.tokens()
            if t.type in ("fence", "code_block", "html_block") and t.map
            for n in range(*t.map)
        }

    def migrate(self):
        if self.role not in PREFIX:
            return
        protected = self.protected()
        lines = self.body.splitlines(keepends=True)
        for i, line in enumerate(lines):
            m = LEGACY.fullmatch(line.rstrip())
            if not m or i in protected or line.rstrip() == "## " + m[1]:
                continue
            if not ID.fullmatch(m[1]):
                raise Problem(f"{self.path}: invalid ID {m[1]}")
            rest = m[2].strip()
            padding = "\n" if i and lines[i - 1].strip() else ""
            lines[i] = f"{padding}## {m[1]}\n\n" + (rest + "\n" if rest else "")
        self.body = "".join(lines)

    def edit_refs(self, targets, move=None, *, check=False):
        # Only change plain ID tokens and exact Markdown references. Leave inline
        # code, paths, fenced examples and the text of unrelated links intact.
        protected = self.protected()
        pattern = re.compile(
            r"`+[^`]*`+|!?\[[^\]]*\](?:\([^)]*\)|\[[^]]*\])|https?://\S+|(?<![\w#/\[\`.-])([RDQ]\d+)(?![\w/\]-]|\.\w)"
        )

        def replace(m):
            ident = m[1]
            if ident and ident in targets:
                target = targets[ident]
                if self.path == target and ident not in (move or {}):
                    return ident
                new = (move or {}).get(ident, ident)
                return f"[{new}]({rel(self.path, target)}#{new.lower()})"
            if move and m[0].startswith("[") and "](" in m[0]:
                label, href = m[0][1:-1].split("](", 1)
                ref = resolve(self.path, href)
                if ref and ref[1].upper() in move and ref[0] == move["_from"]:
                    old = ref[1].upper()
                    new = move[old]
                    return (
                        f"[{label.replace(old, new)}]({rel(self.path, targets[old])}#{new.lower()})"
                    )
            return m[0]

        updated = "".join(
            line
            if i in protected or line.lstrip().startswith(("#", "[!"))
            else pattern.sub(replace, line)
            for i, line in enumerate(self.body.splitlines(keepends=True))
        )
        changed = updated != self.body
        if not check:
            self.body = updated
        return changed
