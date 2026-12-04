#!/usr/bin/env python3
"""Stage a file where Chrome's file_upload can read it, outside the clone and any synced folder.

Usage: uv run --project <crew> python <crew>/src/employmentcrew/tools/upload.py stage <file> <application folder name>
       uv run --project <crew> python <crew>/src/employmentcrew/tools/upload.py clear <application folder name>

`stage` copies the file to <cache>/<application folder name>/ and prints the copy's path; `clear`
deletes that folder. <cache> is ~/Library/Caches/employmentcrew/upload on macOS and
$XDG_CACHE_HOME/employmentcrew/upload (default ~/.cache/...) elsewhere.
"""
import os
import shutil
import sys
from pathlib import Path


def cache_dir() -> Path:
    home = Path(os.environ.get("HOME") or Path.home())
    if sys.platform == "darwin":
        base = home / "Library" / "Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
    return base / "employmentcrew" / "upload"


def _folder(name: str) -> Path:
    if not name or name in (".", "..") or "/" in name or "\\" in name:
        raise SystemExit(f"upload: not a folder name: {name!r}")
    return cache_dir() / name


def stage(file: str, name: str) -> Path:
    src = Path(file)
    if not src.is_file():
        raise SystemExit(f"upload: no such file: {file}")
    dest = _folder(name)
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / src.name
    shutil.copy2(src, out)
    return out


def clear(name: str) -> None:
    shutil.rmtree(_folder(name), ignore_errors=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "stage":
        print(stage(a[1], a[2]))
    elif len(a) == 2 and a[0] == "clear":
        clear(a[1])
    else:
        raise SystemExit(__doc__)
