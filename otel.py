"""Otel: tüm iş kuralları burada.

Arayüz hiçbir kontrolü kendisi yapmaz; Otel'in metotlarını çağırır.
Bir kural bozulursa açıklayıcı mesajlı ValueError fırlatılır, arayüz bu mesajı
messagebox.showerror ile gösterir.
"""
import os
import re
from datetime import date, datetime, timedelta

from depo import JsonDepo
from modeller import AKTIF, IPTAL, ODA_TIPLERI, Oda, Rezervasyon
from odeme import Odeme

TARIH_BICIMI = "%d.%m.%Y"   # arayüzde GG.AA.YYYY
EPOSTA_DESENI = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")   # ad@alan.uzanti


# ---------------------------------------------------------------- yardımcılar

def tarihler_cakisiyor_mu(giris1, cikis1, giris2, cikis2):
    """Konaklama [giriş, çıkış) aralığıdır: giriş gecesi dahil, çıkış günü hariç.

    İki aralık ancak her biri diğeri bitmeden başlıyorsa çakışır.
    10-15 dolu iken 12-17 -> 12 < 15 ve 10 < 17 -> çakışır.
    10-15 dolu iken 15-18 -> 15 < 15 yanlış      -> çakışmaz (çıkış günü giriş yapılabilir).
    """
    return giris1 < cikis2 and giris2 < cikis1


def tarih_coz(deger, alan="Tarih"):
    """'GG.AA.YYYY' metnini (veya hazır date'i) datetime.date'e çevirir."""
    if isinstance(deger, date):
        return deger
    try:
        return datetime.strptime(str(deger).strip(), TARIH_BICIMI).date()
    except ValueError:
        raise ValueError(f"{alan} GG.AA.YYYY biçiminde olmalı.") from None


def gece_sayisi_hesapla(giris, cikis):
    gece = (cikis - giris).days
    if gece < 1:
        raise ValueError("Çıkış tarihi giriş tarihinden sonra olmalı.")
    return gece


def ucret_hesapla(gecelik_fiyat, giris, cikis):
    return gece_sayisi_hesapla(giris, cikis) * gecelik_fiyat


def pozitif_tam_sayi(deger, alan):
    try:
        sayi = int(str(deger).strip())
    except ValueError:
        raise ValueError(f"{alan} pozitif bir tam sayı olmalı.") from None
    if sayi <= 0:
        raise ValueError(f"{alan} pozitif bir tam sayı olmalı.")
    return sayi


def pozitif_sayi(deger, alan):
    try:
        sayi = float(str(deger).strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{alan} pozitif bir sayı olmalı.") from None
    if sayi <= 0:
        raise ValueError(f"{alan} pozitif bir sayı olmalı.")
    return int(sayi) if sayi.is_integer() else sayi


# ---------------------------------------------------------------- Otel sınıfı

class Otel:
    def __init__(self, veri_klasoru, bugun=None):
        # bugun: testlerde sabit bir gün vermek için; normalde date.today()
        self._bugun = bugun
        self.odeme = Odeme(bugun)
        self.oda_deposu = JsonDepo(os.path.join(veri_klasoru, "odalar.json"), [])
        self.rez_deposu = JsonDepo(os.path.join(veri_klasoru, "rezervasyonlar.json"), [])
        self.admin_deposu = JsonDepo(os.path.join(veri_klasoru, "admin.json"), {})

        self.odalar = [Oda.from_dict(d) for d in self.oda_deposu.yukle()]
        self.rezervasyonlar = [Rezervasyon.from_dict(d) for d in self.rez_deposu.yukle()]
        self.admin = self.admin_deposu.yukle()

    @property
    def bugun(self):
        return self._bugun or date.today()

    def uyarilar(self):
        """Yükleme sırasında oluşan uyarılar (eksik/bozuk dosya)."""
        depolar = [self.oda_deposu, self.rez_deposu, self.admin_deposu]
        return [d.uyari for d in depolar if d.uyari]

    def kaydet(self):
        self.oda_deposu.kaydet([o.to_dict() for o in self.odalar])
        self.rez_deposu.kaydet([r.to_dict() for r in self.rezervasyonlar])

    # ------------------------------------------------------------ arama

    def oda_bul(self, oda_no):
        oda_no = pozitif_tam_sayi(oda_no, "Oda numarası")
        for o in self.odalar:
            if o.oda_no == oda_no:
                return o
        raise ValueError(f"{oda_no} numaralı oda bulunamadı.")

    def rezervasyon_bul(self, rez_no):
        rez_no = str(rez_no).strip().upper()
        for r in self.rezervasyonlar:
            if r.rez_no == rez_no:
                return r
        raise ValueError(f"{rez_no} numaralı rezervasyon bulunamadı.")

    def rezervasyon_ara(self, metin):
        """Yönetici arama kutusu: rez no, ad, soyad, telefon veya oda no içinde geçenler."""
        metin = str(metin).strip().lower()
        if not metin:
            return list(self.rezervasyonlar)
        return [r for r in self.rezervasyonlar
                if metin in r.rez_no.lower() or metin in r.ad.lower()
                or metin in r.soyad.lower() or metin in r.telefon
                or metin == str(r.oda_no)]

    # ------------------------------------------------------------ uygunluk

    def oda_uygun_mu(self, oda_no, giris, cikis, haric_rez_no=None):
        """Odada bu tarihlerle çakışan AKTİF rezervasyon yoksa True.

        İptal edilenler atlanır, böylece iptal edilen oda kendiliğinden boşa çıkar.
        haric_rez_no: güncellenen rezervasyonun kendisiyle çakışmasını engeller.
        """
        for r in self.rezervasyonlar:
            if (r.oda_no == oda_no and r.aktif_mi
                    and r.rez_no != haric_rez_no
                    and tarihler_cakisiyor_mu(giris, cikis, r.giris, r.cikis)):
                return False
        return True

    def uygun_odalari_bul(self, giris, cikis, kisi):
        giris, cikis, kisi = self._tarih_ve_kisi_kontrol(giris, cikis, kisi)
        return [o for o in self.odalar
                if o.kapasite >= kisi and self.oda_uygun_mu(o.oda_no, giris, cikis)]

    def _tarih_ve_kisi_kontrol(self, giris, cikis, kisi, gecmis_serbest=False):
        giris = tarih_coz(giris, "Giriş tarihi")
        cikis = tarih_coz(cikis, "Çıkış tarihi")
        gece_sayisi_hesapla(giris, cikis)          # çıkış > giriş değilse hata
        if not gecmis_serbest and giris < self.bugun:
            raise ValueError("Geçmiş bir tarihe rezervasyon yapılamaz.")
        kisi = pozitif_tam_sayi(kisi, "Kişi sayısı")
        return giris, cikis, kisi

    # ------------------------------------------------------------ rezervasyon işlemleri

    def yeni_rez_no(self):
        # En büyük numaranın bir fazlası; kayıtlar silinmediği için numara tekrar kullanılmaz.
        en_buyuk = max((int(r.rez_no[1:]) for r in self.rezervasyonlar), default=0)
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

        rez.oda_no, rez.giris, rez.cikis, rez.kisi_sayisi = oda.oda_no, giris, cikis, kisi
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
        ad, soyad, telefon = str(ad).strip(), str(soyad).strip(), str(telefon).strip()
        if not ad or not soyad:
            raise ValueError("Ad ve soyad boş bırakılamaz.")
        if not telefon.isdigit() or not 10 <= len(telefon) <= 11:
            raise ValueError("Telefon 10–11 rakam olmalı.")
        return ad, soyad, telefon

    @staticmethod
    def _eposta_kontrol(eposta):
        eposta = str(eposta).strip()
        if not EPOSTA_DESENI.match(eposta):
            raise ValueError("E-posta adresi geçersiz (örnek: ad@ornek.com).")
        return eposta

    @staticmethod
    def _adres_kontrol(adres):
        adres = {k: str(adres.get(k, "")).strip() for k in ("adres", "il", "ilce", "posta_kodu", "ulke")}
        if not all(adres.values()):
            raise ValueError("Açık adres, il, ilçe, posta kodu ve ülke boş bırakılamaz.")
        if adres["ulke"] == "Türkiye" and not (adres["posta_kodu"].isdigit()
                                               and len(adres["posta_kodu"]) == 5):
            raise ValueError("Posta kodu 5 rakam olmalı.")
        return adres

    def musteri_bilgisi_kontrol(self, ad, soyad, telefon, eposta):
        """Sihirbazın 3. adımı: ödemeye geçmeden kişisel bilgileri doğrular."""
        return (*self._musteri_kontrol(ad, soyad, telefon), self._eposta_kontrol(eposta))

    def musteri_rezervasyonlari(self, anahtar):
        """Müşterinin Rezervasyonlarım ekranı: rezervasyon no veya telefonun TAMAMI ile arar,
        böylece müşteri başkasının kaydını parça arama ile göremez."""
        anahtar = str(anahtar).replace(" ", "").strip()
        if not anahtar:
            raise ValueError("Telefon veya rezervasyon numarası girin.")
        if anahtar.upper().startswith("R"):
            return [self.rezervasyon_bul(anahtar)]
        sonuc = [r for r in self.rezervasyonlar if r.telefon == anahtar]
        if not sonuc:
            raise ValueError("Bu telefonla kayıtlı rezervasyon bulunamadı.")
        return sorted(sonuc, key=lambda r: r.giris, reverse=True)

    def durum_metni(self, rez):
        """Ekranda gösterilecek durum: İptal / Tamamlandı (çıkış günü geçti) / Aktif."""
        if not rez.aktif_mi:
            return IPTAL
        return "Tamamlandı" if rez.cikis <= self.bugun else AKTIF

    # ------------------------------------------------------------ oda yönetimi (yönetici)

    def _oda_alanlari(self, tip, kapasite, fiyat):
        if tip not in ODA_TIPLERI:
            raise ValueError("Geçerli bir oda tipi seçin.")
        return tip, pozitif_tam_sayi(kapasite, "Kapasite"), pozitif_sayi(fiyat, "Fiyat")

    def oda_ekle(self, oda_no, tip, kapasite, fiyat, ozellikler=""):
        oda_no = pozitif_tam_sayi(oda_no, "Oda numarası")
        if any(o.oda_no == oda_no for o in self.odalar):
            raise ValueError(f"{oda_no} numaralı oda zaten var.")
        oda = Oda(oda_no, *self._oda_alanlari(tip, kapasite, fiyat), str(ozellikler).strip())
        self.odalar.append(oda)
        self.odalar.sort(key=lambda o: o.oda_no)
        self.kaydet()
        return oda

    def oda_guncelle(self, oda_no, tip, kapasite, fiyat, ozellikler=""):
        # Fiyat değişikliği mevcut rezervasyonların ücretini değiştirmez (alındığı fiyattan kalır).
        oda = self.oda_bul(oda_no)
        tip, kapasite, fiyat = self._oda_alanlari(tip, kapasite, fiyat)
        en_kalabalik = max((r.kisi_sayisi for r in self.aktif_rezervasyonlar()
                            if r.oda_no == oda.oda_no), default=0)
        if kapasite < en_kalabalik:
            raise ValueError(f"Bu odada {en_kalabalik} kişilik aktif rezervasyon var, "
                             f"kapasite bundan az olamaz.")
        oda.tip, oda.kapasite, oda.gecelik_fiyat = tip, kapasite, fiyat
        oda.ozellikler = str(ozellikler).strip()
        self.kaydet()
        return oda

    def oda_sil(self, oda_no):
        oda = self.oda_bul(oda_no)
        if any(r.oda_no == oda.oda_no for r in self.aktif_rezervasyonlar()):
            raise ValueError("Bu odada aktif rezervasyon var, silinemez.")
        self.odalar.remove(oda)
        self.kaydet()

    # ------------------------------------------------------------ istatistik

    def aktif_rezervasyonlar(self):
        return [r for r in self.rezervasyonlar if r.aktif_mi]

    def dolu_odalar(self, tarih=None):
        """{oda_no: rezervasyon} — o gece kalınan odalar (giris <= tarih < cikis)."""
        tarih = tarih_coz(tarih) if tarih else self.bugun
        return {r.oda_no: r for r in self.aktif_rezervasyonlar()
                if r.giris <= tarih < r.cikis}

    def doluluk_orani(self, tarih=None):
        if not self.odalar:
            return 0.0
        return len(self.dolu_odalar(tarih)) / len(self.odalar) * 100

    def donem_doluluk_orani(self, baslangic, bitis):
        """Tarih aralığının doluluğu: dolu oda-gece / (oda sayısı x gece sayısı) x 100.

        Başlangıç ve bitiş günü dahildir (01.12-31.12 = 31 gece). Aralığa taşan
        rezervasyonun sadece içeride kalan geceleri sayılır; iptaller sayılmaz.
        """
        bas = tarih_coz(baslangic, "Başlangıç tarihi")
        bit = tarih_coz(bitis, "Bitiş tarihi")
        if bit < bas:
            raise ValueError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
        if not self.odalar:
            return 0.0
        son = bit + timedelta(days=1)
        dolu = sum(max(0, (min(r.cikis, son) - max(r.giris, bas)).days)
                   for r in self.aktif_rezervasyonlar())
        return dolu / (len(self.odalar) * (son - bas).days) * 100

    def donem_raporu(self, baslangic, bitis):
        """Raporlar sekmesi: tarih aralığıyla kesişen rezervasyonlardan özet ve oda tipine göre tablo.

        Gelir: aralıkla kesişen aktif rezervasyonların toplam ücreti (bölünmez).
        Doluluk: donem_doluluk_orani ile aynı oda-gece hesabı.
        """
        bas = tarih_coz(baslangic, "Başlangıç tarihi")
        bit = tarih_coz(bitis, "Bitiş tarihi")
        if bit < bas:
            raise ValueError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
        son = bit + timedelta(days=1)
        gece = (son - bas).days

        def icerdeki_gece(r):
            return max(0, (min(r.cikis, son) - max(r.giris, bas)).days)

        donemdeki = [r for r in self.rezervasyonlar if icerdeki_gece(r) > 0]
        aktif = [r for r in donemdeki if r.aktif_mi]
        oda_tipi = {o.oda_no: o.tip for o in self.odalar}
        tipler = {t: {"tip": t, "oda_sayisi": 0, "dolu_gece": 0, "gelir": 0} for t in ODA_TIPLERI}
        for o in self.odalar:
            tipler.setdefault(o.tip, {"tip": o.tip, "oda_sayisi": 0, "dolu_gece": 0, "gelir": 0})
            tipler[o.tip]["oda_sayisi"] += 1
        for r in aktif:
            tip = oda_tipi.get(r.oda_no, "Silinmiş oda")
            satir = tipler.setdefault(tip, {"tip": tip, "oda_sayisi": 0, "dolu_gece": 0, "gelir": 0})
            satir["dolu_gece"] += icerdeki_gece(r)
            satir["gelir"] += r.toplam_ucret
        for satir in tipler.values():
            oda_gece = satir["oda_sayisi"] * gece
            satir["doluluk"] = satir["dolu_gece"] / oda_gece * 100 if oda_gece else 0.0
        dolu_gece = sum(icerdeki_gece(r) for r in aktif)
        oda_gece = len(self.odalar) * gece
        return {
            "rezervasyon": len(donemdeki),
            "aktif": len(aktif),
            "iptal": len(donemdeki) - len(aktif),
            "iptal_tutari": sum(r.toplam_ucret for r in donemdeki if not r.aktif_mi),
            "gelir": sum(r.toplam_ucret for r in aktif),
            "dolu_gece": dolu_gece,
            "oda_gece": oda_gece,
            "doluluk": dolu_gece / oda_gece * 100 if oda_gece else 0.0,
            "tipler": list(tipler.values()),
        }

    def toplam_gelir(self):
        return sum(r.toplam_ucret for r in self.aktif_rezervasyonlar())

    def musteriler(self):
        """Ayrı müşteri dosyası yok: müşteriler rezervasyonlardan türetilir."""
        return [{"ad": r.ad, "soyad": r.soyad, "telefon": r.telefon, "eposta": r.eposta,
                 "rez_no": r.rez_no,
                 "oda_no": r.oda_no, "giris": r.giris, "cikis": r.cikis}
                for r in self.rezervasyonlar]

    def toplam_musteri(self):
        return len({r.telefon for r in self.rezervasyonlar})

    def istatistik(self):
        aktif = self.aktif_rezervasyonlar()
        tip_gelir = {}
        tip_sayi = {}
        oda_tipi = {o.oda_no: o.tip for o in self.odalar}
        for r in aktif:
            tip = oda_tipi.get(r.oda_no, "Silinmiş oda")
            tip_gelir[tip] = tip_gelir.get(tip, 0) + r.toplam_ucret
            tip_sayi[tip] = tip_sayi.get(tip, 0) + 1
        return {
            "toplam_rezervasyon": len(self.rezervasyonlar),
            "aktif_rezervasyon": len(aktif),
            "iptal_rezervasyon": len(self.rezervasyonlar) - len(aktif),
            "toplam_gelir": self.toplam_gelir(),
            "toplam_musteri": self.toplam_musteri(),
            "en_cok_tercih_edilen_tip": max(tip_sayi, key=tip_sayi.get) if tip_sayi else None,
            "tipe_gore_gelir": tip_gelir,
        }

    # ------------------------------------------------------------ yönetici girişi

    def admin_dogrula(self, kullanici_adi, sifre):
        if (kullanici_adi.strip() != self.admin.get("kullanici_adi")
                or sifre != self.admin.get("sifre")):
            raise ValueError("Kullanıcı adı veya şifre hatalı.")
        return True
