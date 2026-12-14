"""Raporlar sekmesindeki "Excel'e Aktar": dönem raporunu 6 sayfalık .xlsx dosyasına yazar.

Sayfalar: Özet, Oda Tipleri, Odalar, Rezervasyonlar, Günlük Doluluk, Müşteriler.
Her sayfanın satırlarını ayrı bir fonksiyon hazırlar, sayfa_ekle Excel'e yazar.
Hesaplar Otel.donem_raporu ile aynı kuralı izler: döneme taşan rezervasyonun sadece
içerideki geceleri ve o gecelerin ücreti sayılır; iptaller gelire ve doluluğa girmez.
"""
from datetime import datetime, timedelta

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .otel import bol, donem_coz, gelir_payi, kesisen_gece

# Sütun biçimi -> Excel sayı biçimi
BICIMLER = {"metin": "General", "sayi": "0", "tl": '#,##0 "TL"', "yuzde": "0.0%",
            "tarih": "dd.mm.yyyy", "ondalik": "0.0"}
KALIN = Font(bold=True)
GRI = Font(color="808080")
BASLIK_ZEMINI = PatternFill("solid", fgColor="E6EFE8")


def excel_raporu_yaz(otel, baslangic, bitis, yol):
    rapor = otel.donem_raporu(baslangic, bitis)          # tarihleri de doğrular (ValueError)
    donem_basi, donem_sonu = donem_coz(baslangic, bitis)
    donemdeki = otel.donemdeki_rezervasyonlar(donem_basi, donem_sonu)
    donemdeki.sort(key=lambda rez: (rez.giris, rez.rez_no))
    aktif = [rez for rez in donemdeki if rez.aktif_mi]

    kitap = Workbook()
    kitap.remove(kitap.active)       # openpyxl'in kendiliğinden açtığı boş sayfa
    ozet_sayfasi(kitap, otel, rapor, donemdeki, aktif, donem_basi, donem_sonu)
    tip_sayfasi(kitap, otel, rapor)
    oda_sayfasi(kitap, otel, aktif, donem_basi, donem_sonu)
    rezervasyon_sayfasi(kitap, otel, donemdeki)
    gunluk_sayfasi(kitap, otel, donem_basi, donem_sonu)
    musteri_sayfasi(kitap, donemdeki)
    kitap.save(yol)


# ---------------------------------------------------------------- Excel'e yazma

def sayfa_ekle(kitap, ad, sutunlar, satirlar):
    """sutunlar: [(başlık, biçim, genişlik)], satirlar: her satır bir değer listesi."""
    sayfa = kitap.create_sheet(ad)
    for sutun_no, (baslik, bicim, genislik) in enumerate(sutunlar, start=1):
        hucre = sayfa.cell(1, sutun_no, baslik)
        hucre.font = KALIN
        hucre.fill = BASLIK_ZEMINI
        sayfa.column_dimensions[get_column_letter(sutun_no)].width = genislik
        for satir_no, satir in enumerate(satirlar, start=2):
            hucre_yaz(sayfa, satir_no, sutun_no, satir[sutun_no - 1], bicim)
    sayfa.freeze_panes = "A2"        # başlık satırı kaydırınca yerinde kalır
    return sayfa


def hucre_yaz(sayfa, satir_no, sutun_no, deger, bicim):
    if isinstance(deger, str):
        deger = ILLEGAL_CHARACTERS_RE.sub("", deger)     # Excel'in kabul etmediği karakterler
    hucre = sayfa.cell(satir_no, sutun_no, deger)
    hucre.number_format = BICIMLER[bicim]
    if hucre.data_type == "f":       # "=" ile başlayan müşteri notu formül olarak çalışmasın
        hucre.data_type = "s"


def satir_yazi_tipi(sayfa, satir_no, yazi_tipi):
    for hucre in sayfa[satir_no]:
        hucre.font = yazi_tipi


# ---------------------------------------------------------------- sayfalar

def ozet_sayfasi(kitap, otel, rapor, donemdeki, aktif, donem_basi, donem_sonu):
    son_gun = donem_sonu - timedelta(days=1)
    toplam_gece = sum(rez.gece_sayisi for rez in aktif)
    telefonlar = {rez.telefon for rez in donemdeki}

    en_cok_tip = "-"
    en_cok_sayi = 0
    for tip_bilgisi in rapor["tipler"]:
        if tip_bilgisi["rezervasyon"] > en_cok_sayi:
            en_cok_tip = tip_bilgisi["tip"]
            en_cok_sayi = tip_bilgisi["rezervasyon"]

    bilgiler = [      # (bilgi, değer, biçim)
        ("Dönem", f"{donem_basi:%d.%m.%Y} – {son_gun:%d.%m.%Y}", "metin"),
        ("Rapor tarihi", f"{datetime.now():%d.%m.%Y %H:%M}", "metin"),
        ("Toplam rezervasyon", rapor["rezervasyon"], "sayi"),
        ("İptal edilmemiş rezervasyon", rapor["aktif"], "sayi"),
        ("İptal edilen rezervasyon", rapor["iptal"], "sayi"),
        ("Toplam gelir (iptaller hariç)", rapor["gelir"], "tl"),
        ("İptal tutarı (gelire girmedi)", rapor["iptal_tutari"], "tl"),
        ("Bugünkü doluluk", otel.doluluk_orani() / 100, "yuzde"),
        ("Dönem doluluğu", rapor["doluluk"] / 100, "yuzde"),
        ("Dolu / toplam oda-gece", f"{rapor['dolu_gece']} / {rapor['oda_gece']}", "metin"),
        ("Ortalama konaklama (gece)", bol(toplam_gece, len(aktif)), "ondalik"),
        ("Ortalama rezervasyon tutarı", bol(rapor["gelir"], len(aktif)), "tl"),
        ("En çok tercih edilen oda tipi", en_cok_tip, "metin"),
        ("Müşteri sayısı", len(telefonlar), "sayi"),
    ]
    satirlar = [[bilgi, deger] for bilgi, deger, _ in bilgiler]
    sayfa = sayfa_ekle(kitap, "Özet", [("Bilgi", "metin", 32), ("Değer", "metin", 26)], satirlar)
    # Bu sayfada biçim sütuna göre değil satıra göre değişir.
    for satir_no, (_, _, bicim) in enumerate(bilgiler, start=2):
        sayfa.cell(satir_no, 2).number_format = BICIMLER[bicim]


def tip_sayfasi(kitap, otel, rapor):
    sutunlar = [("Oda Tipi", "metin", 16), ("Oda Sayısı", "sayi", 11), ("Rezervasyon", "sayi", 12),
                ("Dolu Gece", "sayi", 11), ("Doluluk", "yuzde", 10), ("Gelir", "tl", 14),
                ("Ort. Gecelik Gelir", "tl", 18)]
    satirlar = []
    for tip_bilgisi in rapor["tipler"]:
        satirlar.append([tip_bilgisi["tip"], tip_bilgisi["oda_sayisi"], tip_bilgisi["rezervasyon"], tip_bilgisi["dolu_gece"],
                         tip_bilgisi["doluluk"] / 100, tip_bilgisi["gelir"], bol(tip_bilgisi["gelir"], tip_bilgisi["dolu_gece"])])
    satirlar.append(["Toplam", len(otel.odalar), rapor["aktif"], rapor["dolu_gece"],
                     rapor["doluluk"] / 100, rapor["gelir"], bol(rapor["gelir"], rapor["dolu_gece"])])
    sayfa = sayfa_ekle(kitap, "Oda Tipleri", sutunlar, satirlar)
    satir_yazi_tipi(sayfa, sayfa.max_row, KALIN)         # Toplam satırı


def oda_sayfasi(kitap, otel, aktif, donem_basi, donem_sonu):
    sutunlar = [("Oda No", "sayi", 8), ("Tip", "metin", 14), ("Kapasite", "sayi", 9),
                ("Gecelik Fiyat", "tl", 13), ("Özellikler", "metin", 30), ("Rezervasyon", "sayi", 12),
                ("Dolu Gece", "sayi", 10), ("Doluluk", "yuzde", 10), ("Gelir", "tl", 13)]
    gun_sayisi = (donem_sonu - donem_basi).days
    satirlar = []
    for oda in sorted(otel.odalar, key=lambda oda: oda.oda_no):
        odanin_rezleri = [rez for rez in aktif if rez.oda_no == oda.oda_no]
        dolu_gece = sum(kesisen_gece(rez.giris, rez.cikis, donem_basi, donem_sonu) for rez in odanin_rezleri)
        gelir = sum(gelir_payi(rez, donem_basi, donem_sonu) for rez in odanin_rezleri)
        satirlar.append([oda.oda_no, oda.tip, oda.kapasite, oda.gecelik_fiyat, oda.ozellikler,
                         len(odanin_rezleri), dolu_gece, dolu_gece / gun_sayisi, gelir])
    sayfa_ekle(kitap, "Odalar", sutunlar, satirlar)


def rezervasyon_sayfasi(kitap, otel, donemdeki):
    sutunlar = [("Rez No", "metin", 8), ("Ad Soyad", "metin", 20), ("Telefon", "metin", 13),
                ("E-posta", "metin", 26), ("Oda", "sayi", 6), ("Tip", "metin", 13), ("Giriş", "tarih", 11),
                ("Çıkış", "tarih", 11), ("Gece", "sayi", 6), ("Kişi", "sayi", 6), ("Tutar", "tl", 11),
                ("Durum", "metin", 11), ("Sağlayıcı", "metin", 10), ("Kart", "metin", 18),
                ("İşlem No", "metin", 13), ("Fatura İli", "metin", 12), ("Not", "metin", 30)]
    satirlar = []
    for rez in donemdeki:
        odeme = rez.odeme or {}        # eski kayıtlarda ödeme bilgisi yok (None)
        kart = ""
        if odeme.get("son4"):
            kart = f"{odeme.get('kart_turu', '')} •••• {odeme['son4']}"
        satirlar.append([rez.rez_no, f"{rez.ad} {rez.soyad}", rez.telefon, rez.eposta, rez.oda_no,
                         otel.oda_tipi_bul(rez.oda_no), rez.giris, rez.cikis, rez.gece_sayisi, rez.kisi_sayisi,
                         rez.toplam_ucret, otel.durum_metni(rez), odeme.get("saglayici", ""), kart,
                         odeme.get("islem_no", ""), rez.adres.get("il", ""), rez.notu])
    sayfa = sayfa_ekle(kitap, "Rezervasyonlar", sutunlar, satirlar)
    for satir_no, rez in enumerate(donemdeki, start=2):
        if not rez.aktif_mi:
            satir_yazi_tipi(sayfa, satir_no, GRI)


def gunluk_sayfasi(kitap, otel, donem_basi, donem_sonu):
    sutunlar = [("Tarih", "tarih", 12), ("Dolu Oda", "sayi", 10), ("Boş Oda", "sayi", 10),
                ("Doluluk", "yuzde", 10)]
    satirlar = []
    gun = donem_basi
    while gun < donem_sonu:
        dolu = len(otel.dolu_odalar(gun))
        satirlar.append([gun, dolu, len(otel.odalar) - dolu, bol(dolu, len(otel.odalar))])
        gun += timedelta(days=1)
    sayfa_ekle(kitap, "Günlük Doluluk", sutunlar, satirlar)


def musteri_sayfasi(kitap, donemdeki):
    sutunlar = [("Ad Soyad", "metin", 22), ("Telefon", "metin", 13), ("E-posta", "metin", 28),
                ("Rezervasyon", "sayi", 12), ("İptal", "sayi", 8), ("Toplam Harcama", "tl", 15)]
    musteriler = {}      # telefon -> müşterinin toplamları
    for rez in donemdeki:
        if rez.telefon not in musteriler:
            musteriler[rez.telefon] = {"ad": f"{rez.ad} {rez.soyad}", "eposta": rez.eposta,
                                     "rezervasyon": 0, "iptal": 0, "harcama": 0}
        musteri = musteriler[rez.telefon]
        musteri["rezervasyon"] += 1
        if rez.aktif_mi:
            musteri["harcama"] += rez.toplam_ucret
        else:
            musteri["iptal"] += 1

    satirlar = []
    for telefon, musteri in musteriler.items():
        satirlar.append([musteri["ad"], telefon, musteri["eposta"], musteri["rezervasyon"], musteri["iptal"], musteri["harcama"]])
    satirlar.sort(key=lambda satir: (-satir[5], satir[0]))      # çok harcayan üstte, eşitse ada göre
    sayfa_ekle(kitap, "Müşteriler", sutunlar, satirlar)
