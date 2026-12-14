"""Yönetici paneli: giriş penceresi ve sekmeler.

Sekmeler: Odalar, Rezervasyonlar, Müşteriler, Günlük Durum, Raporlar. Her sekmenin
yenile() metodu tabloyu Otel'deki güncel veriden yeniden doldurur.
Uyarılar alttaki şeritte kırmızı, bilgi mesajları gri gösterilir.
"""
import calendar
import tkinter as tk
from collections import Counter
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from cekirdek.modeller import ODA_TIPLERI
from cekirdek.otel import kucuk_harf, tarih_coz

from . import stil


class GirisPenceresi(tk.Toplevel):
    def __init__(self, uygulama, basarili):
        super().__init__(uygulama)
        self.uygulama, self.basarili = uygulama, basarili
        self.title("Yönetici Girişi")
        self.configure(bg=stil.Y_ZEMIN)
        self.resizable(False, False)
        self.transient(uygulama)
        cerceve = ttk.Frame(self, padding=(22, 18))
        cerceve.pack(fill="both", expand=True)
        ttk.Label(cerceve, text="Otel Rezervasyon – Yönetici", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.kullanici, self.sifre = tk.StringVar(), tk.StringVar()
        ttk.Label(cerceve, text="Kullanıcı adı").grid(row=1, column=0, sticky="w", pady=6)
        ilk = ttk.Entry(cerceve, textvariable=self.kullanici, width=26)
        ilk.grid(row=1, column=1, pady=6, padx=(24, 0))
        ttk.Label(cerceve, text="Şifre").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(cerceve, textvariable=self.sifre, width=26, show="•").grid(row=2, column=1, pady=6, padx=(24, 0))
        self.hata = ttk.Label(cerceve, text="", style="Hata.TLabel")
        self.hata.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        dugmeler = ttk.Frame(cerceve)
        dugmeler.grid(row=4, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(dugmeler, text="Vazgeç", command=self.destroy).pack(side="left", padx=8)
        ttk.Button(dugmeler, text="Giriş", command=self.giris, default="active").pack(side="left")
        self.bind("<Return>", lambda olay: self.giris())
        self.bind("<Escape>", lambda olay: self.destroy())
        stil.ortala(self, uygulama)
        self.grab_set()
        ilk.focus_set()

    def giris(self):
        try:
            self.uygulama.otel.admin_dogrula(self.kullanici.get(), self.sifre.get())
        except ValueError as hata:
            self.hata.config(text=str(hata))
            self.sifre.set("")
            return
        self.destroy()
        self.basarili()


class YoneticiPaneli(tk.Frame):
    def __init__(self, uygulama):
        super().__init__(uygulama, bg=stil.Y_ZEMIN)
        self.uygulama, self.otel = uygulama, uygulama.otel

        self.durum_cizgi = tk.Frame(self, height=2, bg="#d0d0d0")
        self.durum = tk.Label(self, anchor="w", padx=12, pady=5)
        self.durum.pack(side="bottom", fill="x")
        self.durum_cizgi.pack(side="bottom", fill="x")
        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True, padx=12, pady=(10, 10))
        self.sekmeler = []
        for ad, sinif in [("Odalar", OdalarSekmesi), ("Rezervasyonlar", RezervasyonlarSekmesi),
                          ("Müşteriler", MusterilerSekmesi), ("Günlük Durum", GunlukDurumSekmesi),
                          ("Raporlar", RaporlarSekmesi)]:
            sekme = sinif(self.defter, self)
            self.defter.add(sekme, text=ad)
            self.sekmeler.append(sekme)
        # Menü çubuğu yok; çıkış düğmesi sekmelerin hizasında sağ üstte
        ttk.Button(self, text="Çıkış Yap", command=uygulama.acilis).place(relx=1, x=-12, y=8, anchor="ne")
        # Bir sekmedeki değişiklik (oda silme, iptal) diğerine geçince görünsün
        self.defter.bind("<<NotebookTabChanged>>", lambda olay: self._sekme_degisti())
        self.mesaj(f"Giriş yapıldı. {len(self.otel.odalar)} oda, "
                   f"{self.otel.istatistik()['aktif_rezervasyon']} aktif rezervasyon yüklendi.")

    def _sekme_degisti(self):
        sekme = self.sekmeler[self.defter.index("current")]
        sekme.yenile()
        self.mesaj(sekme.durum_metni)

    def mesaj(self, metin, hata=False):
        if hata:
            self.durum.config(text="Uyarı: " + metin, bg=stil.UYARI_ZEMIN, fg=stil.UYARI_METIN, font="Kalin")
            self.durum_cizgi.config(bg=stil.UYARI_CIZGI)
        else:
            self.durum.config(text=metin, bg=stil.Y_ZEMIN, fg="#1a1a1a", font="Normal")
            self.durum_cizgi.config(bg="#d0d0d0")

    def calistir(self, islem, basari_mesaji):
        """islem() ValueError fırlatırsa kırmızı uyarı; yoksa gri bilgi ve tüm sekmeler yenilenir."""
        try:
            islem()
        except ValueError as hata:
            self.mesaj(str(hata), hata=True)
            return False
        self.hepsini_yenile(basari_mesaji)
        return True

    def hepsini_yenile(self, mesaj):
        for sekme in self.sekmeler:
            sekme.yenile()
        self.mesaj(mesaj)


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
        self.tip_filtre.bind("<<ComboboxSelected>>", lambda olay: self.yenile())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        self.ara.trace_add("write", lambda *_: self.yenile())
        ttk.Entry(filtre, textvariable=self.ara, width=18).pack(side="left", padx=6)
        self.sayi = ttk.Label(filtre, style="Soluk.TLabel")
        self.sayi.pack(side="right")

        cerceve, self.agac = stil.tablo(self, [
            ("no", "Oda No", 100), ("tip", "Tip", 130), ("kap", "Kapasite", 110),
            ("fiyat", "Gecelik Fiyat", 150), ("ozellik", "Özellikler", 260), ("rez", "Aktif Rez.", 120)],
            yukseklik=10)
        cerceve.pack(fill="both", expand=True)
        self.agac.bind("<<TreeviewSelect>>", lambda olay: self.secildi())
        self.agac.bind("<Button-1>", lambda olay: self.panel.mesaj(""))     # yeni satıra tıklayınca eski uyarı silinir

        self.form = ttk.LabelFrame(self, text="Oda Bilgileri", padding=(12, 4, 12, 10))
        self.form.pack(fill="x", pady=(14, 0))
        self.degiskenler = {ad: tk.StringVar() for ad in ("no", "tip", "kap", "fiyat", "ozellik")}
        for i, (ad, baslik, genislik) in enumerate([("no", "Oda No", 8), ("tip", "Tip", 13), ("kap", "Kapasite", 6),
                                                    ("fiyat", "Gecelik (TL)", 10), ("ozellik", "Özellikler", 15)]):
            ttk.Label(self.form, text=baslik).grid(row=0, column=i, sticky="w", padx=(0, 10))
            if ad == "tip":
                bilesen = ttk.Combobox(self.form, textvariable=self.degiskenler[ad], values=ODA_TIPLERI, state="readonly",
                                 width=genislik)
            elif ad == "kap":
                bilesen = ttk.Spinbox(self.form, textvariable=self.degiskenler[ad], from_=1, to=10, width=genislik)
            else:
                bilesen = ttk.Entry(self.form, textvariable=self.degiskenler[ad], width=genislik)
            bilesen.grid(row=1, column=i, sticky="w", padx=(0, 10))
        self.form.columnconfigure(5, weight=1)
        dugmeler = ttk.Frame(self.form)
        dugmeler.grid(row=1, column=6, sticky="e")
        for metin, komut, buton_stili in [("Ekle", self.ekle, "TButton"), ("Güncelle", self.guncelle, "TButton"),
                                   ("Sil", self.sil, "Tehlike.TButton"), ("Temizle", self.temizle, "TButton")]:
            ttk.Button(dugmeler, text=metin, command=komut, style=buton_stili).pack(side="left", padx=(6, 0))
        self.yenile()

    def yenile(self):
        tip, ara = self.tip_filtre.get(), kucuk_harf(self.ara.get().strip())
        aktif = Counter(rez.oda_no for rez in self.otel.aktif_rezervasyonlar())
        odalar = [oda for oda in self.otel.odalar
                  if (tip == "Hepsi" or oda.tip == tip)
                  and (ara in str(oda.oda_no) or ara in kucuk_harf(oda.tip) or ara in kucuk_harf(oda.ozellikler))]
        secili = self.agac.selection()
        self.agac.delete(*self.agac.get_children())
        for oda in odalar:
            self.agac.insert("", "end", iid=str(oda.oda_no), values=(
                oda.oda_no, oda.tip, oda.kapasite, stil.para(oda.gecelik_fiyat), oda.ozellikler, aktif[oda.oda_no]))
        if secili and self.agac.exists(secili[0]):
            self.agac.selection_set(secili[0])
        self.sayi.config(text=f"{len(odalar)} oda")

    def secildi(self):
        secili = self.agac.selection()
        if not secili:
            return
        oda = self.otel.oda_bul(secili[0])
        self.degiskenler["no"].set(oda.oda_no)
        self.degiskenler["tip"].set(oda.tip)
        self.degiskenler["kap"].set(oda.kapasite)
        self.degiskenler["fiyat"].set(oda.gecelik_fiyat)
        self.degiskenler["ozellik"].set(oda.ozellikler)
        self.form.config(text=f"Oda Bilgileri (seçili: {oda.oda_no})")

    def _alanlar(self):
        return [self.degiskenler[ad].get() for ad in ("no", "tip", "kap", "fiyat", "ozellik")]

    def ekle(self):
        if self.panel.calistir(lambda: self.otel.oda_ekle(*self._alanlar()),
                               f"{self.degiskenler['no'].get().strip()} numaralı oda eklendi."):
            self.agac.selection_set(self.degiskenler["no"].get().strip())

    def guncelle(self):
        # Oda numarası kutusu değiştirilirse başka odanın üzerine yazılmasın: sadece seçili oda güncellenir.
        secili = self.agac.selection()
        no = self.degiskenler["no"].get().strip()
        if not secili:
            self.panel.mesaj("Güncellemek için listeden bir oda seçin.", hata=True)
            return
        if no != secili[0]:
            self.panel.mesaj(f"Oda numarası değiştirilemez. Seçili oda: {secili[0]}.", hata=True)
            return
        self.panel.calistir(lambda: self.otel.oda_guncelle(*self._alanlar()), f"{no} numaralı oda güncellendi.")

    def sil(self):
        no = self.degiskenler["no"].get().strip()
        if not no:
            self.panel.mesaj("Silmek için listeden bir oda seçin.", hata=True)
            return
        try:
            self.otel.oda_bul(no)       # olmayan oda için "silinsin mi?" diye sormadan hata ver
        except ValueError as hata:
            self.panel.mesaj(str(hata), hata=True)
            return
        if any(str(rez.oda_no) == no for rez in self.otel.aktif_rezervasyonlar()):
            self.panel.mesaj(f"{no} numaralı odanın aktif rezervasyonu var, silinemez.", hata=True)
            return
        if not messagebox.askyesno("Oda sil", f"{no} numaralı oda silinsin mi?", parent=self):
            return
        if self.panel.calistir(lambda: self.otel.oda_sil(no), f"{no} numaralı oda silindi."):
            self.temizle()

    def temizle(self):
        for degisken in self.degiskenler.values():
            degisken.set("")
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
        # Değer bir değişkende tutulur; sekme ilk açıldığında kutu boş çizilmesin.
        self.durum_secimi = tk.StringVar(value="Hepsi")
        self.durum = ttk.Combobox(filtre, textvariable=self.durum_secimi, state="readonly", width=12,
                                  values=["Hepsi", "Aktif", "Tamamlandı", "İptal"])
        self.durum.pack(side="left", padx=(6, 12))
        self.durum.bind("<<ComboboxSelected>>", lambda olay: self._filtrele())
        ttk.Label(filtre, text="Ara").pack(side="left")
        self.ara = tk.StringVar()
        ara = ttk.Entry(filtre, textvariable=self.ara, width=20)
        ara.pack(side="left", padx=6)
        ara.bind("<Return>", lambda olay: self._filtrele())
        ttk.Button(filtre, text="Filtrele", command=self._filtrele).pack(side="left", padx=6)
        for metin, komut, buton_stili in [("Rezervasyonu İptal Et", self.iptal, "Tehlike.TButton"),
                                   ("Güncelle", self.guncelle, "TButton"), ("Detay", self.detay, "TButton")]:
            ttk.Button(filtre, text=metin, command=komut, style=buton_stili).pack(side="right", padx=(8, 0))

        ozet = ttk.LabelFrame(self, text="Özet", padding=(12, 4, 12, 8))
        ozet.pack(side="bottom", fill="x", pady=(14, 0))
        self.ozet = {}
        for ad, baslik in [("oda", "Oda:"), ("dolu", "Bugün dolu:"), ("bos", "Boş:"), ("doluluk", "Doluluk:"),
                           ("rez", "Rezervasyon:"), ("aktif", "Aktif:"), ("tamam", "Tamamlandı:"),
                           ("iptal", "İptal:"),
                           ("musteri", "Müşteri:"), ("gelir", "Gelir (iptaller hariç):")]:
            ttk.Label(ozet, text=baslik).pack(side="left")
            self.ozet[ad] = ttk.Label(ozet, style="Kalin.TLabel")
            self.ozet[ad].pack(side="left", padx=(4, 16))

        cerceve, self.agac = stil.tablo(self, [
            ("no", "Rez. No", 90), ("musteri", "Müşteri", 160), ("oda", "Oda", 70), ("giris", "Giriş", 120),
            ("cikis", "Çıkış", 120), ("gece", "Gece", 60), ("kisi", "Kişi", 60), ("tutar", "Tutar", 110),
            ("durum", "Durum", 90)], yukseklik=10)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("iptal", foreground=stil.PASIF_SATIR)
        self.agac.bind("<Double-1>", lambda olay: self.detay())
        self.yenile()

    def _filtrele(self):
        self.yenile()
        self.panel.mesaj(self.durum_metni)

    def yenile(self):
        durum = self.durum.get()
        rezler = [rez for rez in self.otel.rezervasyon_ara(self.ara.get())
                  if durum == "Hepsi" or self.otel.durum_metni(rez) == durum]
        rezler.sort(key=lambda rez: rez.giris, reverse=True)
        secili = self.agac.selection()
        self.agac.delete(*self.agac.get_children())
        for rez in rezler:
            self.agac.insert("", "end", iid=rez.rez_no, tags=() if rez.aktif_mi else ("iptal",), values=(
                rez.rez_no, f"{rez.ad} {rez.soyad}", rez.oda_no, stil.tarih(rez.giris), stil.tarih(rez.cikis),
                rez.gece_sayisi, rez.kisi_sayisi, stil.para(rez.toplam_ucret), self.otel.durum_metni(rez)))
        if secili and self.agac.exists(secili[0]):
            self.agac.selection_set(secili[0])
            self.agac.see(secili[0])
        self.durum_metni = f"{len(rezler)} kayıt listelendi · veriler: rezervasyonlar.json"
        self._ozeti_yaz()

    def _ozeti_yaz(self):
        oda = len(self.otel.odalar)
        dolu = len(self.otel.dolu_odalar())
        sayilar = self.otel.istatistik()
        self.ozet["oda"].config(text=oda)
        self.ozet["dolu"].config(text=dolu)
        self.ozet["bos"].config(text=oda - dolu)
        self.ozet["doluluk"].config(text=stil.yuzde(self.otel.doluluk_orani()))
        self.ozet["rez"].config(text=sayilar["toplam_rezervasyon"])
        self.ozet["aktif"].config(text=sayilar["aktif_rezervasyon"])
        self.ozet["tamam"].config(text=sayilar["tamamlanan_rezervasyon"])
        self.ozet["iptal"].config(text=sayilar["iptal_rezervasyon"])
        self.ozet["musteri"].config(text=sayilar["toplam_musteri"])
        self.ozet["gelir"].config(text=stil.para(sayilar["toplam_gelir"]))

    def _secili(self):
        secili = self.agac.selection()
        if not secili:
            self.panel.mesaj("Önce listeden bir rezervasyon seçin.", hata=True)
            return None
        return self.otel.rezervasyon_bul(secili[0])

    def detay(self):
        rez = self._secili()
        if rez is None:
            return
        # Eski kayıtlarda adres ve ödeme bilgisi olmayabilir; o zaman "-" yazılır.
        adres_parcalari = []
        for alan in ("adres", "ilce", "il", "posta_kodu", "ulke"):
            if rez.adres.get(alan):
                adres_parcalari.append(rez.adres[alan])
        adres = ", ".join(adres_parcalari) or "-"
        odeme = "-"
        if rez.odeme:
            odeme_bilgisi = rez.odeme
            odeme = f"{odeme_bilgisi['kart_turu']} •••• {odeme_bilgisi['son4']} · {odeme_bilgisi['saglayici']} · {odeme_bilgisi['islem_no']}"
        try:
            oda = self.otel.oda_bul(rez.oda_no)
            oda_metni = f"{rez.oda_no} · {oda.tip} ({oda.kapasite} kişilik)"
        except ValueError:          # oda sonradan silinmiş olabilir
            oda_metni = f"{rez.oda_no} (silinmiş oda)"
        messagebox.showinfo(f"Rezervasyon {rez.rez_no}", "\n".join([
            f"Müşteri: {rez.ad} {rez.soyad}",
            f"Telefon: {rez.telefon}",
            f"E-posta: {rez.eposta or '-'}",
            f"Fatura adresi: {adres}",
            f"Oda: {oda_metni}",
            f"Kişi sayısı: {rez.kisi_sayisi}",
            f"Tarihler: {stil.tarih(rez.giris)} → {stil.tarih(rez.cikis)} ({rez.gece_sayisi} gece)",
            f"Tutar: {stil.para(rez.toplam_ucret)}",
            f"Ödeme: {odeme}",
            f"Not: {rez.notu or '-'}",
            f"Durum: {self.otel.durum_metni(rez)}"]), parent=self)

    def _secili_aktif(self):
        """Seçili rezervasyon; iptal edilmişse pencere/soru açmadan uyarı verir ve None döner."""
        rez = self._secili()
        if rez is not None and not rez.aktif_mi:
            self.panel.mesaj(f"{rez.rez_no} zaten iptal edilmiş.", hata=True)
            return None
        return rez

    def guncelle(self):
        rez = self._secili_aktif()
        if rez is not None:
            GuncellePenceresi(self, rez)

    def iptal(self):
        rez = self._secili_aktif()
        if rez is None:
            return
        if not messagebox.askyesno("İptal onayı", f"{rez.rez_no} ({rez.ad} {rez.soyad}, oda {rez.oda_no}) "
                                   f"iptal edilsin mi?\nOda bu tarihler için tekrar boşa çıkar.",
                                   icon="warning", default="no", parent=self):
            return
        self.panel.calistir(lambda: self.otel.rezervasyon_iptal(rez.rez_no),
                            f"{rez.rez_no} iptal edildi; oda {rez.oda_no} bu tarihlerde tekrar müsait.")


class GuncellePenceresi(tk.Toplevel):
    def __init__(self, sekme, rez):
        super().__init__(sekme)
        self.sekme, self.rez = sekme, rez
        self.title(f"Rezervasyon Güncelle – {rez.rez_no}")
        self.configure(bg=stil.Y_ZEMIN)
        self.resizable(False, False)
        self.transient(sekme.winfo_toplevel())
        cerceve = ttk.Frame(self, padding=18)
        cerceve.pack()
        ttk.Label(cerceve, text=f"{rez.rez_no} · {rez.ad} {rez.soyad}", font="AraBaslik").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.degiskenler = {"oda": tk.StringVar(value=rez.oda_no), "giris": tk.StringVar(value=stil.tarih(rez.giris)),
                  "cikis": tk.StringVar(value=stil.tarih(rez.cikis)), "kisi": tk.StringVar(value=rez.kisi_sayisi)}
        odalar = [oda.oda_no for oda in sekme.otel.odalar]
        for i, (ad, baslik) in enumerate([("oda", "Oda No"), ("giris", "Giriş (GG.AA.YYYY)"),
                                          ("cikis", "Çıkış (GG.AA.YYYY)"), ("kisi", "Kişi sayısı")]):
            ttk.Label(cerceve, text=baslik).grid(row=i + 1, column=0, sticky="w", pady=4)
            if ad == "oda":
                bilesen = ttk.Combobox(cerceve, textvariable=self.degiskenler[ad], values=odalar, width=14)
            else:
                bilesen = ttk.Entry(cerceve, textvariable=self.degiskenler[ad], width=16)
            bilesen.grid(row=i + 1, column=1, sticky="w", padx=(14, 0), pady=4)
        ttk.Label(cerceve, text="Ücret yeni oda ve tarihlere göre yeniden hesaplanır.", style="Soluk.TLabel").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.hata = ttk.Label(cerceve, style="Hata.TLabel", wraplength=320)
        self.hata.grid(row=6, column=0, columnspan=2, sticky="w", pady=(4, 0))
        dugmeler = ttk.Frame(cerceve)
        dugmeler.grid(row=7, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(dugmeler, text="Vazgeç", command=self.destroy).pack(side="left", padx=8)
        ttk.Button(dugmeler, text="Kaydet", command=self.kaydet, default="active").pack(side="left")
        self.bind("<Return>", lambda olay: self.kaydet())
        self.bind("<Escape>", lambda olay: self.destroy())
        stil.ortala(self, sekme.winfo_toplevel())
        self.grab_set()

    def kaydet(self):
        try:
            rez = self.sekme.otel.rezervasyon_guncelle(
                self.rez.rez_no, oda_no=self.degiskenler["oda"].get(), giris=self.degiskenler["giris"].get(),
                cikis=self.degiskenler["cikis"].get(), kisi=self.degiskenler["kisi"].get())
        except ValueError as hata:
            self.hata.config(text=str(hata))
            return
        self.destroy()
        self.sekme.panel.hepsini_yenile(f"{rez.rez_no} güncellendi. Yeni tutar: {stil.para(rez.toplam_ucret)}.")


# ---------------------------------------------------------------- Müşteriler

class MusterilerSekmesi(ttk.Frame):
    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel
        self.durum_metni = ""

        filtre = ttk.Frame(self)
        filtre.pack(fill="x", pady=(0, 10))
        ttk.Label(filtre, text="Ara (ad, telefon, rez. no, oda no)").pack(side="left")
        self.ara = tk.StringVar()
        self.ara.trace_add("write", lambda *_: self._ara_degisti())     # her harfte tablo yenilenir
        ttk.Entry(filtre, textvariable=self.ara, width=24).pack(side="left", padx=6)

        cerceve, self.agac = stil.tablo(self, [
            ("ad", "Ad", 130), ("soyad", "Soyad", 130), ("telefon", "Telefon", 130), ("eposta", "E-posta", 220),
            ("rez", "Rez. No", 90), ("oda", "Oda", 70), ("giris", "Giriş", 110), ("cikis", "Çıkış", 110)])
        cerceve.pack(fill="both", expand=True)
        self.yenile()

    def _ara_degisti(self):
        self.yenile()
        self.panel.mesaj(self.durum_metni)     # alttaki kayıt sayısı da aramaya göre değişsin

    def yenile(self):
        musteriler = self.otel.musteriler(self.ara.get())
        self.agac.delete(*self.agac.get_children())
        for musteri in musteriler:
            self.agac.insert("", "end", values=(musteri["ad"], musteri["soyad"], musteri["telefon"], musteri["eposta"], musteri["rez_no"],
                                                musteri["oda_no"], stil.tarih(musteri["giris"]), stil.tarih(musteri["cikis"])))
        self.durum_metni = f"{len(musteriler)} kayıt listelendi · toplam {self.otel.toplam_musteri()} müşteri"


# ---------------------------------------------------------------- Günlük Durum

class GunlukDurumSekmesi(ttk.Frame):
    """Seçilen tarihte hangi oda dolu, hangisi boş, odada kim kalıyor ve doluluk oranı."""

    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel
        self.durum_metni = ""

        ust = ttk.Frame(self)
        ust.pack(fill="x", pady=(0, 10))
        ttk.Label(ust, text="Tarih (GG.AA.YYYY)").pack(side="left")
        self.tarih = tk.StringVar(value=stil.tarih(self.otel.bugun))
        kutu = ttk.Entry(ust, textvariable=self.tarih, width=12)
        kutu.pack(side="left", padx=6)
        kutu.bind("<Return>", lambda olay: self._goster())
        ttk.Button(ust, text="Göster", command=self._goster).pack(side="left", padx=6)
        self.ozet = ttk.Label(ust, style="Kalin.TLabel")
        self.ozet.pack(side="right")

        cerceve, self.agac = stil.tablo(self, [
            ("oda", "Oda No", 90), ("tip", "Tip", 140), ("durum", "Durum", 90), ("musteri", "Müşteri", 180),
            ("telefon", "Telefon", 130), ("giris", "Giriş", 120), ("cikis", "Çıkış", 120)])
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("bos", foreground=stil.PASIF_SATIR)
        self.yenile()

    def _goster(self):
        if self.yenile():
            self.panel.mesaj(self.durum_metni)

    def yenile(self):
        try:
            gun = tarih_coz(self.tarih.get())
        except ValueError as hata:
            self.panel.mesaj(str(hata), hata=True)
            return False
        dolu_odalar = self.otel.dolu_odalar(gun)        # {oda_no: rezervasyon}
        self.agac.delete(*self.agac.get_children())
        for oda in self.otel.odalar:
            if oda.oda_no in dolu_odalar:
                rez = dolu_odalar[oda.oda_no]
                self.agac.insert("", "end", values=(oda.oda_no, oda.tip, "Dolu", f"{rez.ad} {rez.soyad}", rez.telefon,
                                                    stil.tarih(rez.giris), stil.tarih(rez.cikis)))
            else:
                self.agac.insert("", "end", tags=("bos",), values=(oda.oda_no, oda.tip, "Boş", "", "", "", ""))
        bos = len(self.otel.odalar) - len(dolu_odalar)
        self.ozet.config(text=f"Dolu: {len(dolu_odalar)}   Boş: {bos}   "
                              f"Doluluk: {stil.yuzde(self.otel.doluluk_orani(gun))}")
        self.durum_metni = f"{stil.tarih(gun)} tarihindeki oda durumu"
        return True


# ---------------------------------------------------------------- Raporlar

class RaporlarSekmesi(ttk.Frame):
    def __init__(self, defter, panel):
        super().__init__(defter, padding=12)
        self.panel, self.otel = panel, panel.otel
        self.durum_metni = ""
        bugun = self.otel.bugun
        ayin_son_gunu = calendar.monthrange(bugun.year, bugun.month)[1]      # 28, 29, 30 veya 31
        ay_sonu = bugun.replace(day=ayin_son_gunu)

        donem = ttk.LabelFrame(self, text="Dönem", padding=(12, 4, 12, 10))
        donem.pack(fill="x")
        self.bas = tk.StringVar(value=stil.tarih(bugun.replace(day=1)))
        self.bit = tk.StringVar(value=stil.tarih(ay_sonu))
        ttk.Label(donem, text="Başlangıç").pack(side="left")
        ttk.Entry(donem, textvariable=self.bas, width=12).pack(side="left", padx=(6, 14))
        ttk.Label(donem, text="Bitiş").pack(side="left")
        ttk.Entry(donem, textvariable=self.bit, width=12).pack(side="left", padx=(6, 14))
        ttk.Button(donem, text="Hesapla", command=self._hesapla).pack(side="left")
        ttk.Button(donem, text="Excel'e Aktar", command=self._excel).pack(side="left", padx=(8, 0))

        kartlar = ttk.Frame(self)
        kartlar.pack(fill="x", pady=14)
        self.kart_degeri = {}        # kartlardaki büyük sayı
        self.kart_aciklamasi = {}    # altındaki soluk yazı
        for i, (ad, baslik) in enumerate([("gelir", "Toplam Gelir"), ("bugun", "Bugünkü Doluluk"),
                                          ("donem", "Dönem Doluluğu"), ("rez", "Rezervasyon"),
                                          ("iptal", "İptal")]):
            kart = ttk.LabelFrame(kartlar, text=baslik, padding=(12, 2, 12, 8))
            kart.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            kartlar.columnconfigure(i, weight=1, uniform="k")
            self.kart_degeri[ad] = ttk.Label(kart, style="Buyuk.TLabel")
            self.kart_degeri[ad].pack(anchor="w")
            self.kart_aciklamasi[ad] = ttk.Label(kart, style="Soluk.TLabel")
            self.kart_aciklamasi[ad].pack(anchor="w")

        cerceve, self.agac = stil.tablo(self, [
            ("tip", "Oda Tipi", 190), ("oda", "Oda Sayısı", 200), ("gece", "Dolu Gece", 200),
            ("doluluk", "Doluluk", 150), ("gelir", "Gelir", 190)], yukseklik=8)
        cerceve.pack(fill="both", expand=True)
        self.agac.tag_configure("toplam", font="Kalin", background=stil.Y_BASLIK)
        self.yenile()

    def _hesapla(self):
        if self.yenile():
            self.panel.mesaj(self.durum_metni)

    def _kart_yaz(self, ad, deger, aciklama):
        self.kart_degeri[ad].config(text=deger)
        self.kart_aciklamasi[ad].config(text=aciklama)

    def _excel(self):
        # Burada içe aktarılır: openpyxl kurulu olmayan bilgisayarda da program açılsın.
        try:
            from cekirdek.rapor import excel_raporu_yaz
        except ImportError:
            self.panel.mesaj("Excel için openpyxl gerekli: python -m pip install openpyxl", hata=True)
            return
        try:
            self.otel.donem_raporu(self.bas.get(), self.bit.get())     # tarihleri önce doğrula
        except ValueError as hata:
            self.panel.mesaj(str(hata), hata=True)
            return
        ad = f"otel-raporu-{self.bas.get()}-{self.bit.get()}.xlsx".replace("/", ".")
        yol = filedialog.asksaveasfilename(parent=self, title="Excel raporunu kaydet", initialfile=ad,
                                           defaultextension=".xlsx", filetypes=[("Excel dosyası", "*.xlsx")])
        if not yol:
            return
        try:
            excel_raporu_yaz(self.otel, self.bas.get(), self.bit.get(), yol)
        except (ValueError, OSError) as hata:
            self.panel.mesaj(f"Rapor kaydedilemedi: {hata}", hata=True)
            return
        self.panel.mesaj(f"Rapor kaydedildi: {yol}")

    def yenile(self):
        try:
            rapor = self.otel.donem_raporu(self.bas.get(), self.bit.get())
        except ValueError as hata:
            self.panel.mesaj(str(hata), hata=True)
            return False
        self._kart_yaz("gelir", stil.para(rapor["gelir"]), "iptaller hariç")
        self._kart_yaz("bugun", stil.yuzde(self.otel.doluluk_orani()),
                       f"{len(self.otel.dolu_odalar())} / {len(self.otel.odalar)} oda ({self.otel.bugun:%d.%m})")
        self._kart_yaz("donem", stil.yuzde(rapor["doluluk"]), f"{rapor['dolu_gece']} / {rapor['oda_gece']} oda-gece")
        self._kart_yaz("rez", rapor["rezervasyon"], f"{rapor['aktif']} iptal edilmemiş")
        self._kart_yaz("iptal", rapor["iptal"], f"{stil.para(rapor['iptal_tutari'])} gelire girmedi")

        self.agac.delete(*self.agac.get_children())
        for tip_bilgisi in rapor["tipler"]:
            self.agac.insert("", "end", values=(tip_bilgisi["tip"], tip_bilgisi["oda_sayisi"], tip_bilgisi["dolu_gece"],
                                                stil.yuzde(tip_bilgisi["doluluk"]), stil.para(tip_bilgisi["gelir"])))
        self.agac.insert("", "end", tags=("toplam",), values=(
            "Toplam", len(self.otel.odalar), rapor["dolu_gece"], stil.yuzde(rapor["doluluk"]), stil.para(rapor["gelir"])))
        self.durum_metni = f"Rapor {datetime.now():%d.%m.%Y %H:%M} tarihinde hesaplandı"
        return True
