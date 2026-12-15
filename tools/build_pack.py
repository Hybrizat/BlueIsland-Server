#!/usr/bin/env python3
"""Build the packwiz pack from a frozen Minecraft server mods folder.

The pack mirrors the server's exact jars:
  * jars that are byte-identical to a published Modrinth file are downloaded
    from Modrinth's CDN (and carry Modrinth update metadata);
  * every other jar is uploaded to the GitHub release named by
    --release-tag (default: mods) under a hash-based asset name and referenced
    by its release URL;
  * jars matching a line in tools/exclude-mods.txt are skipped (case-insensitive
    substring match against mod IDs, display name and jar filename).

No third-party Python libraries are required.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

MODRINTH_API = "https://api.modrinth.com/v2"
USER_AGENT = "blueisland-server-build/1.0 (+https://github.com/Hybrizat/BlueIsland-Server)"
DEFAULT_OWNER = "Hybrizat"
DEFAULT_REPO = "BlueIsland-Server"
RELEASE_TAG = "mods"
ASSET_PREFIX = "mods-"
DEFAULT_EXCLUDE_FILE = Path(__file__).resolve().parent / "exclude-mods.txt"


def load_exclude_patterns(path: Path | None) -> list[str]:
    if path is None:
        return []
    if not path.is_file():
        print(f"Exclude file not found, nothing excluded: {path}")
        return []
    patterns = []
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line.lower())
    return patterns


def exclusion_matches(rec: dict, patterns: list[str]) -> list[str]:
    haystack = [rec["jar"].lower(), *(modid.lower() for modid in rec["modIds"])]
    if rec.get("displayName"):
        haystack.append(rec["displayName"].lower())
    return [pattern for pattern in patterns if any(pattern in value for value in haystack)]


def sha512_file(path: Path) -> str:
    h = hashlib.sha512()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def http_json(url: str, payload=None, timeout: int = 120):
    data = None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def read_jar_metadata(path: Path) -> dict:
    rec = {"jar": path.name, "modIds": [], "versions": [], "displayName": None}
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            for candidate in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
                if candidate in names:
                    try:
                        data = tomllib.loads(z.read(candidate).decode("utf-8", "replace"))
                        for mod in data.get("mods", []):
                            if isinstance(mod, dict) and mod.get("modId"):
                                rec["modIds"].append(mod["modId"])
                                rec["versions"].append(mod.get("version"))
                                rec["displayName"] = rec["displayName"] or mod.get("displayName")
                    except Exception:
                        pass
                    break
            if "fabric.mod.json" in names:
                try:
                    mod = json.loads(z.read("fabric.mod.json").decode("utf-8"))
                    rec["modIds"].append(mod.get("id"))
                    rec["versions"].append(mod.get("version"))
                    rec["displayName"] = rec["displayName"] or mod.get("name")
                except Exception:
                    pass
    except Exception as exc:  # pragma: no cover - defensive
        rec["error"] = str(exc)
    rec["modIds"] = [m for m in rec["modIds"] if m]
    rec["primaryModId"] = rec["modIds"][0] if rec["modIds"] else None
    rec["version"] = rec["versions"][0] if rec["versions"] else None
    return rec


def version_sort_key(version: str | None):
    nums = tuple(int(x) for x in re.findall(r"\d+", version or ""))
    return nums


def choose_from_duplicate_group(group: list[dict]) -> tuple[dict, list[dict], str]:
    """Pick one jar out of jars declaring the same primary mod id."""
    if len(group) == 1:
        return group[0], [], ""

    # Byte-identical copies: keep the cleanest filename (no "[中文名] " prefix).
    by_hash = defaultdict(list)
    for rec in group:
        by_hash[rec["sha512"]].append(rec)
    if len(by_hash) == 1:
        ordered = sorted(group, key=lambda r: (r["jar"].startswith("["), len(r["jar"]), r["jar"]))
        return ordered[0], ordered[1:], f"identical copies of {ordered[0]['jar']}"

    # Different versions: keep the highest numeric version, breaking ties by
    # newest file timestamp.
    ordered = sorted(
        group,
        key=lambda r: (version_sort_key(r["version"]), r["mtime"]),
        reverse=True,
    )
    chosen = ordered[0]
    reason = f"multiple versions ({', '.join(str(r['version']) for r in group)}); kept {chosen['version']}"
    return chosen, ordered[1:], reason


def dedupe(records: list[dict]) -> tuple[list[dict], list[dict]]:
    kept: list[dict] = []
    dropped: list[dict] = []
    by_modid = defaultdict(list)
    no_id = []
    for rec in records:
        if rec["primaryModId"]:
            by_modid[rec["primaryModId"]].append(rec)
        else:
            no_id.append(rec)

    for modid, group in sorted(by_modid.items()):
        chosen, losers, reason = choose_from_duplicate_group(group)
        kept.append(chosen)
        for loser in losers:
            loser = dict(loser)
            loser["reason"] = reason
            dropped.append(loser)
    kept.extend(no_id)
    kept.sort(key=lambda r: r["jar"])
    return kept, dropped


def sanitize_slug(value: str) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9._-]+", "-", value)
    return value.strip(".-") or "mod"


def toml_string(value: str) -> str:
    value = value.replace("\\", "\\\\").replace('"', '\\"')
    value = value.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return f'"{value}"'


def write_metadata(repo_dir: Path, rec: dict, used_names: set[str],
                   owner: str, repo: str, release_tag: str) -> str:
    modrinth = rec.get("modrinth")
    if modrinth:
        base_name = modrinth.get("slug") or rec["primaryModId"] or rec["jar"][:-4]
    else:
        base_name = rec["primaryModId"] or sanitize_slug(rec["jar"][:-4])
    stem = sanitize_slug(base_name)
    name = stem
    counter = 1
    while name in used_names:
        counter += 1
        name = f"{stem}-{counter}"
    used_names.add(name)
    meta_rel = f"mods/{name}.pw.toml"

    if modrinth:
        side = modrinth["side"]
        display_name = modrinth.get("title") or rec.get("displayName") or rec["primaryModId"] or name
        download = modrinth["download"]
        lines = [
            f"name = {toml_string(display_name)}",
            f"filename = {toml_string(rec['jar'])}",
            f"side = {toml_string(side)}",
            "",
            "[download]",
            f"url = {toml_string(download['url'])}",
            'hash-format = "sha512"',
            f"hash = {toml_string(download['sha512'])}",
            "",
            "[update.modrinth]",
            f"mod-id = {toml_string(modrinth['project_id'])}",
            f"version = {toml_string(modrinth['version_id'])}",
            "",
        ]
    else:
        asset_name = f"{ASSET_PREFIX}{rec['sha512'][:16]}.jar"
        encoded = urllib.parse.quote(asset_name)
        url = f"https://github.com/{owner}/{repo}/releases/download/{urllib.parse.quote(release_tag)}/{encoded}"
        display_name = rec.get("displayName") or rec["primaryModId"] or rec["jar"][:-4]
        lines = [
            f"name = {toml_string(display_name)}",
            f"filename = {toml_string(rec['jar'])}",
            'side = "both"',
            "",
            "[download]",
            f"url = {toml_string(url)}",
            'hash-format = "sha512"',
            f"hash = {toml_string(rec['sha512'])}",
            "",
        ]
        rec["assetName"] = asset_name

    meta_path = repo_dir / meta_rel
    meta_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return meta_rel


def ensure_release_assets(repo_dir: Path, owner: str, repo: str, release_tag: str,
                          assets: list[tuple[str, Path]]) -> None:
    """Upload any missing release assets via the authenticated gh CLI."""
    if not assets:
        print("No assets to upload.")
        return
    gh = shutil.which("gh")
    if not gh:
        raise SystemExit("gh CLI not found; needed to upload release assets")
    repo_slug = f"{owner}/{repo}"
    existing: set[str] = set()
    view = subprocess.run([gh, "release", "view", release_tag, "-R", repo_slug,
                           "--json", "assets", "--jq", ".assets[].name"],
                          capture_output=True, text=True)
    if view.returncode == 0:
        existing = {line.strip() for line in view.stdout.splitlines() if line.strip()}
    else:
        print(f"Release {release_tag} not found; creating it.")
        note = ("Automatically uploaded jars that are not byte-identical to a published "
                "Modrinth file. Asset names are derived from the SHA-512 of the jar so that "
                "old manifest versions keep resolving.")
        subprocess.run([gh, "release", "create", release_tag, "-R", repo_slug,
                        "--title", "Mod JAR assets", "--notes", note], check=True)

    missing = [(name, src) for name, src in assets if name not in existing]
    if not missing:
        print("All release assets already present.")
        return

    staging = repo_dir / ".asset-staging"
    staging.mkdir(parents=True, exist_ok=True)
    staged_paths = []
    for name, src in missing:
        dest = staging / name
        shutil.copy2(src, dest)
        staged_paths.append((dest, name))
    print(f"Uploading {len(staged_paths)} assets to release {release_tag}...")
    # One call per 10 files keeps command lines short and gives progress.
    for i in range(0, len(staged_paths), 10):
        batch = [str(p) for p, _ in staged_paths[i:i + 10]]
        subprocess.run([gh, "release", "upload", release_tag, *batch,
                        "-R", repo_slug, "--clobber"], check=True)
        print(f"  uploaded {min(i + 10, len(staged_paths))}/{len(staged_paths)}")
    shutil.rmtree(staging, ignore_errors=True)


def build(args) -> None:
    repo_dir = Path(args.repo_dir).resolve()
    mods_dir = Path(args.mods_dir).resolve()
    owner, repo = args.owner, args.repo
    release_tag = args.release_tag

    mod_files = sorted(mods_dir.glob("*.jar"))
    if not mod_files:
        raise SystemExit(f"No jars found in {mods_dir}")
    print(f"Scanning {len(mod_files)} jars in {mods_dir} ...")
    records = []
    for path in mod_files:
        rec = read_jar_metadata(path)
        rec.update({
            "path": path,
            "size": path.stat().st_size,
            "mtime": path.stat().st_mtime,
            "sha512": sha512_file(path),
        })
        records.append(rec)

    exclude_path = Path(args.exclude_file) if args.exclude_file else None
    exclude_patterns = load_exclude_patterns(exclude_path)
    excluded = []
    if exclude_patterns:
        kept_after_exclude = []
        for rec in records:
            hits = exclusion_matches(rec, exclude_patterns)
            if hits:
                rec = dict(rec)
                rec["excludePatterns"] = hits
                excluded.append(rec)
            else:
                kept_after_exclude.append(rec)
        records = kept_after_exclude
    print(f"Excluded {len(excluded)} jar(s) by policy file {exclude_path.name if exclude_path else '(none)'}.")
    for rec in excluded:
        print(f"  - excluded {rec['jar']} ({', '.join(rec['excludePatterns'])})")

    selected, dropped = dedupe(records)
    print(f"Kept {len(selected)} unique mods; dropped {len(dropped)} duplicate jar(s).")
    for rec in dropped:
        print(f"  - dropped {rec['jar']}: {rec['reason']}")

    # Exact-hash lookup on Modrinth.
    hashes = [rec["sha512"] for rec in selected]
    resolved: dict[str, dict] = {}
    for i in range(0, len(hashes), 100):
        batch = hashes[i:i + 100]
        data = http_json(f"{MODRINTH_API}/version_files",
                         {"hashes": batch, "algorithm": "sha512"})
        resolved.update(data)
        print(f"  Modrinth hash lookup {min(i + 100, len(hashes))}/{len(hashes)}")

    project_ids = sorted({v["project_id"] for v in resolved.values()})
    projects: dict[str, dict] = {}
    for i in range(0, len(project_ids), 100):
        batch = project_ids[i:i + 100]
        url = f"{MODRINTH_API}/projects?ids=" + urllib.parse.quote(json.dumps(batch))
        for project in http_json(url):
            projects[project["id"]] = project

    side_counts = defaultdict(int)
    for rec in selected:
        version = resolved.get(rec["sha512"])
        file_info = None
        if version:
            for candidate in version.get("files", []):
                if candidate.get("hashes", {}).get("sha512") == rec["sha512"]:
                    file_info = candidate
                    break
        if version and file_info:
            project = projects.get(version["project_id"], {})
            client_side = project.get("client_side")
            server_side = project.get("server_side")
            if server_side == "unsupported":
                side = "client"
            elif client_side == "unsupported":
                side = "server"
            else:
                side = "both"
            rec["modrinth"] = {
                "project_id": version["project_id"],
                "version_id": version["id"],
                "version_number": version.get("version_number"),
                "slug": project.get("slug"),
                "title": project.get("title"),
                "side": side,
                "download": {
                    "url": file_info["url"],
                    "sha512": file_info["hashes"]["sha512"],
                },
            }
            side_counts[side] += 1
        else:
            side_counts["hosted"] += 1

    # Rebuild metadata from scratch so removed mods disappear from the index.
    mods_out = repo_dir / "mods"
    if mods_out.exists():
        for old in mods_out.glob("*.pw.toml"):
            old.unlink()
    mods_out.mkdir(parents=True, exist_ok=True)

    used_names: set[str] = set()
    meta_entries = []
    assets: list[tuple[str, Path]] = []
    for rec in selected:
        rel = write_metadata(repo_dir, rec, used_names, owner, repo, release_tag)
        meta_path = repo_dir / rel
        meta_entries.append({"file": rel, "hash": sha512_file(meta_path)})
        if rec.get("assetName"):
            assets.append((rec["assetName"], rec["path"]))

    meta_entries.sort(key=lambda e: e["file"])

    index_lines = ['hash-format = "sha512"', ""]
    for entry in meta_entries:
        index_lines += [
            "[[files]]",
            f"file = {toml_string(entry['file'])}",
            f"hash = {toml_string(entry['hash'])}",
            "metafile = true",
            "",
        ]
    index_path = repo_dir / "index.toml"
    index_path.write_text("\n".join(index_lines), encoding="utf-8", newline="\n")

    pack_version = args.version or datetime.now().strftime("%Y.%m.%d")
    pack_lines = [
        f"name = {toml_string(args.pack_name)}",
        'author = "Hybrizat"',
        f"version = {toml_string(pack_version)}",
        'pack-format = "packwiz:1.1.0"',
        f"description = {toml_string(args.description)}",
        "",
        "[index]",
        'file = "index.toml"',
        'hash-format = "sha512"',
        f"hash = {toml_string(sha512_file(index_path))}",
        "",
        "[versions]",
        'minecraft = "1.21.1"',
        'neoforge = "21.1.219"',
        "",
    ]
    (repo_dir / "pack.toml").write_text("\n".join(pack_lines), encoding="utf-8", newline="\n")

    matched = len(selected) - len(assets)
    print()
    print(f"Done: {len(selected)} mods, {matched} from Modrinth, {len(assets)} hosted on GitHub releases, "
          f"{len(excluded)} jar(s) excluded by policy.")
    print("Sides:", ", ".join(f"{k}={v}" for k, v in sorted(side_counts.items())))
    print("Hosted jars:")
    for rec in selected:
        if rec.get("assetName"):
            print(f"  {rec['assetName']}  <-  {rec['jar']}")

    if args.upload_assets:
        ensure_release_assets(repo_dir, owner, repo, release_tag, assets)

    report = {
        "built_at": datetime.now().isoformat(timespec="seconds"),
        "source_mods_dir": mods_dir.name,
        "exclude_file": exclude_path.name if exclude_path else None,
        "selected": len(selected),
        "matched_modrinth": matched,
        "hosted": len(assets),
        "excluded": [
            {
                "jar": r["jar"],
                "modIds": r["modIds"],
                "version": r["version"],
                "sha512": r["sha512"],
                "matched_patterns": r["excludePatterns"],
            }
            for r in excluded
        ],
        "dropped_duplicates": [
            {"jar": r["jar"], "version": r["version"], "sha512": r["sha512"], "reason": r["reason"]}
            for r in dropped
        ],
        "hosted_jars": [
            {"jar": r["jar"], "asset": r["assetName"], "sha512": r["sha512"]}
            for r in selected if r.get("assetName")
        ],
    }
    (repo_dir / "tools").mkdir(parents=True, exist_ok=True)
    (repo_dir / "tools" / "last-build.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mods-dir", default=str(Path(__file__).resolve().parent.parent / "server-mods"),
                        help="folder containing the exact jars the server runs")
    parser.add_argument("--repo-dir", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--owner", default=DEFAULT_OWNER)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--release-tag", default=RELEASE_TAG)
    parser.add_argument("--exclude-file", default=str(DEFAULT_EXCLUDE_FILE),
                        help="lines are case-insensitive substrings matched against mod IDs, "
                             "display names and jar filenames; '#' starts a comment")
    parser.add_argument("--pack-name", default="BlueIsland-Server")
    parser.add_argument("--description",
                        default="BlueIsland-Server - Minecraft 1.21.1 / NeoForge 21.1.219 "
                                "server modpack, synced with packwiz.")
    parser.add_argument("--version", default=None)
    parser.add_argument("--upload-assets", action="store_true",
                        help="upload missing hosted jars to the GitHub release via gh")
    args = parser.parse_args()
    build(args)


if __name__ == "__main__":
    main()
