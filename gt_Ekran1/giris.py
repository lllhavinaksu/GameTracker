import hashlib
import json
import os
from datetime import datetime

from PyQt5 import QtWidgets, uic
from pymongo import MongoClient
from pymongo.errors import PyMongoError

KLASOR = os.path.dirname(os.path.abspath(__file__))
AYAR_DOSYASI = os.path.join(KLASOR, "ayarlar.json")  # açık oturum ve tema

# Diğer ekranlarında veritabanı adı farklıysa burayı değiştir
istemci = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=3000)
kullanicilar = istemci["game_tracker"]["kullanicilar"]


def ayar_oku():
    try:
        with open(AYAR_DOSYASI, encoding="utf-8") as dosya:
            return json.load(dosya)
    except (OSError, ValueError):
        return {}  # dosya henüz yok ya da bozuk


def ayar_yaz(anahtar, deger):
    ayarlar = ayar_oku()
    ayarlar[anahtar] = deger
    with open(AYAR_DOSYASI, "w", encoding="utf-8") as dosya:
        json.dump(ayarlar, dosya)


def sifrele(sifre, tuz):
    # Şifre veritabanına düz yazı olarak kaydedilmez
    return hashlib.pbkdf2_hmac("sha256", sifre.encode(), tuz, 100_000)


def simdi():
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def kullanici_bul(ad):
    return kullanicilar.find_one({"kullanici": ad})


class GirisEkrani(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(KLASOR, "gt_giris.ui"), self)
        self.kullanici = None
        self.btn_giris.clicked.connect(self.giris_yap)
        self.btn_kayit.clicked.connect(self.kayit_ol)

    def bilgileri_al(self):
        return self.le_kullanici.text().strip(), self.le_sifre.text()

    def giris_yap(self):
        ad, sifre = self.bilgileri_al()
        try:
            kayit = kullanici_bul(ad)
            if kayit is None or sifrele(sifre, kayit["tuz"]) != kayit["sifre"]:
                self.lbl_mesaj.setText("Kullanıcı adı veya şifre yanlış.")
                return
            kullanicilar.update_one({"kullanici": ad}, {"$set": {"son_giris": simdi()}})
        except PyMongoError:
            self.lbl_mesaj.setText("MongoDB'ye bağlanılamadı.")
            return
        self.oturum_ac(ad)

    def kayit_ol(self):
        ad, sifre = self.bilgileri_al()
        if not ad or len(sifre) < 6:
            self.lbl_mesaj.setText("Ad boş olamaz, şifre en az 6 karakter.")
            return
        try:
            if kullanici_bul(ad):
                self.lbl_mesaj.setText("Bu kullanıcı adı alınmış.")
                return
            tuz = os.urandom(16)
            kullanicilar.insert_one({
                "kullanici": ad, "tuz": tuz, "sifre": sifrele(sifre, tuz),
                "kayit_tarihi": simdi(), "son_giris": simdi()})
        except PyMongoError:
            self.lbl_mesaj.setText("MongoDB'ye bağlanılamadı.")
            return
        self.oturum_ac(ad)

    def oturum_ac(self, ad):
        self.kullanici = ad
        ayar_yaz("kullanici", ad)
        self.accept()  # pencereyi "başarılı" olarak kapatır
