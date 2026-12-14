"""Otel: tüm iş kuralları burada.

Arayüz hiçbir kontrolü kendisi yapmaz; Otel'in metotlarını çağırır.
Bir kural bozulursa açıklayıcı mesajlı ValueError fırlatılır, arayüz bu mesajı
ekranda kırmızı gösterir. Hata bir form kutusuna aitse AlanHatasi kullanılır.
"""
import math
import os
import re
from collections import Counter
from datetime import date, datetime, timedelta

from .depo import JsonDepo
from .modeller import AKTIF, IPTAL, ODA_TIPLERI, AlanHatasi, Oda, Rezervasyon
from .odeme import Odeme

TARIH_BICIMI = "%d.%m.%Y"   # arayüzde GG.AA.YYYY
EPOSTA_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")   # ad@alan.uzanti
ADRES_ALANLARI = {"adres": "Açık adres", "il": "İl", "ilce": "İlçe", "posta_kodu": "Posta kodu", "ulke": "Ülke"}
SILINMIS_ODA = "Silinmiş oda"
TAMAMLANDI = "Tamamlandı"     # dosyada saklanmaz; çıkış günü geçmiş aktif kayıt ekranda böyle görünür


# ---------------------------------------------------------------- yardımcılar

def tarihler_cakisiyor_mu(giris1, cikis1, giris2, cikis2):
    """Konaklama [giriş, çıkış) aralığıdır: giriş gecesi dahil, çıkış günü hariç.

    İki aralık ancak her biri diğeri bitmeden başlıyorsa çakışır.
    10-15 dolu iken 12-17 -> 12 < 15 ve 10 < 17 -> çakışır.
    10-15 dolu iken 15-18 -> 15 < 15 yanlış      -> çakışmaz (çıkış günü giriş yapılabilir).
    """
    return giris1 < cikis2 and giris2 < cikis1


def tarih_coz(deger, baslik="Tarih", alan=""):
    """'GG.AA.YYYY' metnini (veya hazır date'i) datetime.date'e çevirir.

    baslik: hata mesajında geçen ad. alan: hatanın gösterileceği form kutusu.
    """
    if isinstance(deger, date):
        return deger
    try:
        return datetime.strptime(str(deger).strip(), TARIH_BICIMI).date()
    except ValueError:
        # Hem "abc" gibi yanlış biçim hem de 31.02 gibi olmayan gün buraya düşer.
        raise AlanHatasi(f"{baslik} geçerli bir tarih olmalı (GG.AA.YYYY).", alan) from None


def donem_coz(baslangic, bitis):
    """Rapor dönemini çözer: (ilk gün, son günün ertesi günü). Başlangıç ve bitiş günü dahildir."""
    ilk_gun = tarih_coz(baslangic, "Başlangıç tarihi")
    son_gun = tarih_coz(bitis, "Bitiş tarihi")
    if son_gun < ilk_gun:
        raise ValueError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
    return ilk_gun, son_gun + timedelta(days=1)


def kesisen_gece(giris, cikis, donem_basi, donem_sonu):
    """Konaklamanın dönem içinde kalan gece sayısı (dönem sonu hariç). Kesişmiyorsa 0."""
    ilk_gece = max(giris, donem_basi)
    son = min(cikis, donem_sonu)
    if son <= ilk_gece:
        return 0
    return (son - ilk_gece).days


def kucuk_harf(metin):
    """Türkçe küçük harf: Python'da "I".lower() "i" verir, "ı" olması gerekir."""
    return str(metin).replace("I", "ı").replace("İ", "i").lower()


def gelir_payi(rez, donem_basi, donem_sonu):
    """Rezervasyon ücretinin döneme düşen kısmı: gecelik ücret x dönem içindeki gece."""
    gece = kesisen_gece(rez.giris, rez.cikis, donem_basi, donem_sonu)
    return rez.toplam_ucret / rez.gece_sayisi * gece


def bol(pay, payda):
    """Bölme; payda 0 ise (oda yok, rezervasyon yok) hata yerine 0 döner."""
    if payda == 0:
        return 0
    return pay / payda


def gece_sayisi_hesapla(giris, cikis):
    gece = (cikis - giris).days
    if gece < 1:
        raise AlanHatasi("Çıkış tarihi giriş tarihinden sonra olmalı.", "cikis")
    return gece


def ucret_hesapla(gecelik_fiyat, giris, cikis):
    return gece_sayisi_hesapla(giris, cikis) * gecelik_fiyat


def pozitif_tam_sayi(deger, baslik, alan=""):
    try:
        sayi = int(str(deger).strip())
    except ValueError:
        sayi = 0        # sayı değilse aşağıdaki kontrolde hata verir
    if sayi <= 0:
        raise AlanHatasi(f"{baslik} pozitif bir tam sayı olmalı.", alan)
    return sayi


def pozitif_sayi(deger, baslik):
    try:
        sayi = float(str(deger).strip().replace(",", "."))
    except ValueError:
        sayi = 0
    # float() "nan" ve "inf" metinlerini de kabul eder; isfinite bunları eler.
    if not math.isfinite(sayi) or sayi <= 0:
        raise ValueError(f"{baslik} pozitif bir sayı olmalı.")
    if sayi == int(sayi):
        return int(sayi)        # 1200.0 yerine 1200 saklansın
    return sayi


# ---------------------------------------------------------------- Otel sınıfı

class Otel:
    def __init__(self, veri_klasoru, bugun=None):
        # bugun: denerken sabit bir gün vermek için; normalde date.today()
        self._bugun = bugun
        self.odeme = Odeme(bugun)
        self.oda_deposu = JsonDepo(os.path.join(veri_klasoru, "odalar.json"), [])
        self.rez_deposu = JsonDepo(os.path.join(veri_klasoru, "rezervasyonlar.json"), [])
        self.admin_deposu = JsonDepo(os.path.join(veri_klasoru, "admin.json"), {})

        self.odalar = self._kayitlari_yukle(self.oda_deposu, Oda)
        self.rezervasyonlar = self._kayitlari_yukle(self.rez_deposu, Rezervasyon)
        self.admin = self.admin_deposu.yukle()

    @staticmethod
    def _kayitlari_yukle(depo, sinif):
        """JSON'daki sözlükleri Oda/Rezervasyon nesnelerine çevirir; eksik alanlı kayıtları atlar."""
        kayitlar = []
        okunamayan = 0
        for sozluk in depo.yukle():
            try:
                kayitlar.append(sinif.from_dict(sozluk))
            except (KeyError, TypeError, ValueError):
                okunamayan += 1
        if okunamayan > 0:
            depo.bozuk_bildir(f"içinde {okunamayan} kayıt okunamadı")
        return kayitlar

    @property
    def bugun(self):
        return self._bugun or date.today()

    def uyarilar(self):
        """Yükleme sırasında oluşan uyarılar (eksik/bozuk dosya)."""
        depolar = [self.oda_deposu, self.rez_deposu, self.admin_deposu]
        return [depo.uyari for depo in depolar if depo.uyari]

    def kaydet(self):
        self.oda_deposu.kaydet([oda.to_dict() for oda in self.odalar])
        self.rez_deposu.kaydet([rez.to_dict() for rez in self.rezervasyonlar])

    # ------------------------------------------------------------ arama

    def oda_bul(self, oda_no):
        oda_no = pozitif_tam_sayi(oda_no, "Oda numarası")
        for oda in self.odalar:
            if oda.oda_no == oda_no:
                return oda
        raise ValueError(f"{oda_no} numaralı oda bulunamadı.")

    def rezervasyon_bul(self, rez_no):
        rez_no = str(rez_no).strip().upper()
        for rez in self.rezervasyonlar:
            if rez.rez_no == rez_no:
                return rez
        raise ValueError(f"{rez_no} numaralı rezervasyon bulunamadı.")

    def rezervasyon_ara(self, metin):
        """Yönetici arama kutusu: rez no, ad soyad ve telefonun içinde; oda no'da tam eşleşme arar.

        Kutu boşsa bütün rezervasyonlar döner (boş metin her metnin içinde geçer).
        """
        metin = kucuk_harf(str(metin).strip())
        bulunanlar = []
        for rez in self.rezervasyonlar:
            ad_soyad = kucuk_harf(f"{rez.ad} {rez.soyad}")
            if (metin in rez.rez_no.lower() or metin in ad_soyad
                    or metin in rez.telefon or metin == str(rez.oda_no)):
                bulunanlar.append(rez)
        return bulunanlar

    def oda_tipi_bul(self, oda_no):
        for oda in self.odalar:
            if oda.oda_no == oda_no:
                return oda.tip
        return SILINMIS_ODA

    # ------------------------------------------------------------ uygunluk

    def oda_uygun_mu(self, oda_no, giris, cikis, haric_rez_no=None):
        """Odada bu tarihlerle çakışan AKTİF rezervasyon yoksa True.

        İptal edilenler atlanır, böylece iptal edilen oda kendiliğinden boşa çıkar.
        haric_rez_no: güncellenen rezervasyonun kendisiyle çakışmasını engeller.
        """
        for rez in self.rezervasyonlar:
            if (rez.oda_no == oda_no and rez.aktif_mi
                    and rez.rez_no != haric_rez_no
                    and tarihler_cakisiyor_mu(giris, cikis, rez.giris, rez.cikis)):
                return False
        return True

    def uygun_odalari_bul(self, giris, cikis, kisi):
        giris, cikis, kisi = self._tarih_ve_kisi_kontrol(giris, cikis, kisi)
        en_buyuk = max((oda.kapasite for oda in self.odalar), default=0)
        if kisi > en_buyuk:
            raise AlanHatasi(f"En büyük odamız {en_buyuk} kişilik.", "kisi")
        return [oda for oda in self.odalar
                if oda.kapasite >= kisi and self.oda_uygun_mu(oda.oda_no, giris, cikis)]

    def _tarih_ve_kisi_kontrol(self, giris, cikis, kisi, gecmis_serbest=False):
        giris = tarih_coz(giris, "Giriş tarihi", "giris")
        cikis = tarih_coz(cikis, "Çıkış tarihi", "cikis")
        gece_sayisi_hesapla(giris, cikis)          # çıkış > giriş değilse hata
        if not gecmis_serbest and giris < self.bugun:
            raise AlanHatasi("Geçmiş bir tarihe rezervasyon yapılamaz.", "giris")
        kisi = pozitif_tam_sayi(kisi, "Kişi sayısı", "kisi")
        return giris, cikis, kisi

    # ------------------------------------------------------------ rezervasyon işlemleri

    def yeni_rez_no(self):
        # En büyük numaranın bir fazlası; kayıtlar silinmediği için numara tekrar kullanılmaz.
        en_buyuk = max((int(rez.rez_no[1:]) for rez in self.rezervasyonlar), default=0)
        return f"R{en_buyuk + 1:04d}"

    def rezervasyon_olustur(self, ad, soyad, telefon, eposta, adres, oda_no, giris, cikis,
                            kisi, kart, notu=""):
        """adres: {"adres", "il", "ilce", "posta_kodu", "ulke"}  ("adres" = açık adres satırı)
        kart:  {"saglayici", "kart_no", "skt", "cvv"} — sadece ödeme için kullanılır, kaydedilmez.
        """
        ad, soyad, telefon = self._musteri_kontrol(ad, soyad, telefon)
        eposta = self._eposta_kontrol(eposta)
        adres = self._adres_kontrol(adres)
        giris, cikis, kisi = self._tarih_ve_kisi_kontrol(giris, cikis, kisi)
        oda = self.oda_bul(oda_no)
        # Arama ile kayıt arasında veri değişmiş olabilir: kayıt anında yeniden kontrol.
        self._oda_kontrol(oda, giris, cikis, kisi)
        ucret = ucret_hesapla(oda.gecelik_fiyat, giris, cikis)

        # Ödeme en sonda: önceki kontroller geçmeden karttan para çekilmez.
        # Ödeme başarısızsa ValueError fırlar ve rezervasyon kaydedilmez.
        odeme = self.odeme.ode(kart.get("saglayici"), kart.get("kart_no", ""),
                               kart.get("skt", ""), kart.get("cvv", ""), ucret)

        rez = Rezervasyon(self.yeni_rez_no(), ad, soyad, telefon, oda.oda_no,
                          giris, cikis, kisi, ucret, eposta=eposta, adres=adres, odeme=odeme,
                          notu=str(notu).strip())
        self.rezervasyonlar.append(rez)
        self.kaydet()
        return rez

    def rezervasyon_iptal(self, rez_no, musteri=False):
        """musteri=True: müşteri ekranından; giriş günü geçmiş rezervasyonu iptal edemez (yönetici edebilir)."""
        rez = self.rezervasyon_bul(rez_no)
        if not rez.aktif_mi:
            raise ValueError(f"{rez.rez_no} zaten iptal edilmiş.")
        if musteri and rez.giris < self.bugun:
            raise ValueError("Geçmiş tarihli rezervasyonlar iptal edilemez.")
        rez.durum = IPTAL       # kayıt silinmez, istatistik için kalır
        self.kaydet()
        return rez

    def rezervasyon_guncelle(self, rez_no, oda_no, giris, cikis, kisi):
        """Yönetici için: tarih/oda/kişi değişince çakışma yeniden kontrol edilir, ücret yeniden hesaplanır."""
        rez = self.rezervasyon_bul(rez_no)
        if not rez.aktif_mi:
            raise ValueError("İptal edilmiş rezervasyon güncellenemez.")
        giris, cikis, kisi = self._tarih_ve_kisi_kontrol(giris, cikis, kisi, gecmis_serbest=True)
        oda = self.oda_bul(oda_no)
        self._oda_kontrol(oda, giris, cikis, kisi, haric_rez_no=rez.rez_no)

        rez.oda_no = oda.oda_no
        rez.giris = giris
        rez.cikis = cikis
        rez.kisi_sayisi = kisi
        rez.toplam_ucret = ucret_hesapla(oda.gecelik_fiyat, giris, cikis)
        self.kaydet()
        return rez

    def _oda_kontrol(self, oda, giris, cikis, kisi, haric_rez_no=None):
        if kisi > oda.kapasite:
            raise ValueError(f"Bu oda en fazla {oda.kapasite} kişilik.")
        if not self.oda_uygun_mu(oda.oda_no, giris, cikis, haric_rez_no):
            raise ValueError("Oda bu tarihlerde dolu.")

    @staticmethod
    def _musteri_kontrol(ad, soyad, telefon):
        ad = str(ad).strip()
        soyad = str(soyad).strip()
        telefon = str(telefon).strip()
        if not ad:
            raise AlanHatasi("Ad ve soyad boş bırakılamaz.", "ad")
        if not soyad:
            raise AlanHatasi("Ad ve soyad boş bırakılamaz.", "soyad")
        if not telefon.isdigit() or len(telefon) not in (10, 11):
            raise AlanHatasi("Telefon 10–11 rakam olmalı.", "telefon")
        return ad, soyad, telefon

    @staticmethod
    def _eposta_kontrol(eposta):
        eposta = str(eposta).strip()
        if not EPOSTA_DESENI.match(eposta):
            raise AlanHatasi("E-posta adresi geçersiz (örnek: ad@ornek.com).", "eposta")
        return eposta

    @staticmethod
    def _adres_kontrol(adres):
        temiz = {}
        for alan, baslik in ADRES_ALANLARI.items():
            temiz[alan] = str(adres.get(alan, "")).strip()
            if not temiz[alan]:
                raise AlanHatasi(f"{baslik} boş bırakılamaz.", alan)
        posta_kodu = temiz["posta_kodu"]
        if temiz["ulke"] == "Türkiye" and (not posta_kodu.isdigit() or len(posta_kodu) != 5):
            raise AlanHatasi("Posta kodu 5 rakam olmalı.", "posta_kodu")
        return temiz

    def musteri_bilgisi_kontrol(self, ad, soyad, telefon, eposta):
        """Sihirbazın 3. adımı: ödemeye geçmeden kişisel bilgileri doğrular."""
        ad, soyad, telefon = self._musteri_kontrol(ad, soyad, telefon)
        eposta = self._eposta_kontrol(eposta)
        return ad, soyad, telefon, eposta

    def musteri_rezervasyonlari(self, anahtar):
        """Müşterinin Rezervasyonlarım ekranı: rezervasyon no veya telefonun TAMAMI ile arar,
        böylece müşteri başkasının kaydını parça arama ile göremez."""
        anahtar = str(anahtar).replace(" ", "").strip()
        if not anahtar:
            raise ValueError("Telefon veya rezervasyon numarası girin.")
        if anahtar.upper().startswith("R"):
            return [self.rezervasyon_bul(anahtar)]
        sonuc = [rez for rez in self.rezervasyonlar if rez.telefon == anahtar]
        if not sonuc:
            raise ValueError("Bu telefonla kayıtlı rezervasyon bulunamadı.")
        return sorted(sonuc, key=lambda rez: rez.giris, reverse=True)

    def durum_metni(self, rez):
        """Ekranda gösterilecek durum: İptal / Tamamlandı (çıkış günü geçti) / Aktif."""
        if not rez.aktif_mi:
            return IPTAL
        if rez.cikis <= self.bugun:
            return TAMAMLANDI
        return AKTIF

    # ------------------------------------------------------------ oda yönetimi (yönetici)

    def _oda_alanlari(self, tip, kapasite, fiyat):
        if tip not in ODA_TIPLERI:
            raise ValueError("Geçerli bir oda tipi seçin.")
        return tip, pozitif_tam_sayi(kapasite, "Kapasite"), pozitif_sayi(fiyat, "Fiyat")

    def oda_ekle(self, oda_no, tip, kapasite, fiyat, ozellikler=""):
        oda_no = pozitif_tam_sayi(oda_no, "Oda numarası")
        if any(oda.oda_no == oda_no for oda in self.odalar):
            raise ValueError(f"{oda_no} numaralı oda zaten var.")
        tip, kapasite, fiyat = self._oda_alanlari(tip, kapasite, fiyat)
        oda = Oda(oda_no, tip, kapasite, fiyat, str(ozellikler).strip())
        self.odalar.append(oda)
        self.odalar.sort(key=lambda oda: oda.oda_no)
        self.kaydet()
        return oda

    def oda_guncelle(self, oda_no, tip, kapasite, fiyat, ozellikler=""):
        # Fiyat değişikliği mevcut rezervasyonların ücretini değiştirmez (alındığı fiyattan kalır).
        oda = self.oda_bul(oda_no)
        tip, kapasite, fiyat = self._oda_alanlari(tip, kapasite, fiyat)
        en_kalabalik = 0
        for rez in self.aktif_rezervasyonlar():
            if rez.oda_no == oda.oda_no and rez.kisi_sayisi > en_kalabalik:
                en_kalabalik = rez.kisi_sayisi
        if kapasite < en_kalabalik:
            raise ValueError(f"Bu odada {en_kalabalik} kişilik aktif rezervasyon var, "
                             f"kapasite bundan az olamaz.")
        oda.tip = tip
        oda.kapasite = kapasite
        oda.gecelik_fiyat = fiyat
        oda.ozellikler = str(ozellikler).strip()
        self.kaydet()
        return oda

    def oda_sil(self, oda_no):
        oda = self.oda_bul(oda_no)
        if any(rez.oda_no == oda.oda_no for rez in self.aktif_rezervasyonlar()):
            raise ValueError("Bu odada aktif rezervasyon var, silinemez.")
        self.odalar.remove(oda)
        self.kaydet()

    # ------------------------------------------------------------ istatistik

    def aktif_rezervasyonlar(self):
        return [rez for rez in self.rezervasyonlar if rez.aktif_mi]

    def dolu_odalar(self, tarih=None):
        """{oda_no: rezervasyon} — o gece kalınan odalar (giris <= tarih < cikis)."""
        tarih = tarih_coz(tarih) if tarih else self.bugun
        return {rez.oda_no: rez for rez in self.aktif_rezervasyonlar()
                if rez.giris <= tarih < rez.cikis}

    def doluluk_orani(self, tarih=None):
        return bol(len(self.dolu_odalar(tarih)), len(self.odalar)) * 100

    def donemdeki_rezervasyonlar(self, donem_basi, donem_sonu):
        """Dönemle en az bir gecesi kesişen rezervasyonlar (iptaller dahil)."""
        return [rez for rez in self.rezervasyonlar
                if kesisen_gece(rez.giris, rez.cikis, donem_basi, donem_sonu) > 0]

    def donem_raporu(self, baslangic, bitis):
        """Raporlar sekmesi: dönemin özeti ve oda tipine göre tablo.

        Doluluk: dolu oda-gece / (oda sayısı x gece sayısı) x 100. Döneme taşan
        rezervasyonun sadece içeride kalan geceleri sayılır.
        Gelir: aynı şekilde sadece dönem içindeki gecelerin ücreti (gecelik ücret x gece).
        """
        donem_basi, donem_sonu = donem_coz(baslangic, bitis)
        donemdeki = self.donemdeki_rezervasyonlar(donem_basi, donem_sonu)
        aktif = [rez for rez in donemdeki if rez.aktif_mi]
        iptal = [rez for rez in donemdeki if not rez.aktif_mi]

        rapor = self._doluluk_ve_gelir(aktif, len(self.odalar), donem_basi, donem_sonu)
        rapor["rezervasyon"] = len(donemdeki)
        rapor["aktif"] = len(aktif)
        rapor["iptal"] = len(iptal)
        rapor["iptal_tutari"] = sum(rez.toplam_ucret for rez in iptal)
        rapor["tipler"] = self._tip_tablosu(aktif, donem_basi, donem_sonu)
        return rapor

    def _tip_tablosu(self, aktif, donem_basi, donem_sonu):
        """Her oda tipi için bir satır. Odası sonradan silinen kayıtlar "Silinmiş oda" satırına girer."""
        tipler = list(ODA_TIPLERI)
        for rez in aktif:
            if self.oda_tipi_bul(rez.oda_no) not in tipler:
                tipler.append(self.oda_tipi_bul(rez.oda_no))

        tablo = []
        for tip in tipler:
            tipin_odalari = [oda for oda in self.odalar if oda.tip == tip]
            tipin_rezleri = [rez for rez in aktif if self.oda_tipi_bul(rez.oda_no) == tip]
            satir = self._doluluk_ve_gelir(tipin_rezleri, len(tipin_odalari), donem_basi, donem_sonu)
            satir["tip"] = tip
            satir["oda_sayisi"] = len(tipin_odalari)
            satir["rezervasyon"] = len(tipin_rezleri)
            tablo.append(satir)
        return tablo

    @staticmethod
    def _doluluk_ve_gelir(rezervasyonlar, oda_sayisi, donem_basi, donem_sonu):
        dolu_gece = 0
        gelir = 0
        for rez in rezervasyonlar:
            dolu_gece += kesisen_gece(rez.giris, rez.cikis, donem_basi, donem_sonu)
            gelir += gelir_payi(rez, donem_basi, donem_sonu)
        oda_gece = oda_sayisi * (donem_sonu - donem_basi).days
        return {
            "dolu_gece": dolu_gece,
            "oda_gece": oda_gece,
            "doluluk": bol(dolu_gece, oda_gece) * 100,
            "gelir": gelir,
        }

    def toplam_gelir(self):
        return sum(rez.toplam_ucret for rez in self.aktif_rezervasyonlar())

    def musteriler(self, aranan=""):
        """Yönetici müşteri listesi. Ayrı müşteri dosyası yok: müşteriler rezervasyonlardan türetilir."""
        liste = []
        for rez in self.rezervasyon_ara(aranan):
            liste.append({"ad": rez.ad, "soyad": rez.soyad, "telefon": rez.telefon, "eposta": rez.eposta,
                          "rez_no": rez.rez_no, "oda_no": rez.oda_no, "giris": rez.giris, "cikis": rez.cikis})
        return liste

    def toplam_musteri(self):
        """Aynı telefon = aynı müşteri. Küme (set) tekrar edenleri bir kez tutar."""
        telefonlar = {rez.telefon for rez in self.rezervasyonlar}
        return len(telefonlar)

    def istatistik(self):
        """Yönetici panelindeki özet: tüm zamanların sayıları (iptaller gelire girmez).

        Durumlar ekrandaki gibi sayılır: Aktif, Tamamlandı (çıkış günü geçmiş), İptal.
        """
        durumlar = Counter(self.durum_metni(rez) for rez in self.rezervasyonlar)
        return {
            "toplam_rezervasyon": len(self.rezervasyonlar),
            "aktif_rezervasyon": durumlar[AKTIF],
            "tamamlanan_rezervasyon": durumlar[TAMAMLANDI],
            "iptal_rezervasyon": durumlar[IPTAL],
            "toplam_gelir": self.toplam_gelir(),
            "toplam_musteri": self.toplam_musteri(),
        }

    # ------------------------------------------------------------ yönetici girişi

    def admin_dogrula(self, kullanici_adi, sifre):
        if not kullanici_adi.strip() or not sifre:
            raise ValueError("Kullanıcı adı ve şifre girin.")
        if (kullanici_adi.strip() != self.admin.get("kullanici_adi")
                or sifre != self.admin.get("sifre")):
            raise ValueError("Kullanıcı adı veya şifre hatalı.")
        return True
