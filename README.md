# Mini Otel Rezervasyon Sistemi

Python 3.10+, yalnızca standart kütüphane.

- `modeller.py` – Oda, Rezervasyon (to_dict / from_dict)
- `depo.py` – JsonDepo: JSON okuma/yazma (bozuk/eksik dosya kontrolü, güvenli yazma)
- `odeme.py` – Odeme: BIN ile kart türü, Luhn, son kullanma/CVV kontrolü, sahte ödeme
- `otel.py` – Otel: çakışma, uygun oda arama, ücret, rezervasyon ve oda işlemleri, istatistik
- `rapor.py` – Raporlar sekmesindeki "Excel'e Aktar": 6 sayfalık dönem raporu (Özet, Oda Tipleri, Odalar, Rezervasyonlar, Günlük Doluluk, Müşteriler)
- `xlsx.py` – ek kütüphane gerektirmeyen basit .xlsx yazıcı (grafik yok)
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
- `arayuz/uygulama.py` – ana pencere ve açılış ekranı (Yeni Rezervasyon, Rezervasyonlarım, Yönetici girişi)
- `arayuz/musteri.py` – 5 adımlı sihirbaz (Tarih ve Kişi → Oda → Bilgiler → Ödeme → Onay) ve Rezervasyonlarım (telefon veya rez. no ile arama, iptal)
- `arayuz/yonetici.py` – giriş penceresi; Odalar, Rezervasyonlar, Raporlar (Excel'e Aktar) sekmeleri
- `arayuz/stil.py` – renkler, yazı tipleri, ortak küçük yardımcılar

Arayüz hiçbir kuralı kendisi kontrol etmez: `Otel` metotlarını çağırır, gelen `ValueError` mesajını gösterir.
Linux'ta Tkinter yoksa: `sudo apt install python3-tk`.
