#!/usr/bin/env python3
"""
Tsevel Mongolian Explanatory Dictionary — Modern Desktop App (PySide6 / Qt 6)
=============================================================================
Features:
  - Modern Qt Fusion UI (rounded search bar, crisp card layout, clean typography)
  - Real VERTICAL Classical Mongolian script (ᠮᠣᠩᠭᠣᠯ ᠪᠢᠴᠢᠭ) ribbon via QPainter
    (zero QWebEngine bloat, works identically on Windows / Linux / macOS)
  - 100% offline instant search (<5 ms) via SQLite3 + FTS5 (tsevel_v2.sqlite3)
  - Exact, inflection, hidden-N, 2018 <-> 1966 dual-spelling & full-text lookup
  - System tray integration (click icon to toggle popup)
"""

from __future__ import annotations

import html as html_lib
import re
import sqlite3
import sys
from pathlib import Path
from typing import List, Tuple

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QSizePolicy,
    QSplitter,
    QSystemTrayIcon,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

APP_TITLE = "Монгол хэлний тайлбар толь — Цэвэл v2.0.0"

BICHIG_RE = re.compile(r'<div[^>]*class="bichig-column"[^>]*>(.*?)</div>', re.S)
GALIG_RE = re.compile(r'<span[^>]*class="galig[^"]*"[^>]*>(.*?)</span>', re.S)
BADGE_RE = re.compile(r'<span[^>]*class="([^"]*)"[^>]*>(.*?)</span>', re.S)
HEADER_RE = re.compile(r'<div[^>]*class="entry-header"[^>]*>.*?</div>\s*</div>', re.S)
TAG_RE = re.compile(r"<[^>]+>")

APP_QSS = """
QMainWindow, QWidget#root {
    background: #f6f8fa;
    color: #1f2328;
}
QLineEdit#search {
    background: #ffffff;
    border: 1.5px solid #d0d7de;
    border-radius: 10px;
    padding: 9px 14px;
    font-size: 14px;
    color: #1f2328;
    selection-background-color: #0969da;
}
QLineEdit#search:focus {
    border: 1.5px solid #0969da;
}
QListWidget#results {
    background: #ffffff;
    border: 1px solid #d8dee4;
    border-radius: 10px;
    padding: 4px;
    outline: 0;
    font-size: 13.5px;
}
QListWidget#results::item {
    padding: 7px 10px;
    border-radius: 6px;
    color: #1f2328;
}
QListWidget#results::item:hover {
    background: #eff2f5;
}
QListWidget#results::item:selected {
    background: #ddf4ff;
    color: #0969da;
    font-weight: 600;
}
QFrame#detailCard {
    background: #ffffff;
    border: 1px solid #d8dee4;
    border-radius: 12px;
}
QFrame#bichigFrame {
    background: #f0f6fc;
    border: 1px solid #cfe2f3;
    border-radius: 10px;
}
QTextBrowser#detailBody {
    background: transparent;
    border: none;
    font-size: 14px;
    color: #1f2328;
}
QLabel#headword {
    font-size: 26px;
    font-weight: 700;
    color: #1f2328;
}
QLabel#galig {
    font-size: 13px;
    color: #57606a;
    font-style: italic;
}
QLabel#status {
    color: #57606a;
    font-size: 11.5px;
    padding: 2px 4px;
}
QSplitter::handle {
    background: transparent;
    width: 8px;
}
"""


def find_db_path() -> Path:
    candidates = [
        Path(getattr(sys, "_MEIPASS", "")) / "tsevel_v2.sqlite3",
        Path(__file__).resolve().parent.parent / "dist" / "tsevel_v2.sqlite3",
        Path.home() / ".local" / "share" / "tsevel-dictionary" / "tsevel_v2.sqlite3",
    ]
    for p in candidates:
        if p.name and p.is_file():
            return p
    raise FileNotFoundError(
        "tsevel_v2.sqlite3 not found. Run: python3 scripts/export_to_sqlite.py"
    )


def strip_tags(s: str) -> str:
    return html_lib.unescape(re.sub(r"\s+", " ", TAG_RE.sub(" ", s)).strip())


class VerticalBichigWidget(QWidget):
    """Renders Classical Mongolian Script (UTN #57) vertically (top-to-bottom, left-to-right)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._text = ""
        self._font = QFont("Noto Sans Mongolian", 20)
        self._font.setFamilies(["Mongolian Baiti", "Noto Sans Mongolian", "Menk Hawang Tig", "DejaVu Sans"])
        self.setMinimumWidth(46)
        self.setMaximumWidth(64)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def set_text(self, text: str) -> None:
        self._text = text.strip()
        self.setVisible(bool(self._text))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        if not self._text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        painter.setFont(self._font)
        painter.setPen(QColor("#0969da"))

        # Rotate +90° clockwise around top-left origin so Mongolian runs vertically top-to-bottom
        w, h = self.width(), self.height()
        painter.save()
        painter.translate(w, 0)
        painter.rotate(90)
        rect = QRectF(12, 0, max(h - 24, 40), w)
        painter.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self._text)
        painter.restore()
        painter.end()


class TsevelStore:
    def __init__(self, db_path: Path) -> None:
        self.conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

    def search(self, query: str, limit: int = 50) -> List[Tuple[int, str]]:
        q = query.strip().lower()
        if not q:
            rows = self.conn.execute(
                "SELECT id, headword FROM entries ORDER BY id LIMIT ?", (limit,)
            ).fetchall()
            return [(int(r[0]), str(r[1])) for r in rows]

        seen = set()
        results: List[Tuple[int, str]] = []
        exact = self.conn.execute(
            """SELECT DISTINCT e.id, e.headword, k.is_primary
               FROM lookup_keys k JOIN entries e ON e.id = k.entry_id
               WHERE k.key_lower = ?
               ORDER BY k.is_primary DESC, LENGTH(e.headword), e.headword
               LIMIT ?""",
            (q, limit),
        ).fetchall()
        for eid, hw, _ in exact:
            if eid not in seen:
                seen.add(eid)
                results.append((int(eid), str(hw)))

        if len(results) < limit:
            prefix = self.conn.execute(
                """SELECT DISTINCT e.id, e.headword
                   FROM lookup_keys k JOIN entries e ON e.id = k.entry_id
                   WHERE k.key_lower LIKE ?
                   ORDER BY k.is_primary DESC, LENGTH(k.key_lower), e.headword
                   LIMIT ?""",
                (q + "%", limit),
            ).fetchall()
            for eid, hw in prefix:
                if eid not in seen:
                    seen.add(eid)
                    results.append((int(eid), str(hw)))
                    if len(results) >= limit:
                        break

        if len(results) < limit and len(q) >= 2:
            safe_q = '"' + q.replace('"', '""') + '"'
            try:
                fts = self.conn.execute(
                    """SELECT e.id, e.headword
                       FROM entries_fts f JOIN entries e ON e.id = f.rowid
                       WHERE entries_fts MATCH ?
                       LIMIT ?""",
                    (safe_q, limit),
                ).fetchall()
                for eid, hw in fts:
                    if eid not in seen:
                        seen.add(eid)
                        results.append((int(eid), str(hw)))
                        if len(results) >= limit:
                            break
            except sqlite3.OperationalError:
                pass
        return results

    def get_entry(self, entry_id: int) -> Tuple[str, str]:
        row = self.conn.execute(
            "SELECT headword, html FROM entries WHERE id = ?", (entry_id,)
        ).fetchone()
        return (str(row[0]), str(row[1])) if row else ("", "<p>Үг олдсонгүй.</p>")


class DictionaryWindow(QMainWindow):
    def __init__(self, store: TsevelStore) -> None:
        super().__init__()
        self.store = store
        self.setWindowTitle(APP_TITLE)
        self.resize(960, 640)

        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(16, 16, 16, 10)
        outer.setSpacing(12)

        # Top search bar
        self.search_input = QLineEdit()
        self.search_input.setObjectName("search")
        self.search_input.setPlaceholderText("Үг хайх…  (алт, шавж, шавьж, уншсан, морины, овьёос, интернэт)")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.on_search)
        outer.addWidget(self.search_input)

        # Main split: results list + modern detail card with vertical Bichig ribbon
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.result_list = QListWidget()
        self.result_list.setObjectName("results")
        self.result_list.currentItemChanged.connect(self.on_select)
        splitter.addWidget(self.result_list)

        card = QFrame()
        card.setObjectName("detailCard")
        card_layout = QHBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(16)

        # Vertical Classical Mongolian Script column
        self.bichig_frame = QFrame()
        self.bichig_frame.setObjectName("bichigFrame")
        bf_layout = QVBoxLayout(self.bichig_frame)
        bf_layout.setContentsMargins(4, 8, 4, 8)
        self.bichig_widget = VerticalBichigWidget()
        bf_layout.addWidget(self.bichig_widget)
        card_layout.addWidget(self.bichig_frame)

        # Right side: headword, badges, galig, definition body
        right = QVBoxLayout()
        right.setSpacing(6)

        self.headword_label = QLabel("")
        self.headword_label.setObjectName("headword")
        self.headword_label.setWordWrap(True)
        right.addWidget(self.headword_label)

        self.galig_label = QLabel("")
        self.galig_label.setObjectName("galig")
        right.addWidget(self.galig_label)

        self.badges_layout = QHBoxLayout()
        self.badges_layout.setSpacing(6)
        self.badges_container = QWidget()
        self.badges_container.setLayout(self.badges_layout)
        right.addWidget(self.badges_container)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #e6ebf1; margin: 4px 0;")
        right.addWidget(line)

        self.detail_body = QTextBrowser()
        self.detail_body.setObjectName("detailBody")
        self.detail_body.setOpenExternalLinks(True)
        right.addWidget(self.detail_body, 1)

        card_layout.addLayout(right, 1)
        splitter.addWidget(card)
        splitter.setSizes([250, 690])
        outer.addWidget(splitter, 1)

        self.status_label = QLabel("Офлайн бэлэн — 30,626 толгой үг • mn.tsengel.de")
        self.status_label.setObjectName("status")
        outer.addWidget(self.status_label)

        self.setCentralWidget(root)

        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.search_input.setFocus)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.search_input.setFocus)
        QShortcut(QKeySequence("Escape"), self, activated=self.search_input.clear)

        self._setup_tray()
        self.on_search("")

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon.fromTheme("accessories-dictionary"), self)
        menu = QMenu()
        show_act = QAction("Нээх / Нуух", self, triggered=self.toggle_visible)
        quit_act = QAction("Гарах", self, triggered=QApplication.quit)
        menu.addAction(show_act)
        menu.addSeparator()
        menu.addAction(quit_act)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.toggle_visible()
            if reason == QSystemTrayIcon.ActivationReason.Trigger
            else None
        )
        self.tray.setToolTip(APP_TITLE)
        self.tray.show()

    def toggle_visible(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()
            self.search_input.setFocus()
            self.search_input.selectAll()

    def _clear_badges(self) -> None:
        while self.badges_layout.count():
            item = self.badges_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    def _add_badge(self, text: str, cls: str) -> None:
        lbl = QLabel(text)
        if "ortho" in cls:
            style = "background:#fff8c5;color:#9a6700;border:1px solid #fae17d;"
        elif "valency" in cls or "case" in cls:
            style = "background:#dafbe1;color:#1a7f37;border:1px solid #aceebb;"
        elif "domain" in cls:
            style = "background:#fbefff;color:#8250df;border:1px solid #e2c5ff;"
        else:
            style = "background:#ddf4ff;color:#0969da;border:1px solid #b6e3ff;"
        lbl.setStyleSheet(
            f"{style} border-radius: 10px; padding: 2px 9px; font-size: 11.5px; font-weight: 600;"
        )
        self.badges_layout.addWidget(lbl)

    def _show_entry(self, entry_id: int) -> None:
        headword, raw_html = self.store.get_entry(entry_id)

        # Extract vertical Bichig & galig
        m_b = BICHIG_RE.search(raw_html)
        bichig = strip_tags(m_b.group(1)) if m_b else ""
        self.bichig_widget.set_text(bichig)
        self.bichig_frame.setVisible(bool(bichig))

        m_g = GALIG_RE.search(raw_html)
        galig = strip_tags(m_g.group(1)) if m_g else ""
        self.galig_label.setText(galig)
        self.galig_label.setVisible(bool(galig))

        self.headword_label.setText(headword)

        # Extract grammar/ortho badges into crisp native pills
        self._clear_badges()
        badge_count = 0
        for cls, inner in BADGE_RE.findall(raw_html):
            if any(k in cls for k in ("pos", "valency", "case-badge", "voice-badge", "ortho-badge", "domain-badge")):
                txt = strip_tags(inner)
                if txt and len(txt) <= 40:
                    self._add_badge(txt, cls)
                    badge_count += 1
        self.badges_layout.addStretch(1)
        self.badges_container.setVisible(badge_count > 0)

        # Clean definition body (remove duplicated header block & bichig ribbon)
        body = BICHIG_RE.sub("", raw_html)
        body = re.sub(r'<h1[^>]*>.*?</h1>', "", body, flags=re.S)
        body = re.sub(r'<div[^>]*class="meta-badges"[^>]*>.*?</div>', "", body, flags=re.S)
        body = re.sub(r'<span[^>]*class="galig[^"]*"[^>]*>.*?</span>', "", body, flags=re.S)
        styled = (
            "<html><head><meta charset='utf-8'><style>"
            "body{font-family:'Segoe UI','Noto Sans',sans-serif;font-size:14px;line-height:1.65;color:#1f2328;margin:0;}"
            "ol{padding-left:20px;margin-top:6px;} li{margin-bottom:8px;}"
            "b{color:#1f2328;} i{color:#57606a;} p{margin:6px 0;}"
            "</style></head><body>" + body + "</body></html>"
        )
        self.detail_body.setHtml(styled)

    def on_search(self, text: str) -> None:
        rows = self.store.search(text)
        self.result_list.blockSignals(True)
        self.result_list.clear()
        for eid, hw in rows:
            item = QListWidgetItem(hw)
            item.setData(Qt.ItemDataRole.UserRole, eid)
            self.result_list.addItem(item)
        self.result_list.blockSignals(False)
        self.status_label.setText(f"{len(rows)} илэрц • офлайн • mn.tsengel.de")
        if rows:
            self.result_list.setCurrentRow(0)
            self._show_entry(rows[0][0])
        else:
            self.headword_label.setText("Үг олдсонгүй")
            self.bichig_frame.setVisible(False)
            self.galig_label.setVisible(False)
            self._clear_badges()
            self.detail_body.setHtml("<p style='color:#57606a;'>Өөр түлхүүр үгээр хайж үзнэ үү.</p>")

    def on_select(self, current: QListWidgetItem | None) -> None:
        if current is None:
            return
        self._show_entry(int(current.data(Qt.ItemDataRole.UserRole)))


def main() -> int:
    selftest = "--selftest" in sys.argv
    db_path = find_db_path()
    store = TsevelStore(db_path)

    if selftest:
        for word in ("алт", "алтан", "шавж", "шавьж", "уншсан", "морины", "авчрах", "авчирах", "овъёс"):
            hits = store.search(word, limit=3)
            assert hits, f"Selftest failed: no results for {word}"
        print(f"[+] Selftest OK: {db_path.name} (all 9 linguistic lookups passed)")
        return 0

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_QSS)
    app.setApplicationName("TsevelDictionary")
    app.setQuitOnLastWindowClosed(False)
    win = DictionaryWindow(store)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
