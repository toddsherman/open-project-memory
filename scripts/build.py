"""Package the current checkout and locked pure Python runtime as a zip application."""

import shutil
import zipapp
from importlib.metadata import distribution
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
target = root / "dist" / "project-memory"
target.parent.mkdir(exist_ok=True)
with TemporaryDirectory() as stage:
    tree = Path(stage)
    shutil.copytree(
        root / "src" / "project_memory",
        tree / "project_memory",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for pkg in ("ruamel.yaml", "markdown-it-py", "mdurl"):
        dist = distribution(pkg)
        for item in dist.files:
            p = Path(item)
            if (
                "__pycache__" in p.parts
                or ".." in p.parts
                or p.is_absolute()
                or p.suffix in (".pyc", ".so", ".pyd")
            ):
                continue
            (tree / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(item.locate(), tree / p)
    shutil.copyfile(root / "AGENTS.md", tree / "project_memory" / "guide.md")
    (tree / "ruamel" / "__init__.py").touch()
    (tree / "__main__.py").write_text(
        "from project_memory.cli import main\nraise SystemExit(main())\n"
    )
    zipapp.create_archive(
        tree,
        target,
        interpreter="/usr/bin/env python3",
        compressed=True,
    )
print(target)
