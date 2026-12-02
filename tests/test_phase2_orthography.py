import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from tsevel_grammar import (
    ORTHOGRAPHY_1966_TO_2018,
    ORTHOGRAPHY_CANONICAL_ALIASES,
    get_2018_orthography_info,
)


def test_1966_to_2018_forward_mapping():
    modern, idx = get_2018_orthography_info("шавьж")
    assert modern == "шавж"
    assert "шавж" in idx

    modern, idx = get_2018_orthography_info("эрвээхий")
    assert modern == "эрвээхэй"
    assert "эрвээхэй" in idx

    modern, idx = get_2018_orthography_info("мэндчилэх")
    assert modern == "мэндчлэх"
    assert "мэндчлэх" in idx

    modern, idx = get_2018_orthography_info("бодьтой")
    assert modern == "бодитой"
    assert "бодитой" in idx


def test_legacy_reverse_aliases_for_canonical_lemmas():
    modern, idx = get_2018_orthography_info("авчрах")
    assert modern is None
    assert "авчирах" in idx

    modern, idx = get_2018_orthography_info("цээж")
    assert modern is None
    assert "чээж" in idx

    modern, idx = get_2018_orthography_info("гавьяа")
    assert modern is None
    assert "гавъяа" in idx


def test_no_self_mapping_in_orthography_tables():
    for old, new in ORTHOGRAPHY_1966_TO_2018.items():
        assert old != new, f"Self-mapping found: {old}"
    for canon, aliases in ORTHOGRAPHY_CANONICAL_ALIASES.items():
        assert canon not in aliases, f"Canonical word repeated in aliases: {canon}"
