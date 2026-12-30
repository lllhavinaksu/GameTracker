"""Bütün ekranlarda ortak olan menü işlemleri."""
import os
import sys

from PyQt5.QtCore import QProcess
from PyQt5.QtWidgets import QMessageBox
from pymongo.errors import PyMongoError

try:
    from .giris import ayar_oku, ayar_yaz, kullanici_bul
except ImportError:
    from giris import ayar_oku, ayar_yaz, kullanici_bul

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class OrtakMenu:
    koyu_stil = ""  # her ekran kendi koyu renklerini yazar

    def menuyu_kur(self):
        self.acik_stil = self.styleSheet()
        self.temayi_uygula(ayar_oku().get("koyu", False))
        self.btn_menu.clicked.connect(self.menuyu_ac_kapat)
        self.btn_cikis.clicked.connect(self.close)
        self.btn_profil.clicked.connect(self.profil_goster)
        self.btn_tema.clicked.connect(self.temayi_degistir)
        self.btn_oturum_kapat.clicked.connect(self.oturumu_kapat)

    def menuyu_ac_kapat(self):
        self.frame_menu.setVisible(self.frame_menu.isHidden())

    def temayi_uygula(self, koyu):
        self.setStyleSheet(self.acik_stil + (self.koyu_stil if koyu else ""))
        self.btn_tema.setText("☀  Açık mod" if koyu else "🌙  Koyu mod")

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
        yol = os.path.join(PROJE, klasor, "main.py")
        if not os.path.exists(yol):
            QMessageBox.warning(self, "Hata", f"Ekran bulunamadı:\n{yol}")
            return
        QProcess.startDetached(sys.executable, [yol] + (argumanlar or []))
        self.close()
