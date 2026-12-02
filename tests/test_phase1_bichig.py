import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from tsevel_grammar import (
    CANONICAL_BICHIG_OVERRIDES,
    detect_harmony,
    harmonic_short_vowel,
    parse_hidden_n_headword,
)


def test_vowel_harmony_front_unrounded_fix():
    assert detect_harmony("гэр") == "front_unrounded"
    assert detect_harmony("хүн") == "front_unrounded"
    assert detect_harmony("морь") == "back_rounded"
    assert detect_harmony("өдөр") == "front_rounded"
    assert detect_harmony("алт") == "back_unrounded"
    assert harmonic_short_vowel("гэр") == "э"
    assert harmonic_short_vowel("өдөр") == "ө"
    assert harmonic_short_vowel("морь") == "о"
    assert harmonic_short_vowel("алт") == "а"


def test_hidden_n_headword_parsing():
    assert parse_hidden_n_headword("алт (н)") == ("алт", "алтан", "алт (н)")
    assert parse_hidden_n_headword("ам (ан) i") == ("ам", "аман", "ам (ан) i")
    assert parse_hidden_n_headword("гурав (гурван)") == ("гурав", "гурван", "гурав (гурван)")
    assert parse_hidden_n_headword("гуталч (ин)") == ("гуталч", "гуталчин", "гуталч (ин)")
    assert parse_hidden_n_headword("алба (н)") == ("алба", "албан", "алба (н)")
    assert parse_hidden_n_headword("хурга (h)") == ("хурга", "хурган", "хурга (н)")
    assert parse_hidden_n_headword("цас (ah) i") == ("цас", "цасан", "цас (ан) i")
    assert parse_hidden_n_headword("сод (oh) i") == ("сод", "содон", "сод (он) i")


def test_bichig_mapping_schema_and_canonical_overrides():
    bichig_path = PROJECT_ROOT / "data" / "bichig_mapping.json"
    assert bichig_path.exists()
    data = json.loads(bichig_path.read_text(encoding="utf-8"))
    assert len(data) >= 27500

    # Every single entry must be a dict with valid Mongolian Unicode script 's' (no bare strings!)
    for k, v in data.items():
        assert isinstance(v, dict), f"Entry {k!r} must be dict, got {type(v)}"
        assert "s" in v and isinstance(v["s"], str) and v["s"].strip(), f"Empty script for {k!r}"
        assert any("\u1820" <= ch <= "\u1878" for ch in v["s"]), f"Non-Mongolian script for {k!r}: {v['s']!r}"

    # Verify canonical UTN #57 overrides
    for word, expected in CANONICAL_BICHIG_OVERRIDES.items():
        assert word in data, f"Missing canonical override: {word}"
        assert data[word]["s"] == expected["s"], f"Mismatch for {word}: {data[word]} != {expected}"
        assert data[word]["g"] == expected["g"]


def test_enrichment_file_generated_and_valid():
    enrich_path = PROJECT_ROOT / "data" / "tsevel_grammar_enrichment.json"
    assert enrich_path.exists()
    data = json.loads(enrich_path.read_text(encoding="utf-8"))
    assert len(data) >= 5000
    assert "унших" in data
    assert "хэлзүй" in data or any("grammar_category" in v for v in data.values())
