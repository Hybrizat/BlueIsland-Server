#!/usr/bin/env python3
"""Verify that the packwiz manifests are internally consistent.

Checks:
  * pack.toml points at index.toml and its hash matches;
  * every index entry exists, is a metafile, and its hash matches;
  * every mods/*.pw.toml file is listed in the index;
  * each metadata file has the required fields and an absolute https URL.
"""

from __future__ import annotations

import hashlib
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []


def sha512(path: Path) -> str:
    h = hashlib.sha512()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fail(message: str) -> None:
    errors.append(message)


def main() -> int:
    pack = tomllib.loads((ROOT / "pack.toml").read_text(encoding="utf-8"))
    index_rel = pack["index"]["file"]
    index_path = ROOT / index_rel
    if not index_path.is_file():
        fail(f"missing index file: {index_rel}")
        return report()

    if sha512(index_path) != pack["index"]["hash"]:
        fail("pack.toml: index hash does not match index.toml")

    index = tomllib.loads(index_path.read_text(encoding="utf-8"))
    entries = index.get("files", [])
    indexed = set()
    for entry in entries:
        rel = entry["file"]
        indexed.add(rel)
        path = ROOT / rel
        if not path.is_file():
            fail(f"index references missing file: {rel}")
            continue
        if sha512(path) != entry["hash"]:
            fail(f"index hash mismatch: {rel}")
        if not entry.get("metafile"):
            fail(f"index entry is not a metafile: {rel}")
            continue
        try:
            meta = tomllib.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            fail(f"invalid metadata {rel}: {exc}")
            continue
        for key in ("name", "filename", "download"):
            if key not in meta:
                fail(f"{rel}: missing required key {key}")
        if meta.get("side", "both") not in ("both", "client", "server"):
            fail(f"{rel}: invalid side")
        download = meta.get("download", {})
        mode = download.get("mode", "url")
        if mode == "metadata:curseforge":
            update = meta.get("update", {}).get("curseforge", {})
            if not isinstance(update.get("project-id"), int) or not isinstance(update.get("file-id"), int):
                fail(f"{rel}: CurseForge metadata needs integer project-id and file-id")
            if download.get("hash-format") not in ("sha1", "md5", "sha256", "sha512") or not download.get("hash"):
                fail(f"{rel}: CurseForge metadata needs a supported download hash")
        elif mode in ("", "url"):
            if not download.get("url", "").startswith("https://"):
                fail(f"{rel}: download.url is missing or not https")
            if download.get("hash-format") != "sha512" or not download.get("hash"):
                fail(f"{rel}: direct download hash must be sha512")
        else:
            fail(f"{rel}: unsupported download mode {mode!r}")

    actual = {str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "mods").glob("*.pw.toml")}
    for extra in sorted(actual - indexed):
        fail(f"metadata file not listed in index.toml: {extra}")

    print(f"entries={len(entries)} metadata={len(actual)}")
    return report()


def report() -> int:
    if errors:
        print("PACK INVALID:")
        for err in errors:
            print("  -", err)
        return 1
    print("PACK OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
