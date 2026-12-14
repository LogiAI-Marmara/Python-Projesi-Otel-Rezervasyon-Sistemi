"""Müşteri paneli: 5 adımlı rezervasyon sihirbazı, Rezervasyonlarım ve Odalarımız ekranları.

Kontrollerin hepsi Otel sınıfındadır. Bu dosya formu gösterir, Otel'i çağırır ve
gelen hata mesajını ilgili kutunun altında kırmızı gösterir (kutunun adı AlanHatasi.alan'da).
"""
import os
import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from cekirdek.modeller import ODA_TIPLERI, AlanHatasi
from cekirdek.odeme import SAGLAYICILAR, kart_turu_bul, luhn_gecerli
from cekirdek.otel import tarih_coz, ucret_hesapla

from . import stil

ADIMLAR = ["Tarih ve Kişi", "Oda Seçimi", "Kişisel Bilgiler", "Ödeme", "Onay"]
FARK_ETMEZ = "Fark etmez"
ALANLAR = ("giris", "cikis", "kisi", "tip", "ad", "soyad", "telefon", "eposta", "notu",
           "kart_sahibi", "kart_no", "skt", "cvv", "adres", "il", "ilce", "posta_kodu", "ulke")
ILLER = ["Adana", "Ankara", "Antalya", "Bursa", "Diyarbakır", "Eskişehir", "Gaziantep", "İstanbul", "İzmir",
         "Kayseri", "Kocaeli", "Konya", "Mersin", "Muğla", "Samsun", "Trabzon"]
ULKELER = ["Türkiye", "Almanya", "Azerbaycan", "Birleşik Krallık", "Fransa", "Hollanda", "KKTC"]
# Logo dosyası yoksa sağlayıcı simgesi: baş harf + renk
SAGLAYICI_RENK = {"iyzico": "#1d6b3d", "PayTR": "#1f5fa8", "Param": "#7a3db0",
                  "Sipay": "#b4531f", "Stripe": "#4a4fb0"}
LOGO_KLASORU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logolar")   # iyzico.png, paytr.png ...
VISA_MAVI = "#1a3a8f"
MASTERCARD_SIYAH = "#1f2a22"
SON_ADIM = len(ADIMLAR) - 1


def daire(ust, metin, dolu, boyut=28, font="KucukKalin"):
    """Adım çubuğundaki yuvarlak numara/✓ işareti."""
    tuval = tk.Canvas(ust, width=boyut, height=boyut, bg=ust.cget("bg"), highlightthickness=0)
    tuval.create_oval(1, 1, boyut - 1, boyut - 1, fill=stil.YESIL if dolu else stil.PASIF, outline="")
    tuval.create_text(boyut / 2, boyut / 2, text=metin, fill="white" if dolu else stil.SOLUK, font=font)
    return tuval


class Sihirbaz(tk.Frame):
    def __init__(self, uygulama):
        super().__init__(uygulama, bg=stil.ZEMIN)
        self.uygulama, self.otel = uygulama, uygulama.otel
        # Değişkenler adımlar arasında yaşar: Geri'ye basınca girilenler kaybolmaz.
        self.degiskenler = {ad: tk.StringVar() for ad in ALANLAR}
        bugun = self.otel.bugun
        self.degiskenler["giris"].set(stil.tarih(bugun + timedelta(days=7)))
        self.degiskenler["cikis"].set(stil.tarih(bugun + timedelta(days=10)))
        self.degiskenler["kisi"].set("2")
        self.degiskenler["tip"].set(FARK_ETMEZ)
        self.degiskenler["ulke"].set("Türkiye")
        self.saglayici = tk.StringVar(value=SAGLAYICILAR[0])
        self.oda_secim = tk.StringVar()
        for ad in ("kart_no", "kart_sahibi", "skt"):
            self.degiskenler[ad].trace_add("write", lambda *_: self._kart_ciz())
        self.odalar = []            # aramada bulunan uygun odalar
        self.oda = None             # seçilen oda
        self.rez = None             # oluşturulan rezervasyon
        self.kart_tuval = None      # ödeme adımındaki kart çizimi
        self.alanlar = {}           # ekrandaki form kutuları: ad -> s.Alan
        self.logolar = {}           # Tk görseli silinmesin diye burada tutulur

        self.cubuk = tk.Frame(self, bg="white")
        self.cubuk.pack(fill="x")
        tk.Frame(self, bg=stil.KENAR, height=1).pack(fill="x")
        alt_kap = tk.Frame(self, bg="white")
        alt_kap.pack(side="bottom", fill="x")
        tk.Frame(alt_kap, bg=stil.KENAR, height=1).pack(fill="x")
        self.alt = tk.Frame(alt_kap, bg="white", padx=40, pady=14)
        self.alt.pack(fill="x")
        self.kaydirma = stil.KaydirmaliAlan(self, stil.ZEMIN)
        self.kaydirma.pack(fill="both", expand=True)
        self.icerik = tk.Frame(self.kaydirma.ic, bg=stil.ZEMIN, padx=36, pady=20)
        self.icerik.pack(fill="both", expand=True)
        self.uygulama.bind("<Return>", self._enter_basildi)
        self.bind("<Destroy>", self._ekran_kapandi)
        self.goster(0)

    def _enter_basildi(self, olay):
        """Enter = İleri. Çok satırlı kutuda (Text) Enter alt satıra geçer, orada karışmayız."""
        if self.adim < SON_ADIM and olay.widget.winfo_class() != "Text":
            self.ileri()

    def _ekran_kapandi(self, olay):
        # <Destroy> içerideki her bileşen için de gelir; sadece ekranın kendisi kapanınca bağı kaldır.
        if olay.widget is self:
            self.uygulama.unbind("<Return>")

    # ------------------------------------------------------------ gezinme

    def goster(self, adim):
        """Önceki adımı siler, istenen adımı çizer."""
        self.adim = adim
        for ust in (self.icerik, self.cubuk, self.alt):
            for bilesen in ust.winfo_children():
                bilesen.destroy()
        self.kart_tuval = None
        self.alanlar = {}
        self._adim_cubugu()
        if adim == 0:
            self._tarih()
        elif adim == 1:
            self._oda()
        elif adim == 2:
            self._bilgiler()
        elif adim == 3:
            self._odeme()
        else:
            self._onay()
        self._alt_cubuk()
        self.kaydirma.tuval.yview_moveto(0)

    def geri(self):
        if self.adim == 0:
            self.uygulama.acilis()
        else:
            self.goster(self.adim - 1)

    def ileri(self):
        for alan in self.alanlar.values():
            alan.hata()
        self.genel_hata.config(text="")
        try:
            if self.adim == 0:
                self._tarih_ileri()
            elif self.adim == 1:
                self._oda_ileri()
            elif self.adim == 2:
                self._bilgiler_ileri()
            elif self.adim == 3:
                self._odeme_ileri()
        except ValueError as hata:
            self._hata_goster(hata)

    def _hata_goster(self, hata):
        """Hata bu adımdaki bir kutuya aitse kutunun altında, değilse alt çubukta gösterilir."""
        if isinstance(hata, AlanHatasi) and hata.alan in self.alanlar:
            alan = self.alanlar[hata.alan]
            alan.hata(str(hata))
            alan.giris.focus_set()
        else:
            self.genel_hata.config(text=str(hata))

    def _adim_cubugu(self):
        ic = tk.Frame(self.cubuk, bg="white", padx=40, pady=16)
        ic.pack(fill="x")
        for i, ad in enumerate(ADIMLAR):
            if i:
                cizgi = tk.Frame(ic, bg=stil.YESIL if i <= self.adim else stil.CIZGI, height=2)
                cizgi.grid(row=0, column=i * 2 - 1, sticky="we", padx=10)
                ic.columnconfigure(i * 2 - 1, weight=1, minsize=30)
            bitti, simdi = i < self.adim, i == self.adim
            adim = tk.Frame(ic, bg="white")
            adim.grid(row=0, column=i * 2)
            daire(adim, "✓" if bitti else str(i + 1), bitti or simdi).pack(side="left")
            tk.Label(adim, text=ad, bg="white", fg=stil.METIN if bitti or simdi else stil.SOLUK,
                     font="Kalin" if simdi else "Normal").pack(side="left", padx=(10, 0))

    def _alt_cubuk(self):
        sol = tk.Frame(self.alt, bg="white")
        sol.pack(side="left", fill="x", expand=True)
        sag = tk.Frame(self.alt, bg="white")
        sag.pack(side="right")
        if self.adim == 0:
            stil.baglanti(sol, "Ana menüye dön", self.uygulama.acilis).pack(side="left")
        elif self.adim == 1:
            stil.etiket(sol, "Ara toplam:").pack(side="left")
            self.ara_toplam = stil.etiket(sol, "", font="AraBaslik")
            self.ara_toplam.pack(side="left", padx=(4, 0))
            self._ara_toplam_yaz()
        elif self.adim == 2:
            stil.etiket(sol, "Telefon numaranız rezervasyonunuzu bulmak için kullanılır.", stil.SOLUK).pack(side="left")
        elif self.adim == 3:
            stil.etiket(sol, "Kart türü ilk hanelerden (BIN/IIN) anlaşılır.", stil.SOLUK).pack(side="left")
        else:
            stil.etiket(sol, "İptal etmek için Rezervasyonlarım ekranını kullanın.", stil.SOLUK).pack(side="left")
            stil.ana_buton(sag, "Ana menüye dön", self.uygulama.acilis).pack(side="right")
            stil.ikincil_buton(sag, "Rezervasyonlarım",
                            lambda: self.uygulama.rezervasyonlarim(self.rez.rez_no)).pack(side="right", padx=12)
        self.genel_hata = stil.etiket(sol, "", stil.HATA)
        self.genel_hata.pack(side="left", padx=16)
        if self.adim < SON_ADIM:
            metin = "İleri ›"
            if self.adim == 3:
                metin = f"{stil.para(self._ucret())} Öde"
            stil.ana_buton(sag, metin, self.ileri).pack(side="right")
        if 0 < self.adim < SON_ADIM:
            stil.ikincil_buton(sag, "‹ Geri", self.geri).pack(side="right", padx=12)

    def _ucret(self):
        return ucret_hesapla(self.oda.gecelik_fiyat, self.giris, self.cikis)

    def _baslik(self, metin, ust=None):
        stil.etiket(ust or self.icerik, metin, font="Baslik").pack(anchor="w", pady=(0, 14))

    def _alan(self, ust, ad, baslik, satir, sutun, **kw):
        self.alanlar[ad] = stil.Alan(ust, baslik, self.degiskenler[ad], satir, sutun, **kw)
        return self.alanlar[ad].giris

    def _metin_kutusu(self, ust, ad, baslik, satir, yukseklik, sutun_say=2):
        """Çok satırlı kutu (Not, Adres)."""
        self.alanlar[ad] = stil.MetinAlani(ust, baslik, self.degiskenler[ad], satir, 0, genislik=20,
                                        sutun_say=sutun_say, padx=0, height=yukseklik)

    # ------------------------------------------------------------ 1. Tarih ve Kişi

    def _tarih(self):
        self._baslik("Konaklama tarihlerinizi girin")
        kart = stil.kart(self.icerik)
        kart.pack(anchor="w")
        kart.columnconfigure((0, 1), weight=1, minsize=300)
        ilk = self._alan(kart, "giris", "Giriş tarihi", 0, 0, ipucu="GG.AA.YYYY")
        self._alan(kart, "cikis", "Çıkış tarihi", 0, 1, padx=0)
        self._alan(kart, "kisi", "Kişi sayısı", 1, 0, genislik=10, doldur=False)
        self._alan(kart, "tip", "Oda tipi", 1, 1, padx=0, tur=ttk.Combobox, state="readonly",
                   style="Yesil.TCombobox", values=[FARK_ETMEZ] + ODA_TIPLERI)
        stil.etiket(self.icerik, "Geçmiş bir tarih seçilemez. Kişi sayısından küçük kapasiteli odalar "
                              "bir sonraki adımda listelenmez.", stil.SOLUK).pack(anchor="w", pady=(14, 0))
        ilk.focus_set()

    def _tarih_ileri(self):
        odalar = self.otel.uygun_odalari_bul(self.degiskenler["giris"].get(), self.degiskenler["cikis"].get(), self.degiskenler["kisi"].get())
        if self.degiskenler["tip"].get() != FARK_ETMEZ:
            odalar = [oda for oda in odalar if oda.tip == self.degiskenler["tip"].get()]
        if not odalar:
            raise ValueError("Bu tarihlerde uygun oda yok. Başka tarih veya oda tipi deneyin.")
        self.giris, self.cikis = tarih_coz(self.degiskenler["giris"].get()), tarih_coz(self.degiskenler["cikis"].get())
        self.kisi = int(self.degiskenler["kisi"].get())
        self.odalar = odalar
        if self.oda not in odalar:
            self.oda = None
        self.goster(1)

    # ------------------------------------------------------------ 2. Oda Seçimi

    def _ozet_satiri(self, kisa=False):
        gece = (self.cikis - self.giris).days
        bas = self.giris.strftime("%d.%m") if kisa else stil.tarih(self.giris)
        return f"{bas} → {stil.tarih(self.cikis)} · {gece} gece · {self.kisi} kişi"

    def _oda(self):
        ust = tk.Frame(self.icerik, bg=stil.ZEMIN)
        ust.pack(fill="x", pady=(0, 10))
        stil.etiket(ust, "Uygun bir oda seçin", font="Baslik").pack(side="left")
        stil.etiket(ust, self._ozet_satiri(), stil.SOLUK).pack(side="right", anchor="s")
        self.oda_secim.set(str(self.oda.oda_no) if self.oda else "")
        self.satirlar = {}
        for oda in self.odalar:
            self.satirlar[oda.oda_no] = self._oda_satiri(oda)
        stil.etiket(self.icerik, "Bu tarihlerde dolu olan odalar listede gösterilmez.", stil.SOLUK).pack(
            anchor="w", pady=(6, 0))
        self._satirlari_boya()

    def _oda_satiri(self, oda):
        satir = tk.Frame(self.icerik, bg="white", padx=14, pady=9, highlightthickness=1,
                         highlightbackground=stil.KENAR, cursor="hand2")
        satir.pack(fill="x", pady=(0, 10))
        satir.columnconfigure(2, weight=1)
        aciklama = oda.tip
        if oda.ozellikler:
            aciklama += f" · {oda.ozellikler}"
        # tristatevalue: verilmezse Tk, henüz oda seçilmemişken bütün düğmeleri noktalı gösterir.
        radyo = tk.Radiobutton(satir, variable=self.oda_secim, value=str(oda.oda_no), bd=0, highlightthickness=0,
                               selectcolor="white", tristatevalue="belirsiz", command=lambda: self._oda_secildi(oda))
        radyo.grid(row=0, column=0, padx=(0, 10))
        etiketler = [
            stil.etiket(satir, str(oda.oda_no), font="Kalin", width=6),
            stil.etiket(satir, aciklama),
            stil.etiket(satir, f"{oda.kapasite} kişi", width=10),
            tk.Label(satir, text=f"{stil.para(oda.gecelik_fiyat)} / gece", bg="white", fg=stil.METIN, anchor="e", width=16),
        ]
        for sutun, etiket in enumerate(etiketler, start=1):
            etiket.grid(row=0, column=sutun, sticky="we", padx=(0, 10))
            etiket.bind("<Button-1>", lambda olay: self._oda_secildi(oda))
        satir.bind("<Button-1>", lambda olay: self._oda_secildi(oda))
        satir.bind("<Double-1>", lambda olay: self.ileri())
        return {"cerceve": satir, "radyo": radyo, "etiketler": etiketler}

    def _oda_secildi(self, oda):
        self.oda = oda
        self.oda_secim.set(str(oda.oda_no))
        self._satirlari_boya()
        self._ara_toplam_yaz()
        self.genel_hata.config(text="")       # "Lütfen bir oda seçin" uyarısı kalmasın

    def _satirlari_boya(self):
        for oda_no, satir in self.satirlar.items():
            secili = self.oda is not None and self.oda.oda_no == oda_no
            self._kutu_boya(satir, secili)

    @staticmethod
    def _kutu_boya(kutu, secili):
        """Seçili oda/sağlayıcı kutusunu yeşil kenarlı, diğerlerini beyaz yapar.

        kutu: {"cerceve": Frame, "radyo": Radiobutton, "etiketler": [Label, ...]}
        """
        if secili:
            zemin = stil.ACIK_YESIL
            kutu["cerceve"].config(bg=zemin, highlightbackground=stil.YESIL, highlightthickness=2)
        else:
            zemin = "white"
            kutu["cerceve"].config(bg=zemin, highlightbackground=stil.KENAR, highlightthickness=1)
        kutu["radyo"].config(bg=zemin, activebackground=zemin)
        for etiket in kutu["etiketler"]:
            etiket.config(bg=zemin)

    def _ara_toplam_yaz(self):
        if self.oda is None:
            self.ara_toplam.config(text="–")
        else:
            self.ara_toplam.config(text=stil.para(self._ucret()))

    def _oda_ileri(self):
        if self.oda is None:
            raise ValueError("Lütfen listeden bir oda seçin.")
        self.goster(2)

    # ------------------------------------------------------------ 3. Kişisel Bilgiler

    def _secim_karti(self, ust, baslik="Seçiminiz", odeme=False):
        kart = stil.kart(ust, padx=18)
        stil.etiket(kart, baslik, font="AraBaslik").pack(anchor="w", pady=(0, 10))
        stil.etiket(kart, f"Oda {self.oda.oda_no} · {self.oda.tip}").pack(anchor="w")
        if odeme:
            gece = (self.cikis - self.giris).days
            stil.etiket(kart, f"{self.giris:%d.%m} → {stil.tarih(self.cikis)}", stil.SOLUK).pack(anchor="w", pady=(8, 0))
            stil.etiket(kart, f"{gece} gece × {stil.para(self.oda.gecelik_fiyat)}", stil.SOLUK).pack(anchor="w", pady=(2, 0))
        else:
            stil.etiket(kart, self._ozet_satiri(kisa=True), stil.SOLUK).pack(anchor="w", pady=(8, 0))
        tk.Frame(kart, bg=stil.PASIF, height=1).pack(fill="x", pady=10)
        satir = tk.Frame(kart, bg="white")
        satir.pack(fill="x")
        stil.etiket(satir, "Toplam").pack(side="left")
        stil.etiket(satir, stil.para(self._ucret()), font="Kalin").pack(side="right")
        if odeme:
            stil.etiket(kart, "Kart numarasının tamamı ve CVV kaydedilmez, dosyaya yalnızca son 4 hane yazılır.",
                     stil.SOLUK, font="Kucuk", wraplength=150).pack(anchor="w", pady=(10, 0))
        return kart

    def _bilgiler(self):
        self._baslik("İletişim bilgileriniz")
        govde = tk.Frame(self.icerik, bg=stil.ZEMIN)
        govde.pack(fill="x")
        kart = stil.kart(govde)
        kart.pack(side="left", anchor="n", fill="x", expand=True)
        kart.columnconfigure((0, 1), weight=1, uniform="b")
        ilk = self._alan(kart, "ad", "Ad", 0, 0)
        self._alan(kart, "soyad", "Soyad", 0, 1, padx=0)
        self._alan(kart, "telefon", "Telefon", 1, 0)
        self._alan(kart, "eposta", "E-posta", 1, 1, padx=0, ipucu="İletişim için kaydedilir.")
        self._metin_kutusu(kart, "notu", "Not (isteğe bağlı)", 2, 3)
        self._secim_karti(govde).pack(side="right", anchor="n", padx=(20, 0), ipadx=20)
        ilk.focus_set()

    def _bilgiler_ileri(self):
        self.otel.musteri_bilgisi_kontrol(self.degiskenler["ad"].get(), self.degiskenler["soyad"].get(),
                                          self.degiskenler["telefon"].get(), self.degiskenler["eposta"].get())
        self.goster(3)

    # ------------------------------------------------------------ 4. Ödeme (test)

    def _odeme(self):
        ust = tk.Frame(self.icerik, bg=stil.ZEMIN)
        ust.pack(fill="x", pady=(0, 14))
        stil.etiket(ust, "Ödeme", font="Baslik").pack(side="left")
        govde = tk.Frame(self.icerik, bg=stil.ZEMIN)
        govde.pack(fill="x")

        # Sağdaki kutular önce yerleşir; pencere darsa sadece kart bilgileri kutusu daralır.
        self._secim_karti(govde, "Özet", odeme=True).pack(side="right", anchor="n", padx=(14, 0))
        cerceve = stil.kart(govde, padx=16)
        cerceve.pack(side="right", anchor="n", padx=(14, 0))
        kart = stil.kart(govde, padx=18)
        kart.pack(side="left", anchor="n", fill="x", expand=True)
        kart.columnconfigure((0, 1), weight=1, uniform="o")
        stil.etiket(kart, "Kart bilgileri", font="AraBaslik").grid(row=0, column=0, columnspan=2, sticky="w")
        self.kart_tuval = tk.Canvas(kart, width=330, height=196, bg="white", highlightthickness=0)
        self.kart_tuval.grid(row=1, column=0, columnspan=2, pady=(8, 12))

        stil.etiket(kart, "Ödeme sağlayıcısı", stil.SOLUK).grid(row=2, column=0, columnspan=2, sticky="w")
        izgara = tk.Frame(kart, bg="white")
        izgara.grid(row=3, column=0, columnspan=2, sticky="we", pady=(4, 10))
        izgara.columnconfigure((0, 1, 2), weight=1, uniform="p")
        self.saglayici_kutulari = {}
        for i, ad in enumerate(SAGLAYICILAR):
            self.saglayici_kutulari[ad] = self._saglayici_kutusu(izgara, ad, i)
        self._saglayici_boya()

        self._alan(kart, "kart_sahibi", "Kart üzerindeki isim", 4, 0, sutun_say=2, padx=0)
        no = tk.Frame(kart, bg="white")
        no.grid(row=5, column=0, columnspan=2, sticky="we")
        no.columnconfigure(0, weight=1)
        kart_no = self._alan(no, "kart_no", "Kart numarası", 0, 0, padx=(0, 10))
        rozetler = tk.Frame(no, bg="white")
        rozetler.grid(row=0, column=1, sticky="w", pady=(24, 0))
        self.rozet = {}
        for tur in ("Visa", "Mastercard"):
            self.rozet[tur] = tk.Label(rozetler, text=tur.upper(), font="KucukKalin", padx=8, pady=3,
                                       highlightthickness=1)
            self.rozet[tur].pack(side="left", padx=(0, 6), anchor="n")
        self._alan(kart, "skt", "Son kullanma (AA/YY)", 6, 0)
        self._alan(kart, "cvv", "CVV", 6, 1, padx=0, show="•")

        stil.etiket(cerceve, "Fatura adresi", font="AraBaslik").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self._metin_kutusu(cerceve, "adres", "Adres", 1, 2)
        self._alan(cerceve, "il", "İl", 2, 0, genislik=9, padx=(0, 10), tur=ttk.Combobox, values=ILLER,
                   style="Yesil.TCombobox")
        self._alan(cerceve, "ilce", "İlçe", 2, 1, genislik=9, padx=0)
        self._alan(cerceve, "posta_kodu", "Posta kodu", 3, 0, genislik=9, padx=(0, 10))
        self._alan(cerceve, "ulke", "Ülke", 3, 1, genislik=8, padx=0, tur=ttk.Combobox, values=ULKELER,
                   style="Yesil.TCombobox")

        self._kart_ciz()
        kart_no.focus_set()

    def _saglayici_kutusu(self, ust, ad, i):
        kutu = tk.Frame(ust, bg="white", padx=4, pady=7, highlightthickness=1, cursor="hand2")
        kutu.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0 if i % 3 == 0 else 6, 0), pady=(0, 6))
        radyo = tk.Radiobutton(kutu, variable=self.saglayici, value=ad, bd=0, highlightthickness=0,
                               selectcolor="white", command=self._saglayici_boya)
        radyo.pack(side="left")
        etiketler = []
        logo = self._logo(ad)
        if logo:
            etiketler.append(tk.Label(kutu, image=logo, bg="white"))
        else:       # logo dosyası yoksa renkli baş harf (rengi değişmesin diye etiketler'e girmez)
            tk.Label(kutu, text=ad[0], bg=SAGLAYICI_RENK[ad], fg="white", font="KucukKalin", width=2).pack(
                side="left", padx=(2, 0))
        if logo is None or ad != "iyzico":      # iyzico logosunda ad zaten yazıyor
            etiketler.append(tk.Label(kutu, text=ad, bg="white", fg=stil.METIN, anchor="w"))
        for etiket in etiketler:
            etiket.pack(side="left", padx=(6, 0))

        for bilesen in [kutu, radyo] + etiketler:
            bilesen.bind("<Button-1>", lambda olay: self._saglayici_secildi(ad))
        return {"cerceve": kutu, "radyo": radyo, "etiketler": etiketler}

    def _saglayici_secildi(self, ad):
        self.saglayici.set(ad)
        self._saglayici_boya()

    def _logo(self, ad):
        """arayuz/logolar/<ad>.png (küçük harf); dosya yoksa veya bozuksa None."""
        yol = os.path.join(LOGO_KLASORU, ad.lower() + ".png")
        if ad not in self.logolar and os.path.exists(yol):
            try:
                self.logolar[ad] = tk.PhotoImage(file=yol)
            except tk.TclError:          # bozuk dosya: baş harfe dön
                self.logolar[ad] = None
        return self.logolar.get(ad)

    def _saglayici_boya(self):
        for ad, kutu in self.saglayici_kutulari.items():
            self._kutu_boya(kutu, secili=self.saglayici.get() == ad)

    def _kart_ciz(self):
        """Kart bilgisi her değiştiğinde çağrılır: kart resmi, rozetler ve numaranın altındaki bilgi.

        Buradaki sadece yazarken gösterilen ön bilgidir; asıl kontrol ödemede Odeme sınıfındadır.
        """
        if self.kart_tuval is None or not self.kart_tuval.winfo_exists():
            return      # ödeme adımında değiliz
        rakamlar = "".join(ch for ch in self.degiskenler["kart_no"].get() if ch.isdigit())[:16]
        tur = None
        if len(rakamlar) >= 4 or rakamlar.startswith("4"):      # Mastercard için ilk 4 hane gerekir
            tur = kart_turu_bul(rakamlar)
        self._kart_resmi(rakamlar, tur)
        self._rozetleri_boya(tur)
        self._kart_no_bilgisi(rakamlar, tur)

    def _kart_resmi(self, rakamlar, tur):
        tuval = self.kart_tuval
        tuval.delete("all")
        _yuvarlak_dikdortgen(tuval, 2, 2, 328, 194, 16, fill="#1f2a44", outline="")
        tuval.create_rectangle(22, 22, 64, 52, fill="#d4b15a", outline="")
        numara = rakamlar.ljust(16, "•")        # eksik haneler nokta görünür
        dortlu_gruplar = [numara[0:4], numara[4:8], numara[8:12], numara[12:16]]
        tuval.create_text(22, 104, anchor="w", fill="white", font="Kart", text="  ".join(dortlu_gruplar))
        sahip = self.degiskenler["kart_sahibi"].get().strip() or "AD SOYAD"
        # İsim için SKT'ye kadar 18 harflik yer var; uzun isim SKT'nin üstüne taşmasın diye kesilir.
        tuval.create_text(22, 152, text="KART SAHİBİ", fill="#c9d3e6", anchor="w", font="Kucuk")
        tuval.create_text(22, 170, text=sahip.upper()[:18], fill="white", anchor="w", font="Kalin")
        skt = self.degiskenler["skt"].get().strip() or "AA/YY"
        tuval.create_text(240, 152, text="SKT", fill="#c9d3e6", anchor="w", font="Kucuk")
        tuval.create_text(240, 170, text=skt[:5], fill="white", anchor="w", font="Kalin")
        # gerçek logo yok, sadece metin (sağ üst köşede)
        if tur == "Visa":
            tuval.create_text(306, 38, text="VISA", fill="white", anchor="e", font="KartMarka")
        elif tur == "Mastercard":
            tuval.create_text(306, 38, text="MASTERCARD", fill="white", anchor="e", font="Kalin")

    def _rozetleri_boya(self, tur):
        """Numaranın yanındaki VISA / MASTERCARD etiketlerinden algılananı renklendirir."""
        for rozet in self.rozet.values():
            rozet.config(bg="white", fg=stil.SOLUK, highlightbackground=stil.CIZGI)
        if tur == "Visa":
            self.rozet["Visa"].config(bg=VISA_MAVI, fg="white", highlightbackground=VISA_MAVI)
        elif tur == "Mastercard":
            self.rozet["Mastercard"].config(bg=MASTERCARD_SIYAH, fg="white", highlightbackground=MASTERCARD_SIYAH)

    def _kart_no_bilgisi(self, rakamlar, tur):
        """Kart numarası kutusunun altındaki yazı: algılanan tür veya kırmızı uyarı."""
        bilgi = ""
        renk = stil.SOLUK
        if len(rakamlar) >= 4 and tur is None:
            bilgi = "Sadece Visa ve Mastercard kabul edilir."
            renk = stil.HATA
        elif len(rakamlar) == 16 and luhn_gecerli(rakamlar):
            bilgi = f"Algılanan: {tur} (BIN {rakamlar[:6]}) · Luhn kontrolü geçti"
            renk = stil.YESIL
        elif len(rakamlar) == 16:
            bilgi = "Kart numarası geçersiz (Luhn kontrolü geçmedi)."
            renk = stil.HATA
        elif tur:
            bilgi = f"Algılanan: {tur}"
        alan = self.alanlar["kart_no"]
        stil.kenar_rengi(alan.giris, renk == stil.HATA)
        alan.alt.config(text=bilgi, fg=renk)

    def _odeme_ileri(self):
        girilen = {ad: degisken.get() for ad, degisken in self.degiskenler.items()}
        adres = {alan: girilen[alan] for alan in ("adres", "il", "ilce", "posta_kodu", "ulke")}
        kart = {"saglayici": self.saglayici.get(), "kart_no": girilen["kart_no"], "skt": girilen["skt"], "cvv": girilen["cvv"]}
        self.rez = self.otel.rezervasyon_olustur(girilen["ad"], girilen["soyad"], girilen["telefon"], girilen["eposta"], adres,
                                                 self.oda.oda_no, self.giris, self.cikis, self.kisi, kart,
                                                 notu=girilen["notu"])
        self.degiskenler["kart_no"].set("")      # kart bilgisi bellekte de kalmasın
        self.degiskenler["cvv"].set("")
        self.goster(4)

    # ------------------------------------------------------------ 5. Onay

    def _onay(self):
        rez = self.rez
        bas = tk.Frame(self.icerik, bg=stil.ZEMIN)
        bas.pack(anchor="w", pady=(0, 14))
        daire(bas, "✓", True, boyut=34, font="AraBaslik").pack(side="left")
        stil.etiket(bas, "Rezervasyonunuz tamamlandı", font="Baslik").pack(side="left", padx=12)
        kart = stil.kart(self.icerik)
        kart.pack(anchor="w", ipadx=60)
        odeme = rez.odeme
        tel = rez.telefon
        if len(tel) == 11:
            tel = f"{tel[:4]} {tel[4:7]} {tel[7:9]} {tel[9:]}"
        satirlar = [
            ("Rezervasyon No", rez.rez_no),
            ("Misafir", f"{rez.ad} {rez.soyad} · {tel}"),
            ("E-posta", rez.eposta),
            ("Oda", f"{rez.oda_no} · {self.oda.tip} ({self.oda.kapasite} kişilik)"),
            ("Kişi sayısı", str(rez.kisi_sayisi)),
            ("Tarihler", f"{stil.tarih(rez.giris)} → {stil.tarih(rez.cikis)} ({rez.gece_sayisi} gece)"),
            ("Ödeme", f"{odeme['kart_turu']} •••• {odeme['son4']} · {odeme['saglayici']}"),
            ("İşlem No", odeme["islem_no"]),
            ("Ödenen", stil.para(rez.toplam_ucret)),
        ]
        for i, (ad, deger) in enumerate(satirlar):
            ad_fontu = None
            deger_fontu = None
            if ad == "Rezervasyon No":
                deger_fontu = "Kalin"
            elif ad == "Ödenen":
                ad_fontu = "Kalin"
                deger_fontu = "AraBaslik"
            stil.etiket(kart, ad, stil.SOLUK, font=ad_fontu).grid(row=i, column=0, sticky="w", pady=3)
            stil.etiket(kart, deger, font=deger_fontu).grid(row=i, column=1, sticky="w", padx=(50, 0))


def _yuvarlak_dikdortgen(tuval, x1, y1, x2, y2, yaricap, **kw):
    noktalar = [x1 + yaricap, y1, x2 - yaricap, y1, x2, y1, x2, y1 + yaricap, x2, y2 - yaricap, x2, y2,
                x2 - yaricap, y2, x1 + yaricap, y2, x1, y2, x1, y2 - yaricap, x1, y1 + yaricap, x1, y1]
    return tuval.create_polygon(noktalar, smooth=True, **kw)


# ---------------------------------------------------------------- Rezervasyonlarım

# (başlık, en az genişlik); başlıksız son sütun İptal Et düğmesi içindir
SUTUNLAR = [("Rez. No", 75), ("Misafir", 160), ("Oda", 135), ("Giriş", 95), ("Çıkış", 95), ("Gece", 55),
            ("Tutar", 95), ("Durum", 95), ("", 85)]


class Rezervasyonlarim(tk.Frame):
    def __init__(self, uygulama, anahtar=""):
        super().__init__(uygulama, bg=stil.ZEMIN)
        self.uygulama, self.otel = uygulama, uygulama.otel
        self.secili = None

        alt_kap = tk.Frame(self, bg="white")
        alt_kap.pack(side="bottom", fill="x")
        tk.Frame(alt_kap, bg=stil.KENAR, height=1).pack(fill="x")
        alt = tk.Frame(alt_kap, bg="white", padx=40, pady=16)
        alt.pack(fill="x")
        stil.baglanti(alt, "Ana menüye dön", uygulama.acilis).pack(side="left")
        stil.etiket(alt, "Geçmiş tarihli rezervasyonlar iptal edilemez.", stil.SOLUK).pack(side="right")

        govde = tk.Frame(self, bg=stil.ZEMIN, padx=40, pady=20)
        govde.pack(fill="both", expand=True)
        stil.etiket(govde, "Rezervasyonlarım", font="Baslik").pack(anchor="w", pady=(0, 14))
        ara = stil.kart(govde, padx=18, pady=14)
        ara.pack(fill="x")
        self.telefon = tk.StringVar()
        self.rez_no = tk.StringVar(value=anahtar)      # Onay ekranından gelinince numara hazır yazılı
        self.alan_tel = stil.Alan(ara, "Telefon", self.telefon, 0, 0, genislik=26, padx=(0, 14))
        self.alan_rez = stil.Alan(ara, "veya Rezervasyon No", self.rez_no, 0, 1, genislik=16, padx=(0, 14))
        stil.ana_buton(ara, "Getir", self.getir).grid(row=0, column=2, sticky="w", pady=(8, 0))
        for alan in (self.alan_tel, self.alan_rez):
            alan.giris.bind("<Return>", lambda olay: self.getir())

        self.mesaj = stil.etiket(govde, "", stil.SOLUK)
        self.mesaj.pack(side="bottom", anchor="w", pady=(8, 0))
        tablo = tk.Frame(govde, bg="white", highlightthickness=1, highlightbackground=stil.KENAR)
        tablo.pack(fill="both", expand=True, pady=(14, 0))
        self._baslik_satiri(tablo)
        self.liste = stil.KaydirmaliAlan(tablo, "white")
        self.liste.pack(fill="both", expand=True)
        self.alan_tel.giris.focus_set()
        if anahtar:
            self.getir()

    def _bos_satir(self, ust, zemin):
        """Sütun genişlikleri ayarlı boş satır; başlık ve kayıt satırları aynı hizada durur."""
        satir = tk.Frame(ust, bg=zemin, padx=14)
        satir.pack(fill="x")
        for i, (_, genislik) in enumerate(SUTUNLAR):
            # weight: pencere büyüyünce artan yer sütunlara eşit dağılır (her satırda aynı, hiza bozulmaz)
            satir.columnconfigure(i, minsize=genislik, weight=1 if i < len(SUTUNLAR) - 1 else 0)
        tk.Frame(ust, bg=stil.PASIF, height=1).pack(fill="x")      # alttaki ince çizgi
        return satir

    def _baslik_satiri(self, ust):
        satir = self._bos_satir(ust, stil.ZEMIN)
        for i, (baslik, _) in enumerate(SUTUNLAR):
            stil.etiket(satir, baslik, font="Kalin").grid(row=0, column=i, sticky="we", pady=9)

    def _rezervasyon_satiri(self, ust, rez):
        satir = self._bos_satir(ust, "white")
        durum = self.otel.durum_metni(rez)
        try:
            tip = self.otel.oda_bul(rez.oda_no).tip.replace(" Kişilik", "")
            oda = f"{rez.oda_no} · {tip}"
        except ValueError:          # oda sonradan silinmiş olabilir
            oda = str(rez.oda_no)
        degerler = [rez.rez_no, f"{rez.ad} {rez.soyad}", oda, stil.tarih(rez.giris), stil.tarih(rez.cikis),
                    rez.gece_sayisi, stil.para(rez.toplam_ucret), durum]

        yazi_rengi = stil.METIN
        if durum != "Aktif":
            yazi_rengi = stil.SOLUK
        for i, deger in enumerate(degerler):
            genislik = SUTUNLAR[i][1]
            etiket = stil.etiket(satir, deger, yazi_rengi, wraplength=genislik - 5)    # uzun ad alt satıra geçer
            etiket.grid(row=0, column=i, sticky="we", pady=9)
            etiket.bind("<Button-1>", lambda olay: self._sec(rez.rez_no))

        if durum == "Aktif":
            etiket.config(fg=stil.YESIL, font="Kalin")         # döngüden kalan son etiket: Durum
            tk.Button(satir, text="İptal Et", command=lambda: self.iptal(rez), bg="white", fg=stil.HATA,
                      activebackground="#fbeceb", activeforeground=stil.HATA, relief="flat", bd=0,
                      highlightthickness=1, highlightbackground="#d79a94", padx=12, pady=2,
                      cursor="hand2").grid(row=0, column=len(degerler), sticky="w", pady=4)
        return satir

    def _sec(self, rez_no):
        self.secili = rez_no
        for no, satir in self.satirlar.items():
            renk = "#dff0e4" if no == rez_no else "white"
            satir.config(bg=renk)
            for bilesen in satir.winfo_children():
                if isinstance(bilesen, tk.Label):
                    bilesen.config(bg=renk)

    def getir(self, bilgi=""):
        for bilesen in self.liste.ic.winfo_children():
            bilesen.destroy()
        self.satirlar = {}
        self.alan_tel.hata()
        self.alan_rez.hata()
        # Rezervasyon no yazılmışsa onunla, yoksa telefonla aranır.
        if self.rez_no.get().strip():
            anahtar = self.rez_no.get()
            alan = self.alan_rez
        else:
            anahtar = self.telefon.get()
            alan = self.alan_tel
        try:
            rezler = self.otel.musteri_rezervasyonlari(anahtar)
        except ValueError as hata:
            alan.hata(str(hata))
            self.mesaj.config(text="")
            return
        for rez in rezler:
            self.satirlar[rez.rez_no] = self._rezervasyon_satiri(self.liste.ic, rez)
        if self.secili in self.satirlar:
            self._sec(self.secili)
        if bilgi:
            self.mesaj.config(text=bilgi, fg=stil.YESIL)
        else:
            self.mesaj.config(text=f"{len(rezler)} rezervasyon bulundu.", fg=stil.SOLUK)

    def iptal(self, rez):
        self._sec(rez.rez_no)
        if not stil.onay_sor(self, "İptal onayı", rez.rez_no, " numaralı rezervasyon iptal edilsin mi?",
                          f"Oda {rez.oda_no}, {rez.giris:%d.%m} – {stil.tarih(rez.cikis)} için tekrar müsait olacak.",
                          evet="Evet, iptal et"):
            return
        try:
            self.otel.rezervasyon_iptal(rez.rez_no, musteri=True)
        except ValueError as hata:
            self.mesaj.config(text=str(hata), fg=stil.HATA)
            return
        self.getir(f"{rez.rez_no} iptal edildi.")


# ---------------------------------------------------------------- Odalarımız

class Odalarimiz(tk.Frame):
    """Müşterinin tarih girmeden oteldeki bütün odaları görebildiği liste."""

    def __init__(self, uygulama):
        super().__init__(uygulama, bg=stil.ZEMIN, padx=40, pady=20)
        stil.etiket(self, "Odalarımız", font="Baslik").pack(anchor="w", pady=(0, 14))
        alt = tk.Frame(self, bg=stil.ZEMIN)
        alt.pack(side="bottom", fill="x", pady=(14, 0))
        stil.baglanti(alt, "Ana menüye dön", uygulama.acilis).pack(side="left")
        stil.ana_buton(alt, "Rezervasyon Yap", uygulama.yeni_rezervasyon).pack(side="right")

        cerceve, agac = stil.tablo(self, [("no", "Oda No", 90), ("tip", "Tip", 150), ("kapasite", "Kapasite", 110),
                                       ("fiyat", "Gecelik Fiyat", 140), ("ozellik", "Özellikler", 300)])
        cerceve.pack(fill="both", expand=True)
        for oda in uygulama.otel.odalar:
            agac.insert("", "end", values=(oda.oda_no, oda.tip, f"{oda.kapasite} kişi", stil.para(oda.gecelik_fiyat),
                                           oda.ozellikler))
