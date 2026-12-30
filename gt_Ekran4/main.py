"""Game Tracker ekran 4: koleksiyon istatistikleri (örnek, bellekte tutulan veriler)."""
import os
import sys
from collections import Counter

from PyQt5 import uic
from PyQt5.QtCore import QProcess
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QWidget
)

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJE_KOKU not in sys.path:
    sys.path.insert(0, PROJE_KOKU)
from gt_Ekran1.giris import ayar_oku
from gt_Ekran1.ortak import OrtakMenu


UI_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gt_scene4.ui")

# MongoDB bağlantısı sonraki aşamada eklenecek. Şimdilik ekranı göstermek için örnek kayıtlar.
SAMPLE_GAMES = [
    {"name": "Hades", "genre": "Aksiyon", "status": "Devam Ediyor", "hours": 24},
    {"name": "Portal 2", "genre": "Bulmaca", "status": "Tamamlandı", "hours": 11},
    {"name": "Hollow Knight", "genre": "Macera", "status": "İstek listesi", "hours": 0},
    {"name": "Celeste", "genre": "Platform", "status": "Tamamlandı", "hours": 8},
    {"name": "Stardew Valley", "genre": "Simülasyon", "status": "Devam Ediyor", "hours": 32},
]

KOYU_TEMA = """
QWidget { color:#EFE6E8; }
QMainWindow, QWidget#centralwidget, QWidget#content { background:#1F1A1B; color:#EFE6E8; }
QMessageBox { background:#1F1A1B; color:#EFE6E8; }
QMessageBox QLabel { color:#EFE6E8; }
QMessageBox QPushButton { background:#3A2F32; color:#EFE6E8; border-color:#44383B; }
QFrame#appHeader, QFrame#totalCard, QFrame#completedCard, QFrame#hoursCard,
QFrame#statusCard, QFrame#genreCard { background:#2B2426; border-color:#44383B; }
QFrame#frame_menu { background:#1F1A1B; }
QFrame#frame_menu QPushButton:hover { background:#3A2F32; }
QFrame#frame_menu QPushButton:disabled, QFrame#frame_menu QPushButton#btn_istatistik { background:#B8323E; color:#FFFFFF; }
QLabel#appBrand, QLabel#pageTitle, QLabel#totalValue, QLabel#completedValue, QLabel#hoursValue { color:#F0A5AE; }
QLabel#eyebrow, QLabel#previewBadge { color:#F08A96; }
QLabel#subtitle, QLabel#footerNote, QLabel#totalCaption, QLabel#completedCaption,
QLabel#hoursCaption, QLabel#statusHint, QLabel#genreHint { color:#BBAAAE; }
QLabel#previewBadge { background:#3A2F32; }
QProgressBar { background:#3A2F32; color:#EFE6E8; }
QProgressBar::chunk { background:#D95D69; }
QLineEdit { background:#2B2426; color:#EFE6E8; border-color:#44383B; }
QPushButton { background:#2B2426; color:#EFE6E8; border-color:#44383B; }
QPushButton:hover { background:#3A2F32; }
"""


class StatisticsWindow(OrtakMenu, QMainWindow):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(UI_PATH, self)
        self.build_app_header()
        self.menuyu_kur()

        # This field has no search behavior on this page; hide it to avoid a dead control.
        self.menuSearch.hide()
        self.btn_istatistik.setEnabled(False)
        self.btn_istatistik.setToolTip("Şu anda İstatistikler ekranındasın")
        self.btn_anasayfa.clicked.connect(lambda: self.open_screen("gt_Ekran1"))
        self.btn_kutuphane.clicked.connect(lambda: self.open_screen("gt_Ekran3"))
        self.btn_oyun_takip.clicked.connect(lambda: self.open_screen("gt_Ekran2"))
        self.btn_oyun_ekle.clicked.connect(lambda: self.open_screen("gt_Ekran2", ["--add-game"]))
        self.refresh_statistics()

    def build_app_header(self):
        """Match the shared app bar used by the tracking and library screens."""
        root = self.centralwidget.layout()
        sidebar, content = self.frame_menu, self.content
        body = QWidget(self.centralwidget)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        root.removeWidget(sidebar)
        root.removeWidget(content)
        sidebar.setParent(body)
        content.setParent(body)
        body_layout.addWidget(sidebar)
        body_layout.addWidget(content, 1)

        header = QFrame(self.centralwidget)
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

    def open_screen(self, folder, arguments=None):
        path = os.path.join(os.path.dirname(os.path.dirname(__file__)), folder, "main.py")
        QProcess.startDetached(sys.executable, [path] + (arguments or []))
        self.close()

    def toggle_sidebar(self):
        self.frame_menu.setVisible(self.frame_menu.isHidden())

    def refresh_statistics(self):
        games = SAMPLE_GAMES
        total = len(games)
        completed = sum(game["status"] == "Tamamlandı" for game in games)
        hours = sum(game["hours"] for game in games)
        self.totalValue.setText(str(total))
        self.completedValue.setText(str(completed))
        self.hoursValue.setText(f"{hours} sa")

        counts = Counter(game["status"] for game in games)
        self.set_status_bar(self.playingBar, counts["Devam Ediyor"], total)
        self.set_status_bar(self.finishedBar, counts["Tamamlandı"], total)
        self.set_status_bar(self.wishlistBar, counts["İstek listesi"], total)

        genres = Counter(game["genre"] for game in games)
        bars = (self.genreBar1, self.genreBar2, self.genreBar3)
        labels = (self.genre1, self.genre2, self.genre3)
        ranked = genres.most_common(3)
        for index, (label, bar) in enumerate(zip(labels, bars)):
            if index < len(ranked):
                name, count = ranked[index]
                label.setText(f"{name}  ·  {count} oyun")
                bar.setValue(round(100 * count / max(1, max(genres.values()))))
            else:
                label.setText("Henüz veri yok")
                bar.setValue(0)

    @staticmethod
    def set_status_bar(bar, count, total):
        bar.setValue(round(100 * count / total) if total else 0)
        bar.setFormat(f"{count} oyun  ·  %p%")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        QMessageBox.warning(None, "Oturum gerekli", "Önce Ekran 1'den oturum aç.")
        sys.exit()
    window = StatisticsWindow(kullanici)
    window.show()
    sys.exit(app.exec_())
