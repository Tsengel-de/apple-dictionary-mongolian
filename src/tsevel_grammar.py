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
    "билиг": {"s": "ᠪᠢᠯᠢᠭ", "g": "bilig"},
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


# ==============================================================================
# PHASE 2: 2018 State Language Council Orthography Normalization & Dual Indexing
# ==============================================================================

# 1966 Tsevel headword -> 2018 State Language Council canonical spelling
# (Adds 2018 search index AND displays a '2018 зөв бичиг' badge on the entry)
ORTHOGRAPHY_1966_TO_2018: Dict[str, str] = {
    "шавьж": "шавж",
    "эрвээхий": "эрвээхэй",
    "бодьтой": "бодитой",
    "билиг": "билэг",
    "билиггүй": "билэггүй",
    "билигт": "билэгт",
    "билигтэй": "билэгтэй",
    "билчээр": "бэлчээр",
    "билчир": "бэлчир",
    "бэлэгдэл": "бэлгэдэл",
    "бэлэгдэх": "бэлгэдэх",
    "бэлэгшээх": "бэлгэшээх",
    "гариг": "гараг",
    "дугариг": "дугараг",
    "дугариглах": "дугараглах",
    "цагариг": "цагараг",
    "цагариглах": "цагараглах",
    "мэндчилэх": "мэндчлэх",
    "ардчилах": "ардчлах",
    "автоматчилах": "автоматчлах",
    "урьдчилах": "урьдчлах",
    "нууцчилах": "нууцчлах",
    "хямдчилах": "хямдчлах",
    "хятадчилах": "хятадчлах",
    "товъёг": "товьёг",
    "товьёог": "товьёг",
    "биндэръяа": "биндэрьяа",
    "овъёс": "овьёос",
    "овёос": "овьёос",
    "овъёос": "овьёос",
    "сувъект": "субъект",
    "ахасчилах": "ахасчлах",
    "аврага": "аварга",
    "авилга": "авлига",
    "айхавтар": "айхтар",
    "байцаа": "байцай",
    "бөжин": "бүжин",
    "гольдрол": "голдирол",
    "олонхи": "олонх",
    "сумъяа": "сумьяа",
    "адъяа": "адьяа",
    "компьютерийн": "компьютерын",
    "интернет": "интернэт",
    "програм": "программ",
    "станция": "станц",
    "комиссия": "комисс",
    "инновация": "инновац",
    "корпорация": "корпорац",
    "лекция": "лекц",
    "компания": "компани",
    "лаборатория": "лаборатори",
    "технология": "технологи",
    "стратегия": "стратеги",
    "экология": "экологи",
    "профессия": "професс",
    "миссия": "мисс",
    "сессия": "сесс",
    "пенсия": "пенс",
    "концепция": "концепц",
    "информация": "информац",
    "организация": "организац",
    "серия": "сери",
    "демократия": "демократи",
}

# Canonical Tsevel headword -> common non-standard / legacy lookup variants
# (Allows macOS 3-finger Look Up to resolve older texts to canonical Tsevel entries)
ORTHOGRAPHY_CANONICAL_ALIASES: Dict[str, List[str]] = {
    "авчрах": ["авчирах"],
    "сурталчлах": ["сурталчилах"],
    "цээж": ["чээж"],
    "цээжлэх": ["чээжлэх"],
    "байгууллага": ["байгуулага"],
    "идэвх": ["идэвхи"],
    "идэвхтэй": ["идэвхитэй"],
    "түвшин": ["төвшин"],
    "бодит": ["бодот"],
    "учрах": ["учирах"],
    "учрал": ["учирал"],
    "нэвтрэх": ["нэвтэрэх"],
    "мэдрэх": ["мэдэрэх"],
    "хүндрэх": ["хүндэрэх"],
    "аврах": ["аварах"],
    "хөдлөх": ["хөдөлөх"],
    "туслах": ["тусалах"],
    "уучлах": ["уучилах"],
    "эмчлэх": ["эмчилэх"],
    "шинжлэх": ["шинжилэх"],
    "үргэлжлэх": ["үргэлжилэх"],
    "зөвлөгөө": ["зөвөлгөө"],
    "төлөвлөгөө": ["төлөвөлгөө"],
    "гавьяа": ["гавъяа"],
    "авьяас": ["авъяс", "авъяас"],
    "харьяа": ["харъяа"],
    "томьёо": ["томъёо"],
}


def get_2018_orthography_info(base_lemma: str) -> Tuple[Optional[str], Set[str]]:
    """
    Given a cleaned Tsevel base lemma, return:
      (modern_2018_badge_form_or_None, set_of_extra_orthography_search_indices)
    """
    key = base_lemma.strip().lower()
    extra_indices: Set[str] = set()
    modern_form: Optional[str] = None

    if key in ORTHOGRAPHY_1966_TO_2018:
        modern_form = ORTHOGRAPHY_1966_TO_2018[key]
        extra_indices.add(modern_form)

    if key in ORTHOGRAPHY_CANONICAL_ALIASES:
        for alias in ORTHOGRAPHY_CANONICAL_ALIASES[key]:
            extra_indices.add(alias)

    return modern_form, extra_indices


# ==============================================================================
# PHASE 3: Grammatical Metadata (POS, Voice, Valency, Case Government, Taxonomy)
# ==============================================================================

POS_EN_TO_MN: Dict[str, str] = {
    "noun": "нэр үг",
    "n": "нэр үг",
    "n.": "нэр үг",
    "verb": "үйл үг",
    "v": "үйл үг",
    "v.": "үйл үг",
    "adj": "тэмдэг нэр",
    "adjective": "тэмдэг нэр",
    "adv": "дайвар үг",
    "adverb": "дайвар үг",
    "pron": "төлөөний үг",
    "pronoun": "төлөөний үг",
    "num": "тооны нэр",
    "numeral": "тооны нэр",
    "conj": "холбоос үг",
    "postp": "дагавар үг",
    "prep": "дагавар үг",
    "part": "сул үг",
    "particle": "сул үг",
    "intj": "аялга үг",
    "interjection": "аялга үг",
}

# Mongolian Case Government Gold Standard (from open-mongolian-dictionary Phase 2)
CASE_GOVERNMENT: Dict[str, Set[str]] = {
    "[+заах]": {
        "унших", "авах", "хийх", "үзэх", "идэх", "уух", "хайрлах", "хүндэтгэх",
        "олох", "мэдэх", "зурах", "барих", "таних", "бичих", "нээх", "хаах",
        "алах", "худалдах", "сонсох", "хүсэх", "хүлээх", "хайх", "баривчлах",
        "хорих", "цохих", "хайчлах", "таслах", "дэмжих", "хамгаалах", "дуусгах",
        "өөрчлөх", "шинэчлэх", "өгөх", "авчрах", "эвдэх", "бүтээх",
        "өгүүлэх", "шийдэх", "сонгох", "шалгах", "уншуулах", "байгуулах", "зохиох",
    },
    "[+өгөх]": {
        "туслах", "найдах", "суух", "итгэх", "хүрэх", "дурлах", "хандах",
        "үзүүлэх", "заах", "таалагдах", "зориулах", "байх", "орох", "хэлэх",
        "ярих", "захирагдах", "зочлох", "хариулах", "талархах", "үйлчлэх",
        "хамаарах", "холбогдох", "очих", "ирэх", "нөлөөлөх",
    },
    "[+гарах]": {
        "айх", "гарах", "буцах", "зугтах", "салах", "татгалзах", "хөндийрөх",
        "эхлэх", "шалтгаалах", "ичих", "эмээх", "залхах",
        "чөлөөлөгдөх", "ялгарах", "сонгогдох", "сэргийлэх", "хамгаалах",
    },
    "[+хамтрах]": {
        "уулзах", "ярилцах", "зөвлөлдөх", "тэмцэлдэх", "тохиролцох",
        "холбогдох", "өрсөлдөх", "хамтрах", "танилцах", "маргалдах",
    },
    "[+үйлдэх]": {
        "хооллох", "бахдах", "бахархах", "амьдрах", "дүүрэх", "баяжих",
        "чимэх", "баясах", "баярлах",
    },
}

VERB_TO_CASES: Dict[str, List[str]] = {}
for _case_tag, _verbs in CASE_GOVERNMENT.items():
    for _v in _verbs:
        VERB_TO_CASES.setdefault(_v, []).append(_case_tag)

# Unambiguous productive Mongolian verbal endings
PRODUCTIVE_VERB_SUFFIX_RE = re.compile(
    r"(?:уулах|үүлэх|лгах|лгэх|лгох|лгөх|гдах|гдэх|гдох|гдөх|лцах|лцэх|лцох|лцөх|"
    r"лдах|лдэх|лдох|лдөх|лах|лэх|лох|лөх|дах|дэх|дох|дөх|тах|тэх|тох|төх|"
    r"жих|ших|рах|рэх|рох|рөх|чих|члах|члэх|члох|члөх|гнах|гнэх|гнох|гнөх)$"
)

VOICE_PATTERNS: List[Tuple[str, str]] = [
    ("үйлдүүлэх хэв", "үйлдүүлэх хэв"),
    ("үйлдэгдэх хэв", "үйлдэгдэх хэв"),
    ("үйлдэлцэх хэв", "үйлдэлцэх хэв"),
    ("үйлдэлдэх хэв", "үйлдэлдэх хэв"),
]


def extract_grammatical_metadata(
    base_lemma: str,
    raw_defn: str,
    enrichment_map: Dict[str, Dict[str, str]],
) -> Dict[str, object]:
    """
    Combine precomputed enrichment metadata (open-mongolian-dictionary + Sovereign
    Grammar Corpus) with Tsevel internal linguistic cues to produce structured
    grammatical metadata for rendering badges.
    """
    key = base_lemma.strip().lower()
    enriched = enrichment_map.get(key, {})
    defn_low = raw_defn.lower()

    meta: Dict[str, object] = {
        "pos": None,
        "voice": None,
        "valency": enriched.get("valency") or None,
        "cases": [],
        "ipa": enriched.get("ipa") or None,
        "grammar_category": enriched.get("grammar_category") or None,
        "grammar_unit": enriched.get("grammar_unit") or None,
    }

    # 1. Explicit Tsevel internal grammatical cues (highest authority for this specific homonym!)
    for needle, label in VOICE_PATTERNS:
        if needle in defn_low:
            meta["voice"] = label
            meta["pos"] = "үйл үг"
            break

    if not meta["pos"]:
        defn_head = defn_low[:160]
        if "сул үг" in defn_head:
            meta["pos"] = "сул үг"
        elif "аялга үг" in defn_head:
            meta["pos"] = "аялга үг"
        elif "холбоос үг" in defn_head:
            meta["pos"] = "холбоос үг"

    # 2. POS from enrichment map (translated to Mongolian label)
    if not meta["pos"] and enriched.get("pos"):
        raw_pos = enriched["pos"].strip().lower()
        meta["pos"] = POS_EN_TO_MN.get(raw_pos, raw_pos)

    # 3. Fallback POS inference from productive Mongolian verbal suffixes
    if not meta["pos"]:
        if len(key) >= 4 and PRODUCTIVE_VERB_SUFFIX_RE.search(key):
            meta["pos"] = "үйл үг"

    # 4. Case government ([+заах], [+өгөх], ...)
    cases: List[str] = []
    if enriched.get("case"):
        for c in str(enriched["case"]).split():
            if c and c not in cases:
                cases.append(c)
    for c in VERB_TO_CASES.get(key, []):
        if c not in cases:
            cases.append(c)
    meta["cases"] = cases

    # If a verb has case government, ensure POS is 'үйл үг'
    if cases and not meta["pos"]:
        meta["pos"] = "үйл үг"

    return meta


# ==============================================================================
# PHASE 4: Vowel-Harmony Inflectional Lookup Indexing & Sub-Compound Extraction
# ==============================================================================

LONG_VOWEL_OR_DIPH = (
    "аа", "ээ", "оо", "өө", "уу", "үү", "ий",
    "ай", "эй", "ой", "уй", "үй", "яа", "еэ", "ёо", "юу", "юү",
)
DATIVE_T_CONSONANTS = set("вгрсд")
SOFT_OR_G_CONSONANTS = set("жчшгьк")
BOLD_PHRASE_RE = re.compile(r"<b>([^<]{3,60})</b>", re.IGNORECASE)
PURE_CYRILLIC_PHRASE_RE = re.compile(r"^[а-яёөү]+(?:\s+[а-яёөү]+){1,3}$")


def generate_verb_inflections(lemma: str) -> Set[str]:
    """
    Generate high-frequency conjugated/participle/converb forms for a Mongolian -х verb
    so macOS 3-finger Look Up resolves real text (e.g. 'уншсан' -> 'унших').
    """
    w = lemma.strip().lower()
    if len(w) < 3 or not w.endswith("х"):
        return set()

    forms: Set[str] = {w + "гүй"}
    raw_stem = w[:-1]
    v = harmonic_short_vowel(w)
    vv = v * 2

    # Case A: Stem ends in long vowel or diphthong (e.g. хийх, суух, нээх, байх, даах, айх)
    if raw_stem.endswith(LONG_VOWEL_OR_DIPH):
        s = raw_stem
        forms.update({
            s + "с" + v + "н",
            s + "д" + v + "г",
            s + "н" + v,
            s + "ж",
            s + "г" + vv + "д",
            s + "в" + v + "л",
        })
        return forms

    # Case B: Stem ends in single connecting vowel (а/э/о/ө/и) after a consonant
    # e.g. унших -> унш, явах -> яв, өгөх -> өг, бичих -> бич, үзэх -> үз, болох -> бол
    if len(raw_stem) >= 3 and raw_stem[-1] in "аэоөи" and raw_stem[-2] not in ALL_VOWELS:
        conn_v = raw_stem[-1]
        c_stem = raw_stem[:-1]
        last_c = c_stem[-1]

        # Avoid ugly illegal 3-consonant clusters like 'тусл' (when stem underwent vowel syncope: туслах -> тусал)
        if len(c_stem) >= 3 and c_stem[-1] in "лрнм" and c_stem[-2] not in ALL_VOWELS and c_stem[-3] in ALL_VOWELS:
            # Restore syncopated vowel before л/р/н/м: тусл -> тусал, хөдл -> хөдөл, авр -> авар
            ep_stem = c_stem[:-1] + v + c_stem[-1]
            forms.update({
                ep_stem + "с" + v + "н",
                ep_stem + "д" + v + "г",
                ep_stem + "н" + v,
                ep_stem + "ж",
                c_stem + vv + "д",
                ep_stem + "б" + v + "л",
            })
            return forms

        forms.add(c_stem + "с" + v + "н")
        forms.add(c_stem + "д" + v + "г")
        forms.add(c_stem + vv + "д")

        # Present-future -нV: after ж/ч/ш with -их keep 'и' (уншина, бичнэ/бичинэ)
        if conn_v == "и" and last_c in "ш":
            forms.add(c_stem + "ин" + v)
        forms.add(c_stem + "н" + v)

        # Converb -ж / -ч
        if conn_v == "и" and last_c in "жчш":
            forms.add(c_stem + "иж")
        elif last_c in "зсдтц":
            forms.add(c_stem + v + "ж")
        else:
            forms.add(c_stem + "ж")
        if last_c in "вгрс":
            forms.add(c_stem + "ч")

        # Conditional -вVл / -бVл
        if last_c in "влмн":
            forms.add(c_stem + "б" + v + "л")
        else:
            forms.add(c_stem + "в" + v + "л")

    return forms


def generate_noun_inflections(base_lemma: str, hidden_n_form: Optional[str] = None) -> Set[str]:
    """
    Generate core Mongolian case forms (genitive, accusative, dative, ablative,
    instrumental, comitative) for nouns and hidden-N stems.
    """
    w = base_lemma.strip().lower()
    if len(w) < 2 or " " in w or "-" in w:
        return set()

    forms: Set[str] = set()
    v = harmonic_short_vowel(w)
    vv = v * 2
    masc = is_masculine(w)
    com_v = "о" if detect_harmony(w) == "back_rounded" else ("а" if masc else "э")

    # Comitative (-тай/-тэй/-той) attaches directly to base lemma
    forms.add(w + "т" + com_v + "й")

    # Determine oblique stem when hidden-N or soft-sign (-ь) is present
    if w.endswith("ь"):
        stem_i = w[:-1] + "и"
        forms.update({
            stem_i + "ны",
            stem_i + "йг",
            stem_i + "нд",
            stem_i + "ноос" if detect_harmony(w) == "back_rounded" else stem_i + "н" + vv + "с",
            stem_i + v + "р",
        })
        if not masc:
            forms.add(stem_i + "ний")

    if hidden_n_form:
        hn = hidden_n_form.strip().lower()
        if hn and hn != w:
            forms.add(hn)
            hn_v = harmonic_short_vowel(hn)
            hn_vv = hn_v * 2
            hn_masc = is_masculine(hn)
            forms.update({
                hn + ("ы" if hn_masc else "ий"),
                hn + "д",
                hn + hn_vv + "с",
                hn + hn_vv + "р",
            })
            # Also syncopated -ны/-ний/-наас/-нээс for consonant + (н) e.g. алт -> алтны, алтнаас
            if w[-1] not in ALL_VOWELS:
                forms.update({
                    w + ("ны" if masc else "ний"),
                    w + ("ыг" if masc else "ийг"),
                    w + "н" + vv + "с",
                    w + vv + "р",
                })
            return forms

    # Regular vowel-final vs consonant-final noun declension
    if w.endswith(LONG_VOWEL_OR_DIPH):
        forms.update({
            w + ("гийн" if not masc else "ны"),
            w + "г",
            w + "д",
            w + "г" + vv + "с",
            w + "г" + vv + "р",
        })
    elif w[-1] in ALL_VOWELS:
        forms.update({
            w + ("гийн" if not masc else "ны"),
            w + "г",
            w + "д",
            w + vv + "с" if w[-1] != v else w + "г" + vv + "с",
        })
    else:
        last_c = w[-1]
        if last_c == "н":
            forms.update({
                w + ("ы" if masc else "ий"),
                w + ("ыг" if masc else "ийг"),
                w + "д",
                w + vv + "с",
                w + vv + "р",
            })
        else:
            use_i = (not masc) or (last_c in SOFT_OR_G_CONSONANTS)
            forms.add(w + ("ийн" if use_i else "ын"))
            forms.add(w + ("ийг" if use_i else "ыг"))
            forms.add(w + ("т" if last_c in DATIVE_T_CONSONANTS else "д"))
            forms.add(w + vv + "с")
            forms.add(w + vv + "р")

    return forms


def extract_sub_compounds(raw_defn: str, max_compounds: int = 8) -> Set[str]:
    """
    Extract clean 2-4 word bolded Mongolian compound phrases from a Tsevel definition
    (e.g. '<b>алтан загас</b>', '<b>аман хуур</b>', '<b>яст мэлхий</b>').
    """
    compounds: Set[str] = set()
    for m in BOLD_PHRASE_RE.finditer(raw_defn):
        phrase = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        phrase = phrase.strip(".,;:!?()\"'«»")
        if PURE_CYRILLIC_PHRASE_RE.match(phrase):
            compounds.add(phrase)
            if len(compounds) >= max_compounds:
                break
    return compounds


def build_safe_inflection_indices(
    base_lemma: str,
    hidden_n_form: Optional[str],
    pos: Optional[str],
    raw_defn: str,
    all_exact_headwords: Set[str],
) -> Set[str]:
    """
    Generate collision-guarded inflectional + sub-compound search indices for an entry.
    Never adds a candidate that collides with an existing exact headword in Tsevel.
    """
    candidates: Set[str] = set()
    if pos == "үйл үг" and base_lemma.lower().endswith("х"):
        candidates.update(generate_verb_inflections(base_lemma))
    elif pos == "нэр үг" or hidden_n_form is not None:
        candidates.update(generate_noun_inflections(base_lemma, hidden_n_form))

    candidates.update(extract_sub_compounds(raw_defn))

    # Strict collision guard: never hijack another entry's exact headword
    base_low = base_lemma.lower()
    safe = {
        c for c in candidates
        if c and c != base_low and c not in all_exact_headwords
    }
    return safe


# ==============================================================================
# PHASE 5: Tsevel XHTML Digitization Cleanup & OCR-Spaced Domain Label Badges
# ==============================================================================

SPACED_DOMAIN_LABELS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"\bа\s+м\s+ь\s+т\s+а\s+н\b"), "амьтан"),
    (re.compile(r"\bу\s+р\s+г\s+а\s+м\s+а\s+л\b"), "ургамал"),
    (re.compile(r"\bз\s+ү\s+й\s+р\b"), "зүйр"),
    (re.compile(r"\bш\s+и\s+л\s+ж\b"), "шилж"),
    (re.compile(r"\bх\s+у\s+у\s+ч\b"), "хууч"),
    (re.compile(r"\bх\s+ө\s+г\s+ж\s+и\s+м\b"), "хөгжим"),
    (re.compile(r"\bш\s+а\s+ш\s+и\s+н\b"), "шашин"),
    (re.compile(r"\bа\s+н\s+а\s+г\s+а\s+а\s+х\b"), "анагаах"),
    (re.compile(r"\bх\s+ү\s+н\s+д\s+э\s+т\b"), "хүндэт"),
    (re.compile(r"\bя\s+р\s+и\s+а\b"), "яриа"),
]

INLINE_NUM_SENSE_RE = re.compile(r"([;:])\s+(\d+)\.\s+")


def clean_tsevel_xhtml(raw_defn: str) -> str:
    """
    Clean raw digitization HTML glitches in Tsevel definitions while faithfully
    preserving Ya. Tsevel's wording.
    """
    s = raw_defn.strip()

    # 1. Remove duplicate closing </p></p> tags
    s = re.sub(r"(</p>\s*){2,}", "</p>", s, flags=re.IGNORECASE)

    # 2. Remove redundant <br/> around list/block tags and collapse multiple <br/>
    s = re.sub(r"(<(?:ol|ul|li|p)>)\s*(?:<br\s*/?>\s*)+", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:<br\s*/?>\s*)+(</(?:ol|ul|li|p)>)", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"(</(?:ol|ul|li|p)>)\s*(?:<br\s*/?>\s*)+(<(?:ol|ul|li|p)>)", r"\1\2", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:<br\s*/?>\s*){2,}", "<br />", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:<br\s*/?>\s*)+$", "", s, flags=re.IGNORECASE)

    # 3. Convert OCR-spaced domain markers (e.g. 'а м ь т а н', 'з ү й р') into semantic badges
    for pat, label in SPACED_DOMAIN_LABELS:
        s = pat.sub(f'<span class="domain-badge">{label}</span>', s)

    # 4. Split inline numbered senses inside <li>...; 2. ...</li> into proper <li> items
    def _split_li(match: re.Match) -> str:
        inner = match.group(1)
        if not INLINE_NUM_SENSE_RE.search(inner):
            return match.group(0)
        parts = INLINE_NUM_SENSE_RE.split(inner)
        # parts = [seg0, punct1, num1, seg1, punct2, num2, seg2, ...]
        items = [parts[0].strip() + parts[1]]
        for idx in range(3, len(parts), 3):
            seg = parts[idx].strip()
            if idx + 1 < len(parts):
                seg += parts[idx + 1]
            if seg:
                items.append(seg)
        return "".join(f"<li>{item}</li>" for item in items if item)

    s = re.sub(r"<li>(.*?)</li>", _split_li, s, flags=re.IGNORECASE | re.DOTALL)
    return s
