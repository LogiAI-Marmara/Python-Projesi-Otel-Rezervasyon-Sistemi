"""Yönetici paneli (klasik ttk): giriş penceresi ve Odalar / Rezervasyonlar / Raporlar sekmeleri.

Uyarılar alttaki şeritte kırmızı, bilgi mesajları gri gösterilir.
"""
import tkinter as tk
from collections import Counter
from datetime import datetime, timedelta
from tkinter import messagebox, ttk

from modeller import ODA_TIPLERI

from . import stil as s


class GirisPenceresi(tk.Toplevel):
    def __init__(self, uyg, basarili):
        super().__init__(uyg)
        self.uyg, self.basarili = uyg, basarili
        self.title("Yönetici Girişi")
        self.resizable(False, False)
        self.transient(uyg)
        f = ttk.Frame(self, padding=18)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Otel Rezervasyon – Yönetici", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        self.kullanici, self.sifre = tk.StringVar(), tk.StringVar()
        ttk.Label(f, text="Kullanıcı adı").grid(row=1, column=0, sticky="w", pady=4)
        ilk = ttk.Entry(f, textvariable=self.kullanici, width=26)
        ilk.grid(row=1, column=1, pady=4)
        ttk.Label(f, text="Şifre").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(f, textvariable=self.sifre, width=26, show="•").grid(row=2, column=1, pady=4)
        self.hata = ttk.Label(f, text="", foreground=s.UYARI_METIN)
        self.hata.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        dugmeler = ttk.Frame(f)
        dugmeler.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(dugmeler, text="Vazgeç", command=self.destroy).pack(side="left", padx=6)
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


class YoneticiPaneli(ttk.Frame):
    def __init__(self, uyg):
        super().__init__(uyg, padding=(8, 6, 8, 0))
        self.uyg, self.otel = uyg, uyg.otel

        menu = tk.Menu(uyg)
        dosya = tk.Menu(menu, tearoff=False)
        dosya.add_command(label="Çıkış Yap", command=uyg.acilis)
        dosya.add_separator()
        dosya.add_command(label="Programı Kapat", command=uyg.destroy)
        menu.add_cascade(label="Dosya", menu=dosya, underline=0)
        menu.add_command(label="Odalar", underline=0, command=lambda: self.defter.select(0))
        menu.add_command(label="Rezervasyonlar", underline=0, command=lambda: self.defter.select(1))
        menu.add_command(label="Raporlar", underline=1, command=lambda: self.defter.select(2))
        uyg.config(menu=menu)

        ust = ttk.Frame(self)
        ust.pack(fill="x")
        ttk.Button(ust, text="Çıkış Yap", command=uyg.acilis).pack(side="right")
        self.durum = tk.Label(self, anchor="w", padx=8, pady=5)
        self.normal_zemin = self.durum.cget("bg")
        self.durum.pack(side="bottom", fill="x", pady=(4, 6))
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True, pady=(4, 0))
        self.sekmeler = [OdalarSekmesi(self.defter, self), RezervasyonlarSekmesi(self.defter, self),
                         RaporlarSekmesi(self.defter, self)]
        for sekme, ad in zip(self.sekmeler, ["Odalar", "Rezervasyonlar", "Raporlar"]):
            self.defter.add(sekme, text=ad)
        # Bir sekmedeki değişiklik (oda silme, iptal) diğerine geçince görünsün
        self.defter.bind("<<NotebookTabChanged>>",
                         lambda e: self.sekmeler[self.defter.index("current")].yenile())
        self.mesaj(f"Giriş yapıldı. {len(self.otel.odalar)} oda, "
                   f"{len(self.otel.aktif_rezervasyonlar())} aktif rezervasyon yüklendi.")

    def mesaj(self, metin, hata=False):
        if hata:
            self.durum.config(text="Uyarı: " + metin, bg=s.UYARI_ZEMIN, fg=s.UYARI_METIN)
        else:
            self.durum.config(text=metin, bg=self.normal_zemin, fg=s.BILGI_METIN)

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
    def __init__(self, defter, panel):
        super().__init__(defter, padding=10)
        self.panel, self.otel = panel, panel.otel

        filtre = ttk.Frame(self)
        filtre.pack(fill="x", pady=(0, 6))
        ttk.Label(filtre, text="Tip").pack(side="left")
        self.tip_filtre = ttk.Combobox(filtre, values=["Hepsi"] + ODA_TIPLERI, state="readonly", width=14)
        self.tip_filtre.set("Hepsi")
        self.tip_filtre.pack(side="left", padx=(4, 12))
        self.tip_filtre.bind("<<ComboboxSelected>>", lambda e: self.yenile())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        self.ara.trace_add("write", lambda *_: self.yenile())
        ttk.Entry(filtre, textvariable=self.ara, width=18).pack(side="left", padx=4)
        self.sayi = ttk.Label(filtre, style="Soluk.TLabel")
        self.sayi.pack(side="right")

        cerceve, self.agac = s.tablo(self, [
            ("no", "Oda No", 90, "center"), ("tip", "Tip", 200, "w"), ("kap", "Kapasite", 90, "center"),
            ("fiyat", "Gecelik Fiyat", 130, "e"), ("rez", "Aktif Rez.", 100, "center")], yukseklik=9)
        cerceve.pack(fill="both", expand=True)
        self.agac.bind("<<TreeviewSelect>>", lambda e: self.secildi())

        self.form = ttk.LabelFrame(self, text="Oda Bilgileri", padding=(12, 6))
        self.form.pack(fill="x", pady=(10, 0))
        self.v = {ad: tk.StringVar() for ad in ("no", "tip", "kap", "fiyat")}
        for i, (ad, baslik) in enumerate([("no", "Oda No"), ("tip", "Tip"), ("kap", "Kapasite"),
                                          ("fiyat", "Gecelik (TL)")]):
            ttk.Label(self.form, text=baslik).grid(row=0, column=i * 2, sticky="w", padx=(0 if i == 0 else 14, 4))
            if ad == "tip":
                w = ttk.Combobox(self.form, textvariable=self.v[ad], values=ODA_TIPLERI, state="readonly", width=14)
            elif ad == "kap":
                w = ttk.Spinbox(self.form, textvariable=self.v[ad], from_=1, to=10, width=6)
            else:
                w = ttk.Entry(self.form, textvariable=self.v[ad], width=10)
            w.grid(row=0, column=i * 2 + 1, sticky="w")
        dugmeler = ttk.Frame(self.form)
        dugmeler.grid(row=1, column=0, columnspan=8, sticky="w", pady=(10, 2))
        for metin, komut in [("Ekle", self.ekle), ("Güncelle", self.guncelle), ("Sil", self.sil),
                             ("Temizle", self.temizle)]:
            ttk.Button(dugmeler, text=metin, command=komut).pack(side="left", padx=(0, 6))
        self.yenile()

    def yenile(self):
        tip, ara = self.tip_filtre.get(), self.ara.get().strip().lower()
        aktif = Counter(r.oda_no for r in self.otel.aktif_rezervasyonlar())
        odalar = [o for o in self.otel.odalar
                  if (tip == "Hepsi" or o.tip == tip) and (ara in str(o.oda_no) or ara in o.tip.lower())]
        secili = self.agac.selection()
        self.agac.delete(*self.agac.get_children())
        for o in odalar:
            self.agac.insert("", "end", iid=str(o.oda_no), values=(
                o.oda_no, o.tip, o.kapasite, s.para(o.gecelik_fiyat), aktif[o.oda_no]))
        if secili and self.agac.exists(secili[0]):
            self.agac.selection_set(secili[0])
        self.sayi.config(text=f"{len(odalar)} / {len(self.otel.odalar)} oda")

    def secildi(self):
        secili = self.agac.selection()
        if not secili:
            return
        o = self.otel.oda_bul(secili[0])
        for ad, deger in zip(("no", "tip", "kap", "fiyat"), (o.oda_no, o.tip, o.kapasite, o.gecelik_fiyat)):
            self.v[ad].set(deger)
        self.form.config(text=f"Oda Bilgileri (seçili: {o.oda_no})")

    def _alanlar(self):
        return [self.v[ad].get() for ad in ("no", "tip", "kap", "fiyat")]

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
        super().__init__(defter, padding=10)
        self.panel, self.otel = panel, panel.otel

        filtre = ttk.Frame(self)
        filtre.pack(fill="x", pady=(0, 6))
        ttk.Label(filtre, text="Durum").pack(side="left")
        self.durum = ttk.Combobox(filtre, values=["Hepsi", "Aktif", "İptal"], state="readonly", width=8)
        self.durum.set("Hepsi")
        self.durum.pack(side="left", padx=(4, 12))
        self.durum.bind("<<ComboboxSelected>>", lambda e: self.yenile())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        ara = ttk.Entry(filtre, textvariable=self.ara, width=20)
        ara.pack(side="left", padx=4)
        ara.bind("<Return>", lambda e: self.yenile())
        ttk.Button(filtre, text="Filtrele", command=self.yenile).pack(side="left", padx=4)
        for metin, komut in [("Rezervasyonu İptal Et", self.iptal), ("Güncelle", self.guncelle),
                             ("Detay", self.detay)]:
            ttk.Button(filtre, text=metin, command=komut).pack(side="right", padx=(6, 0))

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)
        cerceve, self.agac = s.tablo(govde, [
            ("no", "Rez. No", 70, "center"), ("musteri", "Müşteri", 150, "w"), ("oda", "Oda", 50, "center"),
            ("giris", "Giriş", 90, "center"), ("cikis", "Çıkış", 90, "center"), ("gece", "Gece", 45, "center"),
            ("tutar", "Tutar", 90, "e"), ("durum", "Durum", 70, "center")], yukseklik=12)
        cerceve.pack(side="left", fill="both", expand=True)
        self.agac.tag_configure("iptal", foreground=s.UYARI_METIN)
        self.agac.bind("<Double-1>", lambda e: self.detay())

        ozet = ttk.LabelFrame(govde, text="Özet", padding=10)
        ozet.pack(side="right", fill="y", padx=(10, 0))
        self.ozet = {}
        for i, (ad, baslik) in enumerate([("oda", "Toplam oda:"), ("dolu", "Bugün dolu:"),
                                          ("doluluk", "Doluluk:"), ("aktif", "Aktif rezervasyon:"),
                                          ("gelir", "Toplam gelir\n(iptaller hariç):")]):
            ttk.Label(ozet, text=baslik).grid(row=i, column=0, sticky="nw", pady=3)
            self.ozet[ad] = ttk.Label(ozet, style="Kalin.TLabel")
            self.ozet[ad].grid(row=i, column=1, sticky="ne", padx=(12, 0), pady=3)
        self.alt = ttk.Label(self, style="Soluk.TLabel")
        self.alt.pack(anchor="w", pady=(6, 0))
        self.yenile()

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
        self.alt.config(text=f"{len(rezler)} kayıt listelendi · veriler: rezervasyonlar.json")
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
        messagebox.showinfo(f"Rezervasyon {r.rez_no}", "\n".join([
            f"Müşteri: {r.ad} {r.soyad}",
            f"Telefon: {r.telefon}",
            f"E-posta: {r.eposta or '-'}",
            f"Fatura adresi: {adres}",
            f"Oda: {r.oda_no}   Kişi: {r.kisi_sayisi}",
            f"Tarihler: {s.tarih(r.giris)} → {s.tarih(r.cikis)} ({r.gece_sayisi} gece)",
            f"Tutar: {s.para(r.toplam_ucret)}",
            f"Ödeme: {odeme}",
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
        self.resizable(False, False)
        self.transient(sekme.winfo_toplevel())
        f = ttk.Frame(self, padding=16)
        f.pack()
        ttk.Label(f, text=f"{rez.rez_no} · {rez.ad} {rez.soyad}", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.v = {"oda": tk.StringVar(value=rez.oda_no), "giris": tk.StringVar(value=s.tarih(rez.giris)),
                  "cikis": tk.StringVar(value=s.tarih(rez.cikis)), "kisi": tk.StringVar(value=rez.kisi_sayisi)}
        odalar = [o.oda_no for o in sekme.otel.odalar]
        for i, (ad, baslik) in enumerate([("oda", "Oda No"), ("giris", "Giriş (GG.AA.YYYY)"),
                                          ("cikis", "Çıkış (GG.AA.YYYY)"), ("kisi", "Kişi sayısı")]):
            ttk.Label(f, text=baslik).grid(row=i + 1, column=0, sticky="w", pady=3)
            if ad == "oda":
                w = ttk.Combobox(f, textvariable=self.v[ad], values=odalar, width=14)
            else:
                w = ttk.Entry(f, textvariable=self.v[ad], width=16)
            w.grid(row=i + 1, column=1, sticky="w", padx=(10, 0), pady=3)
        ttk.Label(f, text="Ücret yeni oda ve tarihlere göre yeniden hesaplanır.", style="Soluk.TLabel").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.hata = ttk.Label(f, foreground=s.UYARI_METIN, wraplength=300)
        self.hata.grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        d = ttk.Frame(f)
        d.grid(row=7, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(d, text="Vazgeç", command=self.destroy).pack(side="left", padx=6)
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
        super().__init__(defter, padding=10)
        self.panel, self.otel = panel, panel.otel
        bugun = self.otel.bugun
        ay_sonu = (bugun.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)

        donem = ttk.LabelFrame(self, text="Dönem", padding=(10, 6))
        donem.pack(fill="x")
        self.bas = tk.StringVar(value=s.tarih(bugun.replace(day=1)))
        self.bit = tk.StringVar(value=s.tarih(ay_sonu))
        ttk.Label(donem, text="Başlangıç").pack(side="left")
        ttk.Entry(donem, textvariable=self.bas, width=12).pack(side="left", padx=(4, 12))
        ttk.Label(donem, text="Bitiş").pack(side="left")
        ttk.Entry(donem, textvariable=self.bit, width=12).pack(side="left", padx=(4, 12))
        ttk.Button(donem, text="Hesapla", command=self.yenile).pack(side="left")
        ttk.Label(donem, text="(GG.AA.YYYY, iki gün de dahil)", style="Soluk.TLabel").pack(side="left", padx=10)

        kartlar = ttk.Frame(self)
        kartlar.pack(fill="x", pady=10)
        self.kart = {}
        for i, (ad, baslik) in enumerate([("gelir", "Toplam Gelir"), ("bugun", "Bugünkü Doluluk"),
                                          ("donem", "Dönem Doluluğu"), ("rez", "Rezervasyon"),
                                          ("iptal", "İptal")]):
            k = ttk.LabelFrame(kartlar, text=baslik, padding=(10, 4))
            k.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            kartlar.columnconfigure(i, weight=1)
            deger = ttk.Label(k, style="Buyuk.TLabel")
            deger.pack(anchor="w")
            alt = ttk.Label(k, style="Soluk.TLabel")
            alt.pack(anchor="w")
            self.kart[ad] = (deger, alt)

        cerceve, self.agac = s.tablo(self, [
            ("tip", "Oda Tipi", 200, "w"), ("oda", "Oda Sayısı", 110, "center"),
            ("gece", "Dolu Gece", 110, "center"), ("doluluk", "Doluluk", 110, "center"),
            ("gelir", "Gelir", 140, "e")], yukseklik=7)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("toplam", font="Kalin")
        self.alt = ttk.Label(self, style="Soluk.TLabel")
        self.alt.pack(anchor="w", pady=(6, 0))
        self.yenile()

    def yenile(self):
        try:
            r = self.otel.donem_raporu(self.bas.get(), self.bit.get())
        except ValueError as e:
            self.panel.mesaj(str(e), hata=True)
            return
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
        self.alt.config(text=f"{self.bas.get()} – {self.bit.get()} dönemiyle kesişen rezervasyonlar · "
                             f"Rapor {datetime.now():%d.%m.%Y %H:%M} tarihinde hesaplandı")
