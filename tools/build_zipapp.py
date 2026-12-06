"""Build a portable, standard-library-only copy of Rosette Press."""

import shutil
import tempfile
import zipapp
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    target = ROOT / "dist" / "rosette-press.pyz"
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        stage = Path(directory)
        shutil.copytree(ROOT / "rosette_press", stage / "rosette_press",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
        zipapp.create_archive(stage, target, main="rosette_press.__main__:main",
                              interpreter="/usr/bin/env python3", compressed=True)
    print(target)


if __name__ == "__main__":
    main()
