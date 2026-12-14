"""Veri sınıfları: Oda ve Rezervasyon.

Bu sınıflar sadece bilgi tutar. Kurallar (çakışma, kapasite, ücret) otel.py'deki
Otel sınıfındadır. JSON'a yazarken to_dict, okurken from_dict kullanılır.
"""
from datetime import date

ODA_TIPLERI = ["Tek Kişilik", "Çift Kişilik", "Aile Odası", "Suit"]
AKTIF = "Aktif"
IPTAL = "İptal"


class AlanHatasi(ValueError):
    """Formdaki belli bir kutuya ait hata. alan: kutunun adı ("telefon", "kart_no" gibi).

    Arayüz bu ada bakıp mesajı doğru kutunun altında gösterir.
    """

    def __init__(self, mesaj, alan=""):
        super().__init__(mesaj)
        self.alan = alan


class Oda:
    def __init__(self, oda_no, tip, kapasite, gecelik_fiyat, ozellikler=""):
        self.oda_no = oda_no
        self.tip = tip
        self.kapasite = kapasite
        self.gecelik_fiyat = gecelik_fiyat
        self.ozellikler = ozellikler    # "Balkon, Klima" gibi serbest metin

    def to_dict(self):
        return {
            "oda_no": self.oda_no,
            "tip": self.tip,
            "kapasite": self.kapasite,
            "gecelik_fiyat": self.gecelik_fiyat,
            "ozellikler": self.ozellikler,
        }

    @classmethod
    def from_dict(cls, veri):
        return cls(veri["oda_no"], veri["tip"], veri["kapasite"], veri["gecelik_fiyat"], veri.get("ozellikler", ""))

    def __repr__(self):
        return f"Oda({self.oda_no}, {self.tip}, {self.kapasite} kişi, {self.gecelik_fiyat} TL)"


class Rezervasyon:
    def __init__(self, rez_no, ad, soyad, telefon, oda_no, giris, cikis,
                 kisi_sayisi, toplam_ucret, durum=AKTIF, eposta="", adres=None, odeme=None, notu=""):
        self.rez_no = rez_no
        self.ad = ad
        self.soyad = soyad
        self.telefon = telefon
        self.oda_no = oda_no
        self.giris = giris          # datetime.date
        self.cikis = cikis          # datetime.date (bu gün konaklamaya dahil değil)
        self.kisi_sayisi = kisi_sayisi
        self.toplam_ucret = toplam_ucret
        self.durum = durum
        self.eposta = eposta
        self.adres = adres or {}    # {"adres", "il", "ilce", "posta_kodu", "ulke"}
        self.odeme = odeme          # {"saglayici", "kart_turu", "son4", "islem_no"}; eski kayıtlarda None
        self.notu = notu            # müşterinin isteğe bağlı notu

    @property
    def gece_sayisi(self):
        return (self.cikis - self.giris).days

    @property
    def aktif_mi(self):
        return self.durum == AKTIF

    def to_dict(self):
        return {
            "rez_no": self.rez_no,
            "ad": self.ad,
            "soyad": self.soyad,
            "telefon": self.telefon,
            "oda_no": self.oda_no,
            "giris": self.giris.isoformat(),   # JSON'da "YYYY-AA-GG" metni
            "cikis": self.cikis.isoformat(),
            "kisi_sayisi": self.kisi_sayisi,
            "toplam_ucret": self.toplam_ucret,
            "durum": self.durum,
            "eposta": self.eposta,
            "adres": self.adres,
            "odeme": self.odeme,
            "not": self.notu,
        }

    @classmethod
    def from_dict(cls, veri):
        return cls(veri["rez_no"], veri["ad"], veri["soyad"], veri["telefon"], veri["oda_no"],
                   date.fromisoformat(veri["giris"]), date.fromisoformat(veri["cikis"]),
                   veri["kisi_sayisi"], veri["toplam_ucret"], veri.get("durum", AKTIF),
                   # .get: bu alanlar olmayan eski JSON kayıtları da okunabilsin
                   veri.get("eposta", ""), veri.get("adres"), veri.get("odeme"), veri.get("not", ""))

    def __repr__(self):
        return (f"Rezervasyon({self.rez_no}, oda {self.oda_no}, "
                f"{self.giris} - {self.cikis}, {self.durum})")
