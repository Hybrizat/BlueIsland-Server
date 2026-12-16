#!/usr/bin/env python3
"""Check the static GitHub Pages landing page and its local assets.

This intentionally uses only the Python standard library so it can run in the
same GitHub Actions job as verify_pack.py.
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"

REQUIRED_FILES = [
    "index.html",
    "assets/site.css",
    "assets/site.js",
    "assets/logo-mark.svg",
    "assets/favicon.svg",
    "assets/hero-map.svg",
    "assets/og-cover.png",
    "template/BlueIsland-Server-prism.zip",
    "pack.toml",
    "tools/last-build.json",
]

REQUIRED_IDS = {
    "top",
    "main",
    "features",
    "install",
    "mods",
    "faq",
    "migrate",
    "pack-url",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.blank_link_rels: list[tuple[str, str]] = []
        self._anchor_attrs: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key.lower(): (value or "") for key, value in attrs}
        element_id = attr.get("id")
        if element_id:
            self.ids.append(element_id)

        for name in ("href", "src"):
            value = attr.get(name)
            if value:
                self.links.append((tag, value))

        if tag == "a":
            self._anchor_attrs = attr
        else:
            self._anchor_attrs = None

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor_attrs is not None:
            attr = self._anchor_attrs
            if attr.get("target") == "_blank":
                self.blank_link_rels.append((attr.get("href", ""), attr.get("rel", "")))
            self._anchor_attrs = None


def main() -> int:
    errors: list[str] = []

    for relative in REQUIRED_FILES:
        path = ROOT / relative
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"required file missing or empty: {relative}")

    if not (ROOT / ".nojekyll").is_file():
        errors.append("required file missing: .nojekyll")

    if not INDEX.is_file():
        print("FAIL: index.html is missing", file=sys.stderr)
        return 1

    html = INDEX.read_text(encoding="utf-8")
    parser = PageParser()
    parser.feed(html)
    parser.close()

    seen: set[str] = set()
    ids: set[str] = set()
    for element_id in parser.ids:
        if element_id in seen:
            errors.append(f"duplicate id: #{element_id}")
        seen.add(element_id)
        ids.add(element_id)

    missing_ids = sorted(REQUIRED_IDS - ids)
    if missing_ids:
        errors.append("required landing-page ids missing: " + ", ".join(missing_ids))

    checked = 0
    for tag, raw_url in parser.links:
        url = raw_url.strip()
        if not url or url.startswith(("#", "data:", "javascript:", "mailto:", "tel:")):
            if url.startswith("#") and len(url) > 1 and url[1:] not in ids:
                errors.append(f"<{tag}> anchor points to missing id: {raw_url}")
            continue

        parts = urlsplit(url)
        if parts.scheme or url.startswith("//"):
            continue

        target_path = unquote(parts.path)
        if not target_path:
            continue

        target = (ROOT / target_path.lstrip("/")).resolve()
        try:
            target.relative_to(ROOT.resolve())
        except ValueError:
            errors.append(f"<{tag}> references a path outside the repository: {raw_url}")
            continue

        checked += 1
        if not target.exists():
            errors.append(f"<{tag}> references missing local file: {raw_url}")
        if parts.fragment and parts.fragment not in ids:
            errors.append(f"<{tag}> fragment points to missing id: {raw_url}")

    for href, rel in parser.blank_link_rels:
        rel_tokens = set(rel.lower().split())
        if not ({"noopener", "noreferrer"} & rel_tokens):
            errors.append(f"target=_blank link without rel=noopener/noreferrer: {href}")

    if "data-mod-count" not in html:
        errors.append("page is missing the data-mod-count fallback")
    if "data-pack-version" not in html:
        errors.append("page is missing the data-pack-version fallback")
    if "template/BlueIsland-Server-prism.zip" not in html:
        errors.append("page does not link to the Prism template")
    if "pack.toml" not in html:
        errors.append("page does not mention the pack.toml manifest URL")

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1

    print(
        f"Site OK: {len(ids)} unique ids, {checked} local references checked, "
        f"{len(parser.blank_link_rels)} target=_blank links verified."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
