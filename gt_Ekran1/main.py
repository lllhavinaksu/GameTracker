import json
import os
import sys
import threading
from urllib.request import urlopen

from PyQt5 import QtCore, QtWidgets, uic

try:
    from .giris import GirisEkrani, ayar_oku
    from .ortak import OrtakMenu
except ImportError:
    from giris import GirisEkrani, ayar_oku
    from ortak import OrtakMenu

# .ui dosyasını main.py'nin bulunduğu klasörde arar
KLASOR = os.path.dirname(os.path.abspath(__file__))

# Open-Meteo: ücretsiz hava durumu API'si (anahtar gerekmez)
# Koordinatlar Kütahya; şehri değiştirmek için enlem/boylamı değiştir
HAVA_URL = ("https://api.open-meteo.com/v1/forecast"
            "?latitude=39.42&longitude=29.98&current=temperature_2m")


# Koyu modda açık temanın üstüne eklenen renkler
KOYU_TEMA = """
QWidget { color: #EFE6E8; }
#centralwidget, QDialog, QMessageBox { background: #1F1A1B; }
#frame_header, #stat_toplam, #stat_biten, #card_son, #card_enler, #card_istatistik, #card_oneri { background: #2B2426; border-color: #44383B; }
#lbl_header, #lbl_enler_baslik, #lbl_istatistik_baslik, #lbl_oneri_baslik, #lbl_son_baslik { color: #F0A5AE; }
#lbl_sayfa_baslik, #lbl_en_cok_oynanan, #lbl_en_cok_favlanan, #lbl_begenilenler { color: #EFE6E8; }
#lbl_sayfa_alt, #stat_toplam_yazi, #stat_biten_yazi, #lbl_alt, #lbl_grafik, #lbl_oneriler, #lbl_son_eklenen { color: #BBAAAE; }
#lbl_hava { background: #3A2F32; color: #EFE6E8; border-color: #44383B; }
QMessageBox QPushButton { background: #3A2F32; padding: 6px 16px; }
"""


class AnaSayfa(OrtakMenu, QtWidgets.QMainWindow):
    koyu_stil = KOYU_TEMA
    hava_geldi = QtCore.pyqtSignal(str)

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(os.path.join(KLASOR, "gt_anasayfa.ui"), self)

        self.menuyu_kur()
        self.btn_kutuphane.clicked.connect(lambda: self.ekrani_ac("gt_Ekran3"))
        self.btn_oyun_ekle.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))

        # Pencere donmasın diye hava durumu arka planda alınır
        self.hava_geldi.connect(self.lbl_hava.setText)
        threading.Thread(target=self.hava_getir, daemon=True).start()

    def hava_getir(self):
        try:
            with urlopen(HAVA_URL, timeout=5) as cevap:
                veri = json.load(cevap)
            derece = veri["current"]["temperature_2m"]
            self.hava_geldi.emit(f"🌤 Kütahya  {derece:.0f}°C")
        except Exception:
            self.hava_geldi.emit("Hava durumu alınamadı")


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    # Açık oturum yoksa önce giriş ekranını göster
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        giris = GirisEkrani()
        if giris.exec_() != QtWidgets.QDialog.Accepted:
            sys.exit()  # giriş ekranı kapatıldı
        kullanici = giris.kullanici
    pencere = AnaSayfa(kullanici)
    pencere.show()
    sys.exit(app.exec_())
