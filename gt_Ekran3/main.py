import os
import sys
import shutil
import unicodedata
from functools import partial
from PyQt5 import uic
from PyQt5.QtCore import Qt, QProcess
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QDialog, QFormLayout,
    QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox,
    QFileDialog, QMessageBox, QSizePolicy
)

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)
from gt_Ekran1.giris import ayar_oku
from gt_Ekran1.ortak import OrtakMenu

# ------------------------------------------------------------
# AYARLAR
# Bu sürümde MongoDB bağlantısı yoktur. Oyun verileri geçici olarak bellekte tutulur.
# Kapak görselleri proje klasöründeki game_covers dizinine kopyalanır.
# ------------------------------------------------------------
COVERS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "game_covers")

KOYU_TEMA = """
QWidget { color: #EFE6E8; }
QMainWindow, QWidget#centralwidget, QWidget#mainArea { background: #1F1A1B; color: #EFE6E8; }
QFrame#appHeader, QFrame#gameCard, QFrame#detailsPanel { background: #2B2426; border-color: #44383B; }
QFrame#frame_menu { background: #1F1A1B; }
QFrame#frame_menu QPushButton:hover { background: #3A2F32; }
QFrame#frame_menu QPushButton:disabled, QFrame#frame_menu QPushButton#btn_kutuphane { background: #B8323E; color: #FFFFFF; }
QLabel#appBrand, QLabel#pageTitle, QLabel#detailNameLabel, QLabel#cardName { color: #F0A5AE; }
QLabel#cardStatus, QLabel#gameCountLabel { color: #F08A96; }
QLabel#cardCover, QLabel#detailCover { background: #3A2F32; border-color: #44383B; color: #E4C6CB; }
QLabel#detailNotes { background: #241F20; border-color: #44383B; color: #D3C3C6; }
QLineEdit, QComboBox { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QDialog, QMessageBox { background: #1F1A1B; color: #EFE6E8; }
QDialog QLabel, QMessageBox QLabel { color: #EFE6E8; }
QTextEdit, QDoubleSpinBox { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QPushButton { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QDialog QPushButton, QMessageBox QPushButton { background: #3A2F32; color: #EFE6E8; border-color: #44383B; }
QPushButton:checked, QPushButton:hover { background: #3A2F32; color: #FFFFFF; }
QPushButton#addGameButton { background: #B8323E; border-color: #B8323E; color: #FFFFFF; }
QStatusBar { background: #1F1A1B; color: #BBAAAE; }
"""

FIELD_ALIASES = {
    "name": ("name", "title", "oyun_adi", "oyunAdi", "oyun"),
    "genre": ("genre", "tur", "tür", "oyun_turu"),
    "gameplay": ("gameplay", "oynanis", "oynanış", "game_type"),
    "score": ("score", "rating", "puan"),
    "status": ("status", "durum"),
    "start_date": ("start_date", "baslama_tarihi", "başlama_tarihi"),
    "end_date": ("end_date", "bitis_tarihi", "bitiş_tarihi"),
    "notes": ("notes", "note", "notlar", "aciklama", "açıklama"),
    "cover_path": ("cover_path", "cover", "kapak", "kapak_yolu", "image_path"),
    "favorite": ("favorite", "is_favorite", "favori"),
}


def value_of(document, key, default=""):
    for candidate in FIELD_ALIASES.get(key, (key,)):
        if candidate in document and document[candidate] is not None:
            return document[candidate]
    return default


def normalize_text(value):
    """Türkçe karakterleri arama ve durum filtreleri için karşılaştırılabilir yap."""
    text = unicodedata.normalize("NFKD", str(value or "")).casefold()
    return "".join(character for character in text if not unicodedata.combining(character))


class GameStore:
    """MongoDB kullanılmadan çalışan geçici, oturumluk veri deposu."""

    def __init__(self):
        self.connected = False
        self._games = self.demo_games()

    def all_games(self):
        return self._games

    def insert(self, data):
        data["_id"] = "local_" + str(len(self._games) + 1)
        self._games.append(data)
        return True

    def update(self, game_id, data):
        for game in self._games:
            if game.get("_id") == game_id:
                game.update(data)
                return True
        return False

    def delete(self, game_id):
        self._games = [game for game in self._games if game.get("_id") != game_id]
        return True

    @staticmethod
    def demo_games():
        return [
            {"_id": "demo1", "name": "Hollow Knight", "genre": "Metroidvania",
             "gameplay": "Tek oyunculu", "score": 9.5, "status": "Devam Ediyor",
             "start_date": "", "end_date": "", "notes": "Atmosferi ve keşif hissi çok başarılı.",
             "favorite": True, "cover_path": ""},
            {"_id": "demo2", "name": "Stardew Valley", "genre": "Simülasyon",
             "gameplay": "Tek oyunculu", "score": 9, "status": "Tamamlandı",
             "start_date": "", "end_date": "", "notes": "Rahatlatıcı bir oyun.",
             "favorite": False, "cover_path": ""},
            {"_id": "demo3", "name": "Celeste", "genre": "Platform",
             "gameplay": "Tek oyunculu", "score": 8.5, "status": "İstek listesi",
             "start_date": "", "end_date": "", "notes": "",
             "favorite": False, "cover_path": ""},
        ]


class GameDialog(QDialog):
    def __init__(self, game=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Oyun bilgileri")
        self.setMinimumWidth(440)
        self.game = game or {}
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(str(value_of(self.game, "name")))
        self.genre = QLineEdit(str(value_of(self.game, "genre")))
        self.gameplay = QLineEdit(str(value_of(self.game, "gameplay")))
        self.score = QDoubleSpinBox()
        self.score.setRange(0, 10)
        self.score.setSingleStep(0.5)
        self.score.setSuffix(" / 10")
        try:
            self.score.setValue(float(value_of(self.game, "score", 0) or 0))
        except (TypeError, ValueError):
            self.score.setValue(0)
        self.status = QComboBox()
        self.status.addItems(["Oynanmadı", "Devam Ediyor", "Tamamlandı", "İstek listesi", "Bırakıldı"])
        current_status = str(value_of(self.game, "status", "Oynanmadı"))
        if self.status.findText(current_status) < 0:
            self.status.addItem(current_status)
        self.status.setCurrentText(current_status)
        self.start_date = QLineEdit(str(value_of(self.game, "start_date")))
        self.start_date.setPlaceholderText("Örn. 30.12.2026")
        self.end_date = QLineEdit(str(value_of(self.game, "end_date")))
        self.end_date.setPlaceholderText("Örn. 30.12.2026")
        self.notes = QTextEdit(str(value_of(self.game, "notes")))
        self.notes.setPlaceholderText("Oyun hakkındaki düşüncelerini, notlarını yaz...")
        self.favorite = QComboBox()
        self.favorite.addItems(["Hayır", "Evet"])
        self.favorite.setCurrentIndex(1 if value_of(self.game, "favorite", False) else 0)

        for label, widget in [
            ("Oyun adı", self.name), ("Tür", self.genre), ("Oynanış türü", self.gameplay),
            ("Puan", self.score), ("Durum", self.status), ("Başlama tarihi", self.start_date),
            ("Bitiş tarihi", self.end_date), ("Favori", self.favorite), ("Kişisel notlar", self.notes)
        ]:
            form.addRow(label, widget)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Vazgeç")
        save = QPushButton("Kaydet")
        save.setObjectName("primaryButton")
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

    def data(self):
        return {
            "name": self.name.text().strip(),
            "genre": self.genre.text().strip(),
            "gameplay": self.gameplay.text().strip(),
            "score": self.score.value(),
            "status": self.status.currentText(),
            "start_date": self.start_date.text().strip(),
            "end_date": self.end_date.text().strip(),
            "favorite": self.favorite.currentIndex() == 1,
            "notes": self.notes.toPlainText().strip(),
        }


class GameCard(QFrame):
    def __init__(self, game, selected=False, parent=None, on_select=None):
        super().__init__(parent)
        self.game = game
        self.on_select = on_select
        self.setObjectName("gameCard")
        self.setProperty("selected", selected)
        self.setMinimumWidth(205)
        self.setMaximumWidth(280)
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 13)
        layout.setSpacing(10)
        cover = QLabel()
        cover.setObjectName("cardCover")
        cover.setMinimumHeight(155)
        cover.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        cover.setAlignment(Qt.AlignCenter)
        path = value_of(game, "cover_path")
        if path and os.path.isfile(str(path)):
            pix = QPixmap(str(path))
            cover.setPixmap(pix.scaled(cover.width(), cover.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
        else:
            cover.setText("OYUN KAPAĞI")
        layout.addWidget(cover)
        name = QLabel(str(value_of(game, "name", "İsimsiz oyun")))
        name.setObjectName("cardName")
        name.setWordWrap(True)
        name.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        layout.addWidget(name)
        status = QLabel(str(value_of(game, "status", "Durum belirtilmedi")))
        status.setObjectName("cardStatus")
        layout.addWidget(status)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.on_select:
                self.on_select(self.game)
        super().mousePressEvent(event)


class LibraryWindow(OrtakMenu, QMainWindow):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(os.path.join(os.path.dirname(__file__), "gt_scene3.ui"), self)
        self.kur_ust_baslik()
        self.setMinimumSize(1000, 680)
        self.store = GameStore()
        self.games = []
        self.selected_game = None
        self.active_filter = "all"
        os.makedirs(COVERS_DIR, exist_ok=True)
        self.filter_buttons = {
            "all": self.filterAll,
            "favorites": self.filterFavorites,
            "playing": self.filterPlaying,
            "wishlist": self.filterWishlist,
        }
        self.menuyu_kur()
        self.kur_imlecler()
        self.detailsPanel.hide()
        self.btn_kutuphane.setProperty("active", True)

        self.btn_anasayfa.clicked.connect(lambda: self.ekrani_ac("gt_Ekran1"))
        self.searchInput.textChanged.connect(self.render_games)
        self.btn_oyun_ekle.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.btn_kutuphane.setEnabled(False)
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))
        self.addGameButton.clicked.connect(self.add_game)
        self.changeCoverButton.clicked.connect(self.change_cover)
        self.editGameButton.clicked.connect(self.edit_game)
        self.deleteGameButton.clicked.connect(self.delete_game)

        for key, button in self.filter_buttons.items():
            button.clicked.connect(partial(self.set_filter, key))

        self.load_games()
        self.statusBar().showMessage(
            "Önizleme modu: değişiklikler uygulama açıkken tutulur.", 5000
        )

    def kur_ust_baslik(self):
        """Hamburger ve uygulama adını Ekran 1'deki üst çubuğa taşır."""
        root = self.centralWidget().layout()
        sidebar, content = self.frame_menu, self.mainArea
        body = QWidget(self.centralWidget())
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        root.removeWidget(sidebar)
        root.removeWidget(content)
        sidebar.setParent(body)
        content.setParent(body)
        body_layout.addWidget(sidebar)
        body_layout.addWidget(content, 1)

        header = QFrame(self.centralWidget())
        header.setObjectName("appHeader")
        header.setFixedHeight(68)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(12, 10, 12, 10)
        header_layout.setSpacing(14)
        for layout in self.findChildren(QHBoxLayout):
            if layout.indexOf(self.btn_menu) >= 0:
                layout.removeWidget(self.btn_menu)
                break
        self.btn_menu.setParent(header)
        brand = QLabel("🎮 Game Tracker", header)
        brand.setObjectName("appBrand")
        header_layout.addWidget(self.btn_menu)
        header_layout.addWidget(brand)
        header_layout.addStretch(1)

        root.setDirection(QBoxLayout.TopToBottom)
        root.addWidget(header)
        root.addWidget(body, 1)
    def kur_imlecler(self):
        """Sidebar ve filtrelerde tıklanabilir alanları belirt."""
        for button in self.frame_menu.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        for button in self.filter_buttons.values():
            button.setCursor(Qt.PointingHandCursor)

    def toggle_sidebar(self):
        self.frame_menu.setVisible(self.frame_menu.isHidden())

    def ekrani_ac(self, klasor, argumanlar=None):
        yol = os.path.join(os.path.dirname(os.path.dirname(__file__)), klasor, "main.py")
        QProcess.startDetached(sys.executable, [yol] + (argumanlar or []))
        self.close()

    def load_games(self):
        self.games = self.store.all_games()
        self.render_games()

    def set_filter(self, key):
        self.active_filter = key
        for name, button in self.filter_buttons.items():
            button.setChecked(name == key)
        self.render_games()

    def filtered_games(self):
        query = normalize_text(self.searchInput.text().strip())
        result = []
        for game in self.games:
            name = normalize_text(value_of(game, "name"))
            genre = normalize_text(value_of(game, "genre"))
            status = normalize_text(value_of(game, "status"))
            if query and query not in name and query not in genre:
                continue
            favorite_value = value_of(game, "favorite", False)
            is_favorite = (
                favorite_value is True
                or str(favorite_value).strip().casefold() in {"1", "true", "yes", "evet"}
            )
            if self.active_filter == "favorites" and not is_favorite:
                continue
            if self.active_filter == "playing" and not any(
                marker in status for marker in ("devam", "oynaniyor", "playing", "ongoing")
            ):
                continue
            if self.active_filter == "wishlist" and not any(
                marker in status for marker in ("wish", "istek")
            ):
                continue
            result.append(game)
        return result

    def render_games(self):
        previous_rows = self.gamesGrid.rowCount()
        while self.gamesGrid.count():
            item = self.gamesGrid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        visible = self.filtered_games()
        self.gameCountLabel.setText(f"{len(visible)} OYUN")
        viewport_width = self.gamesScrollArea.viewport().width()
        columns = 4 if viewport_width >= 900 else 3
        for column in range(4):
            self.gamesGrid.setColumnStretch(column, 0)
        for row in range(previous_rows + 1):
            self.gamesGrid.setRowStretch(row, 0)
        for index, game in enumerate(visible):
            card = GameCard(
                game,
                self.selected_game is game,
                self.gamesContainer,
                on_select=self.select_game,
            )
            self.gamesGrid.addWidget(card, index // columns, index % columns)
        for column in range(columns):
            self.gamesGrid.setColumnStretch(column, 1)
        row_count = max(1, (len(visible) + columns - 1) // columns)
        row_height = max(
            card.minimumHeight() for card in self.gamesContainer.findChildren(GameCard)
        ) if visible else 210
        content_height = (
            row_count * row_height
            + max(0, row_count - 1) * self.gamesGrid.verticalSpacing()
            + self.gamesGrid.contentsMargins().top()
            + self.gamesGrid.contentsMargins().bottom()
        )
        self.gamesContainer.setMinimumHeight(content_height)
        if self.selected_game is not None and self.selected_game not in visible:
            self.selected_game = None
            self.detailsPanel.hide()
        if not visible:
            empty = QLabel("Burada henüz gösterilecek oyun yok.\nEkran 2'den oyun ekleyebilir veya aramanı değiştirebilirsin.")
            empty.setObjectName("emptyState")
            empty.setAlignment(Qt.AlignCenter)
            self.gamesGrid.addWidget(empty, 0, 0, 1, columns)

    def select_game(self, game):
        self.selected_game = game
        if game is None:
            self.detailsPanel.hide()
            self.detailNameLabel.setText("Bir oyun seç")
            for label in (self.detailGenre, self.detailGameplay, self.detailScore,
                          self.detailStatus, self.detailStart, self.detailEnd):
                label.setText("—")
            self.detailNotes.setText("KİŞİSEL NOTLAR\nBir oyunu seçtiğinde notları burada görünür.")
            self.detailCover.setPixmap(QPixmap())
            self.detailCover.setText("OYUN KAPAĞI")
            self.render_games()
            return
        self.detailsPanel.show()
        self.detailNameLabel.setText(str(value_of(game, "name", "İsimsiz oyun")))
        self.detailGenre.setText(str(value_of(game, "genre", "—") or "—"))
        self.detailGameplay.setText(str(value_of(game, "gameplay", "—") or "—"))
        self.detailScore.setText(str(value_of(game, "score", "—") or "—"))
        self.detailStatus.setText(str(value_of(game, "status", "—") or "—"))
        self.detailStart.setText(str(value_of(game, "start_date", "—") or "—"))
        self.detailEnd.setText(str(value_of(game, "end_date", "—") or "—"))
        notes = str(value_of(game, "notes", "") or "").strip()
        self.detailNotes.setText(
            "KİŞİSEL NOTLAR\n" + (notes if notes else "Bu oyun için henüz kişisel not eklenmemiş.")
        )
        path = value_of(game, "cover_path")
        if path and os.path.isfile(str(path)):
            pix = QPixmap(str(path))
            self.detailCover.setPixmap(pix.scaled(self.detailCover.width(), self.detailCover.height(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation))
            self.detailCover.setText("")
        else:
            self.detailCover.setPixmap(QPixmap())
            self.detailCover.setText("OYUN\nKAPAĞI")
        self.render_games()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "gamesGrid") and hasattr(self, "gamesScrollArea"):
            self.render_games()

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, "gamesGrid"):
            self.render_games()

    def add_game(self):
        dialog = GameDialog(parent=self)
        if dialog.exec_() != QDialog.Accepted:
            return
        data = dialog.data()
        if not data["name"]:
            QMessageBox.warning(self, "Eksik bilgi", "Oyun adı boş bırakılamaz.")
            return
        if self.store.connected:
            self.store.insert(data)
            self.load_games()
            self.statusBar().showMessage("Oyun kütüphaneye eklendi.", 3500)
        else:
            self.store.insert(data)
            self.load_games()
            self.statusBar().showMessage("Oyun geçici listeye eklendi.", 3500)

    def edit_game(self):
        if not self.selected_game:
            return
        dialog = GameDialog(self.selected_game, self)
        if dialog.exec_() != QDialog.Accepted:
            return
        data = dialog.data()
        if not data["name"]:
            QMessageBox.warning(self, "Eksik bilgi", "Oyun adı boş bırakılamaz.")
            return
        if self.store.connected:
            self.store.update(self.selected_game.get("_id"), data)
        else:
            self.store.update(self.selected_game.get("_id"), data)
        self.load_games()
        match = next((g for g in self.games if g.get("_id") == self.selected_game.get("_id")), None)
        if match:
            self.select_game(match)
        self.statusBar().showMessage("Oyun bilgileri güncellendi.", 3500)

    def change_cover(self):
        if not self.selected_game:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Oyun kapağı seç", "", "Görseller (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower() or ".jpg"
        safe_name = "".join(c for c in str(value_of(self.selected_game, "name", "game")) if c.isalnum() or c in "-_")
        destination = os.path.join(COVERS_DIR, f"{safe_name}_{self.selected_game.get('_id', 'game')}{ext}")
        try:
            shutil.copy2(path, destination)
        except Exception as exc:
            QMessageBox.critical(self, "Kapak yüklenemedi", str(exc))
            return
        self.selected_game["cover_path"] = destination
        if self.store.connected:
            self.store.update(self.selected_game.get("_id"), {"cover_path": destination})
        self.select_game(self.selected_game)
        self.statusBar().showMessage("Oyun kapağı güncellendi.", 3500)

    def delete_game(self):
        if not self.selected_game:
            return
        name = str(value_of(self.selected_game, "name", "Bu oyun"))
        answer = QMessageBox.question(
            self, "Oyunu sil", f"“{name}” kütüphaneden silinsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        if self.store.connected:
            self.store.delete(self.selected_game.get("_id"))
        self.store.delete(self.selected_game.get("_id"))
        self.games = self.store.all_games()
        self.selected_game = None
        self.select_game(None)
        self.statusBar().showMessage("Oyun silindi.", 3500)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        QMessageBox.warning(None, "Oturum gerekli", "Önce Ekran 1'den oturum aç.")
        sys.exit()
    window = LibraryWindow(kullanici)
    window.show()
    sys.exit(app.exec_())
