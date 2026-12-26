import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from tsevel_grammar import extract_grammatical_metadata


def _load_enrichment():
    return json.loads((PROJECT_ROOT / "data" / "tsevel_grammar_enrichment.json").read_text(encoding="utf-8"))


def test_case_government_tagging():
    enr = _load_enrichment()

    m_read = extract_grammatical_metadata("унших", "<p>бичиг үзэх</p>", enr)
    assert m_read["pos"] == "үйл үг"
    assert "[+заах]" in m_read["cases"]

    m_help = extract_grammatical_metadata("туслах", "<p>тус хүргэх</p>", enr)
    assert m_help["pos"] == "үйл үг"
    assert "[+өгөх]" in m_help["cases"]

    m_fear = extract_grammatical_metadata("айх", "<p>эмээх</p>", enr)
    assert m_fear["pos"] == "үйл үг"
    assert "[+гарах]" in m_fear["cases"]

    m_meet = extract_grammatical_metadata("уулзах", "<p>учрах</p>", enr)
    assert "[+хамтрах]" in m_meet["cases"]

    m_proud = extract_grammatical_metadata("бахархах", "<p>бахдах</p>", enr)
    assert "[+үйлдэх]" in m_proud["cases"]


def test_tsevel_voice_and_particle_inference():
    enr = _load_enrichment()

    m_caus = extract_grammatical_metadata("ясжуулах", "<p>ясжихын үйлдүүлэх хэв.</p>", enr)
    assert m_caus["pos"] == "үйл үг"
    assert m_caus["voice"] == "үйлдүүлэх хэв"

    m_pass = extract_grammatical_metadata("ятгагдах", "<p>ятгахын үйлдэгдэх хэв.</p>", enr)
    assert m_pass["pos"] == "үйл үг"
    assert m_pass["voice"] == "үйлдэгдэх хэв"

    m_part = extract_grammatical_metadata("аа", "<ol><li>дуудах сул үг</li></ol>", enr)
    assert m_part["pos"] == "сул үг"


def test_css_contains_grammar_badges_and_apple_panel_rules():
    css = (PROJECT_ROOT / "styles" / "Dictionary.css").read_text(encoding="utf-8")
    for cls in (".meta-badges", ".pos", ".valency", ".case-badge", ".voice-badge", ".ortho-badge", ".domain-badge", "html.apple_client-panel"):
        assert cls in css, f"Missing CSS class {cls}"
