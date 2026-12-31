"""Game Tracker ekran 4: koleksiyon istatistikleri."""
import os
import sys
from collections import Counter

from PyQt5 import uic
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox
from pymongo.errors import PyMongoError

KLASOR = os.path.dirname(os.path.abspath(__file__))
# giris.py ve ortak.py, gt_Ekran1 klasöründe duruyor
sys.path.append(os.path.join(os.path.dirname(KLASOR), "gt_Ekran1"))
from giris import ayar_oku, istemci
from ortak import OrtakMenu, hero_guncelle, hero_paneli_olustur

oyun_kayitlari = istemci["game_tracker"]["oyunlar"]  # Ekran 2 ve 3 ile aynı

DURUM_RENKLERI = {
    "Oynanıyor": "#4A90C8",
    "Tamamlandı": "#4FA57A",
    "İstek listesi": "#E3A52F",
    "Beklemede": "#A49AA8",
}

KOYU_TEMA = """
QWidget { color: #EFE6E8; }
QMainWindow, QWidget#centralwidget, QScrollArea, QWidget#content, QMessageBox { background: #1F1A1B; }
QFrame#appHeader, QFrame[kart="true"] { background: #2B2426; border-color: #44383B; }
QFrame#totalCard { border-top: 4px solid #B8323E; }
QFrame#completedCard { border-top: 4px solid #2E8B57; }
QFrame#hoursCard { border-top: 4px solid #2F6FAE; }
QFrame#scoreCard { border-top: 4px solid #C98400; }
QLabel#appBrand, QLabel#pageTitle, QLabel#statusTitle, QLabel#genreTitle, QLabel#hoursTitle, QLabel#platformTitle { color: #F0A5AE; }
QLabel#totalCaption, QLabel#completedCaption, QLabel#hoursCaption, QLabel#scoreCaption { color: #CBBAC0; }
QProgressBar { background: #3A2F32; }
QMessageBox QPushButton { background: #3A2F32; color: #EFE6E8; }
"""


class StatisticsWindow(OrtakMenu, QMainWindow):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        uic.loadUi(os.path.join(KLASOR, "gt_scene4.ui"), self)
        self.hero_panel = hero_paneli_olustur(
            "İstatistikler", lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.pageTitle.hide()
        self.contentLayout.insertWidget(0, self.hero_panel)
        self.menuyu_kur()

        self.btn_istatistik.setEnabled(False)
        self.btn_anasayfa.clicked.connect(lambda: self.ekrani_ac("gt_Ekran1"))
        self.btn_kutuphane.clicked.connect(lambda: self.ekrani_ac("gt_Ekran3"))
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.istatistikleri_goster()

    def istatistikleri_goster(self):
        try:
            oyunlar = list(oyun_kayitlari.find({"kullanici": self.kullanici}))
        except PyMongoError:
            QMessageBox.warning(self, "Hata", "MongoDB'ye bağlanılamadı.")
            return

        # Üstteki sayılar
        hero_guncelle(self.hero_panel, oyunlar)
        toplam = len(oyunlar)
        biten = sum(o.get("durum") == "Tamamlandı" for o in oyunlar)
        puanlar = [o["puan"] for o in oyunlar if o.get("puan")]  # 0 = puan yok
        self.totalValue.setText(str(toplam))
        self.completedValue.setText(str(biten))
        self.hoursValue.setText(f'{sum(o.get("sure", 0) for o in oyunlar)} sa')
        self.scoreValue.setText(f"★ {sum(puanlar) / len(puanlar):.1f}" if puanlar else "—")

        # Grafikler
        self.durum_grafigi(Counter(o.get("durum") for o in oyunlar))
        turler = Counter(o.get("tur") or "Belirtilmemiş" for o in oyunlar)
        self.cubuklari_doldur("genre", turler.most_common(5), "oyun")
        sureler = sorted(((o["ad"], o.get("sure", 0)) for o in oyunlar if o.get("sure")),
                         key=lambda cift: cift[1], reverse=True)
        self.cubuklari_doldur("hours", sureler[:5], "sa")
        platformlar = Counter(o.get("platform") or "Belirtilmemiş" for o in oyunlar)
        self.cubuklari_doldur("platform", platformlar.most_common(5), "oyun")

    def cubuklari_doldur(self, onek, veriler, birim):
        """veriler: büyükten küçüğe sıralı (ad, sayı) çiftleri."""
        en_buyuk = veriler[0][1] if veriler else 1
        for sira in range(1, 6):
            ad = getattr(self, f"{onek}Name{sira}")
            cubuk = getattr(self, f"{onek}Bar{sira}")
            sayi_yazisi = getattr(self, f"{onek}Count{sira}")
            dolu = sira <= len(veriler)
            cubuk.setVisible(dolu)
            if dolu:
                isim, sayi = veriler[sira - 1]
                ad.setText(isim)
                cubuk.setValue(round(100 * sayi / en_buyuk))
                sayi_yazisi.setText(f"{sayi} {birim}")
            else:
                ad.setText("Henüz veri yok" if sira == 1 else "")
                sayi_yazisi.setText("")

    def durum_grafigi(self, sayilar):
        """Halka grafiği bir resim üzerine çizer."""
        toplam = sum(sayilar[durum] for durum in DURUM_RENKLERI)
        resim = QPixmap(170, 170)
        resim.fill(Qt.transparent)
        cizici = QPainter(resim)
        cizici.setRenderHint(QPainter.Antialiasing)
        alan = QRectF(15, 15, 140, 140)
        baslangic = 90 * 16  # Qt açıları derecenin 16'da biri olarak ister
        aciklama = []
        for durum, renk in DURUM_RENKLERI.items():
            if toplam:
                aci = round(360 * 16 * sayilar[durum] / toplam)
                cizici.setPen(QPen(QColor(renk), 28, Qt.SolidLine, Qt.FlatCap))
                cizici.drawArc(alan, baslangic, -aci)  # eksi: saat yönünde
                baslangic -= aci
            aciklama.append(f'<p><span style="color:{renk}; font-size:18px">●</span> '
                            f'{durum}: <b>{sayilar[durum]}</b></p>')
        cizici.end()
        self.statusChart.setPixmap(resim)
        self.statusLegend.setText("".join(aciklama))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    kullanici = ayar_oku().get("kullanici")
    if not kullanici:
        QMessageBox.warning(None, "Oturum gerekli", "Önce Ekran 1'den oturum aç.")
        sys.exit()
    window = StatisticsWindow(kullanici)
    window.show()
    sys.exit(app.exec_())
