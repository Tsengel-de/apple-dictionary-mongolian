#!/usr/bin/env python3
"""
Export Tsevel v2.0.0 Apple Dictionary XML -> SQLite3 + FTS5 Database
=====================================================================
Produces: dist/tsevel_v2.sqlite3
Tables:
  - entries (id, headword, html, plain_text)
  - lookup_keys (key_lower, entry_id, is_primary)  -- fast exact/prefix index
  - entries_fts (headword, plain_text)              -- FTS5 full-text search
"""

from __future__ import annotations

import html as html_lib
import re
import sqlite3
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
XML_PATH = ROOT / "build" / "Mongolian-Tsevel-Explanatory" / "Mongolian-Tsevel-Explanatory.xml"
DB_PATH = ROOT / "dist" / "tsevel_v2.sqlite3"
D_NS = "{http://www.apple.com/DTDs/DictionaryService-1.0.rng}"
TAG_RE = re.compile(r"<[^>]+>")


def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def serialize_inner_html(elem: ET.Element) -> str:
    parts: list[str] = []

    def _walk(node: ET.Element) -> None:
        tag = strip_ns(node.tag)
        if tag == "index":
            if node.tail:
                parts.append(node.tail)
            return
        attrs = []
        for k, v in node.attrib.items():
            lk = strip_ns(k)
            if lk == "priority":
                continue
            attrs.append(f'{lk}="{v}"')
        attr_str = (" " + " ".join(attrs)) if attrs else ""
        if len(node) == 0 and not (node.text or "").strip() and tag in ("br", "hr"):
            parts.append(f"<{tag}{attr_str}/>")
        else:
            parts.append(f"<{tag}{attr_str}>")
            if node.text:
                parts.append(node.text)
            for child in node:
                _walk(child)
            parts.append(f"</{tag}>")
        if node.tail:
            parts.append(node.tail)

    for child in elem:
        _walk(child)
    return "".join(parts).strip()


def main() -> int:
    if not XML_PATH.is_file():
        raise SystemExit(f"ERROR: Missing XML source: {XML_PATH}")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    conn.executescript("""
        CREATE TABLE entries (
            id INTEGER PRIMARY KEY,
            headword TEXT NOT NULL,
            html TEXT NOT NULL,
            plain_text TEXT NOT NULL
        );
        CREATE TABLE lookup_keys (
            key_lower TEXT NOT NULL,
            entry_id INTEGER NOT NULL,
            is_primary INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (entry_id) REFERENCES entries(id)
        );
        CREATE VIRTUAL TABLE entries_fts USING fts5(
            headword,
            plain_text,
            content='entries',
            content_rowid='id'
        );
    """)

    entry_rows = []
    key_rows = []
    entry_id = 0

    print(f"[*] Exporting {XML_PATH.name} -> {DB_PATH.name}...")
    for _, elem in ET.iterparse(str(XML_PATH), events=("end",)):
        if elem.tag != f"{D_NS}entry":
            continue

        title = (elem.attrib.get(f"{D_NS}title") or elem.attrib.get("title") or "").strip()
        keys: set[str] = set()
        for idx in elem.findall(f"{D_NS}index"):
            val = (idx.attrib.get(f"{D_NS}value") or idx.attrib.get("value") or "").strip()
            if val:
                keys.add(val.lower())
        if title:
            keys.add(title.lower())
        if not keys:
            elem.clear()
            continue

        entry_id += 1
        body_html = serialize_inner_html(elem)
        plain = re.sub(r"\s+", " ", html_lib.unescape(TAG_RE.sub(" ", body_html))).strip()
        entry_rows.append((entry_id, title or next(iter(keys)), body_html, plain))

        primary_lower = title.lower()
        for k in keys:
            key_rows.append((k, entry_id, 1 if k == primary_lower else 0))

        elem.clear()

    conn.executemany("INSERT INTO entries (id, headword, html, plain_text) VALUES (?, ?, ?, ?)", entry_rows)
    conn.executemany("INSERT INTO lookup_keys (key_lower, entry_id, is_primary) VALUES (?, ?, ?)", key_rows)
    conn.execute("INSERT INTO entries_fts(entries_fts) VALUES('rebuild')")
    conn.execute("CREATE INDEX idx_lookup_key ON lookup_keys(key_lower)")
    conn.execute("CREATE INDEX idx_entries_headword ON entries(headword)")
    conn.commit()
    conn.close()

    print(f"[+] Entries:     {len(entry_rows):,}")
    print(f"[+] Lookup keys: {len(key_rows):,}")
    print(f"[+] SQLite DB:   {DB_PATH} ({DB_PATH.stat().st_size / 1024 / 1024:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
