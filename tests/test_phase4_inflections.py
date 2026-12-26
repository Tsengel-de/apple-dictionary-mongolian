import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from tsevel_grammar import (
    build_safe_inflection_indices,
    extract_sub_compounds,
    generate_noun_inflections,
    generate_verb_inflections,
)


def test_verb_inflections_core_mongolian_verbs():
    f_read = generate_verb_inflections("унших")
    assert {"уншсан", "уншиж", "уншина", "уншдаг", "уншаад", "уншвал", "уншихгүй"}.issubset(f_read)

    f_do = generate_verb_inflections("хийх")
    assert {"хийсэн", "хийж", "хийнэ", "хийдэг", "хийгээд", "хийвэл", "хийхгүй"}.issubset(f_do)

    f_go = generate_verb_inflections("явах")
    assert {"явсан", "явж", "явна", "явдаг", "яваад", "явбал", "явахгүй"}.issubset(f_go)

    f_give = generate_verb_inflections("өгөх")
    assert {"өгсөн", "өгч", "өгнө", "өгдөг", "өгөөд", "өгвөл"}.issubset(f_give)

    f_help = generate_verb_inflections("туслах")
    assert {"тусалсан", "тусалж", "тусална", "туслаад"}.issubset(f_help)


def test_noun_and_hidden_n_inflections():
    f_horse = generate_noun_inflections("морь")
    assert {"морины", "морийг", "моринд", "мориноос", "мориор", "морьтой"}.issubset(f_horse)

    f_gold = generate_noun_inflections("алт", hidden_n_form="алтан")
    assert {"алтан", "алтны", "алтыг", "алтанд", "алтнаас", "алтаар", "алттай"}.issubset(f_gold)

    f_home = generate_noun_inflections("гэр")
    assert {"гэрийн", "гэрийг", "гэрт", "гэрээс", "гэрээр", "гэртэй"}.issubset(f_home)


def test_sub_compound_extraction():
    defn = "<p>яс бүхий; <i>яст жимс;</i> <b>яст мэлхий</b> амьтан; <b>алтан загас</b> (загас).</p>"
    comps = extract_sub_compounds(defn)
    assert "яст мэлхий" in comps
    assert "алтан загас" in comps


def test_collision_guard_blocks_existing_headwords():
    # Suppose 'болно' or 'алтан' already exists as an exact headword elsewhere
    existing = {"унших", "уншсан", "яст мэлхий"}
    safe = build_safe_inflection_indices(
        "унших", None, "үйл үг", "<p><b>яст мэлхий</b></p>", existing
    )
    assert "уншсан" not in safe
    assert "яст мэлхий" not in safe
    assert "уншиж" in safe
