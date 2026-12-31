import json
import os
import sys
import threading
from urllib.request import urlopen

from PyQt5 import QtCore, QtWidgets, uic

from pymongo.errors import PyMongoError

from giris import GirisEkrani, ayar_oku, istemci
from ortak import OrtakMenu

# .ui dosyasını main.py'nin bulunduğu klasörde arar
KLASOR = os.path.dirname(os.path.abspath(__file__))

# Open-Meteo: ücretsiz hava durumu API'si (anahtar gerekmez)
# Koordinatlar Kütahya; şehri değiştirmek için enlem/boylamı değiştir
HAVA_URL = ("https://api.open-meteo.com/v1/forecast"
            "?latitude=39.42&longitude=29.98&current=temperature_2m")


oyun_kayitlari = istemci["game_tracker"]["oyunlar"]  # Ekran 2 ve 3 ile aynı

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
        self.verileri_goster()
        self.btn_kutuphane.clicked.connect(lambda: self.ekrani_ac("gt_Ekran3"))
        self.btn_oyun_ekle.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))

        # Pencere donmasın diye hava durumu arka planda alınır
        self.hava_geldi.connect(self.lbl_hava.setText)
        threading.Thread(target=self.hava_getir, daemon=True).start()

    def verileri_goster(self):
        """Ana sayfadaki kartları veritabanındaki oyunlarla doldurur."""
        try:
            # _id eklenme sırasına göre arttığı için son eleman en yeni oyundur
            oyunlar = list(oyun_kayitlari.find({"kullanici": self.kullanici}).sort("_id", 1))
        except PyMongoError:
            self.lbl_son_eklenen.setText("MongoDB'ye bağlanılamadı.")
            return
        if not oyunlar:
            return  # tasarımdaki "henüz oyun yok" yazıları kalsın

        def adlar(liste):
            return ", ".join(o["ad"] for o in liste[:3]) or "-"

        self.lbl_toplam.setText(str(len(oyunlar)))
        self.lbl_tamamlanan.setText(str(sum(o["durum"] == "Tamamlandı" for o in oyunlar)))
        self.lbl_son_eklenen.setText(oyunlar[-1]["ad"])

        en_cok = max(oyunlar, key=lambda o: o.get("sure", 0))
        if en_cok.get("sure"):
            self.lbl_en_cok_oynanan.setText(f'En çok oynanan: {en_cok["ad"]} ({en_cok["sure"]} sa)')
        sevilenler = [o for o in oyunlar if o.get("puan", 0) >= 8]
        self.lbl_en_cok_favlanan.setText("Favoriler: " + adlar([o for o in oyunlar if o.get("favori")]))
        self.lbl_begenilenler.setText("Beğenilenler: " + adlar(sevilenler))

        satirlar = []
        for durum in ("Oynanıyor", "Tamamlandı", "İstek listesi", "Beklemede"):
            sayi = sum(o["durum"] == durum for o in oyunlar)
            cubuk = "■" * round(10 * sayi / len(oyunlar))
            satirlar.append(f"{durum} ({sayi})\n{cubuk}")
        self.lbl_grafik.setText("\n".join(satirlar))

        # Öneri: istek listesinde, sevdiğin türlerde olanlar önce gelir
        turler = {o.get("tur") for o in sevilenler}
        istekler = [o for o in oyunlar if o["durum"] == "İstek listesi"]
        istekler.sort(key=lambda o: o.get("tur") not in turler)
        if istekler:
            self.lbl_oneriler.setText("Sırada bunlar olabilir: " + adlar(istekler))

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
