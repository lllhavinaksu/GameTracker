"""Bütün ekranlarda ortak olan menü işlemleri."""
import ctypes
import json
import os
import sys
import threading
from urllib.request import urlopen

from PyQt5.QtCore import QProcess, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QMessageBox, QProgressBar,
    QPushButton, QSizePolicy, QSpacerItem, QVBoxLayout, QWidget,
)
from pymongo.errors import PyMongoError

from giris import ayar_oku, ayar_yaz, kullanici_bul

# Open-Meteo API için desteklenen şehirler: (enlem, boylam)
SEHIRLER = {
    "Kütahya": (39.42, 29.98),
    "İstanbul": (41.01, 28.98),
    "Ankara": (39.93, 32.86),
    "Antalya": (36.89, 30.71),
    "Van": (38.50, 43.38),
}

def olcek_hesapla(genislik, yukseklik):
    """1920x1080 ekranda 1.25 verir; küçük ekranda 1'in altına inmez."""
    olcek = min(genislik / 1536, yukseklik / 864)
    return round(max(1.0, min(olcek, 1.75)), 2)


def ekrani_olcekle():
    """Yazı, buton ve kartları ekran boyutuna göre büyütür (yalnızca Windows)."""
    if not hasattr(ctypes, "windll"):
        return
    ctypes.windll.user32.SetProcessDPIAware()  # ekranın gerçek piksel sayısını al
    genislik = ctypes.windll.user32.GetSystemMetrics(0)
    yukseklik = ctypes.windll.user32.GetSystemMetrics(1)
    os.environ["QT_SCALE_FACTOR"] = str(olcek_hesapla(genislik, yukseklik))


# QApplication oluşturulmadan önce çalışmalı; bu dosya import edilince çalışır
ekrani_olcekle()

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COVERS_DIR = os.path.join(PROJE, "gt_Ekran3", "game_covers")


def kapak_dosyasi_sil(oyun):
    """Oyun silindiğinde veya kapağı değiştiğinde eski kapak dosyasını kaldırır."""
    kapak = (oyun or {}).get("kapak")
    if not kapak:
        return
    yol = os.path.join(COVERS_DIR, kapak)
    try:
        if os.path.isfile(yol):
            os.remove(yol)
    except OSError:
        pass


HERO_STIL_ACIK = """
QFrame#hero_card {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #6E1824, stop:0.55 #A52C38, stop:1 #C94555);
    border-radius: 16px;
    border: none;
}
QLabel#hero_baslik {
    color: #FFFFFF;
    font-family: "Bahnschrift", "Segoe UI";
    font-size: 32px;
    font-weight: 700;
}
QLabel#hero_alt { color: #FCE8EB; font-size: 14px; }
QLabel#hero_tamamlama_yazi { color: #FFE4E8; font-size: 12px; font-weight: 600; }
QProgressBar#hero_bar {
    background: rgba(255, 255, 255, 0.22);
    border: none;
    border-radius: 5px;
    max-height: 10px;
    min-height: 10px;
}
QProgressBar#hero_bar::chunk { background: #FFD166; border-radius: 5px; }
QPushButton#btn_hero_ekle {
    background: #FFFFFF;
    color: #7A1F2B;
    border: none;
    border-radius: 10px;
    padding: 12px 20px;
    font-size: 14px;
    font-weight: 700;
}
QPushButton#btn_hero_ekle:hover { background: #FFF0F2; }
"""

HERO_STIL_KOYU = """
QFrame#hero_card {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4A121B, stop:0.55 #7A1F2B, stop:1 #9D2636);
}
"""


def hero_paneli_olustur(baslik, ekle_tikla):
    """Tüm ekranların üstünde kullanılan ortak hero panelini oluşturur."""
    kart = QFrame()
    kart.setObjectName("hero_card")
    kart.setMinimumHeight(120)
    kart.setStyleSheet(HERO_STIL_ACIK + (HERO_STIL_KOYU if ayar_oku().get("koyu", False) else ""))

    ana_duzen = QHBoxLayout(kart)
    ana_duzen.setContentsMargins(24, 18, 24, 18)
    ana_duzen.setSpacing(18)

    sol = QVBoxLayout()
    sol.setSpacing(6)
    lbl_baslik = QLabel(baslik)
    lbl_baslik.setObjectName("hero_baslik")
    lbl_alt = QLabel("0 oyun  •  0 saat gameplay")
    lbl_alt.setObjectName("hero_alt")
    lbl_alt.setWordWrap(True)

    prog_satir = QHBoxLayout()
    prog_satir.setSpacing(10)
    bar = QProgressBar()
    bar.setObjectName("hero_bar")
    bar.setMaximumSize(260, 10)
    bar.setValue(0)
    bar.setTextVisible(False)
    lbl_yuzde = QLabel("%0 tamamlandı")
    lbl_yuzde.setObjectName("hero_tamamlama_yazi")
    prog_satir.addWidget(bar)
    prog_satir.addWidget(lbl_yuzde)
    prog_satir.addItem(QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Minimum))

    sol.addWidget(lbl_baslik)
    sol.addWidget(lbl_alt)
    sol.addLayout(prog_satir)

    btn_ekle = QPushButton("＋  Yeni oyun ekle")
    btn_ekle.setObjectName("btn_hero_ekle")
    btn_ekle.setCursor(Qt.PointingHandCursor)
    btn_ekle.clicked.connect(ekle_tikla)

    ana_duzen.addLayout(sol, 1)
    ana_duzen.addWidget(btn_ekle)

    kart.lbl_alt = lbl_alt
    kart.bar_tamamlama = bar
    kart.lbl_tamamlama_yazi = lbl_yuzde
    return kart


def hero_guncelle(kart, oyunlar):
    """Ortak hero panelindeki oyun sayısı, süre ve tamamlanma yüzdesini günceller."""
    if kart is None:
        return
    toplam = len(oyunlar)
    biten = sum(o.get("durum") == "Tamamlandı" for o in oyunlar)
    toplam_saat = sum(o.get("sure", 0) for o in oyunlar)
    yuzde = round(100 * biten / toplam) if toplam else 0
    kart.lbl_alt.setText(f"{toplam} oyun  •  {toplam_saat} saat gameplay")
    kart.bar_tamamlama.setValue(yuzde)
    kart.lbl_tamamlama_yazi.setText(f"%{yuzde} tamamlandı")


class HavaDurumuWidget(QFrame):
    """Üst çubukta şehir seçmeli hava durumu kutusu (tüm ekranlarda ortak)."""
    hava_geldi = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("hava_kutu")
        duzen = QHBoxLayout(self)
        duzen.setContentsMargins(10, 4, 10, 4)
        duzen.setSpacing(8)

        self.cmb_sehir = QComboBox()
        self.cmb_sehir.setObjectName("cmb_hava_sehir")
        self.cmb_sehir.addItems(list(SEHIRLER.keys()))
        self.cmb_sehir.setCursor(Qt.PointingHandCursor)

        kayitli_sehir = ayar_oku().get("sehir", "Kütahya")
        if kayitli_sehir not in SEHIRLER:
            kayitli_sehir = "Kütahya"
        self.cmb_sehir.setCurrentText(kayitli_sehir)

        self.lbl_derece = QLabel("Yükleniyor...")
        self.lbl_derece.setObjectName("lbl_hava_derece")

        duzen.addWidget(self.cmb_sehir)
        duzen.addWidget(self.lbl_derece)

        self.hava_geldi.connect(self.lbl_derece.setText)
        self.cmb_sehir.currentTextChanged.connect(self.sehir_degisti)
        self.temayi_uygula(ayar_oku().get("koyu", False))
        self.hava_getir(kayitli_sehir)

    def temayi_uygula(self, koyu):
        if koyu:
            self.setStyleSheet("""
                QFrame#hava_kutu { background: #3A2F32; border: 1px solid #4E4044; border-radius: 14px; }
                QComboBox#cmb_hava_sehir { background: transparent; color: #EFE6E8; border: none; font-size: 13px; font-weight: 600; padding: 2px 4px; min-width: 82px; min-height: 0px; }
                QComboBox#cmb_hava_sehir QAbstractItemView { background: #2B2426; color: #EFE6E8; selection-background-color: #5A3A40; }
                QLabel#lbl_hava_derece { color: #F0A5AE; font-size: 13px; font-weight: 700; }
            """)
        else:
            self.setStyleSheet("""
                QFrame#hava_kutu { background: #F8EDEF; border: 1px solid #EBD8DC; border-radius: 14px; }
                QComboBox#cmb_hava_sehir { background: transparent; color: #382D30; border: none; font-size: 13px; font-weight: 600; padding: 2px 4px; min-width: 82px; min-height: 0px; }
                QComboBox#cmb_hava_sehir QAbstractItemView { background: #FFFFFF; color: #382D30; selection-background-color: #F8E7E8; }
                QLabel#lbl_hava_derece { color: #7A1F2B; font-size: 13px; font-weight: 700; }
            """)

    def sehir_degisti(self, sehir):
        ayar_yaz("sehir", sehir)
        self.lbl_derece.setText("Yükleniyor...")
        self.hava_getir(sehir)

    def hava_getir(self, sehir):
        enlem, boylam = SEHIRLER.get(sehir, SEHIRLER["Kütahya"])
        url = (f"https://api.open-meteo.com/v1/forecast"
               f"?latitude={enlem}&longitude={boylam}&current=temperature_2m")

        def istek():
            try:
                with urlopen(url, timeout=5) as cevap:
                    veri = json.load(cevap)
                derece = veri["current"]["temperature_2m"]
                self.hava_geldi.emit(f"🌤 {derece:.0f}°C")
            except Exception:
                self.hava_geldi.emit("Alınamadı")

        threading.Thread(target=istek, daemon=True).start()


class OrtakMenu:
    koyu_stil = ""  # her ekran kendi koyu renklerini yazar
    yonetici = None  # uygulama.py çalışırken ortak ana pencere

    def menuyu_kur(self):
        self.acik_stil = self.styleSheet()
        koyu = ayar_oku().get("koyu", False)
        self.hava_paneli_ekle()
        self.temayi_uygula(koyu)
        self.btn_menu.clicked.connect(self.menuyu_ac_kapat)
        # window(): sayfanın içinde durduğu pencereyi kapatır
        self.btn_cikis.clicked.connect(lambda: self.window().close())
        self.btn_profil.clicked.connect(self.profil_goster)
        self.btn_tema.clicked.connect(self.temayi_degistir)
        self.btn_oturum_kapat.clicked.connect(self.oturumu_kapat)

    def hava_paneli_ekle(self):
        """Üst çubuğun sağ köşesine ortak şehir seçmeli hava durumu kutusunu ekler."""
        ust = self.findChild(QFrame, "frame_header") or self.findChild(QFrame, "appHeader")
        if ust is None or ust.layout() is None:
            return
        eski_lbl = self.findChild(QLabel, "lbl_hava")
        if eski_lbl is not None:
            eski_lbl.hide()
        self.hava_widget = HavaDurumuWidget(ust)
        ust.layout().addWidget(self.hava_widget)

    def menuyu_ac_kapat(self):
        self.frame_menu.setVisible(self.frame_menu.isHidden())

    def temayi_uygula(self, koyu):
        self.setStyleSheet(self.acik_stil + (self.koyu_stil if koyu else ""))
        self.btn_tema.setText("☀  Açık mod" if koyu else "🌙  Koyu mod")
        if hasattr(self, "hero_panel"):
            self.hero_panel.setStyleSheet(HERO_STIL_ACIK + (HERO_STIL_KOYU if koyu else ""))
        if hasattr(self, "hava_widget"):
            self.hava_widget.temayi_uygula(koyu)

    def temayi_degistir(self):
        koyu = not ayar_oku().get("koyu", False)
        ayar_yaz("koyu", koyu)
        self.temayi_uygula(koyu)

    def profil_goster(self):
        try:
            kayit = kullanici_bul(self.kullanici)
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "MongoDB'ye bağlanılamadı.")
            return
        if kayit is None:
            QMessageBox.warning(self, "Hata", "Kullanıcı bulunamadı.")
            return
        QMessageBox.information(
            self, "Profil",
            f"Kullanıcı adı: {kayit['kullanici']}\n"
            f"Kayıt tarihi: {kayit['kayit_tarihi']}\n"
            f"Son giriş: {kayit['son_giris']}")

    def oturumu_kapat(self):
        ayar_yaz("kullanici", None)
        self.ekrani_ac("gt_Ekran1")  # oturum olmadığı için giriş ekranı açılır

    def ekrani_ac(self, klasor, argumanlar=None):
        if OrtakMenu.yonetici:  # aynı pencerede sayfa değiştir
            OrtakMenu.yonetici.goster(klasor, argumanlar)
            return
        yol = os.path.join(PROJE, klasor, "main.py")
        if not os.path.exists(yol):
            QMessageBox.warning(self, "Hata", f"Ekran bulunamadı:\n{yol}")
            return
        QProcess.startDetached(sys.executable, [yol] + (argumanlar or []))
        self.close()
