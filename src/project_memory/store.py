"""Confined, optimistic multi-file writes. No network or project code execution."""

from __future__ import annotations

import fcntl
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .document import ROLES, Problem


def norm(s):
    return s.lower().replace("-", "_").replace(" ", "_")


class Store:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise Problem("Expected a directory")
        self.reads = {}

    @contextmanager
    def lock(self):
        fd = os.open(self.root, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def file(self, name, strict=False):
        path = Path(name)
        if not name or path.is_absolute() or ".." in path.parts or not path.parts:
            raise Problem(f"Unsafe relative path {name!r}")
        cur = self.root
        for part in path.parts:
            if strict and (not cur.is_dir() or part not in os.listdir(cur)):
                raise Problem(f"Missing or mis-cased file {name}")
            cur = cur / part
            if cur.is_symlink():
                raise Problem(f"Refusing symbolic link {name}")
        return cur

    def obtain(self, name):
        p = self.file(name)
        if name not in self.reads:
            if p.exists() and not p.is_file():
                raise Problem(f"Expected file {name}")
            self.reads[name] = p.read_bytes() if p.is_file() else None
        raw = self.reads[name]
        return raw.decode().replace("\r\n", "\n") if raw is not None else ""

    def discover(self):
        result = {}
        for base in ("", "docs", "documentation", "memory", "project-memory"):
            d = self.file(base) if base else self.root
            if not d.is_dir():
                continue
            for file in sorted(d.iterdir()):
                if file.suffix.lower() != ".md":
                    continue
                role = norm(file.stem)
                if role not in ROLES or (base and role == "index"):
                    continue
                path = file.relative_to(self.root).as_posix()
                if role in result:
                    raise Problem(f"Ambiguous {role}: {result[role]}, {path}. Choose one.")
                result[role] = path
        return {r: result.get(r, r + ".md") for r in ROLES}

    def notes(self):
        base = self.file("knowledge")
        if not base.exists():
            return
        if not base.is_dir():
            raise Problem("knowledge must be a directory")
        for p in sorted(base.rglob("*")):
            if p.is_symlink():
                raise Problem(f"Refusing symlink in knowledge: {p.name}")
            if p.is_file() and p.suffix.lower() == ".md" and p.name not in ("index.md", "log.md"):
                yield p.relative_to(self.root).as_posix()

    def changes(self, edits):
        out = {}
        for name, body in edits.items():
            self.obtain(name)
            before = self.reads[name]
            if before and b"\r\n" in before:
                body = body.replace("\n", "\r\n")
            if body.encode() != before:
                out[name] = body.encode()
        return out

    def atomic(self, name, data):
        p = self.file(name)
        if data is None:
            p.unlink(missing_ok=True)
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".pm-")
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                if p.exists():
                    os.fchmod(stream.fileno(), stat.S_IMODE(p.stat().st_mode))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, p)
        finally:
            Path(tmp).unlink(missing_ok=True)

    def save(self, changes):
        def unchanged(name):
            p = self.file(name)
            if (p.read_bytes() if p.exists() else None) != self.reads[name]:
                raise Problem(f"Concurrent modification of {name}. Retry after reviewing it.")

        for name in self.reads:
            unchanged(name)
        done = []
        try:
            for name, data in changes.items():
                unchanged(name)
                self.atomic(name, data)
                done.append(name)
        except BaseException:
            for name in reversed(done):
                if self.file(name).read_bytes() == changes[name]:
                    self.atomic(name, self.reads[name])
            raise
