"""Ekran 2 ve 3'ün ortak kullandığı oyun türleri."""
TURLER = ["Aksiyon", "Macera", "RPG", "Strateji", "Simülasyon", "Spor",
          "Yarış", "Korku", "Bulmaca", "Kart oyunu", "Diğer"]


def tur_sec(kutu, tur):
    """Kayıtlı türü seçer; listede olmayan eski türler 'Diğer' olur."""
    if tur == "Puzzle":
        tur = "Bulmaca"
    kutu.setCurrentText(tur if tur in TURLER else "Diğer")
