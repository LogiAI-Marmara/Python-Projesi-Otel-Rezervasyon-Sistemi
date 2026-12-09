"""Müşteri paneli: 5 adımlı rezervasyon sihirbazı ve Rezervasyonlarım ekranı.

Kontrollerin hepsi Otel sınıfındadır. Bu dosya formu gösterir, Otel'i çağırır ve
gelen ValueError mesajını kırmızı satırda gösterir.
"""
import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, ttk

from modeller import ODA_TIPLERI
from odeme import SAGLAYICILAR, kart_turu_bul, luhn_gecerli
from otel import tarih_coz, ucret_hesapla

from . import stil as s

ADIMLAR = ["Tarih ve Kişi", "Oda Seçimi", "Kişisel Bilgiler", "Ödeme", "Onay"]
FARK_ETMEZ = "Fark etmez"
ALANLAR = ("giris", "cikis", "kisi", "tip", "ad", "soyad", "telefon", "eposta",
           "kart_sahibi", "kart_no", "skt", "cvv", "adres", "il", "ilce", "posta_kodu", "ulke")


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
        for ad in ("kart_no", "kart_sahibi", "skt"):
            self.v[ad].trace_add("write", lambda *_: self._kart_ciz())
        self.odalar, self.oda, self.rez, self.kart_tuval = [], None, None, None

        self.cubuk = tk.Frame(self, bg="white", highlightbackground=s.KENAR, highlightthickness=1)
        self.cubuk.pack(fill="x")
        self.alt = tk.Frame(self, bg=s.ZEMIN, padx=28, pady=14)
        self.alt.pack(side="bottom", fill="x")
        self.geri_btn = s.ikincil_buton(self.alt, "‹ Geri", self.geri)
        self.geri_btn.pack(side="left")
        self.ileri_btn = s.ana_buton(self.alt, "İleri ›", self.ileri)
        self.ileri_btn.pack(side="right")
        self.hata = s.etiket(self.alt, "", s.HATA)
        self.hata.pack(side="left", padx=16, fill="x", expand=True)
        self.icerik = tk.Frame(self, bg=s.ZEMIN, padx=28, pady=16)
        self.icerik.pack(fill="both", expand=True)
        self.uyg.bind("<Return>", lambda e: self.ileri() if self.adim < 4 else None)
        self.bind("<Destroy>", lambda e: self.uyg.unbind("<Return>") if e.widget is self else None)
        self.goster(0)

    # ------------------------------------------------------------ gezinme

    def goster(self, adim):
        self.adim = adim
        for w in list(self.icerik.winfo_children()) + list(self.cubuk.winfo_children()):
            w.destroy()
        self.kart_tuval = None
        self.hata.config(text="")
        self._adim_cubugu()
        [self._tarih, self._oda, self._bilgiler, self._odeme, self._onay][adim]()
        self.geri_btn.config(text="Ana menüye dön" if adim == 0 else "‹ Geri")
        if adim == 3:
            self.ileri_btn.config(text=f"{s.para(self._ucret())} Öde")
        else:
            self.ileri_btn.config(text="İleri ›")
        if adim == 4:
            self.alt.pack_forget()

    def geri(self):
        if self.adim == 0:
            self.uyg.acilis()
        else:
            self.goster(self.adim - 1)

    def ileri(self):
        try:
            [self._tarih_ileri, self._oda_ileri, self._bilgiler_ileri, self._odeme_ileri][self.adim]()
        except ValueError as e:
            self.hata.config(text=str(e))

    def _adim_cubugu(self):
        ic = tk.Frame(self.cubuk, bg="white", pady=12)
        ic.pack()
        for i, ad in enumerate(ADIMLAR):
            if i:
                tk.Frame(ic, bg=s.YESIL if i <= self.adim else s.KENAR, width=36, height=2).pack(side="left", padx=8)
            bitti, simdi = i < self.adim or self.adim == 4, i == self.adim
            tk.Label(ic, text="✓" if bitti else str(i + 1), width=2, font="Kalin",
                     bg=s.YESIL if bitti or simdi else s.PASIF,
                     fg="white" if bitti or simdi else s.SOLUK).pack(side="left")
            tk.Label(ic, text=ad, bg="white", fg=s.METIN if i <= self.adim else s.SOLUK,
                     font="Kalin" if simdi else None).pack(side="left", padx=(6, 0))

    def _ucret(self):
        return ucret_hesapla(self.oda.gecelik_fiyat, self.giris, self.cikis)

    # ------------------------------------------------------------ 1. Tarih ve Kişi

    def _tarih(self):
        k = s.kart(self.icerik)
        k.pack(anchor="nw")
        s.etiket(k, "Konaklama tarihlerinizi girin", font="Baslik").grid(row=0, column=0, columnspan=2, sticky="w")
        ilk = s.alan(k, "Giriş tarihi (GG.AA.YYYY)", self.v["giris"], 1, 0)
        s.alan(k, "Çıkış tarihi (GG.AA.YYYY)", self.v["cikis"], 1, 1)
        s.alan(k, "Kişi sayısı", self.v["kisi"], 2, 0, tur=ttk.Spinbox, from_=1, to=10)
        s.alan(k, "Oda tipi", self.v["tip"], 2, 1, tur=ttk.Combobox, state="readonly",
               values=[FARK_ETMEZ] + ODA_TIPLERI)
        s.etiket(k, "Geçmiş bir tarih seçilemez. Kişi sayısından küçük kapasiteli odalar "
                    "bir sonraki adımda listelenmez.", s.SOLUK, wraplength=480).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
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

    def _ozet_satiri(self):
        gece = (self.cikis - self.giris).days
        return f"{s.tarih(self.giris)} → {s.tarih(self.cikis)} · {gece} gece · {self.kisi} kişi"

    def _oda(self):
        s.etiket(self.icerik, "Uygun bir oda seçin", font="Baslik").pack(anchor="w")
        s.etiket(self.icerik, self._ozet_satiri(), s.SOLUK).pack(anchor="w", pady=(0, 10))
        cerceve, self.agac = s.tablo(self.icerik, [
            ("no", "Oda", 80, "center"), ("tip", "Oda tipi", 220, "w"), ("kap", "Kapasite", 90, "center"),
            ("fiyat", "Gecelik", 120, "e"), ("toplam", "Toplam", 120, "e")], yukseklik=11)
        cerceve.pack(fill="both", expand=True)
        for o in self.odalar:
            self.agac.insert("", "end", iid=str(o.oda_no), values=(
                o.oda_no, o.tip, f"{o.kapasite} kişi", s.para(o.gecelik_fiyat),
                s.para(ucret_hesapla(o.gecelik_fiyat, self.giris, self.cikis))))
        alt = tk.Frame(self.icerik, bg=s.ZEMIN)
        alt.pack(fill="x", pady=(8, 0))
        s.etiket(alt, f"{len(self.odalar)} uygun oda. Bu tarihlerde dolu olan odalar listede gösterilmez.",
                 s.SOLUK).pack(side="left")
        self.ara_toplam = s.etiket(alt, "", font="AraBaslik")
        self.ara_toplam.pack(side="right")
        self.agac.bind("<<TreeviewSelect>>", lambda e: self._oda_secildi())
        self.agac.bind("<Double-1>", lambda e: self.ileri())
        if self.oda:
            self.agac.selection_set(str(self.oda.oda_no))
        self.agac.focus_set()

    def _oda_secildi(self):
        secili = self.agac.selection()
        if secili:
            self.oda = next(o for o in self.odalar if str(o.oda_no) == secili[0])
            self.ara_toplam.config(text=f"Ara toplam: {s.para(self._ucret())}")

    def _oda_ileri(self):
        if not self.agac.selection():
            raise ValueError("Lütfen listeden bir oda seçin.")
        self.goster(2)

    # ------------------------------------------------------------ 3. Kişisel Bilgiler

    def _secim_karti(self, ust):
        k = s.kart(ust, width=300)
        s.etiket(k, "Seçiminiz", font="AraBaslik").pack(anchor="w")
        s.etiket(k, f"Oda {self.oda.oda_no} · {self.oda.tip}").pack(anchor="w", pady=(6, 0))
        s.etiket(k, self._ozet_satiri(), s.SOLUK).pack(anchor="w")
        gece = (self.cikis - self.giris).days
        s.etiket(k, f"{gece} gece × {s.para(self.oda.gecelik_fiyat)}", s.SOLUK).pack(anchor="w")
        tk.Frame(k, bg=s.KENAR, height=1).pack(fill="x", pady=8)
        satir = tk.Frame(k, bg="white")
        satir.pack(fill="x")
        s.etiket(satir, "Toplam").pack(side="left")
        s.etiket(satir, s.para(self._ucret()), s.YESIL, font="Buyuk").pack(side="right")
        return k

    def _bilgiler(self):
        k = s.kart(self.icerik)
        k.pack(side="left", anchor="n", fill="x", expand=True)
        s.etiket(k, "İletişim bilgileriniz", font="Baslik").grid(row=0, column=0, columnspan=2, sticky="w")
        ilk = s.alan(k, "Ad", self.v["ad"], 1, 0)
        s.alan(k, "Soyad", self.v["soyad"], 1, 1)
        s.alan(k, "Telefon (05xxxxxxxxx)", self.v["telefon"], 2, 0)
        s.alan(k, "E-posta", self.v["eposta"], 2, 1)
        s.etiket(k, "Telefon numaranız veya rezervasyon numaranızla rezervasyonunuzu daha sonra "
                    "Rezervasyonlarım ekranında bulabilirsiniz.", s.SOLUK, wraplength=460).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self._secim_karti(self.icerik).pack(side="right", anchor="n", padx=(16, 0))
        ilk.focus_set()

    def _bilgiler_ileri(self):
        self.otel.musteri_bilgisi_kontrol(self.v["ad"].get(), self.v["soyad"].get(),
                                          self.v["telefon"].get(), self.v["eposta"].get())
        self.goster(3)

    # ------------------------------------------------------------ 4. Ödeme (test)

    def _odeme(self):
        sol = s.kart(self.icerik)
        sag = tk.Frame(self.icerik, bg=s.ZEMIN)
        sag.pack(side="right", anchor="n", fill="both", expand=True, padx=(16, 0))
        sol.pack(side="left", anchor="n", fill="y")

        ust = tk.Frame(sol, bg="white")
        ust.grid(row=0, column=0, columnspan=3, sticky="we")
        s.etiket(ust, "Ödeme", font="Baslik").pack(side="left")
        tk.Label(ust, text="TEST MODU · gerçek ödeme alınmaz", bg=s.TEST_ZEMIN, fg=s.TEST_METIN,
                 font="Kalin", padx=8, pady=2).pack(side="left", padx=12)

        self.kart_tuval = tk.Canvas(sol, width=300, height=180, bg="white", highlightthickness=0)
        self.kart_tuval.grid(row=1, column=0, rowspan=4, sticky="n", padx=(0, 18), pady=(10, 0))

        s.etiket(sol, "Ödeme sağlayıcısı", s.SOLUK).grid(row=1, column=1, columnspan=2, sticky="w", pady=(10, 0))
        izgara = tk.Frame(sol, bg="white")
        izgara.grid(row=2, column=1, columnspan=2, sticky="w")
        for i, ad in enumerate(SAGLAYICILAR):
            tk.Radiobutton(izgara, text=ad + ("\n(yönlendirme)" if ad == "PayPal" else ""), value=ad,
                           variable=self.saglayici, indicatoron=False, width=11, height=2, pady=5, bg="white",
                           selectcolor=s.ACIK_YESIL, relief="solid", bd=1, cursor="hand2").grid(
                row=i // 3, column=i % 3, padx=(0, 6), pady=3)
        s.alan(sol, "Kart üzerindeki isim", self.v["kart_sahibi"], 3, 1, sutun_say=2)
        kart_no = s.alan(sol, "Kart numarası", self.v["kart_no"], 4, 1, sutun_say=2)
        self.kart_bilgi = s.etiket(sol, "", s.SOLUK)
        self.kart_bilgi.grid(row=5, column=1, columnspan=2, sticky="w")
        s.alan(sol, "Son kullanma (AA/YY)", self.v["skt"], 6, 1, genislik=10)
        s.alan(sol, "CVV", self.v["cvv"], 6, 2, genislik=6, show="•")
        s.etiket(sol, "Kart türü ilk hanelerden (BIN) anlaşılır. Sadece Visa ve Mastercard.\n"
                      "Kart numarasının tamamı ve CVV kaydedilmez; dosyaya yalnızca son 4 hane yazılır.\n"
                      "Test kartı: 4111 1111 1111 1111 · 5555 5555 5555 4444", s.SOLUK).grid(
            row=7, column=0, columnspan=3, sticky="w", pady=(10, 0))

        adres = s.kart(sag)
        adres.pack(fill="x")
        s.etiket(adres, "Fatura adresi", font="AraBaslik").grid(row=0, column=0, columnspan=2, sticky="w")
        s.alan(adres, "Açık adres", self.v["adres"], 1, 0, sutun_say=2)
        s.alan(adres, "İl", self.v["il"], 2, 0, genislik=12)
        s.alan(adres, "İlçe", self.v["ilce"], 2, 1, genislik=12)
        s.alan(adres, "Posta kodu", self.v["posta_kodu"], 3, 0, genislik=12)
        s.alan(adres, "Ülke", self.v["ulke"], 3, 1, genislik=12)
        self._secim_karti(sag).pack(fill="x", pady=(12, 0))
        self._kart_ciz()
        kart_no.focus_set()

    def _kart_ciz(self):
        c = self.kart_tuval
        if c is None or not c.winfo_exists():
            return
        self.hata.config(text="")      # kart değişti: eski ödeme hatası artık geçerli değil
        rakamlar = "".join(ch for ch in self.v["kart_no"].get() if ch.isdigit())[:16]
        tur = kart_turu_bul(rakamlar) if rakamlar else None
        renk = {"Visa": "#1a3a8f", "Mastercard": "#8a3b12"}.get(tur, "#3d4a42")
        c.delete("all")
        _yuvarlak_dikdortgen(c, 2, 2, 298, 178, 16, fill=renk, outline="")
        c.create_text(20, 22, text="TEST KARTI", fill="#dfe6f5", anchor="w", font="Kucuk")
        if tur:     # gerçek logo yok, sadece metin
            c.create_text(282, 24, text=tur.upper(), fill="white", anchor="e", font="AraBaslik")
        c.create_rectangle(20, 50, 58, 78, fill="#d4b15a", outline="#b8963f")
        dolu = (rakamlar + "•" * 16)[:16]
        c.create_text(20, 110, anchor="w", fill="white", font="Kart",
                      text=" ".join(dolu[i:i + 4] for i in range(0, 16, 4)))
        c.create_text(20, 142, text="KART SAHİBİ", fill="#dfe6f5", anchor="w", font="Kucuk")
        c.create_text(20, 160, text=(self.v["kart_sahibi"].get().strip() or "AD SOYAD").upper()[:24],
                      fill="white", anchor="w", font="Kalin")
        c.create_text(230, 142, text="SKT", fill="#dfe6f5", anchor="w", font="Kucuk")
        c.create_text(230, 160, text=self.v["skt"].get().strip() or "AA/YY", fill="white", anchor="w", font="Kalin")

        if not rakamlar:
            bilgi, renk = "", s.SOLUK
        elif tur is None:
            bilgi, renk = "Sadece Visa ve Mastercard kabul edilir.", s.HATA
        elif len(rakamlar) < 16:
            bilgi, renk = f"Algılanan: {tur}", s.SOLUK
        elif luhn_gecerli(rakamlar):
            bilgi, renk = f"Algılanan: {tur} (BIN {rakamlar[:6]}) · Luhn kontrolü geçti", s.YESIL
        else:
            bilgi, renk = "Kart numarası geçersiz (Luhn kontrolü geçmedi).", s.HATA
        self.kart_bilgi.config(text=bilgi, fg=renk)

    def _odeme_ileri(self):
        v = {ad: deg.get() for ad, deg in self.v.items()}
        adres = {k: v[k] for k in ("adres", "il", "ilce", "posta_kodu", "ulke")}
        kart = {"saglayici": self.saglayici.get(), "kart_no": v["kart_no"], "skt": v["skt"], "cvv": v["cvv"]}
        self.rez = self.otel.rezervasyon_olustur(v["ad"], v["soyad"], v["telefon"], v["eposta"], adres,
                                                 self.oda.oda_no, self.giris, self.cikis, self.kisi, kart)
        self.v["kart_no"].set("")      # kart bilgisi bellekte de kalmasın
        self.v["cvv"].set("")
        self.goster(4)

    # ------------------------------------------------------------ 5. Onay

    def _onay(self):
        r = self.rez
        k = s.kart(self.icerik, padx=28, pady=20)
        k.pack(anchor="n")
        bas = tk.Frame(k, bg="white")
        bas.pack(anchor="w")
        tk.Label(bas, text="✓", bg=s.YESIL, fg="white", font="Baslik", width=2).pack(side="left")
        s.etiket(bas, "Rezervasyonunuz tamamlandı", font="Baslik").pack(side="left", padx=10)
        tablo = tk.Frame(k, bg="white")
        tablo.pack(anchor="w", pady=(14, 0))
        odeme = r.odeme
        satirlar = [
            ("Rezervasyon No", r.rez_no),
            ("Misafir", f"{r.ad} {r.soyad} · {r.telefon}"),
            ("E-posta", r.eposta),
            ("Oda", f"{r.oda_no} · {self.oda.tip}"),
            ("Tarihler", f"{s.tarih(r.giris)} → {s.tarih(r.cikis)} ({r.gece_sayisi} gece, {r.kisi_sayisi} kişi)"),
            ("Fatura adresi", f"{r.adres['adres']}, {r.adres['ilce']}/{r.adres['il']}"),
            ("Ödeme", f"{odeme['kart_turu']} •••• {odeme['son4']} · {odeme['saglayici']} (test)"),
            ("İşlem No", odeme["islem_no"]),
            ("Ödenen", s.para(r.toplam_ucret)),
        ]
        for i, (ad, deger) in enumerate(satirlar):
            s.etiket(tablo, ad, s.SOLUK).grid(row=i, column=0, sticky="w", pady=2)
            s.etiket(tablo, deger, s.YESIL if i in (0, 8) else s.METIN,
                     font="AraBaslik" if i in (0, 8) else None).grid(row=i, column=1, sticky="w", padx=(24, 0))
        s.etiket(k, "İptal etmek için Rezervasyonlarım ekranını kullanın.", s.SOLUK).pack(anchor="w", pady=(14, 0))
        dugmeler = tk.Frame(k, bg="white")
        dugmeler.pack(fill="x", pady=(14, 0))
        s.ana_buton(dugmeler, "Ana menüye dön", self.uyg.acilis).pack(side="right")
        s.ikincil_buton(dugmeler, "Rezervasyonlarım",
                        lambda: self.uyg.rezervasyonlarim(r.rez_no)).pack(side="right", padx=8)


def _yuvarlak_dikdortgen(c, x1, y1, x2, y2, r, **kw):
    noktalar = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(noktalar, smooth=True, **kw)


class Rezervasyonlarim(tk.Frame):
    def __init__(self, uyg, anahtar=""):
        super().__init__(uyg, bg=s.ZEMIN, padx=28, pady=20)
        self.uyg, self.otel = uyg, uyg.otel
        s.etiket(self, "Rezervasyonlarım", font="Baslik").pack(anchor="w")
        ara = tk.Frame(self, bg=s.ZEMIN)
        ara.pack(fill="x", pady=(10, 10))
        s.etiket(ara, "Telefon veya Rezervasyon No", s.SOLUK).pack(side="left")
        self.anahtar = tk.StringVar(value=anahtar)
        giris = ttk.Entry(ara, textvariable=self.anahtar, width=26)
        giris.pack(side="left", padx=10, ipady=2)
        giris.bind("<Return>", lambda e: self.getir())
        s.ana_buton(ara, "Getir", self.getir).pack(side="left")

        cerceve, self.agac = s.tablo(self, [
            ("no", "Rez. No", 90, "center"), ("oda", "Oda", 170, "w"), ("giris", "Giriş", 110, "center"),
            ("cikis", "Çıkış", 110, "center"), ("tutar", "Tutar", 110, "e"), ("durum", "Durum", 110, "center")],
            yukseklik=10)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("İptal", foreground=s.HATA)
        self.agac.tag_configure("Aktif", foreground=s.YESIL)
        self.agac.tag_configure("Tamamlandı", foreground=s.SOLUK)

        self.mesaj = s.etiket(self, "", s.SOLUK)
        self.mesaj.pack(fill="x", pady=(8, 0))
        alt = tk.Frame(self, bg=s.ZEMIN)
        alt.pack(fill="x", pady=(10, 0))
        s.ikincil_buton(alt, "Ana menüye dön", uyg.acilis).pack(side="left")
        s.etiket(alt, "Geçmiş tarihli rezervasyonlar iptal edilemez.", s.SOLUK).pack(side="left", padx=16)
        self.iptal_btn = tk.Button(alt, text="Seçili rezervasyonu iptal et", command=self.iptal, bg="white",
                                   fg=s.HATA, relief="solid", bd=1, padx=16, pady=6, cursor="hand2")
        self.iptal_btn.pack(side="right")
        giris.focus_set()
        if anahtar:
            self.getir()

    def getir(self, bilgi=""):
        self.agac.delete(*self.agac.get_children())
        try:
            rezler = self.otel.musteri_rezervasyonlari(self.anahtar.get())
        except ValueError as e:
            self.mesaj.config(text=str(e), fg=s.HATA)
            return
        for r in rezler:
            try:
                oda = f"{r.oda_no} · {self.otel.oda_bul(r.oda_no).tip}"
            except ValueError:          # oda sonradan silinmiş olabilir
                oda = str(r.oda_no)
            durum = self.otel.durum_metni(r)
            self.agac.insert("", "end", iid=r.rez_no, tags=(durum,), values=(
                r.rez_no, oda, s.tarih(r.giris), s.tarih(r.cikis), s.para(r.toplam_ucret), durum))
        self.agac.selection_set(rezler[0].rez_no)
        self.mesaj.config(text=bilgi or f"{len(rezler)} rezervasyon bulundu.", fg=s.YESIL if bilgi else s.SOLUK)

    def iptal(self):
        secili = self.agac.selection()
        if not secili:
            self.mesaj.config(text="Önce listeden bir rezervasyon seçin.", fg=s.HATA)
            return
        r = self.otel.rezervasyon_bul(secili[0])
        if not messagebox.askyesno(
                "İptal onayı",
                f"{r.rez_no} numaralı rezervasyon iptal edilsin mi?\n\n"
                f"Oda {r.oda_no}, {s.tarih(r.giris)} – {s.tarih(r.cikis)} için tekrar müsait olacak.",
                icon="warning", default="no", parent=self):
            return
        try:
            self.otel.rezervasyon_iptal(r.rez_no, musteri=True)
        except ValueError as e:
            self.mesaj.config(text=str(e), fg=s.HATA)
            return
        self.getir(f"{r.rez_no} iptal edildi.")
