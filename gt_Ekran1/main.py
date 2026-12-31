import os
import random
import sys
from collections import Counter

from PyQt5 import QtCore, QtGui, QtWidgets, uic
from pymongo.errors import PyMongoError

from giris import GirisEkrani, ayar_oku, istemci
from ortak import COVERS_DIR, OrtakMenu

# .ui dosyasını main.py'nin bulunduğu klasörde arar
KLASOR = os.path.dirname(os.path.abspath(__file__))

oyun_kayitlari = istemci["game_tracker"]["oyunlar"]  # Ekran 2 ve 3 ile aynı

# Rozet renkleri: kapağı olmayan oyunlar için sırayla kullanılır
ROZET_RENKLERI = ["#B8323E", "#2F6FAE", "#2E8B57", "#8B6FD0", "#C98400"]

# Koyu modda açık temanın üstüne eklenen renkler
KOYU_TEMA = """
QWidget { color: #EFE6E8; }
#centralwidget, #scroll_icerik, #w_icerik, QDialog, QMessageBox { background: #1F1A1B; }
#frame_header, #stat_toplam, #stat_biten, #stat_saat, #stat_puan,
#card_oynaniyor, #card_enler, #card_istatistik, #card_oneri {
    background: #2B2426;
    border-color: #44383B;
}
#hero_card {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #4A121B, stop:0.55 #7A1F2B, stop:1 #9D2636);
}
#lbl_header, #lbl_oynaniyor_baslik, #lbl_enler_baslik, #lbl_istatistik_baslik, #lbl_oneri_baslik { color: #F0A5AE; }
#stat_toplam_yazi, #stat_biten_yazi, #stat_saat_yazi, #stat_puan_yazi,
#lbl_oynaniyor_bos, #lbl_oneriler, #lbl_durum_oynaniyor, #lbl_durum_tamamlandi,
#lbl_durum_istek, #lbl_durum_beklemede { color: #CBBAC0; }
QProgressBar { background: #3A2F32; }
#lbl_hava { background: #3A2F32; color: #EFE6E8; border-color: #44383B; }
#lbl_en_cok_oynanan { background: #233447; color: #A8CFF2; }
#lbl_en_cok_favlanan { background: #44282C; color: #F4B0BA; }
#lbl_begenilenler { background: #42361E; color: #F5D07E; }
#lbl_son_eklenen { background: #322B4A; color: #CFC3F7; }
#lbl_favori_tur { background: #3A2A2D; color: #F0A5AE; border-color: #5E3F45; }
#btn_rastgele { background: #42361E; color: #F5D07E; border-color: #66532D; }
#btn_rastgele:hover { background: #524325; }
QFrame[miniKart="true"] { background: #332B2D; border-color: #4B3E42; }
QLabel[oyunAd="true"] { color: #EFE6E8; }
QLabel[oyunAlt="true"] { color: #BFAEB3; }
QMessageBox QPushButton { background: #3A2F32; color: #EFE6E8; padding: 6px 16px; }
"""


class AnaSayfa(OrtakMenu, QtWidgets.QMainWindow):
    koyu_stil = KOYU_TEMA

    def __init__(self, kullanici):
        super().__init__()
        self.kullanici = kullanici
        self.oyunlar = []
        uic.loadUi(os.path.join(KLASOR, "gt_anasayfa.ui"), self)

        self.menuyu_kur()
        self.lay_kartlar.setColumnStretch(0, 4)
        self.lay_kartlar.setColumnStretch(1, 5)
        self.lbl_sayfa_baslik.setText(f"Hoş geldin, {kullanici}!")
        self.verileri_goster()

        # Yan menü ve buton bağlantıları
        self.btn_kutuphane.clicked.connect(lambda: self.ekrani_ac("gt_Ekran3"))
        self.btn_oyun_takip.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2"))
        self.btn_istatistik.clicked.connect(lambda: self.ekrani_ac("gt_Ekran4"))
        self.btn_hero_ekle.clicked.connect(lambda: self.ekrani_ac("gt_Ekran2", ["--add-game"]))
        self.btn_rastgele.clicked.connect(self.rastgele_oyun_sec)

        for buton in (self.btn_hero_ekle, self.btn_rastgele):
            buton.setCursor(QtCore.Qt.PointingHandCursor)

    def mini_oyun_karti(self, oyun, sira):
        """'Şu An Oynanıyor' bölümü için küçük görsel kart oluşturur."""
        kart = QtWidgets.QFrame()
        kart.setProperty("miniKart", True)
        duzen = QtWidgets.QHBoxLayout(kart)
        duzen.setContentsMargins(10, 8, 10, 8)
        duzen.setSpacing(10)

        rozet = QtWidgets.QLabel()
        rozet.setFixedSize(46, 46)
        rozet.setAlignment(QtCore.Qt.AlignCenter)
        kapak_yolu = os.path.join(COVERS_DIR, oyun["kapak"]) if oyun.get("kapak") else ""
        resim = QtGui.QPixmap(kapak_yolu) if kapak_yolu and os.path.isfile(kapak_yolu) else QtGui.QPixmap()
        if not resim.isNull():
            resim = resim.scaled(46, 46, QtCore.Qt.KeepAspectRatioByExpanding, QtCore.Qt.SmoothTransformation)
            rozet.setPixmap(resim.copy((resim.width() - 46) // 2, (resim.height() - 46) // 2, 46, 46))
        else:
            ad = oyun.get("ad", "?")
            rozet.setProperty("kapakRozet", True)
            rozet.setText((ad[:1] or "?").upper())
            renk = ROZET_RENKLERI[sira % len(ROZET_RENKLERI)]
            rozet.setStyleSheet(f"background: {renk}; color: #FFFFFF; border-radius: 7px;")

        metin_duzeni = QtWidgets.QVBoxLayout()
        metin_duzeni.setSpacing(2)
        ad_etiket = QtWidgets.QLabel(oyun.get("ad", "İsimsiz oyun"))
        ad_etiket.setProperty("oyunAd", True)
        alt_parcalar = [oyun.get("platform") or oyun.get("tur") or "Oyun", f'{oyun.get("sure", 0)} sa']
        alt_etiket = QtWidgets.QLabel("  •  ".join(alt_parcalar))
        alt_etiket.setProperty("oyunAlt", True)
        metin_duzeni.addWidget(ad_etiket)
        metin_duzeni.addWidget(alt_etiket)

        duzen.addWidget(rozet)
        duzen.addLayout(metin_duzeni, 1)
        return kart

    def verileri_goster(self):
        """Ana sayfadaki kartları veritabanındaki oyunlarla doldurur."""
        try:
            # _id eklenme sırasına göre arttığı için son eleman en yeni oyundur
            self.oyunlar = list(oyun_kayitlari.find({"kullanici": self.kullanici}).sort("_id", 1))
        except PyMongoError:
            self.lbl_sayfa_alt.setText("MongoDB'ye bağlanılamadı.")
            return
        oyunlar = self.oyunlar
        if not oyunlar:
            return  # tasarımdaki başlangıç yazıları kalsın

        toplam = len(oyunlar)
        biten = sum(o.get("durum") == "Tamamlandı" for o in oyunlar)
        toplam_saat = sum(o.get("sure", 0) for o in oyunlar)
        puanlar = [o["puan"] for o in oyunlar if o.get("puan")]
        yuzde = round(100 * biten / toplam)

        # Hero banner özeti ve ilerleme çubuğu
        self.lbl_sayfa_alt.setText(f"{toplam} oyun  •  {toplam_saat} saat gameplay")
        self.bar_tamamlama.setValue(yuzde)
        self.lbl_tamamlama_yazi.setText(f"%{yuzde} tamamlandı")

        # Üstteki 4 KPI kartı
        self.lbl_toplam.setText(str(toplam))
        self.lbl_tamamlanan.setText(str(biten))
        self.lbl_saat.setText(f"{toplam_saat} sa")
        self.lbl_puan.setText(f"★ {sum(puanlar) / len(puanlar):.1f}" if puanlar else "—")

        # Şu An Oynanıyor kartı (en fazla 3 oyun)
        oynananlar = [o for o in oyunlar if o.get("durum") == "Oynanıyor"]
        if oynananlar:
            self.lbl_oynaniyor_bos.hide()
            for sira, oyun in enumerate(oynananlar[:3]):
                self.lay_oynaniyor_liste.addWidget(self.mini_oyun_karti(oyun, sira))

        # En'ler kartı
        def adlar(liste):
            return ", ".join(o.get("ad", "İsimsiz") for o in liste[:3]) or "-"

        en_cok = max(oyunlar, key=lambda o: o.get("sure", 0))
        if en_cok.get("sure"):
            self.lbl_en_cok_oynanan.setText(f'⏱ En çok oynanan: {en_cok.get("ad", "İsimsiz")} ({en_cok["sure"]} sa)')
        self.lbl_en_cok_favlanan.setText("♥ Favoriler: " + adlar([o for o in oyunlar if o.get("favori")]))
        sevilenler = sorted([o for o in oyunlar if o.get("puan", 0) >= 8],
                            key=lambda o: o.get("puan", 0), reverse=True)
        self.lbl_begenilenler.setText("★ Beğenilenler: " + adlar(sevilenler))
        self.lbl_son_eklenen.setText(f'🕒 Son eklenen: {oyunlar[-1].get("ad", "İsimsiz")}')

        # Renkli durum dağılımı çubukları
        durum_eslesme = [
            ("Oynanıyor", self.lbl_durum_oynaniyor, self.bar_oynaniyor),
            ("Tamamlandı", self.lbl_durum_tamamlandi, self.bar_tamamlandi),
            ("İstek listesi", self.lbl_durum_istek, self.bar_istek),
            ("Beklemede", self.lbl_durum_beklemede, self.bar_beklemede),
        ]
        for durum, etiket, cubuk in durum_eslesme:
            sayi = sum(o.get("durum") == durum for o in oyunlar)
            etiket.setText(f"{durum} ({sayi})")
            cubuk.setValue(round(100 * sayi / toplam))

        # Sırada Ne Oynasan? ve favori tür rozeti
        tur_sayisi = Counter(o.get("tur") for o in (sevilenler or oyunlar) if o.get("tur"))
        if tur_sayisi:
            en_iyi_tur, _ = tur_sayisi.most_common(1)[0]
            self.lbl_favori_tur.setText(f"🎯 Favori türün: {en_iyi_tur}")
        sevilen_turler = {o.get("tur") for o in sevilenler}
        istekler = [o for o in oyunlar if o.get("durum") == "İstek listesi"]
        istekler.sort(key=lambda o: o.get("tur") not in sevilen_turler)
        if istekler:
            self.lbl_oneriler.setText("Sırada bunlar olabilir: " + adlar(istekler))

    def rastgele_oyun_sec(self):
        """İstek listesi, beklemede veya oynanıyor listesinden rastgele bir oyun önerir."""
        if not self.oyunlar:
            QtWidgets.QMessageBox.information(self, "Rastgele Oyun", "Önce koleksiyonuna birkaç oyun ekle!")
            return
        havuz = [o for o in self.oyunlar if o.get("durum") in ("İstek listesi", "Beklemede", "Oynanıyor")]
        secim = random.choice(havuz or self.oyunlar)
        QtWidgets.QMessageBox.information(
            self, "🎲 Rastgele Seçim",
            f"Bugün bunu oynayabilirsin:\n\n"
            f"🎮 {secim.get('ad', 'İsimsiz oyun')}\n"
            f"Tür: {secim.get('tur') or '—'}  •  Durum: {secim.get('durum') or '—'}"
        )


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
