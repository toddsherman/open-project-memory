"""Package the current checkout and locked pure Python runtime as a zip application."""

import shutil
import zipapp
from importlib.metadata import distribution
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
target = root / "dist" / "project-memory"
target.parent.mkdir(exist_ok=True)
with TemporaryDirectory() as stage, TemporaryDirectory(dir=target.parent) as output:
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
    shutil.copyfile(root / "LICENSE", tree / "project_memory" / "LICENSE")
    (tree / "ruamel" / "__init__.py").touch()
    (tree / "__main__.py").write_text(
        "from project_memory.cli import main\nraise SystemExit(main())\n"
    )
    # A concurrent reader must always see a complete executable.
    archive = Path(output) / target.name
    zipapp.create_archive(
        tree,
        archive,
        interpreter="/usr/bin/env python3",
        compressed=True,
    )
    with ZipFile(archive) as packaged:
        if bad := packaged.testzip():
            raise ValueError(f"Damaged archive member {bad}")
    archive.replace(target)
print(target)
