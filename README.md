# Mini Otel Rezervasyon Sistemi

Python 3.10+. Tek ek paket `openpyxl` (sadece "Excel'e Aktar" ve testler için).

## Kurulum

`openpyxl` Python ile birlikte gelmez; **sunum bilgisayarında da bir kez kurulmalıdır** (internet gerekir):

```
python -m pip install -r requirements.txt
```

Kurulu değilse program yine açılır; yalnızca "Excel'e Aktar" düğmesi kurulum uyarısı verir.

## Dosyalar

- `modeller.py` – Oda, Rezervasyon (to_dict / from_dict)
- `depo.py` – JsonDepo: JSON okuma/yazma (bozuk/eksik dosya kontrolü, güvenli yazma)
- `odeme.py` – Odeme: BIN ile kart türü, Luhn, son kullanma/CVV kontrolü, sahte ödeme
- `otel.py` – Otel: çakışma, uygun oda arama, ücret, rezervasyon ve oda işlemleri, istatistik
- `rapor.py` – Raporlar sekmesindeki "Excel'e Aktar": 6 sayfalık dönem raporu (Özet, Oda Tipleri, Odalar, Rezervasyonlar, Günlük Doluluk, Müşteriler)
- `requirements.txt` – gereken ek paket (`openpyxl`)
- `ornek_veri.py` – `data/` altındaki örnek JSON dosyalarını üretir
- `tests/test_otel.py` – iş mantığı testleri

```
python ornek_veri.py                 # örnek veriyi bugüne göre yeniden üret
python ornek_veri.py 14.12.2026      # belirli bir güne göre üret
python -m unittest discover tests    # testleri çalıştır
```

Yönetici girişi: `admin` / `admin123`

Test kartları: Visa `4111 1111 1111 1111`, Mastercard `5555 5555 5555 4444` (son kullanma ileri bir tarih, CVV herhangi 3 rakam). Kart numarasının tamamı ve CVV kaydedilmez.

## Arayüz

```
python main.py
```

- `main.py` – programı başlatır (veri: `data/`)
- `arayuz/uygulama.py` – ana pencere ve açılış ekranı (Yeni Rezervasyon, Rezervasyonlarım, Odalarımız, Yönetici girişi)
- `arayuz/musteri.py` – 5 adımlı sihirbaz (Tarih ve Kişi → Oda → Bilgiler → Ödeme → Onay), Rezervasyonlarım (telefon veya rez. no ile arama, iptal) ve Odalarımız (tüm odalar)
- `arayuz/yonetici.py` – giriş penceresi; Odalar, Rezervasyonlar, Müşteriler, Günlük Durum (seçilen tarihte dolu/boş odalar), Raporlar (Excel'e Aktar) sekmeleri
- `arayuz/stil.py` – renkler, yazı tipleri, ortak küçük yardımcılar

Kuralları `Otel` kontrol eder; arayüz gelen hata mesajını gösterir. Hata bir form kutusuna aitse `AlanHatasi` kutunun adını da taşır. Kart numarası yazılırken görünen Visa/Luhn yazısı sadece ön bilgidir.
Linux'ta Tkinter yoksa: `sudo apt install python3-tk`.
