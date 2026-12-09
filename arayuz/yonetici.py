"""Yönetici paneli (taslak: Seçenek 1, klasik ttk): giriş penceresi ve Odalar / Rezervasyonlar / Raporlar sekmeleri.

Uyarılar alttaki şeritte kırmızı, bilgi mesajları gri gösterilir.
"""
import tkinter as tk
from collections import Counter
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk

from modeller import ODA_TIPLERI
from rapor import excel_raporu_yaz

from . import stil as s


class GirisPenceresi(tk.Toplevel):
    def __init__(self, uyg, basarili):
        super().__init__(uyg)
        self.uyg, self.basarili = uyg, basarili
        self.title("Yönetici Girişi")
        self.configure(bg=s.Y_ZEMIN)
        self.resizable(False, False)
        self.transient(uyg)
        f = ttk.Frame(self, padding=(22, 18))
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Otel Rezervasyon – Yönetici", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.kullanici, self.sifre = tk.StringVar(), tk.StringVar()
        ttk.Label(f, text="Kullanıcı adı").grid(row=1, column=0, sticky="w", pady=6)
        ilk = ttk.Entry(f, textvariable=self.kullanici, width=26)
        ilk.grid(row=1, column=1, pady=6, padx=(24, 0))
        ttk.Label(f, text="Şifre").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(f, textvariable=self.sifre, width=26, show="•").grid(row=2, column=1, pady=6, padx=(24, 0))
        self.hata = ttk.Label(f, text="", style="Hata.TLabel")
        self.hata.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        dugmeler = ttk.Frame(f)
        dugmeler.grid(row=4, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(dugmeler, text="Vazgeç", command=self.destroy).pack(side="left", padx=8)
        ttk.Button(dugmeler, text="Giriş", command=self.giris, default="active").pack(side="left")
        self.bind("<Return>", lambda e: self.giris())
        self.bind("<Escape>", lambda e: self.destroy())
        s.ortala(self, uyg)
        self.grab_set()
        ilk.focus_set()

    def giris(self):
        try:
            self.uyg.otel.admin_dogrula(self.kullanici.get(), self.sifre.get())
        except ValueError as e:
            self.hata.config(text=str(e))
            self.sifre.set("")
            return
        self.destroy()
        self.basarili()


class YoneticiPaneli(tk.Frame):
    def __init__(self, uyg):
        super().__init__(uyg, bg=s.Y_ZEMIN)
        self.uyg, self.otel = uyg, uyg.otel

        self.durum_cizgi = tk.Frame(self, height=2, bg="#d0d0d0")
        self.durum = tk.Label(self, anchor="w", padx=12, pady=5)
        self.durum.pack(side="bottom", fill="x")
        self.durum_cizgi.pack(side="bottom", fill="x")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True, padx=12, pady=(10, 10))
        self.sekmeler = [OdalarSekmesi(self.defter, self), RezervasyonlarSekmesi(self.defter, self),
                         RaporlarSekmesi(self.defter, self)]
        for sekme, ad in zip(self.sekmeler, ["Odalar", "Rezervasyonlar", "Raporlar"]):
            self.defter.add(sekme, text=ad)
        # Menü çubuğu yok; çıkış düğmesi sekmelerin hizasında sağ üstte
        ttk.Button(self, text="Çıkış Yap", command=uyg.acilis).place(relx=1, x=-12, y=8, anchor="ne")
        # Bir sekmedeki değişiklik (oda silme, iptal) diğerine geçince görünsün
        self.defter.bind("<<NotebookTabChanged>>", lambda e: self._sekme_degisti())
        self.mesaj(f"Giriş yapıldı. {len(self.otel.odalar)} oda, "
                   f"{len(self.otel.aktif_rezervasyonlar())} aktif rezervasyon yüklendi.")

    def _sekme_degisti(self):
        sekme = self.sekmeler[self.defter.index("current")]
        sekme.yenile()
        self.mesaj(sekme.durum_metni)

    def mesaj(self, metin, hata=False):
        if hata:
            self.durum.config(text="Uyarı: " + metin, bg=s.UYARI_ZEMIN, fg=s.UYARI_METIN, font="Kalin")
            self.durum_cizgi.config(bg=s.UYARI_CIZGI)
        else:
            self.durum.config(text=metin, bg=s.Y_ZEMIN, fg="#1a1a1a", font="Normal")
            self.durum_cizgi.config(bg="#d0d0d0")

    def calistir(self, islem, basari_mesaji):
        """islem() ValueError fırlatırsa kırmızı uyarı; yoksa gri bilgi ve tüm sekmeler yenilenir."""
        try:
            islem()
        except ValueError as e:
            self.mesaj(str(e), hata=True)
            return False
        for sekme in self.sekmeler:
            sekme.yenile()
        self.mesaj(basari_mesaji)
        return True


# ---------------------------------------------------------------- Odalar

class OdalarSekmesi(ttk.Frame):
    durum_metni = ""

    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel

        filtre = ttk.Frame(self)
        filtre.pack(fill="x", pady=(0, 10))
        ttk.Label(filtre, text="Tip").pack(side="left")
        self.tip_filtre = ttk.Combobox(filtre, values=["Hepsi"] + ODA_TIPLERI, state="readonly", width=14)
        self.tip_filtre.set("Hepsi")
        self.tip_filtre.pack(side="left", padx=(6, 12))
        self.tip_filtre.bind("<<ComboboxSelected>>", lambda e: self.yenile())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        self.ara.trace_add("write", lambda *_: self.yenile())
        ttk.Entry(filtre, textvariable=self.ara, width=18).pack(side="left", padx=6)
        self.sayi = ttk.Label(filtre, style="Soluk.TLabel")
        self.sayi.pack(side="right")

        cerceve, self.agac = s.tablo(self, [
            ("no", "Oda No", 100), ("tip", "Tip", 130), ("kap", "Kapasite", 110),
            ("fiyat", "Gecelik Fiyat", 150), ("ozellik", "Özellikler", 260), ("rez", "Aktif Rez.", 120)],
            yukseklik=10)
        cerceve.pack(fill="both", expand=True)
        self.agac.bind("<<TreeviewSelect>>", lambda e: self.secildi())

        self.form = ttk.LabelFrame(self, text="Oda Bilgileri", padding=(12, 4, 12, 10))
        self.form.pack(fill="x", pady=(14, 0))
        self.v = {ad: tk.StringVar() for ad in ("no", "tip", "kap", "fiyat", "ozellik")}
        for i, (ad, baslik, genislik) in enumerate([("no", "Oda No", 8), ("tip", "Tip", 13), ("kap", "Kapasite", 6),
                                                    ("fiyat", "Gecelik (TL)", 10), ("ozellik", "Özellikler", 15)]):
            ttk.Label(self.form, text=baslik).grid(row=0, column=i, sticky="w", padx=(0, 10))
            if ad == "tip":
                w = ttk.Combobox(self.form, textvariable=self.v[ad], values=ODA_TIPLERI, state="readonly",
                                 width=genislik)
            elif ad == "kap":
                w = ttk.Spinbox(self.form, textvariable=self.v[ad], from_=1, to=10, width=genislik)
            else:
                w = ttk.Entry(self.form, textvariable=self.v[ad], width=genislik)
            w.grid(row=1, column=i, sticky="w", padx=(0, 10))
        self.form.columnconfigure(5, weight=1)
        dugmeler = ttk.Frame(self.form)
        dugmeler.grid(row=1, column=6, sticky="e")
        for metin, komut, stil in [("Ekle", self.ekle, "TButton"), ("Güncelle", self.guncelle, "TButton"),
                                   ("Sil", self.sil, "Tehlike.TButton"), ("Temizle", self.temizle, "TButton")]:
            ttk.Button(dugmeler, text=metin, command=komut, style=stil).pack(side="left", padx=(6, 0))
        self.yenile()

    def yenile(self):
        tip, ara = self.tip_filtre.get(), self.ara.get().strip().lower()
        aktif = Counter(r.oda_no for r in self.otel.aktif_rezervasyonlar())
        odalar = [o for o in self.otel.odalar
                  if (tip == "Hepsi" or o.tip == tip)
                  and (ara in str(o.oda_no) or ara in o.tip.lower() or ara in o.ozellikler.lower())]
        secili = self.agac.selection()
        self.agac.delete(*self.agac.get_children())
        for o in odalar:
            self.agac.insert("", "end", iid=str(o.oda_no), values=(
                o.oda_no, o.tip, o.kapasite, s.para(o.gecelik_fiyat), o.ozellikler, aktif[o.oda_no]))
        if secili and self.agac.exists(secili[0]):
            self.agac.selection_set(secili[0])
        self.sayi.config(text=f"{len(odalar)} oda")

    def secildi(self):
        secili = self.agac.selection()
        if not secili:
            return
        o = self.otel.oda_bul(secili[0])
        for ad, deger in zip(("no", "tip", "kap", "fiyat", "ozellik"),
                             (o.oda_no, o.tip, o.kapasite, o.gecelik_fiyat, o.ozellikler)):
            self.v[ad].set(deger)
        self.form.config(text=f"Oda Bilgileri (seçili: {o.oda_no})")

    def _alanlar(self):
        return [self.v[ad].get() for ad in ("no", "tip", "kap", "fiyat", "ozellik")]

    def ekle(self):
        if self.panel.calistir(lambda: self.otel.oda_ekle(*self._alanlar()),
                               f"{self.v['no'].get().strip()} numaralı oda eklendi."):
            self.agac.selection_set(self.v["no"].get().strip())

    def guncelle(self):
        self.panel.calistir(lambda: self.otel.oda_guncelle(*self._alanlar()),
                            f"{self.v['no'].get().strip()} numaralı oda güncellendi.")

    def sil(self):
        no = self.v["no"].get().strip()
        if not no:
            self.panel.mesaj("Silmek için listeden bir oda seçin.", hata=True)
            return
        if any(str(r.oda_no) == no for r in self.otel.aktif_rezervasyonlar()):
            self.panel.mesaj(f"{no} numaralı odanın aktif rezervasyonu var, silinemez.", hata=True)
            return
        if not messagebox.askyesno("Oda sil", f"{no} numaralı oda silinsin mi?", parent=self):
            return
        if self.panel.calistir(lambda: self.otel.oda_sil(no), f"{no} numaralı oda silindi."):
            self.temizle()

    def temizle(self):
        for v in self.v.values():
            v.set("")
        self.agac.selection_remove(*self.agac.selection())
        self.form.config(text="Oda Bilgileri")


# ---------------------------------------------------------------- Rezervasyonlar

class RezervasyonlarSekmesi(ttk.Frame):
    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel
        self.durum_metni = ""

        filtre = ttk.Frame(self)
        filtre.pack(fill="x", pady=(0, 10))
        ttk.Label(filtre, text="Durum").pack(side="left")
        self.durum = ttk.Combobox(filtre, values=["Hepsi", "Aktif", "İptal"], state="readonly", width=12)
        self.durum.set("Hepsi")
        self.durum.pack(side="left", padx=(6, 12))
        self.durum.bind("<<ComboboxSelected>>", lambda e: self._filtrele())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        ara = ttk.Entry(filtre, textvariable=self.ara, width=20)
        ara.pack(side="left", padx=6)
        ara.bind("<Return>", lambda e: self._filtrele())
        ttk.Button(filtre, text="Filtrele", command=self._filtrele).pack(side="left", padx=6)
        for metin, komut, stil in [("Rezervasyonu İptal Et", self.iptal, "Tehlike.TButton"),
                                   ("Güncelle", self.guncelle, "TButton"), ("Detay", self.detay, "TButton")]:
            ttk.Button(filtre, text=metin, command=komut, style=stil).pack(side="right", padx=(8, 0))

        ozet = ttk.LabelFrame(self, text="Özet", padding=(12, 4, 12, 8))
        ozet.pack(side="bottom", fill="x", pady=(14, 0))
        self.ozet = {}
        for ad, baslik in [("oda", "Toplam oda:"), ("dolu", "Bugün dolu:"), ("doluluk", "Doluluk:"),
                           ("aktif", "Aktif rezervasyon:"), ("gelir", "Toplam gelir (iptaller hariç):")]:
            ttk.Label(ozet, text=baslik).pack(side="left")
            self.ozet[ad] = ttk.Label(ozet, style="Kalin.TLabel")
            self.ozet[ad].pack(side="left", padx=(4, 30))

        cerceve, self.agac = s.tablo(self, [
            ("no", "Rez. No", 90), ("musteri", "Müşteri", 160), ("oda", "Oda", 70), ("giris", "Giriş", 130),
            ("cikis", "Çıkış", 130), ("gece", "Gece", 70), ("tutar", "Tutar", 110), ("durum", "Durum", 90)],
            yukseklik=10)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("iptal", foreground=s.PASIF_SATIR)
        self.agac.bind("<Double-1>", lambda e: self.detay())
        self.yenile()

    def _filtrele(self):
        self.yenile()
        self.panel.mesaj(self.durum_metni)

    def yenile(self):
        durum = self.durum.get()
        rezler = [r for r in self.otel.rezervasyon_ara(self.ara.get())
                  if durum == "Hepsi" or r.durum == durum]
        rezler.sort(key=lambda r: r.giris, reverse=True)
        secili = self.agac.selection()
        self.agac.delete(*self.agac.get_children())
        for r in rezler:
            self.agac.insert("", "end", iid=r.rez_no, tags=() if r.aktif_mi else ("iptal",), values=(
                r.rez_no, f"{r.ad} {r.soyad}", r.oda_no, s.tarih(r.giris), s.tarih(r.cikis),
                r.gece_sayisi, s.para(r.toplam_ucret), r.durum))
        if secili and self.agac.exists(secili[0]):
            self.agac.selection_set(secili[0])
            self.agac.see(secili[0])
        self.durum_metni = f"{len(rezler)} kayıt listelendi · veriler: rezervasyonlar.json"
        self.ozet["oda"].config(text=len(self.otel.odalar))
        self.ozet["dolu"].config(text=len(self.otel.dolu_odalar()))
        self.ozet["doluluk"].config(text=s.yuzde(self.otel.doluluk_orani()))
        self.ozet["aktif"].config(text=len(self.otel.aktif_rezervasyonlar()))
        self.ozet["gelir"].config(text=s.para(self.otel.toplam_gelir()))

    def _secili(self):
        secili = self.agac.selection()
        if not secili:
            self.panel.mesaj("Önce listeden bir rezervasyon seçin.", hata=True)
            return None
        return self.otel.rezervasyon_bul(secili[0])

    def detay(self):
        r = self._secili()
        if r is None:
            return
        a, o = r.adres, r.odeme
        adres = ", ".join(x for x in (a.get("adres"), a.get("ilce"), a.get("il"), a.get("posta_kodu"),
                                      a.get("ulke")) if x) or "-"
        odeme = f"{o['kart_turu']} •••• {o['son4']} · {o['saglayici']} · {o['islem_no']}" if o else "-"
        try:
            oda = self.otel.oda_bul(r.oda_no)
            oda_metni = f"{r.oda_no} · {oda.tip} ({oda.kapasite} kişilik)"
        except ValueError:          # oda sonradan silinmiş olabilir
            oda_metni = f"{r.oda_no} (silinmiş oda)"
        messagebox.showinfo(f"Rezervasyon {r.rez_no}", "\n".join([
            f"Müşteri: {r.ad} {r.soyad}",
            f"Telefon: {r.telefon}",
            f"E-posta: {r.eposta or '-'}",
            f"Fatura adresi: {adres}",
            f"Oda: {oda_metni}",
            f"Kişi sayısı: {r.kisi_sayisi}",
            f"Tarihler: {s.tarih(r.giris)} → {s.tarih(r.cikis)} ({r.gece_sayisi} gece)",
            f"Tutar: {s.para(r.toplam_ucret)}",
            f"Ödeme: {odeme}",
            f"Not: {r.notu or '-'}",
            f"Durum: {r.durum}"]), parent=self)

    def guncelle(self):
        r = self._secili()
        if r is not None:
            GuncellePenceresi(self, r)

    def iptal(self):
        r = self._secili()
        if r is None:
            return
        if not messagebox.askyesno("İptal onayı", f"{r.rez_no} ({r.ad} {r.soyad}, oda {r.oda_no}) "
                                   f"iptal edilsin mi?\nOda bu tarihler için tekrar boşa çıkar.",
                                   icon="warning", default="no", parent=self):
            return
        self.panel.calistir(lambda: self.otel.rezervasyon_iptal(r.rez_no),
                            f"{r.rez_no} iptal edildi; oda {r.oda_no} bu tarihlerde tekrar müsait.")


class GuncellePenceresi(tk.Toplevel):
    def __init__(self, sekme, rez):
        super().__init__(sekme)
        self.sekme, self.rez = sekme, rez
        self.title(f"Rezervasyon Güncelle – {rez.rez_no}")
        self.configure(bg=s.Y_ZEMIN)
        self.resizable(False, False)
        self.transient(sekme.winfo_toplevel())
        f = ttk.Frame(self, padding=18)
        f.pack()
        ttk.Label(f, text=f"{rez.rez_no} · {rez.ad} {rez.soyad}", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.v = {"oda": tk.StringVar(value=rez.oda_no), "giris": tk.StringVar(value=s.tarih(rez.giris)),
                  "cikis": tk.StringVar(value=s.tarih(rez.cikis)), "kisi": tk.StringVar(value=rez.kisi_sayisi)}
        odalar = [o.oda_no for o in sekme.otel.odalar]
        for i, (ad, baslik) in enumerate([("oda", "Oda No"), ("giris", "Giriş (GG.AA.YYYY)"),
                                          ("cikis", "Çıkış (GG.AA.YYYY)"), ("kisi", "Kişi sayısı")]):
            ttk.Label(f, text=baslik).grid(row=i + 1, column=0, sticky="w", pady=4)
            if ad == "oda":
                w = ttk.Combobox(f, textvariable=self.v[ad], values=odalar, width=14)
            else:
                w = ttk.Entry(f, textvariable=self.v[ad], width=16)
            w.grid(row=i + 1, column=1, sticky="w", padx=(14, 0), pady=4)
        ttk.Label(f, text="Ücret yeni oda ve tarihlere göre yeniden hesaplanır.", style="Soluk.TLabel").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.hata = ttk.Label(f, style="Hata.TLabel", wraplength=320)
        self.hata.grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        d = ttk.Frame(f)
        d.grid(row=7, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(d, text="Vazgeç", command=self.destroy).pack(side="left", padx=8)
        ttk.Button(d, text="Kaydet", command=self.kaydet, default="active").pack(side="left")
        self.bind("<Return>", lambda e: self.kaydet())
        self.bind("<Escape>", lambda e: self.destroy())
        s.ortala(self, sekme.winfo_toplevel())
        self.grab_set()

    def kaydet(self):
        try:
            r = self.sekme.otel.rezervasyon_guncelle(self.rez.rez_no, *(self.v[k].get() for k in
                                                                        ("oda", "giris", "cikis", "kisi")))
        except ValueError as e:
            self.hata.config(text=str(e))
            return
        self.destroy()
        self.sekme.panel.calistir(lambda: None, f"{r.rez_no} güncellendi. Yeni tutar: {s.para(r.toplam_ucret)}.")


# ---------------------------------------------------------------- Raporlar

class RaporlarSekmesi(ttk.Frame):
    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel
        self.durum_metni = ""
        bugun = self.otel.bugun
        ay_sonu = (bugun.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)

        donem = ttk.LabelFrame(self, text="Dönem", padding=(12, 4, 12, 10))
        donem.pack(fill="x")
        self.bas = tk.StringVar(value=s.tarih(bugun.replace(day=1)))
        self.bit = tk.StringVar(value=s.tarih(ay_sonu))
        ttk.Label(donem, text="Başlangıç").pack(side="left")
        ttk.Entry(donem, textvariable=self.bas, width=12).pack(side="left", padx=(6, 14))
        ttk.Label(donem, text="Bitiş").pack(side="left")
        ttk.Entry(donem, textvariable=self.bit, width=12).pack(side="left", padx=(6, 14))
        ttk.Button(donem, text="Hesapla", command=self._hesapla).pack(side="left")
        ttk.Button(donem, text="Excel'e Aktar", command=self._excel).pack(side="left", padx=(8, 0))

        kartlar = ttk.Frame(self)
        kartlar.pack(fill="x", pady=14)
        self.kart = {}
        for i, (ad, baslik) in enumerate([("gelir", "Toplam Gelir"), ("bugun", "Bugünkü Doluluk"),
                                          ("donem", "Dönem Doluluğu"), ("rez", "Rezervasyon"),
                                          ("iptal", "İptal")]):
            k = ttk.LabelFrame(kartlar, text=baslik, padding=(12, 2, 12, 8))
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            kartlar.columnconfigure(i, weight=1, uniform="k")
            deger = ttk.Label(k, style="Buyuk.TLabel")
            deger.pack(anchor="w")
            alt = ttk.Label(k, style="Soluk.TLabel")
            alt.pack(anchor="w")
            self.kart[ad] = (deger, alt)

        cerceve, self.agac = s.tablo(self, [
            ("tip", "Oda Tipi", 190), ("oda", "Oda Sayısı", 200), ("gece", "Dolu Gece", 200),
            ("doluluk", "Doluluk", 150), ("gelir", "Gelir", 190)], yukseklik=8)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("toplam", font="Kalin", background=s.Y_BASLIK)
        self.yenile()

    def _hesapla(self):
        if self.yenile():
            self.panel.mesaj(self.durum_metni)

    def _excel(self):
        try:
            self.otel.donem_raporu(self.bas.get(), self.bit.get())     # tarihleri önce doğrula
        except ValueError as e:
            self.panel.mesaj(str(e), hata=True)
            return
        ad = f"otel-raporu-{self.bas.get()}-{self.bit.get()}.xlsx".replace("/", ".")
        yol = filedialog.asksaveasfilename(parent=self, title="Excel raporunu kaydet", initialfile=ad,
                                           defaultextension=".xlsx", filetypes=[("Excel dosyası", "*.xlsx")])
        if not yol:
            return
        try:
            excel_raporu_yaz(self.otel, self.bas.get(), self.bit.get(), yol)
        except (ValueError, OSError) as e:
            self.panel.mesaj(f"Rapor kaydedilemedi: {e}", hata=True)
            return
        self.panel.mesaj(f"Rapor kaydedildi: {yol}")

    def yenile(self):
        try:
            r = self.otel.donem_raporu(self.bas.get(), self.bit.get())
        except ValueError as e:
            self.panel.mesaj(str(e), hata=True)
            return False
        bugun = self.otel.bugun
        self.kart["gelir"][0].config(text=s.para(r["gelir"]))
        self.kart["gelir"][1].config(text="iptaller hariç")
        self.kart["bugun"][0].config(text=s.yuzde(self.otel.doluluk_orani()))
        self.kart["bugun"][1].config(text=f"{len(self.otel.dolu_odalar())} / {len(self.otel.odalar)} oda "
                                          f"({bugun.strftime('%d.%m')})")
        self.kart["donem"][0].config(text=s.yuzde(r["doluluk"]))
        self.kart["donem"][1].config(text=f"{r['dolu_gece']} / {r['oda_gece']} oda-gece")
        self.kart["rez"][0].config(text=r["rezervasyon"])
        self.kart["rez"][1].config(text=f"{r['aktif']} aktif")
        self.kart["iptal"][0].config(text=r["iptal"])
        self.kart["iptal"][1].config(text=f"{s.para(r['iptal_tutari'])} gelire girmedi")

        self.agac.delete(*self.agac.get_children())
        for t in r["tipler"]:
            self.agac.insert("", "end", values=(t["tip"], t["oda_sayisi"], t["dolu_gece"],
                                                s.yuzde(t["doluluk"]), s.para(t["gelir"])))
        self.agac.insert("", "end", tags=("toplam",), values=(
            "Toplam", len(self.otel.odalar), r["dolu_gece"], s.yuzde(r["doluluk"]), s.para(r["gelir"])))
        self.durum_metni = f"Rapor {datetime.now():%d.%m.%Y %H:%M} tarihinde hesaplandı"
        return True
