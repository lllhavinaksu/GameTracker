import json
import os
import sys
import threading
from urllib.request import urlopen

from PyQt5 import QtCore, QtWidgets, uic

# .ui dosyasını main.py'nin bulunduğu klasörde arar
KLASOR = os.path.dirname(os.path.abspath(__file__))

# Open-Meteo: ücretsiz hava durumu API'si (anahtar gerekmez)
# Koordinatlar Kütahya; şehri değiştirmek için enlem/boylamı değiştir
HAVA_URL = ("https://api.open-meteo.com/v1/forecast"
            "?latitude=39.42&longitude=29.98&current=temperature_2m")


class AnaSayfa(QtWidgets.QMainWindow):
    hava_geldi = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(KLASOR, "gt_anasayfa.ui"), self)

        # Yan menü başta kapalı
        self.frame_menu.hide()

        # Buton bağlantıları
        self.btn_menu.clicked.connect(self.menuyu_ac_kapat)
        self.btn_cikis.clicked.connect(self.close)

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

    def menuyu_ac_kapat(self):
        kapali_mi = self.frame_menu.isHidden()
        self.frame_menu.setVisible(kapali_mi)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    pencere = AnaSayfa()
    pencere.show()
    sys.exit(app.exec_())
