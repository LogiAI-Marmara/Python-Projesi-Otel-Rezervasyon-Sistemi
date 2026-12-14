"""Ana pencere ve açılış ekranı. Ekranlar aynı pencerede birbirinin yerine geçer."""
import tkinter as tk
from tkinter import messagebox

from . import stil
from .musteri import Odalarimiz, Rezervasyonlarim, Sihirbaz
from .yonetici import GirisPenceresi, YoneticiPaneli


class Uygulama(tk.Tk):
    def __init__(self, otel):
        super().__init__()
        self.otel = otel
        # Ödeme adımı taslakta en geniş/uzun ekran; ekran izin verdiği kadar büyük aç
        # 130 piksel: başlık çubuğu + Windows görev çubuğu payı, pencerenin altı ekran dışında kalmasın
        ekran_en, ekran_boy = self.winfo_screenwidth(), self.winfo_screenheight()
        en, boy = min(1120, ekran_en - 40), min(900, ekran_boy - 130)
        self.geometry(f"{en}x{boy}+{(ekran_en - en) // 2}+20")
        self.minsize(1000, 600)
        self.configure(bg=stil.ZEMIN)
        stil.stilleri_kur(self)
        self.ekran = None
        self.acilis()
        uyarilar = otel.uyarilar()
        if uyarilar:   # eksik/bozuk JSON dosyası
            self.after(200, lambda: messagebox.showwarning("Veri dosyası", "\n".join(uyarilar), parent=self))

    def goster(self, sinif, baslik, *arg):
        if self.ekran is not None:
            self.ekran.destroy()
        self.title(baslik)
        self.ekran = sinif(self, *arg)
        self.configure(bg=self.ekran.cget("bg"))
        self.ekran.pack(fill="both", expand=True)

    def acilis(self):
        self.goster(Acilis, "Otel Rezervasyon Sistemi")

    def yeni_rezervasyon(self):
        self.goster(Sihirbaz, "Otel Rezervasyon – Yeni Rezervasyon")

    def rezervasyonlarim(self, anahtar=""):
        self.goster(Rezervasyonlarim, "Otel Rezervasyon – Rezervasyonlarım", anahtar)

    def odalarimiz(self):
        self.goster(Odalarimiz, "Otel Rezervasyon – Odalarımız")

    def yonetici_girisi(self):
        GirisPenceresi(self, basarili=self.yonetici_paneli)     # giriş doğruysa paneli açar

    def yonetici_paneli(self):
        self.goster(YoneticiPaneli, "Otel Rezervasyon Sistemi – Yönetici Paneli (admin)")


class Acilis(tk.Frame):
    def __init__(self, uygulama):
        super().__init__(uygulama, bg=stil.ZEMIN)
        orta = tk.Frame(self, bg=stil.ZEMIN)
        orta.place(relx=0.5, rely=0.46, anchor="center")
        stil.etiket(orta, "Hoş geldiniz", font="Baslik").pack()
        stil.etiket(orta, "Ne yapmak istersiniz?", stil.SOLUK, font="Orta").pack(pady=(4, 26))
        secenekler = tk.Frame(orta, bg=stil.ZEMIN)
        secenekler.pack()
        for i, (baslik, aciklama, komut) in enumerate([
                ("Yeni Rezervasyon", "Tarih seç, uygun odayı bul, rezervasyon yap.", uygulama.yeni_rezervasyon),
                ("Rezervasyonlarım", "Rezervasyonunu görüntüle veya iptal et.", uygulama.rezervasyonlarim)]):
            self._secenek(secenekler, baslik, aciklama, komut, vurgulu=i == 0).pack(side="left", padx=10)
        stil.baglanti(orta, "Odalarımızı inceleyin", uygulama.odalarimiz).pack(pady=(30, 0))
        stil.baglanti(orta, "Yönetici girişi", uygulama.yonetici_girisi).pack(pady=(12, 0))

    @staticmethod
    def _secenek(ust, baslik, aciklama, komut, vurgulu):
        """Tıklanabilir kart: başlık + kısa açıklama. Fare üstüne gelince yeşil kenar."""
        kart = tk.Frame(ust, bg="white", width=240, height=116, cursor="hand2",
                        highlightthickness=2 if vurgulu else 1,
                        highlightbackground=stil.YESIL if vurgulu else stil.KENAR)
        kart.pack_propagate(False)
        baslik_etiketi = stil.etiket(kart, baslik, stil.YESIL if vurgulu else "black", font="AraBaslik", cursor="hand2")
        baslik_etiketi.pack(anchor="w", padx=20, pady=(24, 4))
        aciklama_etiketi = stil.etiket(kart, aciklama, stil.SOLUK, wraplength=196, cursor="hand2")
        aciklama_etiketi.pack(anchor="w", padx=20)
        for bilesen in (kart, baslik_etiketi, aciklama_etiketi):
            bilesen.bind("<Button-1>", lambda olay: komut())
        if not vurgulu:
            kart.bind("<Enter>", lambda olay: kart.config(highlightbackground=stil.YESIL))
            kart.bind("<Leave>", lambda olay: kart.config(highlightbackground=stil.KENAR))
        return kart
