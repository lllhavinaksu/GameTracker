"""Game Tracker: uygulama buradan başlatılır. Bütün ekranlar tek pencerede açılır."""
import importlib.util
import os
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(KOK, "gt_Ekran1"))

from ortak import OrtakMenu  # QApplication'dan önce: ekran ölçeğini ayarlar
from giris import GirisEkrani, ayar_oku

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication, QDialog, QMainWindow, QStackedWidget

# klasör adı -> o klasördeki main.py içinde bulunan ekran sınıfı
EKRANLAR = {
    "gt_Ekran1": "AnaSayfa",
    "gt_Ekran2": "OyunEkrani",
    "gt_Ekran3": "LibraryWindow",
    "gt_Ekran4": "StatisticsWindow",
}


def sinif_yukle(klasor):
    """Dosyaların hepsinin adı main.py olduğu için her birini ayrı isimle yükler."""
    yol = os.path.join(KOK, klasor, "main.py")
    tanim = importlib.util.spec_from_file_location(klasor + "_main", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return getattr(modul, EKRANLAR[klasor])


class Uygulama(QMainWindow):
    def __init__(self):
        super().__init__()
        self.siniflar = {klasor: sinif_yukle(klasor) for klasor in EKRANLAR}
        self.sayfalar = QStackedWidget()
        self.setCentralWidget(self.sayfalar)
        self.kullanici = None
        self.resize(1280, 820)

    def goster(self, klasor, argumanlar=None):
        self.kaydedilmemisleri_sor()
        if not ayar_oku().get("kullanici"):  # oturum kapatıldı
            QTimer.singleShot(0, self.oturum_ac)
            return
        eski = self.sayfalar.currentWidget()
        # Sayfa her seferinde yeniden kurulur: veriler ve tema güncel gelir
        sayfa = self.siniflar[klasor](self.kullanici)
        sayfa.setAttribute(Qt.WA_StyledBackground, True)  # arka plan rengi görünsün
        self.sayfalar.addWidget(sayfa)
        self.sayfalar.setCurrentWidget(sayfa)
        self.setWindowTitle(sayfa.windowTitle())
        if eski:
            self.sayfalar.removeWidget(eski)
            # Hava durumu isteği (en fazla birkaç saniye) bitsin diye geç siliyoruz
            QTimer.singleShot(10000, eski.deleteLater)
        if argumanlar and "--add-game" in argumanlar:
            QTimer.singleShot(0, sayfa.oyun_ekle)

    def kaydedilmemisleri_sor(self):
        sayfa = self.sayfalar.currentWidget()
        if hasattr(sayfa, "ask_unsaved"):  # Kütüphanedeki notlar
            sayfa.ask_unsaved()

    def oturum_ac(self):
        """Giriş yapılırsa ana sayfayı açar, pencere kapatılırsa uygulamadan çıkar."""
        self.kullanici = ayar_oku().get("kullanici")
        if not self.kullanici:
            self.hide()
            giris = GirisEkrani()
            if giris.exec_() != QDialog.Accepted:
                QApplication.quit()
                return
            self.kullanici = giris.kullanici
        self.goster("gt_Ekran1")
        self.show()

    def closeEvent(self, event):
        self.kaydedilmemisleri_sor()
        event.accept()
        QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # giriş ekranına dönerken kapanmasın
    pencere = Uygulama()
    OrtakMenu.yonetici = pencere
    QTimer.singleShot(0, pencere.oturum_ac)
    sys.exit(app.exec_())
