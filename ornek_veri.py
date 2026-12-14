"""Örnek veri üretir: data/odalar.json, data/rezervasyonlar.json, data/admin.json.

Tarihler çalıştırıldığı güne göre kurulur; sunumdan önce yeniden çalıştırılırsa
"bugün" ve "yoğun gün" yine anlamlı olur.

    python ornek_veri.py               # bugüne göre
    python ornek_veri.py 14.12.2026    # verilen güne göre

Üretilen veri şunları içerir: geçmiş, bugüne denk gelen ve gelecek rezervasyonlar;
5 iptal; bitişik rezervasyonlar (birinin çıkışı = diğerinin girişi);
bugünden 3 gün sonra 20 odadan 15'i dolu (doluluk %75).
"""
import os
import sys
from datetime import date, timedelta

from cekirdek.depo import JsonDepo
from cekirdek.modeller import IPTAL, Oda, Rezervasyon
from cekirdek.odeme import SAGLAYICILAR
from cekirdek.otel import tarih_coz, tarihler_cakisiyor_mu

KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

ODA_GRUPLARI = [  # (numaralar, tip, kapasite, gecelik fiyat)
    (range(101, 106), "Tek Kişilik", 1, 1200),
    (range(201, 207), "Çift Kişilik", 2, 1800),
    (range(301, 306), "Aile Odası", 4, 2800),
    (range(401, 405), "Suit", 3, 4500),
]

MUSTERILER = [
    ("Ayşe", "Yılmaz", "05321234567"), ("Mehmet", "Kaya", "05339876543"),
    ("Zeynep", "Demir", "05441112233"), ("Ali", "Çelik", "05052223344"),
    ("Elif", "Şahin", "05363334455"), ("Mustafa", "Yıldız", "05424445566"),
    ("Fatma", "Aydın", "05315556677"), ("Ahmet", "Öztürk", "05376667788"),
    ("Emre", "Arslan", "05457778899"), ("Selin", "Doğan", "05068889900"),
    ("Burak", "Koç", "05389990011"), ("Merve", "Kurt", "05300001122"),
    ("Can", "Özdemir", "05341213141"), ("Deniz", "Aksoy", "05462324252"),
    ("Hakan", "Polat", "05073435363"), ("Gizem", "Erdem", "05394546474"),
]

ADRESLER = [  # (açık adres, il, ilçe, posta kodu)
    ("Caferağa Mah. Moda Cad. No:10 D:3", "İstanbul", "Kadıköy", "34710"),
    ("Kızılay Mah. Atatürk Blv. No:45 D:7", "Ankara", "Çankaya", "06690"),
    ("Alsancak Mah. Kıbrıs Şehitleri Cad. No:22", "İzmir", "Konak", "35250"),
    ("Fethiye Mah. Ata Sok. No:5 D:2", "Bursa", "Nilüfer", "16110"),
    ("Konyaaltı Cad. No:88 D:4", "Antalya", "Muratpaşa", "07040"),
    ("Hoşnudiye Mah. İsmet İnönü Cad. No:12", "Eskişehir", "Tepebaşı", "26010"),
]

# Örnek kayıtlarda kart numarası yok, sadece özet (Luhn'dan geçen test kartlarının son 4 hanesi).
TEST_KARTLARI = [("Visa", "1111"), ("Mastercard", "4444")]

TR_HARF = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def eposta_uret(ad, soyad):
    return f"{ad}.{soyad}".translate(TR_HARF).lower() + "@ornek.com"


OZELLIKLER = {"Tek Kişilik": ["Klima, TV", "Klima"],
              "Çift Kişilik": ["Balkon, Klima", "Klima, TV"],
              "Aile Odası": ["Balkon, Mutfak", "Mutfak, Klima"],
              "Suit": ["Jakuzi, Deniz manzarası", "Jakuzi, Balkon"]}


def odalari_uret():
    return [Oda(no, tip, kap, fiyat, OZELLIKLER[tip][no % 2])
            for numaralar, tip, kap, fiyat in ODA_GRUPLARI for no in numaralar]


def rezervasyonlari_uret(odalar, bugun):
    yogun_gun = bugun + timedelta(days=3)
    konaklamalar = []  # (oda, giris, cikis)
    for i, oda in enumerate(odalar):
        # i odanın sırasıdır: i % 2 == 0 her 2. oda, i % 3 == 0 her 3. oda demektir.
        # Sonuçta çakışma olmadığını main() içinde cakisma_yok_mu kontrol eder.
        #
        # Geçmiş konaklama (her 2. oda); bazıları bugünü kapsar.
        if i % 2 == 0:
            if i % 6 == 0:
                giris = bugun - timedelta(days=1)                     # bugün odada
            else:
                giris = bugun - timedelta(days=15 - i % 5)
            konaklamalar.append((oda, giris, giris + timedelta(days=3)))
        # Yoğun günü kapsayan konaklama: ilk 15 oda -> 15/20 dolu = %75.
        son_cikis = bugun + timedelta(days=5)
        if i < 15:
            giris = bugun + timedelta(days=2 + i % 2)
            son_cikis = bugun + timedelta(days=4 + i % 3)
            assert giris <= yogun_gun < son_cikis
            konaklamalar.append((oda, giris, son_cikis))
        # Gelecek konaklama, 2 gece (her 3. oda). Sırası 4'e de bölünenlerde bitişik:
        # yeni giriş = önceki çıkış. Diğerlerinde arada 2 gün boşluk var.
        if i % 3 == 0:
            giris = son_cikis
            if i % 4 != 0:
                giris = son_cikis + timedelta(days=2)
            konaklamalar.append((oda, giris, giris + timedelta(days=2)))

    konaklamalar.sort(key=lambda konaklama: (konaklama[1], konaklama[0].oda_no))
    rezervasyonlar = []
    for sayac, (oda, giris, cikis) in enumerate(konaklamalar, start=1):
        ad, soyad, tel = MUSTERILER[sayac % len(MUSTERILER)]   # bazı müşteriler tekrar gelir
        kisi = 1 + sayac % oda.kapasite
        ucret = (cikis - giris).days * oda.gecelik_fiyat
        acik_adres, il, ilce, posta_kodu = ADRESLER[sayac % len(ADRESLER)]
        kart_turu, son4 = TEST_KARTLARI[sayac % 2]
        rezervasyonlar.append(Rezervasyon(
            f"R{sayac:04d}", ad, soyad, tel, oda.oda_no, giris, cikis, kisi, ucret,
            eposta=eposta_uret(ad, soyad),
            adres={"adres": acik_adres, "il": il, "ilce": ilce, "posta_kodu": posta_kodu, "ulke": "Türkiye"},
            odeme={"saglayici": SAGLAYICILAR[sayac % len(SAGLAYICILAR)], "kart_turu": kart_turu,
                   "son4": son4, "islem_no": f"ISL-{sayac:08d}"}))

    # Yoğun günü kapsamayan 5 kaydı iptal et (doluluk %75 kalsın); listeye eşit aralıkla yayılır.
    adaylar = [rez for rez in rezervasyonlar if not rez.giris <= yogun_gun < rez.cikis]
    aralik = len(adaylar) // 5
    for sira in range(5):
        adaylar[sira * aralik].durum = IPTAL
    return rezervasyonlar


def cakisma_yok_mu(rezervasyonlar):
    aktif = [rez for rez in rezervasyonlar if rez.aktif_mi]
    for i, rez1 in enumerate(aktif):
        for rez2 in aktif[i + 1:]:
            if rez1.oda_no == rez2.oda_no and tarihler_cakisiyor_mu(rez1.giris, rez1.cikis, rez2.giris, rez2.cikis):
                return False
    return True


def main():
    bugun = tarih_coz(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    odalar = odalari_uret()
    rezervasyonlar = rezervasyonlari_uret(odalar, bugun)
    assert cakisma_yok_mu(rezervasyonlar), "Örnek veride çakışma var!"

    JsonDepo(os.path.join(KLASOR, "odalar.json"), []).kaydet([oda.to_dict() for oda in odalar])
    JsonDepo(os.path.join(KLASOR, "rezervasyonlar.json"), []).kaydet(
        [rez.to_dict() for rez in rezervasyonlar])
    JsonDepo(os.path.join(KLASOR, "admin.json"), {}).kaydet(
        {"kullanici_adi": "admin", "sifre": "admin123"})

    iptal = sum(not rez.aktif_mi for rez in rezervasyonlar)
    print(f"{len(odalar)} oda, {len(rezervasyonlar)} rezervasyon ({iptal} iptal) yazıldı -> {KLASOR}")
    print(f"Yoğun gün: {(bugun + timedelta(days=3)).strftime('%d.%m.%Y')}")


if __name__ == "__main__":
    main()
