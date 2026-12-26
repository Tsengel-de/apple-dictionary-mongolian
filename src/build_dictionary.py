#!/usr/bin/env python3
"""
Apple Dictionary Builder for Mongolian (macOS) — v2.0.0
=======================================================
Builds native Apple Dictionary source packages (.xml, Info.plist, DefaultStyle.css, Makefile)
for Ya. Tsevel's Mongolian Explanatory Dictionary (30,626 entries), renewed with:
  1. Sovereign Mongolian Grammar Corpus UTN #57 Classical Script + Scientific Romanization
  2. 2018 State Language Council Orthography Normalization & Dual Search Indexing
  3. Hidden-N ('алт (н)' -> 'алт', 'алтан') & Sub-Compound ('яст мэлхий') Indexing
  4. Grammatical Badges: Mongolian POS, Verb Voice (хэв), Valency, Case Government ([+заах]...)
  5. Vowel-Harmony Inflectional Lookup Indexing (collision-guarded)
  6. Cleaned XHTML Typography & Local Light/Dark Visual Preview Generator

Author: Tsengel (tsengel.de | tsengel@tsengel.de)
License: GNU General Public License v3.0 (or later)
"""

import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path
import lxml.html

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
BUILD_DIR = PROJECT_ROOT / "build"
STYLES_DIR = PROJECT_ROOT / "styles"

sys.path.insert(0, str(PROJECT_ROOT / "src"))
from tsevel_grammar import (
    build_safe_inflection_indices,
    clean_tsevel_xhtml,
    extract_grammatical_metadata,
    get_2018_orthography_info,
    parse_hidden_n_headword,
)

VERSION = "2.0.0"

PLIST_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
\t<key>CFBundleDevelopmentRegion</key>
\t<string>{dev_region}</string>
\t<key>CFBundleIdentifier</key>
\t<string>{bundle_id}</string>
\t<key>CFBundleDisplayName</key>
\t<string>{display_name}</string>
\t<key>CFBundleName</key>
\t<string>{bundle_name}</string>
\t<key>CFBundleShortVersionString</key>
\t<string>{version}</string>
\t<key>DCSDictionaryCopyright</key>
\t<string>{copyright}</string>
\t<key>DCSDictionaryManufacturerName</key>
\t<string>{author}</string>
\t<key>DCSDictionaryLanguages</key>
\t<array>
\t\t<dict>
\t\t\t<key>DCSDictionaryIndexLanguage</key>
\t\t\t<string>{index_lang}</string>
\t\t\t<key>DCSDictionaryTargetLanguage</key>
\t\t\t<string>{target_lang}</string>
\t\t</dict>
\t</array>
\t<key>DCSDictionaryDefaultPrefs</key>
\t<dict/>
</dict>
</plist>
"""

MAKEFILE_TEMPLATE = """#
# Apple Dictionary Makefile
# Generated automatically by build_dictionary.py (v{version})
#

DICT_NAME           = "{dict_name}"
DICT_SRC_PATH       = "{dict_src_xml}"
CSS_PATH            = "DefaultStyle.css"
PLIST_PATH          = "Info.plist"

DICT_BUILD_TOOL_DIR ?= /Applications/Utilities/Dictionary Development Kit
DICT_BUILD_TOOL_BIN = $(DICT_BUILD_TOOL_DIR)/bin

DICT_DEV_KIT_OBJ_DIR ?= ./objects
export DICT_DEV_KIT_OBJ_DIR

DESTINATION_FOLDER  = ~/Library/Dictionaries
RM                  = /bin/rm

all:
\t"$(DICT_BUILD_TOOL_BIN)/build_dict.sh" $(DICT_NAME) $(DICT_SRC_PATH) $(CSS_PATH) $(PLIST_PATH)
\t@echo "Build completed: $(DICT_DEV_KIT_OBJ_DIR)/$(DICT_NAME).dictionary"

install:
\t@echo "Installing $(DICT_NAME) into $(DESTINATION_FOLDER)..."
\tmkdir -p $(DESTINATION_FOLDER)
\tditto --noextattr --norsrc $(DICT_DEV_KIT_OBJ_DIR)/$(DICT_NAME).dictionary $(DESTINATION_FOLDER)/$(DICT_NAME).dictionary
\ttouch $(DESTINATION_FOLDER)
\t@echo "Installed. Relaunch Dictionary.app or enable in Dictionary Settings."

clean:
\t$(RM) -rf $(DICT_DEV_KIT_OBJ_DIR)
"""

PREVIEW_SHOWCASE_LEMMAS = [
    "алт (н)",
    "ам (ан) i",
    "морь, морин",
    "унших",
    "туслах",
    "айх",
    "шавьж",
    "эрвээхий i",
    "мэндчилэх",
    "авчрах",
    "ясжуулах",
    "монгол",
]


def _lookup_bichig(bichig_mapping: dict, *candidates: str | None) -> dict | None:
    for cand in candidates:
        if not cand:
            continue
        val = bichig_mapping.get(cand) or bichig_mapping.get(cand.lower())
        if isinstance(val, dict) and val.get("s"):
            return val
        if isinstance(val, str) and val.strip():
            return {"s": val.strip(), "g": ""}
    return None


def _write_visual_preview(preview_cards: list[tuple[str, str]], css_text: str, out_path: Path) -> None:
    cards_html = "\n".join(
        f'<div class="preview-card"><div class="preview-label">{html.escape(label)}</div>{card}</div>'
        for label, card in preview_cards
    )
    doc = f"""<!DOCTYPE html>
<html lang="mn">
<head>
<meta charset="UTF-8" />
<title>Tsevel Apple Dictionary v{VERSION} — Visual Preview</title>
<style>
{css_text}
.preview-toolbar {{ position: sticky; top: 0; z-index: 10; background: #1d1d1f; color: #f5f5f7; padding: 12px 20px; display: flex; align-items: center; justify-content: space-between; font-family: -apple-system, sans-serif; }}
.preview-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 18px; padding: 20px; max-width: 1400px; margin: 0 auto; }}
.preview-card {{ background: var(--bg-color); border: 1px solid var(--border-color); border-radius: 12px; padding: 16px 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); }}
.preview-label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-secondary); margin-bottom: 8px; border-bottom: 1px dashed var(--border-color); padding-bottom: 4px; }}
body.force-dark {{ --bg-color: #1c1c1e; --text-color: #f5f5f7; --text-secondary: #98989d; --accent-color: #2997ff; --badge-bg: #1a2a44; --badge-text: #8ab4f8; --bichig-border: #2c4266; --example-color: #aeaeb2; --border-color: #38383a; background: #121214; }}
body.force-dark .valency {{ color: #ce93d8 !important; background-color: rgba(206, 147, 216, 0.14); border-color: rgba(206, 147, 216, 0.32); }}
body.force-dark .case-badge {{ color: #80cbc4 !important; background-color: rgba(128, 203, 196, 0.14); border-color: rgba(128, 203, 196, 0.32); }}
body.force-dark .voice-badge {{ color: #ffb74d !important; background-color: rgba(255, 183, 77, 0.14); border-color: rgba(255, 183, 77, 0.32); }}
body.force-dark .ortho-badge {{ color: #81c784 !important; background-color: rgba(129, 199, 132, 0.14); border-color: rgba(129, 199, 132, 0.32); }}
body:not(.force-dark) {{ background: #f2f2f7; }}
button.toggle-btn {{ background: #0071e3; color: #fff; border: none; border-radius: 6px; padding: 6px 14px; cursor: pointer; font-weight: 600; }}
</style>
</head>
<body>
<div class="preview-toolbar">
  <div><strong>Монгол хэлний тайлбар толь (Я. Цэвэл) v{VERSION}</strong> — Visual Preview ({len(preview_cards)} showcase entries)</div>
  <button class="toggle-btn" onclick="document.body.classList.toggle('force-dark')">Toggle Light / Dark Mode</button>
</div>
<div class="preview-grid">
{cards_html}
</div>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")


def build_tsevel() -> bool:
    """Builds Tsevel Mongolian Explanatory Dictionary (30,626 entries) — v2.0.0."""
    dict_name = "Mongolian-Tsevel-Explanatory"
    out_dir = BUILD_DIR / dict_name
    out_dir.mkdir(parents=True, exist_ok=True)

    tsevel_src = DATA_DIR / "tsevel" / "monmon.txt"
    if not tsevel_src.exists():
        print(f"[-] Tsevel source not found at {tsevel_src}")
        return False

    print(f"[*] Parsing Tsevel data from {tsevel_src}...")
    raw = tsevel_src.read_bytes()
    parts = raw.split(b"\x00")
    entries: list[tuple[str, str]] = []
    for i in range(0, len(parts) - 1, 2):
        word = parts[i].decode("utf-8", errors="replace").strip()
        # Strip stray trailing punctuation OCR artifact (e.g. 'жамъян:')
        word = re.sub(r"[:;]+$", "", word).strip()
        defn = parts[i + 1].decode("utf-8", errors="replace").strip()
        if word and defn:
            entries.append((word, defn))

    print(f"[+] Loaded {len(entries):,} Tsevel entries.")

    # Load UTN #57 Traditional Mongolian script mapping
    bichig_mapping: dict = {}
    bichig_json_path = DATA_DIR / "bichig_mapping.json"
    if bichig_json_path.exists():
        bichig_mapping = json.loads(bichig_json_path.read_text(encoding="utf-8"))
        print(f"[+] Loaded {len(bichig_mapping):,} Traditional Mongolian script mappings.")

    # Load grammar enrichment metadata (POS, valency, case, taxonomy)
    enrichment_map: dict = {}
    enrichment_path = DATA_DIR / "tsevel_grammar_enrichment.json"
    if enrichment_path.exists():
        enrichment_map = json.loads(enrichment_path.read_text(encoding="utf-8"))
        print(f"[+] Loaded {len(enrichment_map):,} grammar enrichment records.")

    # Pass 1: Collect all exact headwords across Tsevel for inflection collision guard
    all_exact_headwords: set[str] = set()
    for word, _ in entries:
        base, expanded, _ = parse_hidden_n_headword(word)
        if base:
            all_exact_headwords.add(base.lower())
        if expanded:
            all_exact_headwords.add(expanded.lower())
        for part in re.split(r"[,/]", word):
            pb, pe, _ = parse_hidden_n_headword(part.strip())
            if pb:
                all_exact_headwords.add(pb.lower())
            if pe:
                all_exact_headwords.add(pe.lower())

    xml_filename = f"{dict_name}.xml"
    xml_path = out_dir / xml_filename
    print(f"[*] Writing Apple Dictionary XML (v{VERSION}): {xml_path}...")

    stats = {
        "entries": 0,
        "bichig": 0,
        "ortho_2018": 0,
        "pos_tagged": 0,
        "case_tagged": 0,
        "total_indices": 0,
        "inflection_indices": 0,
    }
    preview_cards: list[tuple[str, str]] = []
    showcase_seen: set[str] = set()

    with open(xml_path, "w", encoding="utf-8") as out:
        out.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        out.write(
            '<d:dictionary xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:d="http://www.apple.com/DTDs/DictionaryService-1.0.rng">\n'
        )

        for idx, (raw_word, raw_defn) in enumerate(entries):
            entry_id = f"tsevel_{idx + 1}"
            base_word, hidden_n_form, display_word = parse_hidden_n_headword(raw_word)
            title_esc = html.escape(display_word, quote=True)

            # 1. Exact & structural search indices
            indices: set[str] = {display_word}
            if base_word:
                indices.add(base_word)
                indices.add(base_word.lower())
            if hidden_n_form:
                indices.add(hidden_n_form)
                indices.add(hidden_n_form.lower())

            first_comma_part: str | None = None
            for part in re.split(r"[,/]", display_word):
                pb, pe, _ = parse_hidden_n_headword(part.strip())
                if pb:
                    if first_comma_part is None:
                        first_comma_part = pb
                    indices.add(pb)
                    indices.add(pb.lower())
                if pe:
                    indices.add(pe)
                    indices.add(pe.lower())

            lookup_lemma = first_comma_part if ("," in display_word and first_comma_part) else base_word

            # 2. Phase 2: 2018 Orthography normalization & bidirectional lookup aliases
            modern_2018, ortho_indices = get_2018_orthography_info(lookup_lemma)
            if modern_2018:
                stats["ortho_2018"] += 1
            indices.update(ortho_indices)

            # 3. Phase 1: Traditional Mongolian script (UTN #57)
            bichig_data = _lookup_bichig(
                bichig_mapping, lookup_lemma, modern_2018, base_word, hidden_n_form, display_word
            )
            if bichig_data and bichig_data.get("s"):
                stats["bichig"] += 1
                indices.add(bichig_data["s"])

            # 4. Phase 3: Grammatical metadata (POS, voice, valency, case government, taxonomy)
            gmeta = extract_grammatical_metadata(lookup_lemma, raw_defn, enrichment_map)
            if gmeta["pos"]:
                stats["pos_tagged"] += 1
            if gmeta["cases"]:
                stats["case_tagged"] += 1

            # 5. Phase 4: Collision-guarded inflectional + sub-compound indices
            inflections = build_safe_inflection_indices(
                lookup_lemma, hidden_n_form, gmeta["pos"], raw_defn, all_exact_headwords
            )
            stats["inflection_indices"] += len(inflections)
            indices.update(inflections)

            # Filter empty values and deduplicate case-insensitively (Apple DDK index is case-insensitive)
            seen_ci: set[str] = set()
            clean_indices: list[str] = []
            for item in sorted(i.strip() for i in indices if i and i.strip()):
                low = item.lower()
                if low not in seen_ci:
                    seen_ci.add(low)
                    clean_indices.append(item)
            stats["total_indices"] += len(clean_indices)

            # 6. Phase 5: Clean and validate definition XHTML via lxml
            cleaned_html = clean_tsevel_xhtml(raw_defn)
            try:
                frag = lxml.html.fragment_fromstring(cleaned_html, create_parent="div")
                clean_div = lxml.html.tostring(frag, method="xml", encoding="utf-8").decode("utf-8")
                if clean_div.startswith("<div>"):
                    clean_def = '<div class="definition tsevel-body">' + clean_div[5:]
                elif clean_div.startswith("<div "):
                    clean_def = '<div class="definition tsevel-body">' + clean_div[clean_div.find(">") + 1 :]
                else:
                    clean_def = f'<div class="definition tsevel-body">{clean_div}</div>'
            except Exception:
                clean_def = f'<div class="definition tsevel-body"><p>{html.escape(raw_defn)}</p></div>'

            # Build metadata badge ribbon
            badges: list[str] = []
            if gmeta["pos"]:
                badges.append(f'<span class="pos">{html.escape(str(gmeta["pos"]))}</span>')
            if gmeta["voice"]:
                badges.append(f'<span class="voice-badge">{html.escape(str(gmeta["voice"]))}</span>')
            if gmeta["valency"]:
                badges.append(f'<span class="valency">{html.escape(str(gmeta["valency"]))}</span>')
            for ctag in gmeta["cases"]:
                badges.append(f'<span class="case-badge">{html.escape(str(ctag))}</span>')
            if modern_2018:
                badges.append(f'<span class="ortho-badge">2018: {html.escape(modern_2018)}</span>')
            if gmeta["grammar_unit"]:
                badges.append(f'<span class="taxonomy-badge">Хэлзүй: {html.escape(str(gmeta["grammar_unit"]))}</span>')

            badges_html = f'      <div class="meta-badges">{" ".join(badges)}</div>\n' if badges else ""

            # Build inner entry body (also reused for preview.html)
            body_chunks: list[str] = []
            if bichig_data and bichig_data.get("s"):
                bichig_script = html.escape(bichig_data["s"])
                galig = html.escape(bichig_data.get("g", ""))
                galig_span = f' <span class="galig">({galig})</span>' if galig else ""
                body_chunks.append('  <div class="entry-header">\n')
                body_chunks.append(f'    <div class="bichig-column">{bichig_script}</div>\n')
                body_chunks.append('    <div class="header-content">\n')
                body_chunks.append('      <div class="header-row">\n')
                body_chunks.append(f'        <h1>{html.escape(display_word)}{galig_span}</h1>\n')
                body_chunks.append('      </div>\n')
                if badges_html:
                    body_chunks.append(badges_html)
                body_chunks.append('    </div>\n')
                body_chunks.append('  </div>\n')
            else:
                body_chunks.append('  <div class="header-content">\n')
                body_chunks.append(f'    <h1>{html.escape(display_word)}</h1>\n')
                if badges_html:
                    body_chunks.append(badges_html)
                body_chunks.append('  </div>\n')

            body_chunks.append(f'  {clean_def}\n')
            body_chunks.append(
                f'  <div class="source-badge">Я. Цэвэл — Монгол хэлний тайлбар толь • v{VERSION}</div>\n'
            )
            inner_html = "".join(body_chunks)

            out.write(f'<d:entry id="{entry_id}" d:title="{title_esc}">\n')
            for idx_val in clean_indices:
                val_esc = html.escape(idx_val, quote=True)
                out.write(f'  <d:index d:value="{val_esc}" d:title="{title_esc}"/>\n')
            out.write(inner_html)
            out.write("</d:entry>\n")
            stats["entries"] += 1

            # Capture showcase entries for local HTML preview
            if display_word in PREVIEW_SHOWCASE_LEMMAS and display_word not in showcase_seen:
                showcase_seen.add(display_word)
                sample_idx = ", ".join(clean_indices[:8])
                preview_cards.append((f"{display_word}  |  indices ({len(clean_indices)}): {sample_idx}", inner_html))

        out.write("</d:dictionary>\n")

    size_mb = xml_path.stat().st_size / (1024 * 1024)
    print(f"[+] Wrote {xml_path} ({size_mb:.1f} MB)")
    print(
        f"[+] Stats: {stats['entries']:,} entries | {stats['bichig']:,} Bichig | "
        f"{stats['ortho_2018']:,} 2018 ortho badges | {stats['pos_tagged']:,} POS | "
        f"{stats['case_tagged']:,} case-govt | {stats['total_indices']:,} total indices "
        f"(+{stats['inflection_indices']:,} inflections/compounds)"
    )

    # Write Info.plist
    plist_path = out_dir / "Info.plist"
    plist_path.write_text(
        PLIST_TEMPLATE.format(
            dev_region="mn",
            bundle_id="org.tsengel.dictionary.Tsevel-Mongolian-Explanatory",
            display_name="Монгол хэлний тайлбар толь (Цэвэл)",
            bundle_name=dict_name,
            version=VERSION,
            copyright="Cultural Heritage / Public Domain (1966). Renewed &amp; Packaged for Apple macOS by Tsengel (tsengel.de)",
            author="Ya. Tsevel / Tsengel (tsengel.de)",
            index_lang="mn",
            target_lang="mn",
        ),
        encoding="utf-8",
    )
    print(f"[+] Wrote {plist_path} (version {VERSION})")

    # Copy CSS
    css_src = STYLES_DIR / "Dictionary.css"
    shutil.copy(css_src, out_dir / "DefaultStyle.css")
    print("[+] Copied DefaultStyle.css")

    # Write Makefile
    makefile_path = out_dir / "Makefile"
    makefile_path.write_text(
        MAKEFILE_TEMPLATE.format(dict_name=dict_name, dict_src_xml=xml_filename, version=VERSION),
        encoding="utf-8",
    )
    print(f"[+] Wrote {makefile_path}")

    # Write visual Light/Dark HTML preview for browser inspection on Linux
    preview_path = BUILD_DIR / "preview.html"
    _write_visual_preview(preview_cards, css_src.read_text(encoding="utf-8"), preview_path)
    print(f"[+] Wrote visual preview: {preview_path} ({len(preview_cards)} showcase cards)")

    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Apple Dictionary Builder for Mongolian (macOS) — v2.0.0")
    parser.add_argument("--dict", choices=["tsevel"], default="tsevel", help="Which dictionary to build (default: tsevel)")
    args = parser.parse_args()

    print("=" * 68)
    print(f"Apple Dictionary Builder for Mongolian (macOS) v{VERSION} — Tsengel.de")
    print("=" * 68)

    if args.dict == "tsevel" and build_tsevel():
        print("\n[SUCCESS] Apple Dictionary source package generated successfully in ./build/")
    else:
        print("\n[FAILURE] Dictionary failed to build.")
        sys.exit(1)


if __name__ == "__main__":
    main()
