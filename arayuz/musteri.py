"""Müşteri paneli: 5 adımlı rezervasyon sihirbazı ve Rezervasyonlarım ekranı (taslak: Seçenek 4).

Kontrollerin hepsi Otel sınıfındadır. Bu dosya formu gösterir, Otel'i çağırır ve
gelen ValueError mesajını ilgili alanın altında kırmızı gösterir.
"""
import os
import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from modeller import ODA_TIPLERI
from odeme import SAGLAYICILAR, kart_turu_bul, luhn_gecerli
from otel import tarih_coz, ucret_hesapla

from . import stil as s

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
# Hata mesajındaki kelime -> hatanın gösterileceği alan (ilk eşleşen kazanır)
HATA_ALANI = [("Çıkış", "cikis"), ("Giriş", "giris"), ("Geçmiş", "giris"), ("Kişi", "kisi"),
              ("Ad ve soyad", "ad"), ("Telefon", "telefon"), ("E-posta", "eposta"),
              ("Kart numarası", "kart_no"), ("Visa", "kart_no"), ("Son kullanma", "skt"), ("CVV", "cvv"),
              ("Posta kodu", "posta_kodu"), ("Açık adres", "adres")]


def daire(ust, metin, dolu, boyut=28, font="KucukKalin"):
    """Adım çubuğundaki yuvarlak numara/✓ işareti."""
    c = tk.Canvas(ust, width=boyut, height=boyut, bg=ust.cget("bg"), highlightthickness=0)
    c.create_oval(1, 1, boyut - 1, boyut - 1, fill=s.YESIL if dolu else s.PASIF, outline="")
    c.create_text(boyut / 2, boyut / 2, text=metin, fill="white" if dolu else s.SOLUK, font=font)
    return c


class Sihirbaz(tk.Frame):
    def __init__(self, uyg):
        super().__init__(uyg, bg=s.ZEMIN)
        self.uyg, self.otel = uyg, uyg.otel
        # Değişkenler adımlar arasında yaşar: Geri'ye basınca girilenler kaybolmaz.
        self.v = {ad: tk.StringVar() for ad in ALANLAR}
        bugun = self.otel.bugun
        self.v["giris"].set(s.tarih(bugun + timedelta(days=7)))
        self.v["cikis"].set(s.tarih(bugun + timedelta(days=10)))
        self.v["kisi"].set("2")
        self.v["tip"].set(FARK_ETMEZ)
        self.v["ulke"].set("Türkiye")
        self.saglayici = tk.StringVar(value=SAGLAYICILAR[0])
        self.oda_secim = tk.StringVar()
        for ad in ("kart_no", "kart_sahibi", "skt"):
            self.v[ad].trace_add("write", lambda *_: self._kart_ciz())
        self.odalar, self.oda, self.rez, self.kart_tuval = [], None, None, None
        self.alanlar = {}

        self.cubuk = tk.Frame(self, bg="white")
        self.cubuk.pack(fill="x")
        tk.Frame(self, bg=s.KENAR, height=1).pack(fill="x")
        alt_kap = tk.Frame(self, bg="white")
        alt_kap.pack(side="bottom", fill="x")
        tk.Frame(alt_kap, bg=s.KENAR, height=1).pack(fill="x")
        self.alt = tk.Frame(alt_kap, bg="white", padx=40, pady=14)
        self.alt.pack(fill="x")
        self.kaydirma = s.KaydirmaliAlan(self, s.ZEMIN)
        self.kaydirma.pack(fill="both", expand=True)
        self.icerik = tk.Frame(self.kaydirma.ic, bg=s.ZEMIN, padx=36, pady=20)
        self.icerik.pack(fill="both", expand=True)
        self.uyg.bind("<Return>", lambda e: self.ileri() if self.adim < 4 and e.widget.winfo_class() != "Text"
                      else None)
        self.bind("<Destroy>", lambda e: self.uyg.unbind("<Return>") if e.widget is self else None)
        self.goster(0)

    # ------------------------------------------------------------ gezinme

    def goster(self, adim):
        self.adim = adim
        for ust in (self.icerik, self.cubuk, self.alt):
            for w in ust.winfo_children():
                w.destroy()
        self.kart_tuval, self.alanlar = None, {}
        self._adim_cubugu()
        [self._tarih, self._oda, self._bilgiler, self._odeme, self._onay][adim]()
        self._alt_cubuk()
        self.kaydirma.tuval.yview_moveto(0)

    def geri(self):
        if self.adim == 0:
            self.uyg.acilis()
        else:
            self.goster(self.adim - 1)

    def ileri(self):
        for alan in self.alanlar.values():
            alan.hata()
        self.genel_hata.config(text="")
        try:
            [self._tarih_ileri, self._oda_ileri, self._bilgiler_ileri, self._odeme_ileri][self.adim]()
        except ValueError as e:
            self._hata_goster(str(e))

    def _hata_goster(self, mesaj):
        for kelime, ad in HATA_ALANI:
            if kelime in mesaj and ad in self.alanlar:
                self.alanlar[ad].hata(mesaj)
                self.alanlar[ad].giris.focus_set()
                return
        self.genel_hata.config(text=mesaj)

    def _adim_cubugu(self):
        ic = tk.Frame(self.cubuk, bg="white", padx=40, pady=16)
        ic.pack(fill="x")
        for i, ad in enumerate(ADIMLAR):
            if i:
                cizgi = tk.Frame(ic, bg=s.YESIL if i <= self.adim else s.CIZGI, height=2)
                cizgi.grid(row=0, column=i * 2 - 1, sticky="we", padx=10)
                ic.columnconfigure(i * 2 - 1, weight=1, minsize=30)
            bitti, simdi = i < self.adim, i == self.adim
            adim = tk.Frame(ic, bg="white")
            adim.grid(row=0, column=i * 2)
            daire(adim, "✓" if bitti else str(i + 1), bitti or simdi).pack(side="left")
            tk.Label(adim, text=ad, bg="white", fg=s.METIN if bitti or simdi else s.SOLUK,
                     font="Kalin" if simdi else "Normal").pack(side="left", padx=(10, 0))

    def _alt_cubuk(self):
        sol = tk.Frame(self.alt, bg="white")
        sol.pack(side="left", fill="x", expand=True)
        sag = tk.Frame(self.alt, bg="white")
        sag.pack(side="right")
        if self.adim == 0:
            s.baglanti(sol, "Ana menüye dön", self.uyg.acilis).pack(side="left")
        elif self.adim == 1:
            s.etiket(sol, "Ara toplam:").pack(side="left")
            self.ara_toplam = s.etiket(sol, "", font="AraBaslik")
            self.ara_toplam.pack(side="left", padx=(4, 0))
            self._ara_toplam_yaz()
        elif self.adim == 2:
            s.etiket(sol, "Telefon numaranız rezervasyonunuzu bulmak için kullanılır.", s.SOLUK).pack(side="left")
        elif self.adim == 3:
            s.etiket(sol, "Kart türü ilk hanelerden (BIN/IIN) anlaşılır.", s.SOLUK).pack(side="left")
        else:
            s.etiket(sol, "İptal etmek için Rezervasyonlarım ekranını kullanın.", s.SOLUK).pack(side="left")
            s.ana_buton(sag, "Ana menüye dön", self.uyg.acilis).pack(side="right")
            s.ikincil_buton(sag, "Rezervasyonlarım",
                            lambda: self.uyg.rezervasyonlarim(self.rez.rez_no)).pack(side="right", padx=12)
        self.genel_hata = s.etiket(sol, "", s.HATA)
        self.genel_hata.pack(side="left", padx=16)
        if self.adim < 4:
            metin = f"{s.para(self._ucret())} Öde" if self.adim == 3 else "İleri ›"
            s.ana_buton(sag, metin, self.ileri).pack(side="right")
        if 0 < self.adim < 4:
            s.ikincil_buton(sag, "‹ Geri", self.geri).pack(side="right", padx=12)

    def _ucret(self):
        return ucret_hesapla(self.oda.gecelik_fiyat, self.giris, self.cikis)

    def _baslik(self, metin, ust=None):
        s.etiket(ust or self.icerik, metin, font="Baslik").pack(anchor="w", pady=(0, 14))

    def _alan(self, ust, ad, baslik, satir, sutun, **kw):
        self.alanlar[ad] = s.Alan(ust, baslik, self.v[ad], satir, sutun, **kw)
        return self.alanlar[ad].giris

    def _metin_kutusu(self, ust, ad, baslik, satir, yukseklik, sutun_say=2):
        """Çok satırlı kutu (Not, Adres). İçerik her tuşta self.v[ad]'a yazılır."""
        cerceve = tk.Frame(ust, bg="white")
        cerceve.grid(row=satir, column=0, columnspan=sutun_say, sticky="we", pady=(0, 4))
        s.etiket(cerceve, baslik).pack(anchor="w", pady=(0, 4))
        kutu = tk.Text(cerceve, height=yukseklik, width=20, wrap="word", relief="flat", bd=0, padx=8, pady=6,
                       highlightthickness=1, highlightbackground=s.ALAN_KENAR, highlightcolor=s.YESIL,
                       fg=s.METIN, font="Normal")
        kutu.insert("1.0", self.v[ad].get())
        kutu.bind("<KeyRelease>", lambda e: self.v[ad].set(kutu.get("1.0", "end-1c")))
        kutu.pack(fill="x")
        alan = s.Alan.__new__(s.Alan)          # aynı hata gösterimi için hafif bir Alan
        alan.giris, alan.ipucu = kutu, ""
        alan.alt = s.etiket(cerceve, "", s.SOLUK, font="Kucuk")
        alan.alt.pack(anchor="w")
        self.alanlar[ad] = alan

    # ------------------------------------------------------------ 1. Tarih ve Kişi

    def _tarih(self):
        self._baslik("Konaklama tarihlerinizi girin")
        k = s.kart(self.icerik)
        k.pack(anchor="w")
        k.columnconfigure((0, 1), weight=1, minsize=300)
        ilk = self._alan(k, "giris", "Giriş tarihi", 0, 0, ipucu="GG.AA.YYYY")
        self._alan(k, "cikis", "Çıkış tarihi", 0, 1, padx=0)
        self._alan(k, "kisi", "Kişi sayısı", 1, 0, genislik=10, doldur=False)
        self._alan(k, "tip", "Oda tipi", 1, 1, padx=0, tur=ttk.Combobox, state="readonly",
                   style="Yesil.TCombobox", values=[FARK_ETMEZ] + ODA_TIPLERI)
        s.etiket(self.icerik, "Geçmiş bir tarih seçilemez. Kişi sayısından küçük kapasiteli odalar "
                              "bir sonraki adımda listelenmez.", s.SOLUK).pack(anchor="w", pady=(14, 0))
        ilk.focus_set()

    def _tarih_ileri(self):
        odalar = self.otel.uygun_odalari_bul(self.v["giris"].get(), self.v["cikis"].get(), self.v["kisi"].get())
        if self.v["tip"].get() != FARK_ETMEZ:
            odalar = [o for o in odalar if o.tip == self.v["tip"].get()]
        if not odalar:
            raise ValueError("Bu tarihlerde uygun oda yok. Başka tarih veya oda tipi deneyin.")
        self.giris, self.cikis = tarih_coz(self.v["giris"].get()), tarih_coz(self.v["cikis"].get())
        self.kisi = int(self.v["kisi"].get())
        self.odalar = odalar
        if self.oda not in odalar:
            self.oda = None
        self.goster(1)

    # ------------------------------------------------------------ 2. Oda Seçimi

    def _ozet_satiri(self, kisa=False):
        gece = (self.cikis - self.giris).days
        bas = self.giris.strftime("%d.%m") if kisa else s.tarih(self.giris)
        return f"{bas} → {s.tarih(self.cikis)} · {gece} gece · {self.kisi} kişi"

    def _oda(self):
        ust = tk.Frame(self.icerik, bg=s.ZEMIN)
        ust.pack(fill="x", pady=(0, 10))
        s.etiket(ust, "Uygun bir oda seçin", font="Baslik").pack(side="left")
        s.etiket(ust, self._ozet_satiri(), s.SOLUK).pack(side="right", anchor="s")
        self.oda_secim.set(str(self.oda.oda_no) if self.oda else "")
        self.satirlar = {}
        for o in self.odalar:
            self.satirlar[o.oda_no] = self._oda_satiri(o)
        s.etiket(self.icerik, "Bu tarihlerde dolu olan odalar listede gösterilmez.", s.SOLUK).pack(
            anchor="w", pady=(6, 0))
        self._satirlari_boya()

    def _oda_satiri(self, o):
        satir = tk.Frame(self.icerik, bg="white", padx=14, pady=9, highlightthickness=1,
                         highlightbackground=s.KENAR, cursor="hand2")
        satir.pack(fill="x", pady=(0, 10))
        satir.columnconfigure(2, weight=1)
        aciklama = o.tip + (f" · {o.ozellikler}" if o.ozellikler else "")
        parcalar = [
            tk.Radiobutton(satir, variable=self.oda_secim, value=str(o.oda_no), bd=0, highlightthickness=0,
                           command=lambda: self._oda_secildi(o)),
            s.etiket(satir, str(o.oda_no), font="Kalin", width=6),
            s.etiket(satir, aciklama),
            s.etiket(satir, f"{o.kapasite} kişi", width=10),
            tk.Label(satir, text=f"{s.para(o.gecelik_fiyat)} / gece", bg="white", fg=s.METIN, anchor="e", width=16),
        ]
        for i, w in enumerate(parcalar):
            w.grid(row=0, column=i, sticky="we", padx=(0, 10) if i < 4 else 0)
            if i:
                w.bind("<Button-1>", lambda e: self._oda_secildi(o))
        satir.bind("<Button-1>", lambda e: self._oda_secildi(o))
        satir.bind("<Double-1>", lambda e: self.ileri())
        return satir, parcalar

    def _oda_secildi(self, oda):
        self.oda = oda
        self.oda_secim.set(str(oda.oda_no))
        self._satirlari_boya()
        self._ara_toplam_yaz()

    def _satirlari_boya(self):
        for no, (satir, parcalar) in self.satirlar.items():
            secili = self.oda is not None and self.oda.oda_no == no
            renk = s.ACIK_YESIL if secili else "white"
            satir.config(bg=renk, highlightbackground=s.YESIL if secili else s.KENAR,
                         highlightthickness=2 if secili else 1)
            for w in parcalar:
                w.config(bg=renk)
            parcalar[0].config(activebackground=renk, selectcolor="white")

    def _ara_toplam_yaz(self):
        if hasattr(self, "ara_toplam") and self.ara_toplam.winfo_exists():
            self.ara_toplam.config(text=s.para(self._ucret()) if self.oda else "–")

    def _oda_ileri(self):
        if self.oda is None:
            raise ValueError("Lütfen listeden bir oda seçin.")
        self.goster(2)

    # ------------------------------------------------------------ 3. Kişisel Bilgiler

    def _secim_karti(self, ust, baslik="Seçiminiz", odeme=False):
        k = s.kart(ust, padx=18)
        s.etiket(k, baslik, font="AraBaslik").pack(anchor="w", pady=(0, 10))
        s.etiket(k, f"Oda {self.oda.oda_no} · {self.oda.tip}").pack(anchor="w")
        if odeme:
            gece = (self.cikis - self.giris).days
            s.etiket(k, f"{self.giris:%d.%m} → {s.tarih(self.cikis)}", s.SOLUK).pack(anchor="w", pady=(8, 0))
            s.etiket(k, f"{gece} gece × {s.para(self.oda.gecelik_fiyat)}", s.SOLUK).pack(anchor="w", pady=(2, 0))
        else:
            s.etiket(k, self._ozet_satiri(kisa=True), s.SOLUK).pack(anchor="w", pady=(8, 0))
        tk.Frame(k, bg=s.PASIF, height=1).pack(fill="x", pady=10)
        satir = tk.Frame(k, bg="white")
        satir.pack(fill="x")
        s.etiket(satir, "Toplam").pack(side="left")
        s.etiket(satir, s.para(self._ucret()), font="Kalin").pack(side="right")
        if odeme:
            s.etiket(k, "Kart numarasının tamamı ve CVV kaydedilmez, dosyaya yalnızca son 4 hane yazılır.",
                     s.SOLUK, font="Kucuk", wraplength=150).pack(anchor="w", pady=(10, 0))
        return k

    def _bilgiler(self):
        self._baslik("İletişim bilgileriniz")
        govde = tk.Frame(self.icerik, bg=s.ZEMIN)
        govde.pack(fill="x")
        k = s.kart(govde)
        k.pack(side="left", anchor="n", fill="x", expand=True)
        k.columnconfigure((0, 1), weight=1, uniform="b")
        ilk = self._alan(k, "ad", "Ad", 0, 0)
        self._alan(k, "soyad", "Soyad", 0, 1, padx=0)
        self._alan(k, "telefon", "Telefon", 1, 0)
        self._alan(k, "eposta", "E-posta", 1, 1, padx=0, ipucu="Rezervasyon numaranız bu adrese gönderilir.")
        self._metin_kutusu(k, "notu", "Not (isteğe bağlı)", 2, 3)
        self._secim_karti(govde).pack(side="right", anchor="n", padx=(20, 0), ipadx=20)
        ilk.focus_set()

    def _bilgiler_ileri(self):
        self.otel.musteri_bilgisi_kontrol(self.v["ad"].get(), self.v["soyad"].get(),
                                          self.v["telefon"].get(), self.v["eposta"].get())
        self.goster(3)

    # ------------------------------------------------------------ 4. Ödeme (test)

    def _odeme(self):
        ust = tk.Frame(self.icerik, bg=s.ZEMIN)
        ust.pack(fill="x", pady=(0, 14))
        s.etiket(ust, "Ödeme", font="Baslik").pack(side="left")
        govde = tk.Frame(self.icerik, bg=s.ZEMIN)
        govde.pack(fill="x")

        # Sağdaki kutular önce yerleşir; pencere darsa sadece kart bilgileri kutusu daralır.
        self._secim_karti(govde, "Özet", odeme=True).pack(side="right", anchor="n", padx=(14, 0))
        f = s.kart(govde, padx=16)
        f.pack(side="right", anchor="n", padx=(14, 0))
        k = s.kart(govde, padx=18)
        k.pack(side="left", anchor="n", fill="x", expand=True)
        k.columnconfigure((0, 1), weight=1, uniform="o")
        s.etiket(k, "Kart bilgileri", font="AraBaslik").grid(row=0, column=0, columnspan=2, sticky="w")
        self.kart_tuval = tk.Canvas(k, width=330, height=196, bg="white", highlightthickness=0)
        self.kart_tuval.grid(row=1, column=0, columnspan=2, pady=(8, 12))

        s.etiket(k, "Ödeme sağlayıcısı", s.SOLUK).grid(row=2, column=0, columnspan=2, sticky="w")
        izgara = tk.Frame(k, bg="white")
        izgara.grid(row=3, column=0, columnspan=2, sticky="we", pady=(4, 10))
        izgara.columnconfigure((0, 1, 2), weight=1, uniform="p")
        self.saglayici_kutulari = {ad: self._saglayici_kutusu(izgara, ad, i) for i, ad in enumerate(SAGLAYICILAR)}
        self._saglayici_boya()

        self._alan(k, "kart_sahibi", "Kart üzerindeki isim", 4, 0, sutun_say=2, padx=0)
        no = tk.Frame(k, bg="white")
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
        self._alan(k, "skt", "Son kullanma (AA/YY)", 6, 0)
        self._alan(k, "cvv", "CVV", 6, 1, padx=0, show="•")

        s.etiket(f, "Fatura adresi", font="AraBaslik").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        self._metin_kutusu(f, "adres", "Adres", 1, 2)
        self._alan(f, "il", "İl", 2, 0, genislik=9, padx=(0, 10), tur=ttk.Combobox, values=ILLER,
                   style="Yesil.TCombobox")
        self._alan(f, "ilce", "İlçe", 2, 1, genislik=9, padx=0)
        self._alan(f, "posta_kodu", "Posta kodu", 3, 0, genislik=9, padx=(0, 10))
        self._alan(f, "ulke", "Ülke", 3, 1, genislik=8, padx=0, tur=ttk.Combobox, values=ULKELER,
                   style="Yesil.TCombobox")

        self._kart_ciz()
        kart_no.focus_set()

    def _saglayici_kutusu(self, ust, ad, i):
        kutu = tk.Frame(ust, bg="white", padx=4, pady=7, highlightthickness=1, cursor="hand2")
        kutu.grid(row=i // 3, column=i % 3, sticky="nsew", padx=(0 if i % 3 == 0 else 6, 0), pady=(0, 6))
        rb = tk.Radiobutton(kutu, variable=self.saglayici, value=ad, bd=0, highlightthickness=0,
                            command=self._saglayici_boya)
        rb.pack(side="left")
        logo = self._logo(ad)
        if logo:
            parcalar = [kutu, rb, tk.Label(kutu, image=logo, bg="white")]
            parcalar[-1].pack(side="left", padx=(6, 0))
            if logo.width() < 40:    # sadece simge olan logolarda ad yanına yazılır (iyzico logosu zaten yazı)
                parcalar.append(tk.Label(kutu, text=ad, bg="white", fg=s.METIN, anchor="w"))
                parcalar[-1].pack(side="left", padx=(6, 0))
        else:   # logo dosyası yoksa renkli baş harf + ad
            tk.Label(kutu, text=ad[0], bg=SAGLAYICI_RENK[ad], fg="white", font="KucukKalin", width=2).pack(
                side="left", padx=(2, 5))
            parcalar = [kutu, rb, tk.Label(kutu, text=ad, bg="white", fg=s.METIN, anchor="w")]
            parcalar[-1].pack(side="left")
        for w in parcalar:
            w.bind("<Button-1>", lambda e: (self.saglayici.set(ad), self._saglayici_boya()))
        return parcalar

    def _logo(self, ad):
        """arayuz/logolar/<ad>.png (küçük harf); Tk görseli silinmesin diye self.logolar'da tutulur."""
        if not hasattr(self, "logolar"):
            self.logolar = {}
        yol = os.path.join(LOGO_KLASORU, ad.lower() + ".png")
        if ad not in self.logolar and os.path.exists(yol):
            try:
                self.logolar[ad] = tk.PhotoImage(file=yol)
            except tk.TclError:          # bozuk dosya: baş harfe dön
                self.logolar[ad] = None
        return self.logolar.get(ad)

    def _saglayici_boya(self):
        for ad, parcalar in self.saglayici_kutulari.items():
            secili = self.saglayici.get() == ad
            renk = s.ACIK_YESIL if secili else "white"
            parcalar[0].config(highlightbackground=s.YESIL if secili else s.KENAR, highlightthickness=2 if secili else 1)
            for w in parcalar:
                w.config(bg=renk)
            parcalar[1].config(activebackground=renk, selectcolor="white")

    def _kart_ciz(self):
        c = self.kart_tuval
        if c is None or not c.winfo_exists():
            return
        rakamlar = "".join(ch for ch in self.v["kart_no"].get() if ch.isdigit())[:16]
        tur = kart_turu_bul(rakamlar) if len(rakamlar) >= 4 or rakamlar.startswith("4") else None
        c.delete("all")
        _yuvarlak_dikdortgen(c, 2, 2, 328, 194, 16, fill="#1f2a44", outline="")
        c.create_rectangle(22, 22, 64, 52, fill="#d4b15a", outline="")
        dolu = (rakamlar + "•" * 16)[:16]
        c.create_text(22, 104, anchor="w", fill="white", font="Kart",
                      text="  ".join(dolu[i:i + 4] for i in range(0, 16, 4)))
        c.create_text(22, 152, text="KART SAHİBİ", fill="#c9d3e6", anchor="w", font="Kucuk")
        c.create_text(22, 170, text=(self.v["kart_sahibi"].get().strip() or "AD SOYAD").upper()[:22],
                      fill="white", anchor="w", font="Kalin")
        c.create_text(132, 152, text="SKT", fill="#c9d3e6", anchor="w", font="Kucuk")
        c.create_text(132, 170, text=self.v["skt"].get().strip() or "AA/YY", fill="white", anchor="w",
                      font="Kalin")
        if tur:     # gerçek logo yok, sadece metin
            c.create_text(306, 164, text=tur.upper() if tur == "Visa" else "MASTERCARD", fill="white",
                          anchor="e", font="KartMarka" if tur == "Visa" else "Kalin")

        for ad, rozet in self.rozet.items():
            aktif = ad == tur
            rozet.config(bg=("#1a3a8f" if ad == "Visa" else "#1f2a22") if aktif else "white",
                         fg="white" if aktif else s.SOLUK, highlightbackground=s.CIZGI if not aktif else rozet.cget("bg"))
        alan = self.alanlar.get("kart_no")
        if not rakamlar:
            bilgi, renk = "", s.SOLUK
        elif tur is None and len(rakamlar) >= 4:
            bilgi, renk = "Sadece Visa ve Mastercard kabul edilir.", s.HATA
        elif len(rakamlar) < 16:
            bilgi, renk = f"Algılanan: {tur}" if tur else "", s.SOLUK
        elif luhn_gecerli(rakamlar):
            bilgi, renk = f"Algılanan: {tur} (BIN {rakamlar[:6]}) · Luhn kontrolü geçti", s.YESIL
        else:
            bilgi, renk = "Kart numarası geçersiz (Luhn kontrolü geçmedi).", s.HATA
        if alan:
            s.kenar_rengi(alan.giris, renk == s.HATA)
            alan.alt.config(text=bilgi, fg=renk)

    def _odeme_ileri(self):
        v = {ad: deg.get() for ad, deg in self.v.items()}
        adres = {k: v[k] for k in ("adres", "il", "ilce", "posta_kodu", "ulke")}
        kart = {"saglayici": self.saglayici.get(), "kart_no": v["kart_no"], "skt": v["skt"], "cvv": v["cvv"]}
        self.rez = self.otel.rezervasyon_olustur(v["ad"], v["soyad"], v["telefon"], v["eposta"], adres,
                                                 self.oda.oda_no, self.giris, self.cikis, self.kisi, kart,
                                                 notu=v["notu"])
        self.v["kart_no"].set("")      # kart bilgisi bellekte de kalmasın
        self.v["cvv"].set("")
        self.goster(4)

    # ------------------------------------------------------------ 5. Onay

    def _onay(self):
        r = self.rez
        bas = tk.Frame(self.icerik, bg=s.ZEMIN)
        bas.pack(anchor="w", pady=(0, 14))
        daire(bas, "✓", True, boyut=34, font="AraBaslik").pack(side="left")
        s.etiket(bas, "Rezervasyonunuz tamamlandı", font="Baslik").pack(side="left", padx=12)
        k = s.kart(self.icerik)
        k.pack(anchor="w", ipadx=60)
        odeme = r.odeme
        tel = r.telefon
        if len(tel) == 11:
            tel = f"{tel[:4]} {tel[4:7]} {tel[7:9]} {tel[9:]}"
        satirlar = [
            ("Rezervasyon No", r.rez_no),
            ("Misafir", f"{r.ad} {r.soyad} · {tel}"),
            ("E-posta", r.eposta),
            ("Oda", f"{r.oda_no} · {self.oda.tip} ({self.oda.kapasite} kişilik)"),
            ("Kişi sayısı", str(r.kisi_sayisi)),
            ("Tarihler", f"{s.tarih(r.giris)} → {s.tarih(r.cikis)} ({r.gece_sayisi} gece)"),
            ("Ödeme", f"{odeme['kart_turu']} •••• {odeme['son4']} · {odeme['saglayici']}"),
            ("İşlem No", odeme["islem_no"]),
            ("Ödenen", s.para(r.toplam_ucret)),
        ]
        for i, (ad, deger) in enumerate(satirlar):
            son = i == len(satirlar) - 1
            s.etiket(k, ad, s.SOLUK, font="Kalin" if son else None).grid(row=i, column=0, sticky="w", pady=3)
            s.etiket(k, deger, font="AraBaslik" if son else ("Kalin" if i == 0 else None)).grid(
                row=i, column=1, sticky="w", padx=(50, 0))


def _yuvarlak_dikdortgen(c, x1, y1, x2, y2, r, **kw):
    noktalar = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(noktalar, smooth=True, **kw)


# ---------------------------------------------------------------- Rezervasyonlarım

SUTUNLAR = [("Rez. No", 110), ("Oda", 180), ("Giriş", 130), ("Çıkış", 130), ("Tutar", 110), ("Durum", 130),
            ("", 110)]


class Rezervasyonlarim(tk.Frame):
    def __init__(self, uyg, anahtar=""):
        super().__init__(uyg, bg=s.ZEMIN)
        self.uyg, self.otel = uyg, uyg.otel
        self.secili = None

        alt_kap = tk.Frame(self, bg="white")
        alt_kap.pack(side="bottom", fill="x")
        tk.Frame(alt_kap, bg=s.KENAR, height=1).pack(fill="x")
        alt = tk.Frame(alt_kap, bg="white", padx=40, pady=16)
        alt.pack(fill="x")
        s.baglanti(alt, "Ana menüye dön", uyg.acilis).pack(side="left")
        s.etiket(alt, "Geçmiş tarihli rezervasyonlar iptal edilemez.", s.SOLUK).pack(side="right")

        govde = tk.Frame(self, bg=s.ZEMIN, padx=40, pady=20)
        govde.pack(fill="both", expand=True)
        s.etiket(govde, "Rezervasyonlarım", font="Baslik").pack(anchor="w", pady=(0, 14))
        ara = s.kart(govde, padx=18, pady=14)
        ara.pack(fill="x")
        self.telefon, self.rez_no = tk.StringVar(), tk.StringVar()
        (self.rez_no if anahtar.upper().startswith("R") else self.telefon).set(anahtar)
        self.alan_tel = s.Alan(ara, "Telefon", self.telefon, 0, 0, genislik=26, padx=(0, 14))
        self.alan_rez = s.Alan(ara, "veya Rezervasyon No", self.rez_no, 0, 1, genislik=16, padx=(0, 14))
        s.ana_buton(ara, "Getir", self.getir).grid(row=0, column=2, sticky="w", pady=(8, 0))
        for alan in (self.alan_tel, self.alan_rez):
            alan.giris.bind("<Return>", lambda e: self.getir())

        self.mesaj = s.etiket(govde, "", s.SOLUK)
        self.mesaj.pack(side="bottom", anchor="w", pady=(8, 0))
        tablo = tk.Frame(govde, bg="white", highlightthickness=1, highlightbackground=s.KENAR)
        tablo.pack(fill="both", expand=True, pady=(14, 0))
        self._satir(tablo, [b for b, _ in SUTUNLAR], baslik=True)
        self.liste = s.KaydirmaliAlan(tablo, "white")
        self.liste.pack(fill="both", expand=True)
        self.alan_tel.giris.focus_set()
        if anahtar:
            self.getir()

    def _satir(self, ust, degerler, baslik=False, durum=None, rez=None):
        bg = s.ZEMIN if baslik else "white"
        satir = tk.Frame(ust, bg=bg, padx=14)
        satir.pack(fill="x")
        for i, ((_, genislik), deger) in enumerate(zip(SUTUNLAR, degerler)):
            satir.columnconfigure(i, minsize=genislik)
            if i == 6:
                if deger:
                    tk.Button(satir, text="İptal Et", command=lambda: self.iptal(rez), bg="white", fg=s.HATA,
                              activebackground="#fbeceb", activeforeground=s.HATA, relief="flat", bd=0,
                              highlightthickness=1, highlightbackground="#d79a94", padx=12, pady=2,
                              cursor="hand2").grid(row=0, column=i, sticky="w", pady=4)
                continue
            renk = s.YESIL if durum == "Aktif" and i == 5 else (s.SOLUK if durum and durum != "Aktif" else s.METIN)
            lbl = tk.Label(satir, text=deger, bg=bg, fg=renk, anchor="w",
                           font="Kalin" if baslik or (i == 5 and durum == "Aktif") else "Normal")
            lbl.grid(row=0, column=i, sticky="we", pady=9)
            if rez:
                lbl.bind("<Button-1>", lambda e: self._sec(rez.rez_no))
        tk.Frame(ust, bg=s.PASIF, height=1).pack(fill="x")
        return satir

    def _sec(self, rez_no):
        self.secili = rez_no
        for no, satir in self.satirlar.items():
            renk = "#dff0e4" if no == rez_no else "white"
            satir.config(bg=renk)
            for w in satir.winfo_children():
                if isinstance(w, tk.Label):
                    w.config(bg=renk)

    def getir(self, bilgi=""):
        for w in self.liste.ic.winfo_children():
            w.destroy()
        self.satirlar = {}
        self.alan_tel.hata()
        self.alan_rez.hata()
        anahtar = self.rez_no.get().strip() or self.telefon.get()
        try:
            rezler = self.otel.musteri_rezervasyonlari(anahtar)
        except ValueError as e:
            (self.alan_rez if self.rez_no.get().strip() else self.alan_tel).hata(str(e))
            self.mesaj.config(text="")
            return
        for r in rezler:
            try:
                tip = self.otel.oda_bul(r.oda_no).tip.replace(" Kişilik", "")
                oda = f"{r.oda_no} · {tip}"
            except ValueError:          # oda sonradan silinmiş olabilir
                oda = str(r.oda_no)
            durum = self.otel.durum_metni(r)
            self.satirlar[r.rez_no] = self._satir(self.liste.ic, [
                r.rez_no, oda, s.tarih(r.giris), s.tarih(r.cikis), s.para(r.toplam_ucret), durum,
                durum == "Aktif"], durum=durum, rez=r)
        if self.secili in self.satirlar:
            self._sec(self.secili)
        self.mesaj.config(text=bilgi or f"{len(rezler)} rezervasyon bulundu.", fg=s.YESIL if bilgi else s.SOLUK)

    def iptal(self, r):
        self._sec(r.rez_no)
        if not s.onay_sor(self, "İptal onayı", r.rez_no, " numaralı rezervasyon iptal edilsin mi?",
                          f"Oda {r.oda_no}, {r.giris:%d.%m} – {s.tarih(r.cikis)} için tekrar müsait olacak.",
                          evet="Evet, iptal et"):
            return
        try:
            self.otel.rezervasyon_iptal(r.rez_no, musteri=True)
        except ValueError as e:
            self.mesaj.config(text=str(e), fg=s.HATA)
            return
        self.getir(f"{r.rez_no} iptal edildi.")
