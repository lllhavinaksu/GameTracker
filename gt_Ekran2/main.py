import os
import sys

from PyQt5 import uic
from pymongo.errors import PyMongoError
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QApplication, QBoxLayout, QComboBox, QDialog, QDialogButtonBox,
    QFormLayout, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QSpinBox, QTableWidgetItem, QToolButton, QVBoxLayout, QWidget
)

KLASOR = os.path.dirname(os.path.abspath(__file__))
UI_DOSYASI = os.path.join(KLASOR, "gt_scene2.ui")

# giris.py ve ortak.py, gt_Ekran1 klasöründe duruyor
sys.path.append(os.path.join(os.path.dirname(KLASOR), "gt_Ekran1"))
from giris import ayar_oku, istemci
from ortak import OrtakMenu, hero_guncelle, hero_paneli_olustur, kapak_dosyasi_sil
from turler import TURLER, tur_sec

oyun_kayitlari = istemci["game_tracker"]["oyunlar"]

# Durum hücresi arka plan renkleri (açık ve koyu mod)
DURUM_RENKLERI_ACIK = {
    "Oynanıyor": "#E9F4EF",
    "Tamamlandı": "#F8E7E8",
    "İstek listesi": "#FFF4DD",
    "Beklemede": "#F0EFF3",
}
DURUM_RENKLERI_KOYU = {
    "Oynanıyor": "#233B31",
    "Tamamlandı": "#44282C",
    "İstek listesi": "#42361E",
    "Beklemede": "#332E36",
}

# Koyu modda açık temanın üstüne eklenen renkler
KOYU_TEMA = """
QWidget { color: #EFE6E8; }
QWidget#Ekran2, QDialog, QMessageBox { background: #1F1A1B; }
QFrame#appHeader { background: #2B2426; border-bottom: 1px solid #44383B; }
QLabel#appBrand, QLabel#lblBaslik { color: #F0A5AE; }
QLabel#lblBolum { color: #EFE6E8; }
QLabel#lblAltBaslik, QLabel#lblBilgi { color: #BBAAAE; }
QLabel#lblToplam, QLabel#lblTamamlanan, QLabel#lblOynanan { background: #2B2426; border-color: #44383B; color: #EFE6E8; }
QLabel#lblToplam { border-top: 4px solid #B8323E; }
QLabel#lblOynanan { border-top: 4px solid #4A90C8; }
QLabel#lblTamamlanan { border-top: 4px solid #4FA57A; }
QLineEdit, QComboBox, QSpinBox { background: #2B2426; border-color: #44383B; color: #EFE6E8; }
QComboBox QAbstractItemView { background: #2B2426; color: #EFE6E8; selection-background-color: #35516E; }
QTableWidget#tblOyunlar { background: #2B2426; alternate-background-color: #312B2F; border-color: #44383B; selection-background-color: #2D435B; selection-color: #FFFFFF; }
QHeaderView::section { background: #342F38; color: #EFE6E8; border-bottom: 1px solid #48404E; }
QMessageBox QPushButton { background: #3A2F32; color: #EFE6E8; }
"""


class SayiHucresi(QTableWidgetItem):
    """Süre ve puan sütunları yazıya göre değil sayıya göre sıralanır."""
    def __init__(self, yazi, sayi):
        super().__init__(yazi)
        self.sayi = sayi

    def __lt__(self, diger):
        return self.sayi < diger.sayi


class OyunFormu(QDialog):
    """Yeni oyun ekleme ve seçili oyunu düzenleme penceresi."""
    def __init__(self, parent=None, oyun=None):
        super().__init__(parent)
        self.setWindowTitle("Oyunu düzenle" if oyun else "Yeni oyun ekle")
        self.setMinimumWidth(360)
        koyu = ayar_oku().get("koyu", False)
        if koyu:
            self.setStyleSheet("""
                QDialog { background: #1F1A1B; color: #EFE6E8; font-family: "Segoe UI"; font-size: 13px; }
                QLabel { color: #F0A5AE; font-weight: 600; }
                QLineEdit, QComboBox, QSpinBox { background: #2B2426; color: #EFE6E8; border: 1px solid #44383B;
                    border-radius: 7px; padding: 7px; min-height: 22px; }
                QComboBox QAbstractItemView { background: #2B2426; color: #EFE6E8; selection-background-color: #5A3A40; }
                QPushButton { background: #B8323E; color: white; border: 0; border-radius: 7px; padding: 8px 14px; font-weight: 600; }
            """)
        else:
            self.setStyleSheet("""
                QDialog { background: #F8F5F5; color: #382D30; font-family: "Segoe UI"; font-size: 13px; }
                QLabel { color: #623E43; font-weight: 600; }
                QLineEdit, QComboBox, QSpinBox { background: white; color: #382D30; border: 1px solid #E7DDE0;
                    border-radius: 7px; padding: 7px; min-height: 22px; }
                QPushButton { background: #B8323E; color: white; border: 0; border-radius: 7px; padding: 8px 14px; font-weight: 600; }
            """)

        self.txtAd = QLineEdit()
        self.cmbDurum = QComboBox()
        self.cmbDurum.addItems(["Oynanıyor", "Tamamlandı", "İstek listesi", "Beklemede"])
        self.txtGelistirici = QLineEdit()
        self.cmbPlatform = QComboBox()
        self.cmbPlatform.setEditable(True)
        self.cmbPlatform.addItems(["Steam", "Epic Games", "PlayStation", "Xbox", "Nintendo Switch", "PC", "Diğer"])
        self.spnSure = QSpinBox()
        self.spnSure.setRange(0, 99999)
        self.spnSure.setSuffix(" saat")
        self.cmbTur = QComboBox()
        self.cmbTur.addItems(TURLER)
        self.spnPuan = QSpinBox()
        self.spnPuan.setRange(0, 10)
        self.spnPuan.setSpecialValueText("Puan yok")
        self.spnPuan.setSuffix(" / 10")

        form = QFormLayout()
        form.setSpacing(12)
        form.addRow("Oyun adı *", self.txtAd)
        form.addRow("Durum", self.cmbDurum)
        form.addRow("Geliştirici", self.txtGelistirici)
        form.addRow("Platform", self.cmbPlatform)
        form.addRow("Oynama süresi", self.spnSure)
        form.addRow("Tür", self.cmbTur)
        form.addRow("Puan", self.spnPuan)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Kaydet")
        buttons.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        if oyun:
            self.txtAd.setText(oyun.get("ad", ""))
            self.cmbDurum.setCurrentText(oyun.get("durum", "Oynanıyor"))
            self.txtGelistirici.setText(oyun.get("gelistirici", ""))
            self.cmbPlatform.setCurrentText(oyun.get("platform", "PC"))
            self.spnSure.setValue(oyun.get("sure", 0))
            tur_sec(self.cmbTur, oyun.get("tur", "Diğer"))
            self.spnPuan.setValue(oyun.get("puan", 0))

    def verileri_al(self):
        return {
            "ad": self.txtAd.text().strip(),
            "durum": self.cmbDurum.currentText(),
            "gelistirici": self.txtGelistirici.text().strip(),
            "platform": self.cmbPlatform.currentText().strip(),
            "sure": self.spnSure.value(),
            "tur": self.cmbTur.currentText().strip(),
            "puan": self.spnPuan.value(),
        }


class OyunEkrani(OrtakMenu, QWidget):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(UI_DOSYASI, self)
        self.kur_ust_baslik()
        self.oyunlar = []  # veritabanından doldurulur

        self.tblOyunlar.setColumnCount(10)
        self.tblOyunlar.setHorizontalHeaderLabels([
            "", "", "Oyun adı", "Durum", "Geliştirici", "Platform", "Süre", "Tür", "Puan", ""
        ])
        header = self.tblOyunlar.horizontalHeader()
        # İşlem simgeleri oyun adının SOLUNDA; çöp kutusu puanın SAĞINDA.
        header.setStretchLastSection(False)
        for col in (0, 1, 9):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            self.tblOyunlar.setColumnWidth(col, 38)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for col, genislik in ((3, 125), (4, 175), (5, 115), (6, 86), (7, 120), (8, 78)):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            self.tblOyunlar.setColumnWidth(col, genislik)
        self.tblOyunlar.verticalHeader().setVisible(False)
        self.tblOyunlar.verticalHeader().setDefaultSectionSize(48)

        # Yan menü, ana ekrandakiyle aynı şekilde açılıp kapanır.
        self.frame_menu.setVisible(True)
        self.hero_panel = hero_paneli_olustur("Oyun Takibi", self.oyun_ekle)
        self.lblBaslik.hide()
        self.btnEkle.hide()
        self.anaLayout.insertWidget(0, self.hero_panel)
        self.menuyu_kur()
        self.btn_anasayfa.clicked.connect(lambda: self.ekrani_ac("gt_Ekran1"))
        self.btn_kutuphane.clicked.connect(lambda: self.ekrani_ac("gt_Ekran3"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))
        self.btn_oyun_takip.setEnabled(False)
        self.btn_oyun_takip.setToolTip("Şu anda Oyun Takip ekranındasın")
        for button in self.frame_menu.findChildren(type(self.btn_menu)):
            button.setCursor(Qt.PointingHandCursor)
        self.btnEkle.clicked.connect(self.oyun_ekle)
        self.txtArama.textChanged.connect(self.filtrele)
        self.cmbDurum.currentTextChanged.connect(self.filtrele)
        self.tblOyunlar.cellDoubleClicked.connect(lambda _r, _c: self.oyun_duzenle_secili())

        self.tabloyu_yenile()

    def kur_ust_baslik(self):
        """Hamburger ve uygulama adını Ekran 1'deki üst çubuğa taşır."""
        root = self.layout()
        sidebar, content_layout = self.frame_menu, self.anaLayout
        body = QWidget(self)
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        root.removeWidget(sidebar)
        root.removeItem(content_layout)
        content = QWidget(body)
        content.setObjectName("w_icerik")
        content.setLayout(content_layout)
        sidebar.setParent(body)
        body_layout.addWidget(sidebar)
        body_layout.addWidget(content, 1)

        header = QFrame(self)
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

    def aksiyon_butonu(self, sembol, ipucu, renk, hover, callback):
        buton = QToolButton()
        buton.setText(sembol)
        buton.setToolTip(ipucu)
        buton.setCursor(Qt.PointingHandCursor)
        buton.setFixedSize(32, 32)
        buton.setFont(QFont("Segoe UI Symbol", 13))
        buton.setStyleSheet(f"""
            QToolButton {{ color: {renk}; background: transparent; border: none; border-radius: 7px; }}
            QToolButton:hover {{ background: {hover}; }}
        """)
        buton.clicked.connect(callback)
        return buton

    def oyunlari_yukle(self):
        try:
            self.oyunlar = list(oyun_kayitlari.find({"kullanici": self.kullanici}))
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "MongoDB'ye bağlanılamadı.")

    def veritabanina_yaz(self, islem, *bilgiler):
        try:
            islem(*bilgiler)
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "Değişiklik kaydedilemedi.")
            return
        self.tabloyu_yenile()

    def temayi_uygula(self, koyu):
        super().temayi_uygula(koyu)
        if hasattr(self, "tblOyunlar") and hasattr(self, "oyunlar"):
            self.durum_renklerini_guncelle(koyu)

    def durum_renklerini_guncelle(self, koyu):
        renkler = DURUM_RENKLERI_KOYU if koyu else DURUM_RENKLERI_ACIK
        varsayilan = "#2B2426" if koyu else "#FFFFFF"
        for row in range(self.tblOyunlar.rowCount()):
            item = self.tblOyunlar.item(row, 3)
            if item is not None:
                item.setBackground(QColor(renkler.get(item.text(), varsayilan)))

    def tabloyu_yenile(self):
        self.oyunlari_yukle()
        koyu = ayar_oku().get("koyu", False)
        renkler = DURUM_RENKLERI_KOYU if koyu else DURUM_RENKLERI_ACIK
        self.tblOyunlar.setSortingEnabled(False)
        self.tblOyunlar.setRowCount(len(self.oyunlar))
        for row, oyun in enumerate(self.oyunlar):
            ad = oyun.get("ad", "İsimsiz oyun")
            durum = oyun.get("durum", "Beklemede")
            sure = oyun.get("sure", 0)
            puan = oyun.get("puan", 0)
            favori = bool(oyun.get("favori", False))
            degerler = [
                (2, ad), (3, durum), (4, oyun.get("gelistirici", "")),
                (5, oyun.get("platform", "")), (6, f"{sure} sa"), (7, oyun.get("tur", "")),
                (8, f"{puan}/10" if puan else "—")
            ]
            for col, deger in degerler:
                if col in (6, 8):
                    item = SayiHucresi(deger, sure if col == 6 else puan)
                else:
                    item = QTableWidgetItem(deger)
                if col == 2:
                    item.setData(Qt.UserRole, oyun.get("_id"))
                item.setTextAlignment(Qt.AlignVCenter | (Qt.AlignLeft if col in (2, 4) else Qt.AlignCenter))
                if col == 3:
                    item.setBackground(QColor(renkler.get(durum, "#2B2426" if koyu else "#FFFFFF")))
                self.tblOyunlar.setItem(row, col, item)

            # Her satırdaki kalp, kalem ve çöp kutusu doğrudan ilgili oyunda işlem yapar.
            # o=oyun yazılmasının sebebi, döngüdeki o anki oyunu butona sabitlemektir.
            kalp = self.aksiyon_butonu(
                "♥" if favori else "♡",
                "Favorilerden çıkar" if favori else "Favorilere ekle",
                "#F08A96" if (favori and koyu) else ("#B8323E" if favori else "#8E7E81"),
                "#3A2F32" if koyu else "#FCEEF3",
                lambda checked=False, o=oyun: self.favori_degistir(o)
            )
            kalem = self.aksiyon_butonu(
                "✎", "Oyunu düzenle", "#A8CFF2" if koyu else "#2F6FAE",
                "#233447" if koyu else "#E9F2FB",
                lambda checked=False, o=oyun: self.oyun_duzenle(o)
            )
            cop = self.aksiyon_butonu(
                "🗑", "Oyunu sil", "#F08A96" if koyu else "#B8323E",
                "#3A2F32" if koyu else "#FCEDEF",
                lambda checked=False, o=oyun: self.oyun_sil(o)
            )
            self.tblOyunlar.setCellWidget(row, 0, kalp)
            self.tblOyunlar.setCellWidget(row, 1, kalem)
            self.tblOyunlar.setCellWidget(row, 9, cop)

        self.tblOyunlar.setSortingEnabled(True)
        self.filtrele()
        self.istatistikleri_guncelle()

    def filtrele(self):
        arama = self.txtArama.text().strip().casefold()
        durum = self.cmbDurum.currentText()
        for row in range(self.tblOyunlar.rowCount()):
            ad_item = self.tblOyunlar.item(row, 2)
            gelistirici_item = self.tblOyunlar.item(row, 4)
            durum_item = self.tblOyunlar.item(row, 3)
            ad = ad_item.text().casefold() if ad_item else ""
            gelistirici = gelistirici_item.text().casefold() if gelistirici_item else ""
            satir_durumu = durum_item.text() if durum_item else ""
            eslesme = arama in ad or arama in gelistirici
            durum_eslesme = durum == "Tüm durumlar" or satir_durumu == durum
            self.tblOyunlar.setRowHidden(row, not (eslesme and durum_eslesme))

    def secili_oyun_indeksi(self):
        row = self.tblOyunlar.currentRow()
        if row < 0:
            return None
        item = self.tblOyunlar.item(row, 2)
        if item is None:
            return None
        oyun_id = item.data(Qt.UserRole)
        return next((i for i, oyun in enumerate(self.oyunlar) if oyun.get("_id") == oyun_id), None)

    def oyun_ekle(self):
        form = OyunFormu(self)
        if form.exec_() == QDialog.Accepted:
            yeni = form.verileri_al()
            if not yeni["ad"]:
                QMessageBox.warning(self, "Eksik bilgi", "Oyun adı boş bırakılamaz.")
                return
            if any(o.get("ad", "").casefold() == yeni["ad"].casefold() for o in self.oyunlar):
                QMessageBox.warning(self, "Kayıt mevcut", "Bu oyun koleksiyonunda zaten bulunuyor.")
                return
            yeni["favori"] = False
            yeni["kullanici"] = self.kullanici
            self.veritabanina_yaz(oyun_kayitlari.insert_one, yeni)

    def oyun_duzenle_secili(self):
        index = self.secili_oyun_indeksi()
        if index is not None:
            self.oyun_duzenle(self.oyunlar[index])

    def oyun_duzenle(self, oyun):
        if oyun not in self.oyunlar:
            return
        index = self.oyunlar.index(oyun)
        form = OyunFormu(self, oyun)
        if form.exec_() == QDialog.Accepted:
            yeni = form.verileri_al()
            if not yeni["ad"]:
                QMessageBox.warning(self, "Eksik bilgi", "Oyun adı boş bırakılamaz.")
                return
            if any(i != index and o.get("ad", "").casefold() == yeni["ad"].casefold() for i, o in enumerate(self.oyunlar)):
                QMessageBox.warning(self, "Kayıt mevcut", "Bu oyun koleksiyonunda zaten bulunuyor.")
                return
            self.veritabanina_yaz(oyun_kayitlari.update_one, {"_id": oyun["_id"]}, {"$set": yeni})

    def oyun_sil(self, oyun):
        if oyun not in self.oyunlar:
            return
        ad = oyun.get("ad", "İsimsiz oyun")
        cevap = QMessageBox.question(
            self, "Oyunu sil", f'“{ad}” koleksiyonundan silinsin mi?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if cevap == QMessageBox.Yes:
            kapak_dosyasi_sil(oyun)
            self.veritabanina_yaz(oyun_kayitlari.delete_one, {"_id": oyun["_id"]})

    def favori_degistir(self, oyun):
        if oyun not in self.oyunlar:
            return
        self.veritabanina_yaz(oyun_kayitlari.update_one, {"_id": oyun["_id"]},
                              {"$set": {"favori": not bool(oyun.get("favori", False))}})

    def istatistikleri_guncelle(self):
        toplam = len(self.oyunlar)
        oynanan = sum(1 for oyun in self.oyunlar if oyun.get("durum") == "Oynanıyor")
        tamamlanan = sum(1 for oyun in self.oyunlar if oyun.get("durum") == "Tamamlandı")
        self.lblToplam.setText(f"TOPLAM OYUN\n{toplam} oyun")
        self.lblOynanan.setText(f"OYNANIYOR\n{oynanan} oyun")
        self.lblTamamlanan.setText(f"TAMAMLANAN\n{tamamlanan} oyun")
        hero_guncelle(self.hero_panel, self.oyunlar)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        print("Önce gt_Ekran1/main.py dosyasını çalıştırıp oturum aç.")
        sys.exit()
    pencere = OyunEkrani(kullanici)
    pencere.show()
    if "--add-game" in sys.argv:
        QTimer.singleShot(0, pencere.oyun_ekle)
    sys.exit(app.exec_())
