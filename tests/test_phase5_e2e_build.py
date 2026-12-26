import plistlib
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = PROJECT_ROOT / "build" / "Mongolian-Tsevel-Explanatory"
XML_PATH = BUILD_DIR / "Mongolian-Tsevel-Explanatory.xml"
PLIST_PATH = BUILD_DIR / "Info.plist"
CSS_PATH = BUILD_DIR / "DefaultStyle.css"

NS_D = "{http://www.apple.com/DTDs/DictionaryService-1.0.rng}"


def test_build_outputs_exist_and_version_is_2_0_0():
    assert XML_PATH.exists(), "XML not built — run `python3 src/build_dictionary.py --dict tsevel` first"
    assert PLIST_PATH.exists()
    assert CSS_PATH.exists()

    plist = plistlib.loads(PLIST_PATH.read_bytes())
    assert plist["CFBundleShortVersionString"] == "2.0.0"
    assert plist["CFBundleIdentifier"] == "org.tsengel.dictionary.Tsevel-Mongolian-Explanatory"


def test_full_xml_well_formed_and_linguistic_lookups():
    """
    Stream-parse the entire generated Apple Dictionary XML (all 30,626 entries)
    and verify structural validity + real lookup resolution across all 5 phases.
    """
    entry_count = 0
    seen_ids = set()
    index_to_titles: dict[str, set[str]] = {}
    sample_entries_xml: dict[str, str] = {}

    watched_titles = {
        "алт (н)",
        "шавьж",
        "эрвээхий",
        "мэндчилэх",
        "унших",
        "туслах",
        "айх",
        "ясжуулах",
        "монгол",
        "авчрах",
        "яст",
    }

    for event, elem in ET.iterparse(str(XML_PATH), events=("end",)):
        if elem.tag == f"{NS_D}entry":
            entry_count += 1
            eid = elem.attrib.get("id", "")
            title = elem.attrib.get(f"{NS_D}title", "")
            assert eid and eid not in seen_ids, f"Invalid or duplicate entry id: {eid}"
            seen_ids.add(eid)
            assert title, f"Empty d:title on entry {eid}"

            # No leftover Latin-paren OCR bugs in display titles
            assert "(ah)" not in title and "(oh)" not in title and "(h)" not in title, f"OCR paren in title: {title}"
            assert not title.endswith(":"), f"Trailing colon in title: {title}"

            entry_indices = []
            for idx_el in elem.findall(f"{NS_D}index"):
                val = idx_el.attrib.get(f"{NS_D}value", "")
                assert val.strip(), f"Empty d:index value in entry {eid}"
                entry_indices.append(val)
                index_to_titles.setdefault(val, set()).add(title)
            assert entry_indices, f"Entry {eid} has zero search indices"

            if title in watched_titles and title not in sample_entries_xml:
                sample_entries_xml[title] = ET.tostring(elem, encoding="unicode")

            elem.clear()

    # 1. Entry count intact
    assert entry_count == 30626, f"Expected 30,626 Tsevel entries, got {entry_count}"

    # 2. Phase 1: Canonical UTN #57 Bichig & Hidden-N lookup
    assert "алт (н)" in index_to_titles.get("алт", set())
    assert "алт (н)" in index_to_titles.get("алтан", set())
    assert "ᠠᠯᠲᠠ" in sample_entries_xml["алт (н)"]
    assert "ᠮᠣᠩᠭᠣᠯ" in sample_entries_xml["монгол"]

    # 3. Phase 2: 2018 Orthography dual lookup + inline badge
    assert "шавьж" in index_to_titles.get("шавж", set())
    assert "2018: шавж" in sample_entries_xml["шавьж"]
    assert "билиг i" in index_to_titles.get("билэг", set())
    assert "билчээр" in index_to_titles.get("бэлчээр", set())
    assert "бэлэгдэл" in index_to_titles.get("бэлгэдэл", set())
    assert "эрвээхий i" in index_to_titles.get("эрвээхэй", set())
    assert "мэндчилэх" in index_to_titles.get("мэндчлэх", set())
    assert "авчрах" in index_to_titles.get("авчирах", set())

    # 4. Phase 3: Grammatical badges (POS, Voice, Case Government)
    assert "[+заах]" in sample_entries_xml["унших"]
    assert "[+өгөх]" in sample_entries_xml["туслах"]
    assert "[+гарах]" in sample_entries_xml["айх"]
    assert "үйлдүүлэх хэв" in sample_entries_xml["ясжуулах"]

    # 5. Phase 4: Inflectional + Sub-Compound Look Up resolution
    assert "унших" in index_to_titles.get("уншсан", set())
    assert "унших" in index_to_titles.get("уншиж", set())
    assert "морь, морин" in index_to_titles.get("морины", set())
    assert "алт (н)" in index_to_titles.get("алтаар", set())
    assert "яст" in index_to_titles.get("яст мэлхий", set())

    # 6. Phase 5: No broken OCR-spaced 'а м ь т а н' or '</p></p>'
    assert "</p></p>" not in sample_entries_xml["алт (н)"]
    assert "а м ь т а н" not in sample_entries_xml["яст"]
