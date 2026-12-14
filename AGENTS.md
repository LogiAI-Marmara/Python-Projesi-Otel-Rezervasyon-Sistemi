# Mini Otel Rezervasyon Sistemi – ajanlar için notlar

2. sınıf Python dersi ödevi (Python + Tkinter + JSON). Ödev metni: `Python Proje 2026_2027.md`.
Sunumlar 14.12.2026'da başlıyor. Kullanıcıyla Türkçe, kısa konuş.

## Kurallar

- **Kod basit kalsın.** Öğrencinin sunumda her satırı anlatabilmesi gerekiyor (kod hâkimiyeti 10 puan).
  Gereksiz soyutlama, yeni kütüphane, süs ekleme. Çalışma mantığını değiştirme; kodu çok
  sadeleştirecek küçük bir davranış değişikliği varsa önce kullanıcıya sor.
- **Ne yaptığını açıklayarak ilerle.** Toplu, gizli yama betikleri yerine görünür, adım adım düzenleme yap.
- **Katmanlar:** arayüz (`arayuz/`) kontrol yapmaz, `Otel` (`cekirdek/otel.py`) metotlarını çağırır.
  Bütün kurallar `Otel`'dedir; hata `ValueError`, kutuya aitse `AlanHatasi(mesaj, alan)`.
- **Testler:** `python -m unittest discover -s tests` (37 test). `tests/` hocaya teslim edilmeyecek,
  belgelerde testten "teslim edilen dosya" gibi bahsetme.
- **Rapor ve sunumu baştan üretme.** `teslim/Proje-Raporu.docx` ve `teslim/Proje-Sunumu.pptx` kullanıcı
  tarafından elle düzenleniyor. Kod değişirse yalnızca değişen metni/resmi dosyanın üzerinde güncelle.
  Dosya Word/PowerPoint'te açıksa (`teslim/~$...` kilit dosyası varsa) önce kullanıcıya kapattır.
- **Ekran görüntüleri:** `ekran-goruntuleri/` (1400×1000, pencere 1120×800 @ %125). Rapordaki resimler
  aynı boyutta; farklı boyutta görüntü koyma, oran bozulur.
- **Test verisi:** `data/` git'te. Elle denemeden sonra `git checkout -- data` ile geri al.
- **Git:** commit/push yalnızca kullanıcı isteyince. Force push yok. Commit mesajına AI/Claude atfı ve
  `Co-Authored-By` ekleme. Git varken ayrıca yedek kopya alma.

## Durum (11.12.2026)

Kod tamam: ödevin zorunlu maddelerinin hepsi var, iki elle test turunda bulunan hatalar düzeltildi.
Bilinçli kararlar (hata değil):
- Ödeme sağlayıcısı seçimi temsilidir, gerçek ödeme yoktur.
- Yönetici tamamlanmış rezervasyonu iptal edebilir (ör. müşteri gelmedi), müşteri edemez.
- Dönem geliri yalnızca dönem içindeki gecelerin ücretini sayar (`gelir_payi`).
- "KLIMA" (noktasız I) araması "klima"yı bulmaz; Türkçe için doğru davranış.

## Yapılacaklar

Bitenin başına `[x]` koyun.

### 1. Git

- [ ] Son değişiklikleri commit edip push et (kod, ekran görüntüleri, `teslim/` dosyaları, bu dosya).
- [ ] Bu dosyayı teslime koyma.

### 2. Programı elle son kez dene

Son düzeltmeler yalnızca otomatik betikle denendi. Bir kez aç (`python main.py`) ve bak:

- [ ] Pencere açılınca altı görev çubuğunun altında kalmıyor mu? (İleri / Ana menüye dön düğmesi görünüyor mu?)
- [ ] Yönetici → Rezervasyonlar: Durum kutusunda ilk açılışta "Hepsi" yazıyor mu?
- [ ] Bir kutuda hata çıkınca Ctrl+V ile yapıştırınca kırmızı yazı kalkıyor mu?
- [ ] Ödeme adımında boş "Öde"ye basınca İl / Posta kodu kutuları aşağı kaymıyor mu?

Denemeden sonra: `git checkout -- data`

### 3. Rapor (`teslim/Proje-Raporu.docx`)

- [ ] Kapaktaki köşeli parantezli yerler: üniversite, fakülte/bölüm, öğrenci no, varsa diğer grup üyeleri, ders kodu ve adı, öğretim üyesi.
- [ ] Sarı işaretli yer: Bölüm 11.1'deki kendi değerlendirmen (ne öğrendin, hangi bölüm zorladı, iş bölümü nasıldı).
- [ ] Bölüm 6 (algoritma) ve Bölüm 11'i kendi cümlelerinle elden geçir. Ödev "kendi ifadeleriyle" istiyor.
- [ ] İsteğe bağlı: "Uygun oda arama" akış şemasına (Şekil 3) "Kişi sayısı en büyük odaya sığıyor mu?" karar kutusu ekle. Hayır çıkışının mesajı: "En büyük odamız 4 kişilik."
- [ ] Son hâlinde Word'de İçindekiler'e sağ tık → Alanı Güncelleştir → Tüm tabloyu güncelleştir.

### 4. Sunum (`teslim/Proje-Sunumu.pptx`)

- [ ] İlk slayt: ad, soyad, numara.
- [ ] Konuşma notlarını bir kez oku, sunumu yüksek sesle bir kez prova et.

### 5. Sunuma hazırlık (kod hâkimiyeti: 10 puan)

Hoca kodun herhangi bir yerini sorabilir. Şunları açıklayabilecek kadar bil:

- [ ] Tarih çakışması: `otel.py` → `tarihler_cakisiyor_mu` (`giris1 < cikis2 and giris2 < cikis1`, çıkış günü neden hariç).
- [ ] Uygun oda arama: `uygun_odalari_bul` ve `oda_uygun_mu` (iptaller neden atlanıyor, güncellemede `haric_rez_no` ne işe yarıyor).
- [ ] Gece ve ücret: `gece_sayisi_hesapla`, `ucret_hesapla`.
- [ ] Dosya: `depo.py` → `yukle` / `kaydet` (`.tmp` dosyası ve `.bozuk` yedeği neden var).
- [ ] OOP: `AlanHatasi(ValueError)` ve `MetinAlani(Alan)` kalıtımı, `Otel` içinde `Odeme` ve `JsonDepo` (birleştirme).
- [ ] Doluluk: `dolu_odalar`, `doluluk_orani` (20 odadan 15'i dolu → %75), dönem raporunda `kesisen_gece` ve `gelir_payi`.
- [ ] Canlı gösterim senaryosu: rezervasyon yap → çakışan tarihte aynı oda çıkmıyor → iptal et → oda tekrar çıkıyor → yanlış şifre → yönetici paneli → Günlük Durum.

### 6. Teslim paketi

- [ ] Sunum yapılacak bilgisayarda Python 3.10+ ve `python -m pip install -r requirements.txt` (openpyxl) hazır olsun.
- [ ] İsteğe bağlı: `python ornek_veri.py` ile örnek veriyi sunum gününe göre yenile.
- [ ] Teslimde: kaynak kod, `data/`, `arayuz/logolar/`, `requirements.txt`, `README.md`, rapor, sunum.
- [ ] `tests/` klasörünü ve bu dosyayı teslime koyma. GitHub linki verilecekse önce depodan sil (eski commit'lerde yine görünür; sorun olursa link yerine zip teslim et).
