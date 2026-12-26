# 📌 Tsevel Mongolian Explanatory Dictionary: Quality Cleanup & Testing Reminder

> **Deadline / Target Date**: End of December 2026  
> **Rule**: **DO NOT PUBLISH OR DEPLOY PREMATURELY**. Keep all changes isolated in this local branch until thoroughly verified.

---

## 📂 Exact Project Paths & Environment

| Parameter | Exact Value |
| :--- | :--- |
| **Repository Path** | `/home/bachka/repos-privat/tsengel-de/language-dev/apple-dictionary-mongolian` |
| **Working Branch** | `fix/tsevel-monmon-ocr-cleaning` (Commit `4e3408f`) |
| **Stable Published Baseline** | `main` (Tag `v1.0.6`) |
| **Cleaned Data File** | `data/tsevel/monmon.txt` (30,626 entries) |
| **Dictionary Builder Script** | `src/build_dictionary.py` |
| **Traditional Script Mapping** | `data/bichig_mapping.json` & `scripts/generate_bichig_mapping.mjs` |
| **XML Output Target** | `build/Mongolian-Tsevel-Explanatory/Mongolian-Tsevel-Explanatory.xml` |

---

## 🛠️ What Was Completed in this Phase (Phase 1 Cleanup)

1. **Headword Typo & Character Normalization (321 words)**:
   - Latin `v` $\rightarrow$ `ү`: `аниргvй` $\rightarrow$ `аниргүй`, `анхааралгvй` $\rightarrow$ `анхааралгүй` (preserved valid Roman numeral homonyms like `iv`, `v`, `vi`).
   - Latin `x` $\rightarrow$ `х`: `гинжлэx` $\rightarrow$ `гинжлэх`, `гишгэx` $\rightarrow$ `гишгэх`.
   - Pipe homonyms $\rightarrow$ Roman numerals: `богших |` $\rightarrow$ `богших i`, `богших ||` $\rightarrow$ `богших ii`, `богших |||` $\rightarrow$ `богших iii` (14 words).
   - Unicode Roman numerals $\rightarrow$ standard ASCII: `бооц ⅰ`, `бооц ⅱ` $\rightarrow$ `бооц i`, `бооц ii` (ⅰ..ⅴ).
   - Trailing punctuation: `гав iv:` $\rightarrow$ `гав iv`, `гавал 1.` $\rightarrow$ `гавал 1`.

2. **Definition Typo & Legacy Font Encoding Normalization (307 definitions)**:
   - Latin `v` $\rightarrow$ `ү`: `нам гvм` $\rightarrow$ `нам гүм`, `чимээгvй` $\rightarrow$ `чимээгүй`, `vйл` $\rightarrow$ `үйл`, `vvний` $\rightarrow$ `үүний`.
   - Latin `x` $\rightarrow$ `х`: `бүдгэрэx` $\rightarrow$ `бүдгэрэх`, `уяx` $\rightarrow$ `уях`, `xалуун` $\rightarrow$ `халуун`, `ноxойг` $\rightarrow$ `нохойг`.
   - Legacy Ukrainian font characters $\rightarrow$ standard Mongolian: `є` $\rightarrow$ `ө`, `ї` $\rightarrow$ `ү`, `Є` $\rightarrow$ `Ө`, `Ї` $\rightarrow$ `Ү` (`зєрчил` $\rightarrow$ `зөрчил`, `хєрєнгєтєн` $\rightarrow$ `хөрөнгөтөн`, `їнэн` $\rightarrow$ `үнэн`, `дїрээр` $\rightarrow$ `дүрээр`).
   - Single-character OCR typos: `буcдаас` $\rightarrow$ `бусдаас`, `cурч` $\rightarrow$ `сурч`, `cандал` $\rightarrow$ `сандал`, `ooнo` $\rightarrow$ `ооно`, `rapгах` $\rightarrow$ `гаргах`, `шap` $\rightarrow$ `шар`, `шүv` $\rightarrow$ `шүү`.
   - Preserved all HTML formatting (`<ol>`, `<li>`, `<b>`, `<i>`, `<p>`, `<br />`).

3. **Data Integrity Metrics**:
   - `Remaining Cyrillic + Latin x`: **0**
   - `Remaining Cyrillic + Latin v`: **0**
   - `Remaining Ukrainian characters`: **0**
   - Total Entry Count: Exactly **30,626**.

---

## 📋 Outstanding Steps Before End-of-Year Release

- [ ] **Linguistic Search Indexing for Hidden-N**:
  - Keep Ya. Tsevel's visible title as `алт (н)` and `ам (ан)`.
  - Add search aliases `<d:index d:value="алт"/>` and `<d:index d:value="алтан"/>`.
- [ ] **Sub-Compound Indexing**:
  - Automatically extract `<b>...</b>` definition phrases (e.g. `<b>алтан загас</b>`, `<b>аман хуур</b>`) and attach as search indices to root headword.
- [ ] **Update Traditional Mongolian Script Mapping**:
  - Run `node scripts/generate_bichig_mapping.mjs` to ensure cleaned headwords have vertical Mongolian script ribbons.
- [ ] **Build Apple XML**:
  ```bash
  cd /home/bachka/repos-privat/tsengel-de/language-dev/apple-dictionary-mongolian
  python3 src/build_dictionary.py --dict tsevel
  ```
- [ ] **Local macOS Look Up Test**:
  - Compile via macOS Dictionary Development Kit (DDK) or test artifact.
  - Verify 3-finger tap Look Up popovers in Safari, Mail, and Pages.
- [ ] **Merge & Publish**:
  - Merge `fix/tsevel-monmon-ocr-cleaning` to `main` ONLY after user review.
  - Generate release DMG: `bash scripts/build_dmg.sh`.
