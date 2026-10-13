# My Sticky Note

Python ve Tkinter ile gelistirilmis, her zaman en ustte kalabilen, hafif bir Windows masaustu yapiskan not uygulamasi.

## Ozellikler

- Her biri kendi duz metin dosyasina kaydedilen birden fazla not ("sayfa"); her yeni nota isim vermek zorunludur (ilk acilista da hazir "Sayfa 1" yerine isim sorulur)
- Uygulamayi her yerden gosterip gizlemek icin genel klavye kisayolu (varsayilan `Alt+"`, menuden degistirilebilir)
- Sistem tepsisi simgesi; kapatma dugmesi pencereyi tepsiye gizler, "Cikis" kapatir; istege bagli "Windows ile baslat"
- Not icine dogrudan resim yapistirma ve yonetme
- Not ici arama (`Ctrl+F`) ve tum notlarda arama (`Ctrl+Shift+F`)
- Otomatik kaydetme (yalnizca metin gercekten degisince), periyodik yedekleme ve guvenli (atomic) dosya yazma
- Bir notun eski surumlerini geri yukleme ve silinen notlari geri getirme (hicbir sey kalici silinmez)
- Bir not baska bir programda duzenlenirse bunu fark eder, sessizce ustune yazmaz
- Notu resimleriyle birlikte bir klasore disa aktarma ve baska bilgisayarda ice aktarma (zip/bulut yok)
- Notlari son degistirilene gore ya da alfabetik siralama; `Ctrl+N` ile yeni not
- Pencere konumu, boyutu, son acik sayfa ve yakinlastirma (zoom) seviyesini hatirlama (ekran disinda kalan konum gorunur bolgeye geri cekilir)
- Tek ornek: uygulama tekrar acilirsa ikinci bir pencere (ve notlarin ustune yazilmasi riski) yerine calisan pencere one getirilir
- Baglantilar resimlerden sonra da dogru vurgulanir, sondaki noktalama baglantiya dahil edilmez (Ctrl+Tikla ile acilir)
- PyInstaller ile tek dosyalik bagimsiz `.exe` olarak paketlenebilir (calistirmak icin Python kurulumu gerekmez)

## Gereksinimler

- Python 3.12+ (yalnizca kaynak koddan calistirmak icin gerekli; paketlenmis `.exe` icin gerekmez)
- Windows (uygulama genel kisayol ve pano/resim destegi icin Windows'a ozgu API'ler kullanir)
- Kod tarafindan kullanilan ucuncu parti paketler (`requirements.txt` icinde):
  - [`Pillow`](https://pypi.org/project/Pillow/) (resim isleme)
  - [`pystray`](https://pypi.org/project/pystray/) (sistem tepsisi simgesi)
- Yalnizca gelistirme icin (`requirements-dev.txt`): `pytest` ve [`pyinstaller`](https://pypi.org/project/pyinstaller/) (`.exe` derlemek icin)

## Kurulum

```bash
git clone <bu-deponun-url'si>
cd my_sticky_note
pip install -r requirements.txt        # uygulamayi calistirmak icin
pip install -r requirements-dev.txt    # test calistirmak / exe derlemek icin
```

## Kullanim

Kaynak koddan calistirmak icin:

```bash
python my_sticky_note.py
```

Not penceresini gostermek/gizlemek icin istediginiz an `Alt+"` (ya da ☰ menusunden sectiginiz kisayol) tusuna basin. Yeni not, geri yukleme, tum notlarda arama, disa/ice aktarma, siralama, kisayol ve otomatik baslatma gibi her sey sag ustteki **☰ menusunde**.

Notlar ve resimler, script'in (veya paketlendiginde `.exe`'nin) yaninda olusturulan `my_sticky_data/` klasoru altinda saklanir; boylece verileriniz her zaman uygulamayla birlikte tasinir.

### Testleri calistirma

```bash
python -m pytest
```

Arayuz testleri uygulamayi gecici bir klasorde calistirir; kendi `my_sticky_data/` klasorunuze asla dokunmaz.

### Logoyu yeniden uretme

```bash
python tools/make_icon.py
```

`assets/icon.png` ve `assets/icon.ico` dosyalarini Pillow ile yeniden cizer.

### Bagimsiz calistirilabilir dosya (exe) olusturma

```bash
pyinstaller my_sticky_note.spec
```

Olusan calistirilabilir dosya `dist/my_sticky_note.exe` konumuna yazilir.

Masaustune kisayol koymak icin (ikonu exe'nin icinden degil, bagimsiz `assets/icon.ico` dosyasindan okunur; boylece Explorer bos ikon gostermez):

```bash
python tools/make_shortcut.py
```

## Proje yapisi

```
my_sticky_note.py          Giris noktasi
my_sticky_note.spec        PyInstaller derleme dosyasi
assets/                    Logo (icon.png, icon.ico)
tools/make_icon.py         Logo uretici
tests/                     pytest testleri
sticky_note_app/
  app.py                   Ana uygulama sinifi
  config.py                Renk/gorunum sabitleri, resource_path()
  logging_setup.py         Donen (rotating) dosya loglama ayari
  platform_win/            Windows'a ozgu entegrasyonlar (pano, kisayol, otomatik baslatma, tek ornek, ekran olculeri)
  storage/                 Sayfa/ayar/yedek/resim/baglanti mantigi (Tk'den bagimsiz, birim testli)
  ui/                      Tkinter arayuz mixin'leri (pencere, sayfalar, metin editoru, resimler, arama, kisayollar, menu, tepsi) ve diyaloglar
```

## Lisans

Bu depoda su an bir lisans dosyasi bulunmuyor. Bir lisans eklenmedigi surece tum haklar yazara aittir.
