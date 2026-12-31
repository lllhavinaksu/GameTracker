import os
import shutil
import sys
from datetime import datetime
from functools import partial

from PyQt5 import uic
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFrame, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QDialog, QFormLayout, QLineEdit, QComboBox, QSpinBox,
    QFileDialog, QMessageBox
)
from pymongo.errors import PyMongoError

KLASOR = os.path.dirname(os.path.abspath(__file__))
# giris.py ve ortak.py, gt_Ekran1 klasöründe duruyor
sys.path.append(os.path.join(os.path.dirname(KLASOR), "gt_Ekran1"))
from giris import ayar_oku, istemci
from ortak import COVERS_DIR, OrtakMenu, hero_guncelle, hero_paneli_olustur, kapak_dosyasi_sil
from turler import TURLER, tur_sec

oyun_kayitlari = istemci["game_tracker"]["oyunlar"]  # Ekran 2 ile aynı koleksiyon

KOYU_TEMA = """
QWidget { color: #EFE6E8; }
QMainWindow, QWidget#centralwidget, QWidget#mainArea { background: #1F1A1B; color: #EFE6E8; }
QFrame#appHeader, QFrame#gameCard, QFrame#detailsPanel { background: #2B2426; border-color: #44383B; }
QFrame#gameCard:hover { background: #332B30; border-color: #4A90C8; }
QLabel#appBrand, QLabel#pageTitle { color: #F0A5AE; }
QLabel#cardName, QLabel#detailNameLabel { color: #EFE6E8; }
QLabel#cardStatus { color: #8AC0EE; }
QLabel#gameCountLabel { background: #322B4A; color: #CFC3F7; }
QLabel#cardCover, QLabel#detailCover { background: #332E3A; border-color: #4C4557; color: #CBBAC0; }
QLabel#detailGenre { background: #322B4A; color: #CFC3F7; }
QLabel#detailGameplay, QComboBox#detailGameplay { background: #233447; color: #A8CFF2; border-color: #35516E; }
QLabel#detailScore { background: #42361E; color: #F5D07E; }
QLabel#detailStatus { background: #233B31; color: #9ED9B9; }
QTextEdit#detailNotes, QLineEdit#detailStart, QLineEdit#detailEnd { background: #241F20; border-color: #44383B; color: #D3C3C6; }
QLineEdit, QComboBox { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QDialog, QMessageBox { background: #1F1A1B; color: #EFE6E8; }
QDialog QLabel, QMessageBox QLabel { color: #EFE6E8; }
QTextEdit, QDoubleSpinBox { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QPushButton { background: #2B2426; color: #EFE6E8; border-color: #44383B; }
QDialog QPushButton, QMessageBox QPushButton { background: #3A2F32; color: #EFE6E8; border-color: #44383B; }
QPushButton:checked { background: #233447; color: #A8CFF2; border-color: #35516E; }
QPushButton:hover { background: #3A2F32; color: #FFFFFF; }
QPushButton#changeCoverButton { background: #233447; color: #A8CFF2; border-color: #35516E; }
QPushButton#changeCoverButton:hover { background: #2D435B; }
QPushButton#updateGameButton { background: #2E8B57; border-color: #2E8B57; color: #FFFFFF; }
QPushButton#removeCoverButton, QPushButton#deleteGameButton { background: #44282C; color: #F4B0BA; border-color: #5E3A40; }
QPushButton#addGameButton { background: #B8323E; border-color: #B8323E; color: #FFFFFF; }
QStatusBar { background: #1F1A1B; color: #BBAAAE; }
QLabel#notesCaption, QLabel#startCaption, QLabel#endCaption { color: #CFC3F7; }
"""

def kapak_resmi(oyun, genislik, yukseklik):
    """Kapağı yatay alanı tam dolduracak şekilde ölçekleyip ortadan kırpar."""
    if not oyun.get("kapak"):
        return None
    resim = QPixmap(os.path.join(COVERS_DIR, oyun["kapak"]))
    if resim.isNull():
        return None
    resim = resim.scaled(genislik, yukseklik, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    return resim.copy((resim.width() - genislik) // 2, (resim.height() - yukseklik) // 2,
                      genislik, yukseklik)


def tarih_bicimle(kutu, yazi):
    """Yazılan rakamların arasına noktaları koyar: 31122026 -> 31.12.2026"""
    imlec = kutu.cursorPosition()
    sol_rakam = sum(k.isdigit() for k in yazi[:imlec])
    rakamlar = "".join(k for k in yazi if k.isdigit())[:8]
    parcalar = [rakamlar[:2], rakamlar[2:4], rakamlar[4:]]
    yeni = ".".join(p for p in parcalar if p)
    kutu.setText(yeni)
    yeni_imlec = 0
    sayilan = 0
    for i, ch in enumerate(yeni):
        if sayilan >= sol_rakam:
            break
        if ch.isdigit():
            sayilan += 1
        yeni_imlec = i + 1
    kutu.setCursorPosition(yeni_imlec)


def tarih_gecerli(yazi):
    """Boş bırakılabilir; doluysa gerçek bir gg.aa.yyyy tarihi olmalı."""
    if not yazi:
        return True
    if len(yazi) != 10:
        return False
    try:
        datetime.strptime(yazi, "%d.%m.%Y")
    except ValueError:  # örneğin 31.02.2026
        return False
    return True


class GameDialog(QDialog):
    """Oyun ekleme ve bilgilerini düzenleme penceresi."""
    def __init__(self, oyun=None, parent=None):
        super().__init__(parent)
        oyun = oyun or {}
        self.setWindowTitle("Oyun bilgileri")
        self.setMinimumWidth(360)
        form = QFormLayout(self)

        self.ad = QLineEdit(oyun.get("ad", ""))
        self.tur = QComboBox()
        self.tur.addItems(TURLER)
        if oyun.get("tur"):
            tur_sec(self.tur, oyun["tur"])
        self.oynanis = QComboBox()
        self.oynanis.setEditable(True)
        self.oynanis.addItems(["Tek oyunculu", "Çok oyunculu", "Co-op"])
        self.oynanis.setCurrentText(oyun.get("oynanis", "Tek oyunculu"))
        self.gelistirici = QLineEdit(oyun.get("gelistirici", ""))
        self.platform = QComboBox()
        self.platform.setEditable(True)
        self.platform.addItems(["Steam", "Epic Games", "PlayStation", "Xbox", "Nintendo Switch", "PC", "Diğer"])
        self.platform.setCurrentText(oyun.get("platform", "PC"))
        self.sure = QSpinBox()
        self.sure.setRange(0, 99999)
        self.sure.setSuffix(" saat")
        self.sure.setValue(oyun.get("sure", 0))
        self.puan = QSpinBox()
        self.puan.setRange(0, 10)
        self.puan.setSpecialValueText("Puan yok")
        self.puan.setSuffix(" / 10")
        self.puan.setValue(oyun.get("puan", 0))
        self.durum = QComboBox()
        self.durum.addItems(["Oynanıyor", "Tamamlandı", "İstek listesi", "Beklemede"])
        self.durum.setCurrentText(oyun.get("durum", "Oynanıyor"))
        self.favori = QComboBox()
        self.favori.addItems(["Hayır", "Evet"])
        self.favori.setCurrentIndex(1 if oyun.get("favori") else 0)

        for yazi, kutu in [
            ("Oyun adı", self.ad), ("Tür", self.tur), ("Oynanış", self.oynanis),
            ("Geliştirici", self.gelistirici), ("Platform", self.platform),
            ("Süre", self.sure), ("Puan", self.puan), ("Durum", self.durum),
            ("Favori", self.favori)
        ]:
            form.addRow(yazi, kutu)
        kaydet = QPushButton("Kaydet")
        kaydet.setObjectName("primaryButton")
        kaydet.clicked.connect(self.accept)
        form.addRow(kaydet)

    def data(self):
        return {
            "ad": self.ad.text().strip(),
            "tur": self.tur.currentText(),
            "oynanis": self.oynanis.currentText().strip(),
            "gelistirici": self.gelistirici.text().strip(),
            "platform": self.platform.currentText().strip(),
            "sure": self.sure.value(),
            "puan": self.puan.value(),
            "durum": self.durum.currentText(),
            "favori": self.favori.currentIndex() == 1,
        }


class GameCard(QFrame):
    def __init__(self, oyun, on_select):
        super().__init__()
        self.oyun = oyun
        self.on_select = on_select
        self.setObjectName("gameCard")
        self.setFixedSize(216, 184)
        self.setCursor(Qt.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        cover = QLabel("OYUN KAPAĞI")
        cover.setObjectName("cardCover")
        cover.setFixedSize(200, 112)  # 16:9 yatay
        cover.setAlignment(Qt.AlignCenter)
        resim = kapak_resmi(oyun, 200, 112)
        if resim:
            cover.setPixmap(resim)
        layout.addWidget(cover)
        for yazi, ad in ((oyun.get("ad", "İsimsiz oyun"), "cardName"),
                         (oyun.get("durum", "—"), "cardStatus")):
            etiket = QLabel(yazi)
            etiket.setObjectName(ad)
            layout.addWidget(etiket)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.on_select(self.oyun)


class LibraryWindow(OrtakMenu, QMainWindow):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(os.path.join(KLASOR, "gt_scene3.ui"), self)
        self.setMinimumSize(1180, 720)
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
        self.hero_panel = hero_paneli_olustur(
            "Kütüphane", lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.pageTitle.hide()
        self.addGameButton.hide()
        self.mainLayout.insertWidget(0, self.hero_panel)
        self.menuyu_kur()
        self.kur_imlecler()
        self.detailsPanel.hide()

        self.btn_anasayfa.clicked.connect(lambda: self.ekrani_ac("gt_Ekran1"))
        self.searchInput.textChanged.connect(self.render_games)
        self.btn_kutuphane.setEnabled(False)
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))
        self.addGameButton.clicked.connect(self.add_game)
        self.changeCoverButton.clicked.connect(self.change_cover)
        self.removeCoverButton.clicked.connect(self.remove_cover)
        self.removeCoverButton.setVisible(False)
        # activated yalnızca kullanıcı listeden seçim yapınca çalışır
        self.detailGameplay.activated[str].connect(self.save_gameplay)
        self.updateGameButton.clicked.connect(self.save_notes)
        self.closePanelButton.clicked.connect(self.close_panel)
        for kutu in (self.detailStart, self.detailEnd):
            # textEdited yalnızca kullanıcı yazınca çalışır
            kutu.textEdited.connect(partial(tarih_bicimle, kutu))
        self.deleteGameButton.clicked.connect(self.delete_game)

        for key, button in self.filter_buttons.items():
            button.clicked.connect(partial(self.set_filter, key))

        self.load_games()
    def kur_imlecler(self):
        """Sidebar ve filtrelerde tıklanabilir alanları belirt."""
        for button in self.frame_menu.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        for button in self.filter_buttons.values():
            button.setCursor(Qt.PointingHandCursor)

    def load_games(self):
        try:
            self.games = list(oyun_kayitlari.find({"kullanici": self.kullanici}))
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "MongoDB'ye bağlanılamadı.")
        self.render_games()
        hero_guncelle(self.hero_panel, self.games)

    def write_db(self, islem, *bilgiler):
        """Veritabanı işlemini yapar; başarılıysa True döner."""
        try:
            islem(*bilgiler)
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "Değişiklik kaydedilemedi.")
            return False
        return True

    def set_filter(self, key):
        self.active_filter = key
        for name, button in self.filter_buttons.items():
            button.setChecked(name == key)
        self.render_games()

    def filtered_games(self):
        arama = self.searchInput.text().strip().casefold()
        sonuc = []
        for oyun in self.games:
            if arama not in oyun.get("ad", "").casefold() and arama not in oyun.get("tur", "").casefold():
                continue
            if self.active_filter == "favorites" and not oyun.get("favori"):
                continue
            if self.active_filter == "playing" and oyun.get("durum") != "Oynanıyor":
                continue
            if self.active_filter == "wishlist" and oyun.get("durum") != "İstek listesi":
                continue
            sonuc.append(oyun)
        return sonuc

    def render_games(self):
        while self.gamesGrid.count():
            widget = self.gamesGrid.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        visible = self.filtered_games()
        self.gameCountLabel.setText(f"{len(visible)} OYUN")
        columns = max(1, self.gamesScrollArea.viewport().width() // 232)
        for index, oyun in enumerate(visible):
            self.gamesGrid.addWidget(GameCard(oyun, self.select_game),
                                     index // columns, index % columns, Qt.AlignLeft | Qt.AlignTop)
        if not visible:
            empty = QLabel("Burada henüz gösterilecek oyun yok.")
            empty.setObjectName("emptyState")
            self.gamesGrid.addWidget(empty, 0, 0)
        # Kartlar sol üstte toplansın, boşluk sağda ve altta kalsın
        for column in range(self.gamesGrid.columnCount()):
            self.gamesGrid.setColumnStretch(column, 0)
        for row in range(self.gamesGrid.rowCount()):
            self.gamesGrid.setRowStretch(row, 0)
        self.gamesGrid.setColumnStretch(columns, 1)
        self.gamesGrid.setRowStretch(self.gamesGrid.rowCount(), 1)

    def panel_values(self):
        return {
            "notlar": self.detailNotes.toPlainText().strip(),
            "baslama": self.detailStart.text().strip(),
            "bitis": self.detailEnd.text().strip(),
        }

    def ask_unsaved(self):
        """Güncelle'ye basılmamış yazı varsa kaybolmadan önce sorar."""
        oyun = self.selected_game
        if oyun is None or all(oyun.get(k, "") == v for k, v in self.panel_values().items()):
            return
        cevap = QMessageBox.question(
            self, "Kaydedilmemiş not", f'“{oyun["ad"]}” için yazdıkların kaydedilsin mi?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if cevap == QMessageBox.Yes:
            self.save_notes()

    def select_game(self, game):
        self.ask_unsaved()
        self.show_details(game)

    def show_details(self, game):
        self.selected_game = game
        self.detailNameLabel.setText(game.get("ad", "İsimsiz oyun"))
        self.detailGenre.setText(game.get("tur") or "—")
        oynanis = game.get("oynanis") or "—"
        if self.detailGameplay.findText(oynanis) < 0:
            self.detailGameplay.addItem(oynanis)  # daha önce elle yazılmış değer
        self.detailGameplay.setCurrentText(oynanis)
        self.detailScore.setText(f'★ {game["puan"]} / 10' if game.get("puan") else "—")
        self.detailStatus.setText(game.get("durum") or "—")
        self.detailStart.setText(game.get("baslama", ""))
        self.detailEnd.setText(game.get("bitis", ""))
        self.detailNotes.setPlainText(game.get("notlar", ""))
        resim = kapak_resmi(game, 252, 140)
        if resim:
            self.detailCover.setPixmap(resim)
            self.removeCoverButton.setVisible(True)
        else:
            self.detailCover.setText("OYUN KAPAĞI\n(yatay görsel)")
            self.removeCoverButton.setVisible(False)
        self.detailsPanel.show()

    def close_panel(self):
        self.ask_unsaved()
        self.selected_game = None
        self.detailsPanel.hide()

    def save_notes(self):
        oyun = self.selected_game
        if oyun is None:
            return
        degerler = self.panel_values()
        hatali = [k for k in ("baslama", "bitis") if not tarih_gecerli(degerler[k])]
        if hatali:
            QMessageBox.warning(self, "Geçersiz tarih",
                                "Tarihi gg.aa.yyyy olarak gir (8 rakam). Hatalı tarih kaydedilmedi.")
            for anahtar in hatali:
                del degerler[anahtar]  # not ve doğru tarih yine kaydedilir
        elif degerler["baslama"] and degerler["bitis"]:
            bas = datetime.strptime(degerler["baslama"], "%d.%m.%Y")
            bit = datetime.strptime(degerler["bitis"], "%d.%m.%Y")
            if bit < bas:
                QMessageBox.warning(self, "Geçersiz tarih aralığı",
                                    "Bitiş tarihi başlama tarihinden önce olamaz.")
                del degerler["bitis"]
        if self.write_db(oyun_kayitlari.update_one, {"_id": oyun["_id"]}, {"$set": degerler}):
            oyun.update(degerler)
            self.statusBar().showMessage("Notlar kaydedildi.", 3500)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "games"):
            self.render_games()

    def showEvent(self, event):
        super().showEvent(event)
        self.render_games()

    def closeEvent(self, event):
        self.ask_unsaved()
        super().closeEvent(event)

    def add_game(self):
        dialog = GameDialog(parent=self)
        if dialog.exec_() != QDialog.Accepted:
            return
        data = dialog.data()
        if not data["ad"]:
            QMessageBox.warning(self, "Eksik bilgi", "Oyun adı boş bırakılamaz.")
            return
        if any(o["ad"].casefold() == data["ad"].casefold() for o in self.games):
            QMessageBox.warning(self, "Kayıt mevcut", "Bu oyun zaten var.")
            return
        data["kullanici"] = self.kullanici
        if self.write_db(oyun_kayitlari.insert_one, data):
            self.load_games()

    def save_gameplay(self, secim):
        """Oynanış türü seçilir seçilmez veritabanına kaydedilir."""
        oyun = self.selected_game
        if oyun is None:
            return
        deger = "" if secim == "—" else secim
        if self.write_db(oyun_kayitlari.update_one, {"_id": oyun["_id"]}, {"$set": {"oynanis": deger}}):
            oyun["oynanis"] = deger
            self.statusBar().showMessage("Oynanış türü kaydedildi.", 3500)

    def change_cover(self):
        oyun = self.selected_game
        if oyun is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Oyun kapağı seç", "", "Görseller (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        eski_kapak = oyun.get("kapak")
        dosya = f'{oyun["_id"]}{os.path.splitext(path)[1].lower()}'
        try:
            shutil.copy2(path, os.path.join(COVERS_DIR, dosya))
        except OSError as hata:
            QMessageBox.critical(self, "Kapak yüklenemedi", str(hata))
            return
        if self.write_db(oyun_kayitlari.update_one, {"_id": oyun["_id"]}, {"$set": {"kapak": dosya}}):
            if eski_kapak and eski_kapak != dosya:
                kapak_dosyasi_sil({"kapak": eski_kapak})
            oyun["kapak"] = dosya
            resim = kapak_resmi(oyun, 252, 140)
            if resim:
                self.detailCover.setPixmap(resim)
            self.removeCoverButton.setVisible(True)
            self.render_games()
            self.statusBar().showMessage("Kapak fotoğrafı güncellendi.", 3500)

    def remove_cover(self):
        oyun = self.selected_game
        if oyun is None or not oyun.get("kapak"):
            return
        cevap = QMessageBox.question(
            self, "Kapağı kaldır", f'“{oyun.get("ad", "Oyun")}” kapak fotoğrafı silinsin mi?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if cevap != QMessageBox.Yes:
            return
        if self.write_db(oyun_kayitlari.update_one, {"_id": oyun["_id"]}, {"$unset": {"kapak": ""}}):
            kapak_dosyasi_sil(oyun)
            oyun.pop("kapak", None)
            self.detailCover.clear()
            self.detailCover.setText("OYUN KAPAĞI\n(yatay görsel)")
            self.removeCoverButton.setVisible(False)
            self.render_games()
            self.statusBar().showMessage("Kapak fotoğrafı kaldırıldı.", 3500)

    def delete_game(self):
        oyun = self.selected_game
        if oyun is None:
            return
        cevap = QMessageBox.question(
            self, "Oyunu sil", f'“{oyun["ad"]}” kütüphaneden silinsin mi?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if cevap != QMessageBox.Yes:
            return
        if self.write_db(oyun_kayitlari.delete_one, {"_id": oyun["_id"]}):
            kapak_dosyasi_sil(oyun)
            self.selected_game = None
            self.detailsPanel.hide()
            self.load_games()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        QMessageBox.warning(None, "Oturum gerekli", "Önce Ekran 1'den oturum aç.")
        sys.exit()
    window = LibraryWindow(kullanici)
    window.show()
    sys.exit(app.exec_())
