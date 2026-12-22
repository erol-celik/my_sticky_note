# My Sticky Note

[English](README.md) · **Türkçe**

Python ve Tkinter ile geliştirilmiş, her zaman en üstte kalabilen, hafif bir Windows masaüstü yapışkan not uygulaması.

![Örnek yapılacaklar listesiyle not penceresi](docs/images/note.png)

## Özellikler

- Her biri kendi düz metin dosyasına kaydedilen birden fazla not ("sayfa"); her yeni nota isim vermek zorunludur (ilk açılışta da hazır "Sayfa 1" yerine isim sorulur)
- Pencereyi her yerden gösterip gizleyen genel klavye kısayolu (varsayılan `Alt+"`, menüden değiştirilebilir)
- Sistem tepsisi simgesi; kapatma düğmesi pencereyi tepsiye gizler, "Çıkış" kapatır; isteğe bağlı "Windows ile başlat"
- Not içine doğrudan resim yapıştırma ve yönetme
- Not içinde arama (`Ctrl+F`) ve bütün notlarda arama (`Ctrl+Shift+F`)
- Otomatik kaydetme (yalnızca metin gerçekten değişince), düzenli yedekleme ve güvenli (atomik) dosya yazma
- Bir notun eski sürümlerini geri yükleme ve silinen notları geri getirme (hiçbir şey kalıcı silinmez)
- Bir not başka bir programda düzenlenirse bunu fark eder, sessizce üstüne yazmaz
- Notu resimleriyle birlikte bir klasöre dışa aktarma ve başka bilgisayarda içe aktarma (zip ya da bulut yok)
- Notları son değiştirilene göre ya da alfabetik sıralama; `Ctrl+N` ile yeni not
- Pencere konumunu, boyutunu, son açık sayfayı ve yakınlaştırmayı hatırlama (ekran dışında kalan pencere görünür alana geri çekilir)
- Tek örnek: uygulama yeniden açılırsa ikinci bir pencere (ve notların üstüne yazma riski) yerine çalışan pencere öne gelir
- Bağlantılar resimlerden sonra da doğru vurgulanır, sondaki noktalama bağlantıya katılmaz (Ctrl+Tıkla ile açılır)
- PyInstaller ile tek dosyalık `.exe` olarak paketlenebilir (çalıştırmak için Python gerekmez)

## Gereksinimler

- Python 3.12+ (yalnızca kaynak koddan çalıştırmak için; paketlenmiş `.exe` için gerekmez)
- Windows (genel kısayol ve panodan resim alma için Windows'a özgü API'ler kullanılır)
- Kullanılan üçüncü taraf paketler (`requirements.txt` içinde):
  - [`Pillow`](https://pypi.org/project/Pillow/) (resim işleme)
  - [`pystray`](https://pypi.org/project/pystray/) (sistem tepsisi simgesi)
- Yalnızca geliştirme için (`requirements-dev.txt`): `pytest` ve [`pyinstaller`](https://pypi.org/project/pyinstaller/) (`.exe` derlemek için)

## Kurulum

```bash
git clone https://github.com/erol-celik/my_sticky_note.git
cd my_sticky_note
pip install -r requirements.txt        # uygulamayı çalıştırmak için
pip install -r requirements-dev.txt    # testler ve exe derlemek için
```

## Kullanım

Kaynak koddan çalıştırmak için:

```bash
python my_sticky_note.py
```

Not penceresini göstermek ya da gizlemek için istediğin an `Alt+"` (ya da ☰ menüsünden seçtiğin kısayol) tuşuna bas. Yeni not, geri yükleme, bütün notlarda arama, dışa ve içe aktarma, sıralama, kısayol ve otomatik başlatma sağ üstteki **☰ menüsünde**.

Notlar ve resimler, betiğin (paketlendiğinde `.exe` dosyasının) yanında oluşan `my_sticky_data/` klasöründe durur; böylece verilerin her zaman uygulamayla birlikte taşınır.

### Testleri çalıştırma

```bash
python -m pytest
```

Arayüz testleri uygulamayı geçici bir klasörde çalıştırır; kendi `my_sticky_data/` klasörüne dokunmaz.

### Logoyu yeniden üretme

```bash
python tools/make_icon.py
```

`assets/icon.png` ve `assets/icon.ico` dosyalarını Pillow ile yeniden çizer.

### Tek dosyalık exe derleme

```bash
pyinstaller my_sticky_note.spec
```

Sonuç `dist/my_sticky_note.exe` konumuna yazılır.

Masaüstüne kısayol koymak için (simge exe'nin içinden değil `assets/icon.ico` dosyasından okunur; böylece Explorer boş simge göstermez):

```bash
python tools/make_shortcut.py
```

## Proje yapısı

```
my_sticky_note.py          Giriş noktası
my_sticky_note.spec        PyInstaller derleme dosyası
assets/                    Logo (icon.png, icon.ico)
tools/make_icon.py         Logo üretici
tools/make_shortcut.py     Masaüstü kısayolu oluşturucu
CHANGELOG.md               Sürüm geçmişi
tests/                     pytest testleri
sticky_note_app/
  app.py                   Ana uygulama sınıfı
  config.py                Renk ve görünüm sabitleri, resource_path()
  logging_setup.py         Dönen dosya günlüğü ayarı
  platform_win/            Windows'a özgü parçalar (pano, kısayol, otomatik başlatma, tek örnek, ekran ölçüleri)
  storage/                 Sayfa, ayar, yedek, resim ve bağlantı mantığı (Tk'den bağımsız, birim testli)
  ui/                      Tkinter arayüzü (pencere, sayfalar, metin editörü, resimler, arama, kısayollar, menü, tepsi) ve diyaloglar
```

## Lisans

Tüm hakları saklıdır.
