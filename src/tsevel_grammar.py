#!/usr/bin/env python3
"""
Mongolian Grammar & Linguistic Engine for Tsevel Apple Dictionary (v2.0.0)
==========================================================================
Provides:
  - Phase 1: Vowel harmony, hidden-N parsing, UTN #57 Classical Script overrides
  - Phase 2: 2018 State Language Council Orthography normalization & dual indexing
  - Phase 3: POS, verb valency, case government ([+заах], [+өгөх], ...), taxonomy
  - Phase 4: Collision-guarded inflectional indexing for macOS 3-finger Look Up
  - Phase 5: Tsevel XHTML digitization cleanup & OCR domain label badges

Author: Tsengel (tsengel.de | tsengel@tsengel.de)
License: GPLv3
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

# Vowel harmony classes (note: fixes VOWELS_FRONT_UNROUNDED typo from earlier prototype)
VOWELS_BACK_ROUNDED = set("оё")
VOWELS_FRONT_ROUNDED = set("ө")
VOWELS_BACK_UNROUNDED = set("ауяю")
VOWELS_FRONT_UNROUNDED = set("эүе")
ALL_VOWELS = set("аэиоөуүяеёюый")
MASCULINE_VOWELS = VOWELS_BACK_ROUNDED | VOWELS_BACK_UNROUNDED
FEMININE_VOWELS = VOWELS_FRONT_ROUNDED | VOWELS_FRONT_UNROUNDED

# Hand-curated canonical Classical Mongolian script overrides (UTN #57 compliant)
# Always takes highest priority above automatic gege-converter heuristics.
CANONICAL_BICHIG_OVERRIDES: Dict[str, Dict[str, str]] = {
    "алт": {"s": "ᠠᠯᠲᠠ", "g": "alta"},
    "алтан": {"s": "ᠠᠯᠲᠠᠨ", "g": "altan"},
    "билэг": {"s": "ᠪᠢᠯᠢᠭ", "g": "bilig"},
    "од": {"s": "ᠣᠳᠣ", "g": "odo"},
    "монгол": {"s": "ᠮᠣᠩᠭᠣᠯ", "g": "mongγol"},
    "морь": {"s": "ᠮᠣᠷᠢ", "g": "mori"},
    "морин": {"s": "ᠮᠣᠷᠢᠨ", "g": "morin"},
    "хэлзүй": {"s": "ᠬᠡᠯᠡᠨ\u202fᠦ ᠵᠦᠢ", "g": "kelen-ü jüi"},
}

# Latin characters mistakenly OCR'd inside Tsevel parenthetical suffixes
PAREN_OCR_FIX = {
    "ah": "ан",
    "h": "н",
    "oh": "он",
}


def detect_harmony(word: str) -> str:
    """Detect Mongolian vowel harmony class from the rightmost governing vowel."""
    w = word.lower()
    for ch in reversed(w):
        if ch in VOWELS_BACK_ROUNDED:
            return "back_rounded"
        if ch in VOWELS_FRONT_ROUNDED:
            return "front_rounded"
        if ch in VOWELS_BACK_UNROUNDED:
            return "back_unrounded"
        if ch in VOWELS_FRONT_UNROUNDED:
            return "front_unrounded"
    return "front_unrounded"


def harmonic_short_vowel(word: str) -> str:
    """Return the harmonic short connecting vowel (а/э/о/ө) for a Mongolian stem."""
    h = detect_harmony(word)
    return {
        "back_rounded": "о",
        "front_rounded": "ө",
        "back_unrounded": "а",
        "front_unrounded": "э",
    }[h]


def is_masculine(word: str) -> bool:
    """Return True if word takes masculine (back) suffixes (а/о/у/я/ё/ю)."""
    return detect_harmony(word) in ("back_rounded", "back_unrounded")


def strip_homonym_numeral(word: str) -> str:
    """Remove trailing Roman or Arabic homonym marker (e.g. 'ааг ii' -> 'ааг')."""
    return re.sub(r"\s+(?:[iIvVxX]+|\d+)$", "", word).strip()


def parse_hidden_n_headword(raw_headword: str) -> Tuple[str, Optional[str], str]:
    """
    Parse a Tsevel headword that may contain a hidden-N or variant suffix in parentheses.
    Examples:
      'алт (н)'          -> ('алт', 'алтан', 'алт (н)')
      'ам (ан) i'        -> ('ам', 'аман', 'ам (ан) i')
      'гурав (гурван)'   -> ('гурав', 'гурван', 'гурав (гурван)')
      'хурга (h)'        -> ('хурга', 'хурган', 'хурга (н)')
      'морь'             -> ('морь', None, 'морь')

    Returns: (base_lemma, expanded_form_or_None, normalized_display_title)
    """
    display = raw_headword.strip()
    # Fix OCR Latin suffixes inside parentheses for clean display
    def _fix_paren(match: re.Match) -> str:
        inner = match.group(1).strip()
        fixed = PAREN_OCR_FIX.get(inner, inner)
        return f"({fixed})"

    display = re.sub(r"\(([^)]+)\)", _fix_paren, display)
    no_num = strip_homonym_numeral(display)

    m = re.match(r"^(.+?)\s*\(([^)]+)\)\s*$", no_num)
    if not m:
        return no_num, None, display

    base = m.group(1).strip()
    inner = m.group(2).strip()
    if not base:
        return no_num, None, display

    # Full-word replacement (e.g. 'гурав (гурван)', 'хонь (хонин)', 'сэлэм (сэлмэн)')
    if len(inner) >= 3:
        return base, inner, display

    # Single-char hidden-N '(н)'
    if inner == "н":
        if base.endswith("н"):
            return base, base, display
        if base[-1].lower() in ALL_VOWELS:
            return base, base + "н", display
        # Consonant-final stem taking '(н)' e.g. 'алт (н)' -> 'алтан', 'бух (н)' -> 'бухан'
        if base == "хэнгэрэг":
            return base, "хэнгэргэн", display
        return base, base + harmonic_short_vowel(base) + "н", display

    # Short suffix attachment (e.g. 'ан', 'эн', 'он', 'өн', 'ин', 'г', 'ээ')
    return base, base + inner, display
