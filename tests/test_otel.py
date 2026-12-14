"""Otel iş mantığı testleri (plandaki senaryo 1–8, 15 ve hata kontrolleri).

Çalıştırmak için proje klasöründe:  python -m unittest discover tests
"""
import os
import sys
import tempfile
import unittest
from datetime import date

from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cekirdek.depo import JsonDepo  # noqa: E402
from cekirdek.modeller import AlanHatasi, Rezervasyon  # noqa: E402
from cekirdek.odeme import Odeme, kart_turu_bul, luhn_gecerli  # noqa: E402
from cekirdek.otel import Otel, kesisen_gece, tarihler_cakisiyor_mu, ucret_hesapla  # noqa: E402
from cekirdek.rapor import excel_raporu_yaz  # noqa: E402

BUGUN = date(2026, 11, 1)
ADRES = {"adres": "Caferağa Mah. Moda Cad. No:10 D:3", "il": "İstanbul", "ilce": "Kadıköy", "posta_kodu": "34710", "ulke": "Türkiye"}
KART = {"saglayici": "iyzico", "kart_no": "4111 1111 1111 1111", "skt": "12/28", "cvv": "123"}


def d(gun):
    return date(2026, 11, gun)


class CakismaFonksiyonuTesti(unittest.TestCase):
    """Dolu: 10–15 Kasım."""

    def test_icine_tasan(self):          # senaryo 2: 12–17
        self.assertTrue(tarihler_cakisiyor_mu(d(12), d(17), d(10), d(15)))

    def test_bitisik_sonra(self):        # senaryo 3: 15–18, çıkış günü giriş
        self.assertFalse(tarihler_cakisiyor_mu(d(15), d(18), d(10), d(15)))

    def test_bitisik_once(self):         # 7–10, giriş günü çıkış
        self.assertFalse(tarihler_cakisiyor_mu(d(7), d(10), d(10), d(15)))

    def test_icte_kalan(self):           # senaryo 4: 11–13
        self.assertTrue(tarihler_cakisiyor_mu(d(11), d(13), d(10), d(15)))

    def test_disini_kaplayan(self):      # 8–20
        self.assertTrue(tarihler_cakisiyor_mu(d(8), d(20), d(10), d(15)))

    def test_ayni_tarihler(self):
        self.assertTrue(tarihler_cakisiyor_mu(d(10), d(15), d(10), d(15)))

    def test_ucret(self):
        self.assertEqual(ucret_hesapla(1800, d(10), d(13)), 5400)

    def test_kesisen_gece(self):         # konaklama 10–15
        self.assertEqual(kesisen_gece(d(10), d(15), d(1), d(30)), 5)    # tamamı içeride
        self.assertEqual(kesisen_gece(d(10), d(15), d(13), d(30)), 2)   # başı taşıyor
        self.assertEqual(kesisen_gece(d(10), d(15), d(1), d(11)), 1)    # sonu taşıyor
        self.assertEqual(kesisen_gece(d(10), d(15), d(15), d(30)), 0)   # çıkış günü sayılmaz


class OtelTesti(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.mkdtemp()
        JsonDepo(os.path.join(self.klasor, "odalar.json"), []).kaydet([
            {"oda_no": 101, "tip": "Tek Kişilik", "kapasite": 1, "gecelik_fiyat": 1200},
            {"oda_no": 201, "tip": "Çift Kişilik", "kapasite": 2, "gecelik_fiyat": 1800},
        ])
        JsonDepo(os.path.join(self.klasor, "admin.json"), {}).kaydet(
            {"kullanici_adi": "admin", "sifre": "admin123"})
        self.otel = Otel(self.klasor, bugun=BUGUN)

    def rez(self, giris, cikis, oda=201, kisi=2, eposta="ayse@ornek.com", adres=ADRES, kart=KART):
        return self.otel.rezervasyon_olustur("Ayşe", "Yılmaz", "05321234567", eposta, adres,
                                             oda, giris, cikis, kisi, kart)

    def test_1_basarili_rezervasyon(self):
        r = self.rez("10.11.2026", "13.11.2026")
        self.assertEqual(r.rez_no, "R0001")
        self.assertEqual(r.gece_sayisi, 3)
        self.assertEqual(r.toplam_ucret, 5400)
        self.assertEqual(self.rez(d(20), d(21)).rez_no, "R0002")

    def test_2_cakisan_tarih_reddedilir(self):
        self.rez(d(10), d(15))
        with self.assertRaisesRegex(ValueError, "dolu"):
            self.rez(d(12), d(17))

    def test_3_bitisik_tarih_kabul(self):
        self.rez(d(10), d(15))
        self.assertEqual(self.rez(d(15), d(18)).rez_no, "R0002")

    def test_4_icte_kalan_reddedilir(self):
        self.rez(d(10), d(15))
        with self.assertRaises(ValueError):
            self.rez(d(11), d(13))

    def test_5_kapasite_asimi(self):
        with self.assertRaisesRegex(ValueError, "en fazla 1 kişilik"):
            self.rez(d(10), d(12), oda=101, kisi=2)
        bulunan = [o.oda_no for o in self.otel.uygun_odalari_bul(d(10), d(12), 2)]
        self.assertEqual(bulunan, [201])

    def test_6_iptal_sonrasi_yeniden(self):
        r = self.rez(d(10), d(15))
        self.otel.rezervasyon_iptal(r.rez_no)
        self.assertEqual(self.rez(d(10), d(15)).rez_no, "R0002")
        with self.assertRaisesRegex(ValueError, "zaten iptal"):
            self.otel.rezervasyon_iptal("r0001")

    def test_7_cikis_giristen_once(self):
        with self.assertRaisesRegex(ValueError, "sonra olmalı"):
            self.rez(d(15), d(12))
        with self.assertRaisesRegex(ValueError, "sonra olmalı"):
            self.rez(d(15), d(15))

    def test_8_doluluk_ve_gelir(self):
        self.rez(d(10), d(15))                         # 201: 5 x 1800 = 9000
        iptal = self.rez(d(10), d(11), oda=101, kisi=1)
        self.otel.rezervasyon_iptal(iptal.rez_no)
        self.assertEqual(self.otel.doluluk_orani(d(12)), 50.0)
        self.assertEqual(self.otel.doluluk_orani(d(15)), 0.0)   # çıkış günü boş sayılır
        self.assertEqual(self.otel.toplam_gelir(), 9000)
        self.assertEqual(self.otel.istatistik()["iptal_rezervasyon"], 1)

    def test_8b_donem_doluluk(self):
        self.rez(d(10), d(15))                         # 201: 10-14 geceleri dolu
        iptal = self.rez(d(1), d(3), oda=101, kisi=1)
        self.otel.rezervasyon_iptal(iptal.rez_no)      # iptal sayılmaz
        self.assertEqual(self.otel.donem_raporu(d(10), d(14))["doluluk"], 50.0)  # 5 / (2 x 5)
        self.assertEqual(self.otel.donem_raporu(d(1), d(10))["doluluk"], 5.0)    # taşan: 1 / (2 x 10)
        self.assertEqual(self.otel.donem_raporu(d(15), d(20))["doluluk"], 0.0)   # çıkış günü boş
        with self.assertRaisesRegex(ValueError, "önce olamaz"):
            self.otel.donem_raporu(d(14), d(10))

    def test_musteri_listesi_ve_arama(self):
        r = self.rez(d(10), d(15))
        self.assertEqual(self.otel.musteriler()[0]["telefon"], "05321234567")
        for aranan in ["r0001", "ayşe yılmaz", "YILMAZ", "AYŞE", "0532123", "201"]:     # büyük I -> ı
            self.assertEqual(self.otel.musteriler(aranan)[0]["rez_no"], r.rez_no)
        self.assertEqual(self.otel.musteriler("mehmet"), [])
        self.rez(d(20), d(21))                         # aynı telefon: tek müşteri
        self.assertEqual(self.otel.istatistik()["toplam_musteri"], 1)

    def test_hata_dogru_kutuya_gider(self):
        for hatali, alan in [({"giris": "bozuk"}, "giris"), ({"cikis": d(9)}, "cikis"),
                             ({"kisi": "iki"}, "kisi"), ({"eposta": "x"}, "eposta"),
                             ({"adres": {**ADRES, "il": ""}}, "il"), ({"kart": {**KART, "cvv": "1"}}, "cvv")]:
            bilgiler = {"giris": d(10), "cikis": d(12), **hatali}
            with self.assertRaises(AlanHatasi) as hata:
                self.rez(**bilgiler)
            self.assertEqual(hata.exception.alan, alan)

    def test_15_guncelleme_cakismasi(self):
        self.rez(d(10), d(15))
        r2 = self.rez(d(20), d(22))
        with self.assertRaisesRegex(ValueError, "dolu"):
            self.otel.rezervasyon_guncelle(r2.rez_no, 201, d(14), d(16), 2)
        # Kendi tarihleri içinde kaydırma kendisiyle çakışmaz.
        g = self.otel.rezervasyon_guncelle(r2.rez_no, 201, d(21), d(24), 2)
        self.assertEqual(g.toplam_ucret, 3 * 1800)

    def test_hatali_girdiler(self):
        for args, mesaj in [
            (("32.13.2026", "15.11.2026", 2), "GG.AA.YYYY"),
            ((d(10), d(12), "iki"), "Kişi sayısı"),
            ((d(10), d(12), -1), "Kişi sayısı"),
            ((date(2026, 10, 1), d(12), 1), "Geçmiş"),
            (("31.02.2026", "15.11.2026", 2), "geçerli bir tarih"),     # biçim doğru, gün yok
            ((d(10), d(12), 99), "En büyük odamız 2 kişilik"),
        ]:
            with self.assertRaisesRegex(ValueError, mesaj):
                self.otel.uygun_odalari_bul(*args)
        with self.assertRaisesRegex(ValueError, "Telefon"):
            self.otel.rezervasyon_olustur("A", "B", "123", "a@b.com", ADRES,
                                          201, d(10), d(12), 1, KART)
        with self.assertRaisesRegex(ValueError, "bulunamadı"):
            self.otel.rezervasyon_bul("R0099")

    def test_eposta_ve_adres(self):
        for kotu in ["", "ayse", "ayse@", "ayse@ornek", "a yse@ornek.com"]:
            with self.assertRaisesRegex(ValueError, "E-posta"):
                self.rez(d(10), d(12), eposta=kotu)
        with self.assertRaisesRegex(ValueError, "boş bırakılamaz"):
            self.rez(d(10), d(12), adres={**ADRES, "ilce": " "})
        with self.assertRaisesRegex(ValueError, "Açık adres"):
            self.rez(d(10), d(12), adres={k: v for k, v in ADRES.items() if k != "adres"})
        with self.assertRaisesRegex(ValueError, "Posta kodu"):
            self.rez(d(10), d(12), adres={**ADRES, "posta_kodu": "347"})

    def test_odeme_basarili_kayit(self):
        r = self.rez(d(10), d(12))
        self.assertEqual(r.odeme["kart_turu"], "Visa")
        self.assertEqual(r.odeme["son4"], "1111")
        self.assertTrue(r.odeme["islem_no"].startswith("ISL-"))
        with open(os.path.join(self.klasor, "rezervasyonlar.json"), encoding="utf-8") as f:
            icerik = f.read()
        self.assertNotIn("4111111111111111", icerik)      # kartın tamamı yazılmaz
        self.assertNotIn('"cvv"', icerik)                  # CVV yazılmaz
        self.assertIn("ayse@ornek.com", icerik)

    def test_odeme_basarisizsa_kayit_yok(self):
        with self.assertRaisesRegex(ValueError, "geçersiz"):
            self.rez(d(10), d(12), kart={**KART, "kart_no": "4111111111111112"})
        self.assertEqual(self.otel.rezervasyonlar, [])
        self.assertFalse(os.path.exists(os.path.join(self.klasor, "rezervasyonlar.json")))
        self.assertEqual(self.rez(d(10), d(12)).rez_no, "R0001")   # numara harcanmadı

    def test_eski_kayit_okunur(self):
        eski = {"rez_no": "R0001", "ad": "Ayşe", "soyad": "Yılmaz", "telefon": "05321234567",
                "oda_no": 201, "giris": "2026-11-10", "cikis": "2026-11-15",
                "kisi_sayisi": 2, "toplam_ucret": 9000, "durum": "Aktif"}
        r = Rezervasyon.from_dict(eski)
        self.assertEqual((r.eposta, r.adres, r.odeme), ("", {}, None))
        self.assertEqual(Rezervasyon.from_dict(r.to_dict()).to_dict(), r.to_dict())

    def test_musteri_ekrani(self):
        r = self.rez(d(10), d(13))
        self.assertEqual(self.otel.musteri_rezervasyonlari("0532 123 45 67"), [r])
        self.assertEqual(self.otel.musteri_rezervasyonlari("r0001"), [r])
        with self.assertRaisesRegex(ValueError, "bulunamadı"):
            self.otel.musteri_rezervasyonlari("0532")          # parça telefonla başkası görülemez
        self.assertEqual(self.otel.musteri_bilgisi_kontrol(" Ayşe ", "Yılmaz", "05321234567", "a@b.co")[0], "Ayşe")
        with self.assertRaisesRegex(ValueError, "E-posta"):
            self.otel.musteri_bilgisi_kontrol("Ayşe", "Yılmaz", "05321234567", "")
        self.otel._bugun = d(11)                               # giriş günü geçti
        with self.assertRaisesRegex(ValueError, "Geçmiş"):
            self.otel.rezervasyon_iptal(r.rez_no, musteri=True)
        self.assertEqual(self.otel.durum_metni(r), "Aktif")
        self.otel._bugun = d(13)
        self.assertEqual(self.otel.durum_metni(r), "Tamamlandı")
        sayilar = self.otel.istatistik()
        self.assertEqual((sayilar["aktif_rezervasyon"], sayilar["tamamlanan_rezervasyon"]), (0, 1))
        self.otel.rezervasyon_iptal(r.rez_no)                  # yönetici iptal edebilir
        self.assertEqual(self.otel.durum_metni(r), "İptal")

    def test_donem_raporu(self):
        self.rez(d(10), d(13))                                 # 201: 3 gece, 5400
        self.rez(d(28), d(30), oda=101, kisi=1)                 # 101: 2 gece, 2400; aralıkta 1 gece
        iptal = self.rez(d(14), d(16))
        self.otel.rezervasyon_iptal(iptal.rez_no)
        rapor = self.otel.donem_raporu("01.11.2026", "28.11.2026")
        self.assertEqual((rapor["rezervasyon"], rapor["aktif"], rapor["iptal"]), (3, 2, 1))
        self.assertEqual(rapor["iptal_tutari"], 3600)
        self.assertEqual(rapor["gelir"], 5400 + 1200)          # 101'in sadece dönemdeki 1 gecesi
        self.assertEqual((rapor["dolu_gece"], rapor["oda_gece"]), (4, 2 * 28))
        self.assertAlmostEqual(rapor["doluluk"], 4 / 56 * 100)
        cift = next(t for t in rapor["tipler"] if t["tip"] == "Çift Kişilik")
        self.assertEqual((cift["oda_sayisi"], cift["dolu_gece"], cift["gelir"]), (1, 3, 5400))
        with self.assertRaises(ValueError):
            self.otel.donem_raporu("10.11.2026", "01.11.2026")

    def test_excel_raporu(self):
        r = self.rez(d(10), d(13))
        r.notu = "=1+1"
        iptal = self.rez(d(14), d(16))
        self.otel.rezervasyon_iptal(iptal.rez_no)
        yol = os.path.join(self.klasor, "rapor.xlsx")
        excel_raporu_yaz(self.otel, "01.11.2026", "30.11.2026", yol)
        kitap = load_workbook(yol)
        self.assertEqual(kitap.sheetnames, ["Özet", "Oda Tipleri", "Odalar", "Rezervasyonlar",
                                            "Günlük Doluluk", "Müşteriler"])
        tipler = kitap["Oda Tipleri"]
        self.assertEqual(tipler.cell(tipler.max_row, 6).value, 5400)             # Toplam satırı geliri
        rezler = kitap["Rezervasyonlar"]
        self.assertEqual(rezler["N2"].value, "Visa •••• 1111")
        self.assertEqual(rezler["Q2"].data_type, "s")                            # not formül olmadı
        self.assertEqual(rezler["A3"].font.color.rgb, "00808080")                # iptal gri
        self.assertEqual(kitap["Günlük Doluluk"].max_row, 31)                    # başlık + 30 gün
        musteri = [hucre.value for hucre in kitap["Müşteriler"][2]]
        self.assertEqual(musteri, ["Ayşe Yılmaz", "05321234567", "ayse@ornek.com", 2, 1, 5400])
        with self.assertRaises(ValueError):
            excel_raporu_yaz(self.otel, "10.11.2026", "01.11.2026", yol)

    def test_oda_yonetimi(self):
        self.otel.oda_ekle("106", "Tek Kişilik", "1", "1300", " Klima ")
        self.assertEqual(self.otel.oda_bul(106).ozellikler, "Klima")
        with self.assertRaisesRegex(ValueError, "zaten var"):
            self.otel.oda_ekle(101, "Tek Kişilik", 1, 1200)
        for fiyat in ["-5", "0", "abc", "nan", "inf"]:
            with self.assertRaisesRegex(ValueError, "Fiyat"):
                self.otel.oda_guncelle(101, "Tek Kişilik", 1, fiyat)
        self.rez(d(10), d(12))
        with self.assertRaisesRegex(ValueError, "silinemez"):
            self.otel.oda_sil(201)
        with self.assertRaisesRegex(ValueError, "kapasite"):
            self.otel.oda_guncelle(201, "Çift Kişilik", 1, 1800)
        self.otel.oda_sil(106)

    def test_kalicilik(self):              # senaryo 14: kapat-aç
        self.rez(d(10), d(15))
        yeni = Otel(self.klasor, bugun=BUGUN)
        self.assertEqual(yeni.rezervasyon_bul("R0001").toplam_ucret, 9000)
        self.assertFalse(yeni.oda_uygun_mu(201, d(12), d(13)))
        r = self.otel.rezervasyon_olustur("Can", "Ak", "05321234568", "c@a.com", ADRES, 201, d(20), d(21), 1,
                                          KART, notu=" Geç giriş ")
        self.assertEqual(Otel(self.klasor, bugun=BUGUN).rezervasyon_bul(r.rez_no).notu, "Geç giriş")

    def test_admin(self):
        self.assertTrue(self.otel.admin_dogrula("admin", "admin123"))
        with self.assertRaisesRegex(ValueError, "hatalı"):
            self.otel.admin_dogrula("admin", "yanlis")
        with self.assertRaisesRegex(ValueError, "girin"):
            self.otel.admin_dogrula(" ", "")

    def test_bozuk_dosya(self):
        yol = os.path.join(self.klasor, "rezervasyonlar.json")
        for icerik in ["{bozuk", '{"liste": "değil"}', '[{"rez_no": "R0001"}]']:   # son: eksik alanlı kayıt
            with open(yol, "w", encoding="utf-8") as f:
                f.write(icerik)
            otel = Otel(self.klasor)
            self.assertEqual(otel.rezervasyonlar, [])
            self.assertTrue(any("rezervasyonlar.json" in u for u in otel.uyarilar()))
            otel.kaydet()                              # asıl dosya değişse de yedekte eski veri durur
            with open(yol + ".bozuk", encoding="utf-8") as f:
                self.assertEqual(f.read(), icerik)


class OrnekVeriTesti(unittest.TestCase):
    def test_ornek_veri_kurallari(self):
        import ornek_veri
        bugun = date(2026, 12, 14)
        odalar = ornek_veri.odalari_uret()
        rezler = ornek_veri.rezervasyonlari_uret(odalar, bugun)
        self.assertEqual(len(odalar), 20)
        self.assertTrue(30 <= len(rezler) <= 40)
        self.assertTrue(ornek_veri.cakisma_yok_mu(rezler))
        self.assertEqual(sum(not r.aktif_mi for r in rezler), 5)
        yogun = date(2026, 12, 17)
        self.assertEqual(sum(r.aktif_mi and r.giris <= yogun < r.cikis for r in rezler), 15)
        self.assertTrue(any(r.giris <= bugun < r.cikis for r in rezler))   # bugün dolu oda var
        self.assertTrue(all("@" in r.eposta and r.odeme["islem_no"].startswith("ISL-")
                            for r in rezler))


class OdemeTesti(unittest.TestCase):
    def setUp(self):
        self.odeme = Odeme(bugun=date(2026, 12, 7))

    def test_bin(self):
        self.assertEqual(kart_turu_bul("4111111111111111"), "Visa")
        self.assertEqual(kart_turu_bul("5555555555554444"), "Mastercard")
        self.assertEqual(kart_turu_bul("2223003122003222"), "Mastercard")   # 2-serisi
        self.assertIsNone(kart_turu_bul("378282246310005"))                  # Amex
        self.assertIsNone(kart_turu_bul("6011111111111117"))                 # Discover

    def test_luhn(self):
        for gecerli in ["4111111111111111", "5555555555554444", "2223003122003222"]:
            self.assertTrue(luhn_gecerli(gecerli))
        self.assertFalse(luhn_gecerli("4111111111111112"))
        self.assertFalse(luhn_gecerli("5555555555554443"))

    def test_kart_hatalari(self):
        for kart_no, skt, cvv, mesaj in [
            ("4111", "12/28", "123", "16 rakam"),
            ("4111-1111-1111-111a", "12/28", "123", "16 rakam"),
            ("6011111111111117", "12/28", "123", "Visa ve Mastercard"),
            ("4111111111111112", "12/28", "123", "geçersiz"),
            ("4111111111111111", "11/26", "123", "Son kullanma"),   # geçmiş ay
            ("4111111111111111", "13/28", "123", "Son kullanma"),
            ("4111111111111111", "1228", "123", "Son kullanma"),
            ("4111111111111111", "12/28", "12", "CVV"),
            ("4111111111111111", "12/28", "abc", "CVV"),
        ]:
            with self.assertRaisesRegex(ValueError, mesaj):
                self.odeme.ode("iyzico", kart_no, skt, cvv, 100)

    def test_ode(self):
        sonuc = self.odeme.ode("PayTR", "5555-5555-5555-4444", "12/26", "123", 5400)  # bu ay geçerli
        self.assertEqual(set(sonuc), {"saglayici", "kart_turu", "son4", "islem_no"})
        self.assertEqual((sonuc["kart_turu"], sonuc["son4"]), ("Mastercard", "4444"))
        self.assertRegex(sonuc["islem_no"], r"^ISL-[0-9A-F]{8}$")
        with self.assertRaisesRegex(ValueError, "sağlayıcı"):
            self.odeme.ode("Bilinmeyen", "4111111111111111", "12/28", "123", 100)


if __name__ == "__main__":
    unittest.main()
