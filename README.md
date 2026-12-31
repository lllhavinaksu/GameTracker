# 🎮 Game Tracker

PyQt5 ve MongoDB kullanılarak geliştirilmiş, çok ekranlı masaüstü **Oyun Takip Uygulaması** (Görsel Programlama dönem projesi).

Kullanıcılar kendi hesaplarıyla giriş yapabilir, oyun koleksiyonlarını ekleyip düzenleyebilir, kapak görseli ve kişisel not tutabilir, oyun istatistiklerini grafiklerle inceleyebilir ve açık/koyu tema arasında geçiş yapabilir.

---

## ✨ Özellikler

- **Kullanıcı Girişi & Kayıt:** Şifreler `PBKDF2-HMAC-SHA256` ve rastgele tuz (`salt`) ile şifrelenerek MongoDB'de saklanır.
- **Ortak Üst Panel (Hero Banner):** Tüm ekranların üstünde bulunduğun sayfanın adı, toplam oyun sayısı, toplam oynama süresi (`gameplay`), tamamlanma ilerleme çubuğu ve **＋ Yeni oyun ekle** kısayolu yer alır.
- **5 Şehirli Canlı Hava Durumu:** Üst çubuğun sağ köşesinde tüm ekranlarda görünen hava durumu kutusu (**Kütahya, İstanbul, Ankara, Antalya, Van**). Seçilen şehir `ayarlar.json` içinde saklanır ve [Open-Meteo API](https://open-meteo.com/) üzerinden arka planda güncellenir (API anahtarı gerekmez).
- **Açık / Koyu Tema:** Sol menüden tek tıkla tüm ekranlarda tema değiştirilebilir; tercih kalıcı olarak saklanır.
- **Açılır/Kapanır Yan Menü & Profil:** Tek pencere içinde 4 ekran arasında hızlı geçiş, kullanıcı profil bilgisi görüntüleme ve oturum kapatma.

### Ekranlar

1. **Ana Sayfa (`gt_Ekran1`):**
   - Kişisel karşılama paneli (`Hoş geldin, <kullanıcı>!`)
   - 4 renkli KPI kartı (*Toplam oyun, Tamamlanan, Toplam süre, Ortalama puan*)
   - **🔥 Şu An Oynanıyor** (kapak küçük resimli veya renkli baş harf rozetli mini kartlar)
   - **👑 En'ler** (*En çok oynanan, Favoriler, Beğenilenler, Son eklenen*)
   - **📊 Durum Dağılımı** (renkli ilerleme çubukları)
   - **✨ Sırada Ne Oynasan?** (beğendiğin türlere göre istek listesi önerisi ve favori tür rozeti)
   - **🎲 Rastgele Oyun Seç:** Ne oynayacağına karar veremediğinde *İstek listesi*, *Beklemede* veya *Oynanıyor* durumundaki oyunlardan rastgele birini seçip önerir.
2. **Oyun Takibi (`gt_Ekran2`):**
   - Aranabilir, durum filtreli ve sayısal sıralanabilir oyun tablosu (*süre ve puan sayıya göre sıralanır*)
   - Satır içi aksiyonlar: **Favori (`♥`)**, **Düzenle (`✎`)**, **Sil (`🗑`)**
   - Tüm ekranların ortak kullandığı **Yeni oyun ekle / Oyunu düzenle** penceresi
3. **Kütüphane (`gt_Ekran3`):**
   - 16:9 kapak görselli kart ızgarası ve filtreler (*Tümü, Favoriler, Oynanıyor, İstek Listesi*)
   - Detay paneli: **kapak fotoğrafı yükleme / kaldırma**, oynanış türü seçimi, başlama/bitiş tarihi doğrulama (`gg.aa.yyyy`) ve kişisel notlar (kaydedilmemiş değişiklik uyarısı ile)
4. **İstatistikler (`gt_Ekran4`):**
   - Koleksiyon özet kartları
   - Durum dağılımı **halka grafiği** (`QPainter`)
   - En çok görülen 5 tür, en çok oynanan 5 oyun ve platform dağılımı çubuk grafikleri

---

## 🛠️ Kullanılan Teknolojiler

- **Python 3**
- **PyQt5** (`.ui` arayüz tasarımları ve `uic.loadUi`)
- **MongoDB** & **PyMongo** (`game_tracker` veritabanı: `kullanicilar` ve `oyunlar` koleksiyonları)
- **Open-Meteo API** (`urllib.request` + `threading` ile asenkron hava durumu)

---

## 📂 Proje Yapısı

```text
gameTracker/
├── uygulama.py               # Ana başlatıcı (tüm ekranları tek pencerede yönetir)
├── gt_Ekran1/
│   ├── gt_giris.ui           # Giriş / kayıt penceresi arayüzü
│   ├── gt_anasayfa.ui        # Ana sayfa arayüzü
│   ├── giris.py              # MongoDB bağlantısı, giriş/kayıt ve ayar okuma/yazma
│   ├── ortak.py              # Ortak menü, tema, hero panel, hava durumu ve kapak silme yardımcıları
│   ├── turler.py             # Ekran 2 ve 3'ün ortak oyun türleri listesi
│   └── main.py               # AnaSayfa ekranı
├── gt_Ekran2/
│   ├── gt_scene2.ui          # Oyun takibi arayüzü
│   └── main.py               # OyunEkrani ve ortak OyunFormu penceresi
├── gt_Ekran3/
│   ├── gt_scene3.ui          # Kütüphane arayüzü
│   ├── main.py               # LibraryWindow ekranı
│   └── game_covers/          # Yüklenen kapak görselleri (otomatik oluşur, .gitignore'dadır)
└── gt_Ekran4/
    ├── gt_scene4.ui          # İstatistikler arayüzü
    └── main.py               # StatisticsWindow ekranı
```

---

## 🚀 Kurulum ve Çalıştırma

### 1. Gereksinimler
- Python 3.10+
- Yerel olarak çalışan **MongoDB** (`mongodb://localhost:27017/`)

### 2. Python paketlerini kur
```bash
pip install PyQt5 pymongo
```

### 3. MongoDB servisinin çalıştığından emin ol
MongoDB yerel makinede varsayılan `27017` portunda açık olmalıdır. Uygulama `game_tracker` veritabanını ilk kayıtta otomatik oluşturur.

### 4. Uygulamayı başlat
```bash
python uygulama.py
```

---

## ℹ️ Notlar

- Kullanıcı tercihleri (açık oturum, tema, seçili şehir) `gt_Ekran1/ayarlar.json` dosyasında tutulur. Bu dosya ve `gt_Ekran3/game_covers/` klasörü `.gitignore` içindedir.
- Bir oyun silindiğinde veya kapak görseli değiştirildiğinde/kaldırıldığında eski görsel dosyası diskten otomatik olarak temizlenir.
- İnternet bağlantısı yoksa uygulama normal şekilde çalışmaya devam eder; hava durumu kutusunda `"Alınamadı"` bilgisi gösterilir.
