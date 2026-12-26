#!/usr/bin/env python3
"""
Tsevel Grammar & UTN #57 Classical Script Enrichment Builder (Phase 1-3 Data)
=============================================================================
Builds self-contained enrichment artifacts inside apple-dictionary-mongolian/data/:
  1. data/bichig_mapping.json
     Priority order (highest wins):
       a) CANONICAL_BICHIG_OVERRIDES (hand-curated UTN #57)
       b) Sovereign Mongolian Grammar Corpus (mongolian_grammar_master.jsonl, 5,970 entries)
       c) open-mongolian-dictionary validated Classical Script (mn_en.jsonl)
       d) @gege-mn/gege-converter automatic base mapping
  2. data/tsevel_grammar_enrichment.json
     Compact per-lemma metadata (pos, valency, case, grammar_category, grammar_unit, ipa)
     sourced from open-mongolian-dictionary + Sovereign Grammar Corpus so GitHub Actions
     can build deterministically without checking out sibling repositories.

Author: Tsengel (tsengel.de | tsengel@tsengel.de)
License: GPLv3
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LANG_DEV_ROOT = PROJECT_ROOT.parent
DATA_DIR = PROJECT_ROOT / "data"

TSEVEL_PATH = DATA_DIR / "tsevel" / "monmon.txt"
BICHIG_PATH = DATA_DIR / "bichig_mapping.json"
ENRICHMENT_OUT = DATA_DIR / "tsevel_grammar_enrichment.json"

GRAMMAR_CORPUS_PATH = (
    LANG_DEV_ROOT
    / "mongolian-ai-language-platform"
    / "data"
    / "gold_standards"
    / "mongolian_grammar_corpus"
    / "mongolian_grammar_master.jsonl"
)
OPEN_DICT_MN_EN_PATH = (
    LANG_DEV_ROOT / "open-mongolian-dictionary" / "data" / "processed" / "mn_en.jsonl"
)

sys.path.insert(0, str(PROJECT_ROOT / "src"))
from tsevel_grammar import CANONICAL_BICHIG_OVERRIDES, parse_hidden_n_headword

# Valid Mongolian Unicode block (U+1800..U+18AF) + NNBSP (U+202F) + MVS (U+180E) + spaces/hyphens
MONGOLIAN_SCRIPT_RE = re.compile(r"^[\u1800-\u18AF\u202F\u200C\u200D\s\-]+$")


def is_valid_utn57_bichig(script: str) -> bool:
    if not script or not script.strip():
        return False
    # Must contain at least one Mongolian letter U+1820..U+1878
    if not any("\u1820" <= ch <= "\u1878" for ch in script):
        return False
    return bool(MONGOLIAN_SCRIPT_RE.match(script))


def load_tsevel_lemmas() -> set[str]:
    raw = TSEVEL_PATH.read_bytes().split(b"\x00")
    lemmas: set[str] = set()
    for i in range(0, len(raw) - 1, 2):
        w = raw[i].decode("utf-8", errors="replace").strip()
        if not w:
            continue
        base, expanded, _ = parse_hidden_n_headword(w)
        if base:
            lemmas.add(base.lower())
        if expanded:
            lemmas.add(expanded.lower())
        for part in re.split(r"[,/]", w):
            pb, pe, _ = parse_hidden_n_headword(part.strip())
            if pb:
                lemmas.add(pb.lower())
            if pe:
                lemmas.add(pe.lower())
    return lemmas


def main() -> None:
    lemmas = load_tsevel_lemmas()
    print(f"[*] Loaded {len(lemmas):,} unique Tsevel base/hidden-N lemmas.")

    # 1. Start from existing bichig_mapping.json (normalizing any string entries to dicts)
    bichig: dict[str, dict[str, str]] = {}
    if BICHIG_PATH.exists():
        raw_bichig = json.loads(BICHIG_PATH.read_text(encoding="utf-8"))
        for k, v in raw_bichig.items():
            kl = k.strip().lower()
            if isinstance(v, str) and is_valid_utn57_bichig(v):
                bichig[kl] = {"s": v.strip(), "g": ""}
            elif isinstance(v, dict) and is_valid_utn57_bichig(v.get("s", "")):
                bichig[kl] = {"s": v["s"].strip(), "g": (v.get("g") or "").strip()}
    print(f"[+] Base bichig entries loaded & normalized: {len(bichig):,}")

    enrichment: dict[str, dict[str, str]] = {}

    # 2. Layer open-mongolian-dictionary (POS, valency, case, ipa, validated bichig)
    open_dict_bichig_added = 0
    open_dict_meta_added = 0
    if OPEN_DICT_MN_EN_PATH.exists():
        for line in OPEN_DICT_MN_EN_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            w = (obj.get("word") or "").strip().lower()
            if not w or w not in lemmas:
                continue

            entry_meta: dict[str, str] = {}
            if obj.get("pos"):
                entry_meta["pos"] = str(obj["pos"]).strip()
            if obj.get("valency"):
                entry_meta["valency"] = str(obj["valency"]).strip()
            if obj.get("case"):
                entry_meta["case"] = str(obj["case"]).strip()
            if obj.get("ipa"):
                entry_meta["ipa"] = str(obj["ipa"]).strip()
            if entry_meta:
                enrichment[w] = entry_meta
                open_dict_meta_added += 1

            # Only fill bichig from open-mongolian-dictionary if valid and missing or lacking galig
            bs = (obj.get("bichig") or "").strip()
            bg = (obj.get("galig") or obj.get("romanization") or "").strip()
            if is_valid_utn57_bichig(bs) and (w not in bichig or not bichig[w].get("g")):
                bichig[w] = {"s": bs, "g": bg}
                open_dict_bichig_added += 1
        print(
            f"[+] open-mongolian-dictionary: {open_dict_meta_added:,} lemma metadata entries, "
            f"{open_dict_bichig_added:,} bichig fills."
        )
    else:
        print(f"[!] Sibling open-mongolian-dictionary not found at {OPEN_DICT_MN_EN_PATH}; skipping.")

    # 3. Layer Sovereign Mongolian Grammar Corpus (UTN #57 authoritative Classical Script & taxonomy)
    grammar_bichig_upgraded = 0
    grammar_tax_added = 0
    if GRAMMAR_CORPUS_PATH.exists():
        for line in GRAMMAR_CORPUS_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            cyr = (obj.get("cyrillic") or "").strip().lower()
            if not cyr:
                continue
            trad = (obj.get("traditional_script") or "").strip()
            rom = (obj.get("romanization") or "").strip()

            # Upgrade bichig for any single-word or exact-matched Tsevel lemma
            if cyr in lemmas and is_valid_utn57_bichig(trad):
                bichig[cyr] = {"s": trad, "g": rom}
                grammar_bichig_upgraded += 1

                meta = enrichment.setdefault(cyr, {})
                cat = (obj.get("category") or "").strip()
                unit = (obj.get("unit_title") or "").strip()
                if cat:
                    meta["grammar_category"] = cat
                if unit:
                    meta["grammar_unit"] = unit
                grammar_tax_added += 1
        print(
            f"[+] Sovereign Grammar Corpus: {grammar_bichig_upgraded:,} UTN #57 Bichig upgrades, "
            f"{grammar_tax_added:,} grammar taxonomy tags."
        )
    else:
        print(f"[!] Sovereign Grammar Corpus not found at {GRAMMAR_CORPUS_PATH}; skipping.")

    # 4. Apply top-priority hand-curated CANONICAL_BICHIG_OVERRIDES
    for k, v in CANONICAL_BICHIG_OVERRIDES.items():
        bichig[k.lower()] = {"s": v["s"], "g": v["g"]}

    # Write deterministic sorted outputs
    BICHIG_PATH.write_text(
        json.dumps(dict(sorted(bichig.items())), ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    ENRICHMENT_OUT.write_text(
        json.dumps(dict(sorted(enrichment.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    covered = sum(1 for w in lemmas if w in bichig)
    print(f"[+] Final bichig_mapping.json: {len(bichig):,} entries (covers {covered:,}/{len(lemmas):,} = {covered/len(lemmas)*100:.1f}% of Tsevel lemmas)")
    print(f"[+] Final tsevel_grammar_enrichment.json: {len(enrichment):,} enriched lemmas")


if __name__ == "__main__":
    main()
