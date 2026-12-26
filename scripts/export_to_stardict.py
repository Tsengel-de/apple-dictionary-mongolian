#!/usr/bin/env python3
"""
Export Tsevel v2.0.0 Apple Dictionary XML -> StarDict (GoldenDict-ng / KOReader / StarDict)
===========================================================================================
Reads build/Mongolian-Tsevel-Explanatory/Mongolian-Tsevel-Explanatory.xml and emits:
  - dist/stardict/mongolian-tsevel-explanatory.ifo
  - dist/stardict/mongolian-tsevel-explanatory.idx
  - dist/stardict/mongolian-tsevel-explanatory.dict
  - dist/Mongolian-Tsevel-Explanatory-StarDict-v2.0.0.zip

Every <d:index d:value="..."/> (headword, hidden-N, 2018/1966 dual spellings,
sub-compounds, and inflections) points to the same compact byte offset in .dict
so all smart lookups work in GoldenDict-ng on Windows, Linux, and macOS with zero bloat.
"""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT / "build" / "Mongolian-Tsevel-Explanatory"
XML_PATH = BUILD_DIR / "Mongolian-Tsevel-Explanatory.xml"
CSS_PATH = BUILD_DIR / "DefaultStyle.css"
OUT_DIR = ROOT / "dist" / "stardict"
ZIP_PATH = ROOT / "dist" / "Mongolian-Tsevel-Explanatory-StarDict-v2.0.0.zip"

DICT_BASE = "mongolian-tsevel-explanatory"
BOOK_NAME = "Монгол хэлний тайлбар толь (Я.Цэвэл v2.0.0)"

D_NS = "{http://www.apple.com/DTDs/DictionaryService-1.0.rng}"
XHTML_NS = "{http://www.w3.org/1999/xhtml}"


def strip_ns(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def serialize_inner_html(elem: ET.Element) -> str:
    """Serialize entry children cleanly without Apple XML namespace prefixes."""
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


def stardict_sort_key(word: str) -> tuple[bytes, bytes]:
    """Standard StarDict .idx sort order: g_ascii_strcasecmp + raw UTF-8 tiebreak."""
    return (word.lower().encode("utf-8"), word.encode("utf-8"))


def main() -> int:
    if not XML_PATH.is_file():
        raise SystemExit(f"ERROR: Missing XML source: {XML_PATH}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    css = CSS_PATH.read_text(encoding="utf-8") if CSS_PATH.is_file() else ""
    inline_style = f"<style>{css}</style>\n" if css else ""

    dict_chunks: list[bytes] = []
    index_entries: list[tuple[str, int, int]] = []
    current_offset = 0
    entry_count = 0

    print(f"[*] Parsing {XML_PATH.name} ({XML_PATH.stat().st_size / 1024 / 1024:.1f} MB)...")
    for _, elem in ET.iterparse(str(XML_PATH), events=("end",)):
        if elem.tag != f"{D_NS}entry":
            continue

        keys: set[str] = set()
        for idx in elem.findall(f"{D_NS}index"):
            val = (idx.attrib.get(f"{D_NS}value") or idx.attrib.get("value") or "").strip()
            if val:
                keys.add(val)

        title = (elem.attrib.get(f"{D_NS}title") or elem.attrib.get("title") or "").strip()
        if title:
            keys.add(title)

        if not keys:
            elem.clear()
            continue

        body_html = serialize_inner_html(elem)
        payload = (f'<div class="tsevel-entry">{body_html}</div>').encode("utf-8")
        size = len(payload)
        dict_chunks.append(payload)

        for k in keys:
            index_entries.append((k, current_offset, size))

        current_offset += size
        entry_count += 1
        elem.clear()

    # Sort index entries strictly per StarDict spec
    index_entries.sort(key=lambda item: stardict_sort_key(item[0]))

    idx_chunks: list[bytes] = []
    for word, offset, size in index_entries:
        idx_chunks.append(word.encode("utf-8") + b"\x00" + struct.pack(">II", offset, size))

    dict_bytes = b"".join(dict_chunks)
    idx_bytes = b"".join(idx_chunks)

    ifo_text = (
        "StarDict's dict ifo file\n"
        "version=2.4.2\n"
        f"wordcount={len(index_entries)}\n"
        f"idxfilesize={len(idx_bytes)}\n"
        f"bookname={BOOK_NAME}\n"
        "author=Ya. Tsevel (1966) | Digitization & 2018 Grammar: Tsengel Norov (tsengel.de)\n"
        "website=https://mn.tsengel.de\n"
        "sametypesequence=h\n"
        "description=Tsevel Mongolian Explanatory Dictionary v2.0.0 with UTN #57 Classical Script, 2018 orthography dual-indexing, grammar/valency badges, hidden-N, and smart inflectional lookups.\n"
    )

    ifo_path = OUT_DIR / f"{DICT_BASE}.ifo"
    idx_path = OUT_DIR / f"{DICT_BASE}.idx"
    dict_path = OUT_DIR / f"{DICT_BASE}.dict"

    ifo_path.write_text(ifo_text, encoding="utf-8")
    idx_path.write_bytes(idx_bytes)
    dict_path.write_bytes(dict_bytes)

    # Include GoldenDict stylesheet & README inside the ZIP
    readme = (
        "Mongolian Explanatory Dictionary (Ya. Tsevel v2.0.0) — StarDict Edition\n"
        "=======================================================================\n"
        "Compatible with GoldenDict-ng (Windows / Linux / macOS), StarDict, KOReader.\n\n"
        "How to install in GoldenDict-ng:\n"
        "  1. Extract this ZIP into a folder (e.g. C:\\Dictionaries\\Tsevel\\).\n"
        "  2. Open GoldenDict-ng -> Edit -> Dictionaries -> Sources -> Files -> Add...\n"
        "  3. Select the extracted folder and click Rescan now.\n"
        "  4. Enable Scan Popup (Ctrl+C+C) for instant Look Up across Windows/Linux apps.\n"
    )

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(ifo_path, f"{DICT_BASE}/{ifo_path.name}")
        zf.write(idx_path, f"{DICT_BASE}/{idx_path.name}")
        zf.write(dict_path, f"{DICT_BASE}/{dict_path.name}")
        if css:
            zf.writestr(f"{DICT_BASE}/article-style.css", css)
        zf.writestr(f"{DICT_BASE}/README.txt", readme)

    print(f"[+] Entries:      {entry_count:,}")
    print(f"[+] Index keys:   {len(index_entries):,}")
    print(f"[+] .dict size:   {len(dict_bytes) / 1024 / 1024:.2f} MB")
    print(f"[+] .idx size:    {len(idx_bytes) / 1024 / 1024:.2f} MB")
    print(f"[+] ZIP output:   {ZIP_PATH} ({ZIP_PATH.stat().st_size / 1024 / 1024:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
