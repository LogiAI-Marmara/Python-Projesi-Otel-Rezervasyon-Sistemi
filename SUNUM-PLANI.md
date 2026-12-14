# Sunum planı (3 kişi)

Grup: 1. kişi Efe Özan, 2. kişi Can Muhammed Dizbay, 3. kişi İsmail Efe Terlemez.

Sıra: **3. kişi → 1. kişi → 2. kişi**. Her slaydın konuşma notunun başında kimin anlattığı yazıyor.
Hoca kodu kime sorarsa o kişi kendi dosyalarını açıp anlatır.

`otel.py` üçünde de var. Herkes şu kuralı bilsin: iki tarih aralığı
`giris1 < cikis2 and giris2 < cikis1` ise çakışır. Çıkış günü sayılmaz, o gün oda yeni misafire verilebilir.

---

## 3. kişi – İsmail Efe Terlemez: Genel yapı ve veri (slayt 1–7)

Slaytlar: kapak, problem, kullanıcılar, teknolojiler, katmanlar, sınıflar, verinin saklanması.

Kod:
- `main.py`: programı başlatır.
- `arayuz/uygulama.py`: ana pencere, açılış ekranı, yönetici giriş penceresi.
- `arayuz/stil.py`: ortak renkler ve form kutuları. `MetinAlani(Alan)` kalıtımı. Hatalı kutunun altında kırmızı yazı.
- `modeller.py`: `Oda`, `Rezervasyon`, `AlanHatasi(ValueError)`. `to_dict` nesneyi sözlüğe, `from_dict` sözlüğü nesneye çevirir.
- `depo.py`: `JsonDepo`. `yukle` dosyayı okur. `kaydet` önce `.tmp` dosyasına yazar, sonra `os.replace` ile asıl dosyanın yerine koyar; program yazarken kapanırsa eski dosya bozulmaz. Okunamayan dosya `.bozuk` adıyla yedeklenir.
- `data/*.json`: odalar, rezervasyonlar, yönetici bilgisi.
- `ornek_veri.py`: örnek oda ve rezervasyon üretir.
- `otel.py` ortak kısım: `Otel.__init__` (içinde `JsonDepo` ve `Odeme` nesneleri var, buna birleştirme denir), `kaydet`.

Sorulabilir:
- Arayüz ile kuralları neden ayırdınız? Arayüz kontrol yapmaz, `Otel`'i çağırır, hata gelirse gösterir. Kural tek yerde olur.
- Kalıtım nerede? `AlanHatasi(ValueError)`, `MetinAlani(Alan)`.
- Program kapanınca veri gider mi? Hayır, her işlemden sonra JSON'a yazılır.

## 1. kişi – Efe Özan: Müşteri tarafı (slayt 8–11 + canlı gösterimin ilk 4 adımı)

Slaytlar: 5 adımlı rezervasyon, tarih çakışması, uygunluk akış şeması, hatalı girişler.

Kod:
- `arayuz/musteri.py`: rezervasyon sihirbazı (tarih ve kişi → oda seçimi → bilgiler → ödeme → onay) ve Rezervasyonlarım ekranı (sorgula, iptal et).
- `otel.py`:
  - `tarihler_cakisiyor_mu`: çakışma kuralı.
  - `oda_uygun_mu`: odanın bütün rezervasyonlarına bakar, iptal edilenleri atlar.
  - `uygun_odalari_bul`: kişi sayısına yeten ve boş olan odaları döndürür.
  - `gece_sayisi_hesapla`, `ucret_hesapla`: gece sayısı × gecelik fiyat.
  - `rezervasyon_olustur`, `rezervasyon_iptal`, `musteri_rezervasyonlari`.
  - `tarih_coz`, `_musteri_kontrol`, `_adres_kontrol`: hatalı girişte `AlanHatasi` atar, program kapanmaz.
- `odeme.py`: kart türü, Luhn kontrolü, son kullanma tarihi. Ödeme gerçek değil.

Sorulabilir:
- 10–15 dolu odaya 15–18 verilir mi? Evet. 12–17? Hayır.
- İptal edilen rezervasyon odayı tutar mı? Hayır, `oda_uygun_mu` iptalleri atlar.

Canlı gösterim: hatalı tarih gir → rezervasyon yap → aynı tarihte oda listede çıkmıyor → iptal et → oda tekrar çıkıyor.

## 2. kişi – Can Muhammed Dizbay: Yönetici tarafı (slayt 12–16 + canlı gösterimin son 2 adımı)

Slaytlar: yönetici sekmeleri, doluluk oranı, test senaryoları, sınırlar, canlı gösterim.

Kod:
- `arayuz/yonetici.py`: Odalar, Rezervasyonlar, Müşteriler, Günlük Durum, Raporlar sekmeleri.
- `otel.py`:
  - `admin_dogrula`: yönetici girişi.
  - `oda_ekle`, `oda_guncelle`, `oda_sil` (aktif rezervasyonu olan oda silinmez).
  - `rezervasyon_ara`, `rezervasyon_guncelle` (`haric_rez_no`: rezervasyon kendisiyle çakışmasın diye).
  - `dolu_odalar`, `doluluk_orani`: 20 odadan 15'i dolu → %75.
  - `donem_raporu`, `kesisen_gece`, `gelir_payi`: dönem geliri yalnızca dönem içindeki geceleri sayar.
  - `istatistik`, `musteriler`.
- `rapor.py`: Excel raporu (openpyxl).

Sorulabilir:
- Doluluk nasıl hesaplanıyor? O gün aktif rezervasyonu olan oda sayısı / toplam oda × 100.
- Rezervasyon güncellenirken neden kendisiyle çakışmıyor? `haric_rez_no` o rezervasyonu kontrolde atlar.

Canlı gösterim: yanlış şifreyle giriş → hata, doğru şifre → yönetici paneli → Günlük Durum.

---

Sunumdan önce herkes programı bir kez açıp kendi kısmını denesin. Denemeden sonra: `git checkout -- data`
