"""Raporlar sekmesindeki "Excel'e Aktar": dönem raporunu 6 sayfalık .xlsx dosyasına yazar.

Sayfalar: Özet, Oda Tipleri, Odalar, Rezervasyonlar, Günlük Doluluk, Müşteriler.
Hesaplar Otel.donem_raporu ile aynı kuralı izler: aralığa taşan rezervasyonun sadece
içerideki geceleri sayılır; iptaller gelire ve doluluğa girmez.
"""
from collections import Counter
from datetime import datetime, timedelta

from otel import tarih_coz
from xlsx import xlsx_yaz


def excel_sayfalari(otel, baslangic, bitis):
    r = otel.donem_raporu(baslangic, bitis)          # tarihleri de doğrular (ValueError)
    bas = tarih_coz(baslangic, "Başlangıç tarihi")
    bit = tarih_coz(bitis, "Bitiş tarihi")
    son = bit + timedelta(days=1)

    def gece(rez):
        return max(0, (min(rez.cikis, son) - max(rez.giris, bas)).days)

    donemdeki = sorted((x for x in otel.rezervasyonlar if gece(x) > 0), key=lambda x: (x.giris, x.rez_no))
    aktif = [x for x in donemdeki if x.aktif_mi]
    odalar = {o.oda_no: o for o in otel.odalar}
    tip_sayisi = Counter(odalar[x.oda_no].tip if x.oda_no in odalar else "Silinmiş oda" for x in aktif)

    ozet = [
        ["Dönem", f"{bas:%d.%m.%Y} – {bit:%d.%m.%Y}"],
        ["Rapor tarihi", f"{datetime.now():%d.%m.%Y %H:%M}"],
        ["Toplam rezervasyon", (r["rezervasyon"], "sayi")],
        ["Aktif rezervasyon", (r["aktif"], "sayi")],
        ["İptal edilen rezervasyon", (r["iptal"], "sayi")],
        ["Toplam gelir (iptaller hariç)", (r["gelir"], "tl")],
        ["İptal tutarı (gelire girmedi)", (r["iptal_tutari"], "tl")],
        ["Bugünkü doluluk", (otel.doluluk_orani() / 100, "yuzde")],
        ["Dönem doluluğu", (r["doluluk"] / 100, "yuzde")],
        ["Dolu / toplam oda-gece", f"{r['dolu_gece']} / {r['oda_gece']}"],
        ["Ortalama konaklama (gece)", (sum(x.gece_sayisi for x in aktif) / len(aktif) if aktif else 0, "ondalik")],
        ["Ortalama rezervasyon tutarı", (r["gelir"] / len(aktif) if aktif else 0, "tl")],
        ["En çok tercih edilen oda tipi", tip_sayisi.most_common(1)[0][0] if tip_sayisi else "-"],
        ["Müşteri sayısı", (len({x.telefon for x in donemdeki}), "sayi")],
    ]

    tipler = [[t["tip"], t["oda_sayisi"], tip_sayisi[t["tip"]], t["dolu_gece"], t["doluluk"] / 100,
               t["gelir"], t["gelir"] / t["dolu_gece"] if t["dolu_gece"] else 0] for t in r["tipler"]]
    tipler.append(["Toplam", len(otel.odalar), len(aktif), r["dolu_gece"], r["doluluk"] / 100,
                   r["gelir"], r["gelir"] / r["dolu_gece"] if r["dolu_gece"] else 0])

    gun_sayisi = (son - bas).days
    oda_satirlari = []
    for o in sorted(otel.odalar, key=lambda o: o.oda_no):
        bu_oda = [x for x in aktif if x.oda_no == o.oda_no]
        dolu = sum(gece(x) for x in bu_oda)
        oda_satirlari.append([o.oda_no, o.tip, o.kapasite, o.gecelik_fiyat, o.ozellikler, len(bu_oda),
                              dolu, dolu / gun_sayisi, sum(x.toplam_ucret for x in bu_oda)])

    rez_satirlari = []
    for x in donemdeki:
        o, odeme, adres = odalar.get(x.oda_no), x.odeme or {}, x.adres or {}
        kart = f"{odeme.get('kart_turu', '')} •••• {odeme['son4']}" if odeme.get("son4") else ""
        rez_satirlari.append([x.rez_no, f"{x.ad} {x.soyad}", x.telefon, x.eposta, x.oda_no,
                              o.tip if o else "Silinmiş oda", x.giris, x.cikis, x.gece_sayisi, x.kisi_sayisi,
                              x.toplam_ucret, otel.durum_metni(x), odeme.get("saglayici", ""), kart,
                              odeme.get("islem_no", ""), adres.get("il", ""), x.notu])

    gunluk = []
    for i in range(gun_sayisi):
        gun = bas + timedelta(days=i)
        dolu = len(otel.dolu_odalar(gun))
        gunluk.append([gun, dolu, len(otel.odalar) - dolu, dolu / len(otel.odalar) if otel.odalar else 0])

    musteri = {}
    for x in donemdeki:
        m = musteri.setdefault(x.telefon, [f"{x.ad} {x.soyad}", x.telefon, x.eposta, 0, 0, 0])
        m[3] += 1
        if x.aktif_mi:
            m[5] += x.toplam_ucret
        else:
            m[4] += 1
    musteriler = sorted(musteri.values(), key=lambda m: (-m[5], m[0]))

    return [
        {"ad": "Özet", "sutunlar": [("Bilgi", "metin", 32), ("Değer", "metin", 26)], "satirlar": ozet},
        {"ad": "Oda Tipleri", "kalin": {len(tipler) - 1}, "satirlar": tipler, "sutunlar": [
            ("Oda Tipi", "metin", 16), ("Oda Sayısı", "sayi", 11), ("Rezervasyon", "sayi", 12),
            ("Dolu Gece", "sayi", 11), ("Doluluk", "yuzde", 10), ("Gelir", "tl", 14),
            ("Ort. Gecelik Gelir", "tl", 18)]},
        {"ad": "Odalar", "satirlar": oda_satirlari, "sutunlar": [
            ("Oda No", "sayi", 8), ("Tip", "metin", 14), ("Kapasite", "sayi", 9),
            ("Gecelik Fiyat", "tl", 13), ("Özellikler", "metin", 30), ("Rezervasyon", "sayi", 12),
            ("Dolu Gece", "sayi", 10), ("Doluluk", "yuzde", 10), ("Gelir", "tl", 13)]},
        {"ad": "Rezervasyonlar", "satirlar": rez_satirlari,
         "gri": {i for i, x in enumerate(donemdeki) if not x.aktif_mi}, "sutunlar": [
            ("Rez No", "metin", 8), ("Ad Soyad", "metin", 20), ("Telefon", "metin", 13),
            ("E-posta", "metin", 26), ("Oda", "sayi", 6), ("Tip", "metin", 13), ("Giriş", "tarih", 11),
            ("Çıkış", "tarih", 11), ("Gece", "sayi", 6), ("Kişi", "sayi", 6), ("Tutar", "tl", 11),
            ("Durum", "metin", 11), ("Sağlayıcı", "metin", 10), ("Kart", "metin", 18),
            ("İşlem No", "metin", 13), ("Fatura İli", "metin", 12), ("Not", "metin", 30)]},
        {"ad": "Günlük Doluluk", "satirlar": gunluk, "sutunlar": [
            ("Tarih", "tarih", 12), ("Dolu Oda", "sayi", 10), ("Boş Oda", "sayi", 10), ("Doluluk", "yuzde", 10)]},
        {"ad": "Müşteriler", "satirlar": musteriler, "sutunlar": [
            ("Ad Soyad", "metin", 22), ("Telefon", "metin", 13), ("E-posta", "metin", 28),
            ("Rezervasyon", "sayi", 12), ("İptal", "sayi", 8), ("Toplam Harcama", "tl", 15)]},
    ]


def excel_raporu_yaz(otel, baslangic, bitis, yol):
    xlsx_yaz(yol, excel_sayfalari(otel, baslangic, bitis))
