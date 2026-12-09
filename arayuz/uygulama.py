"""Ana pencere ve açılış ekranı. Ekranlar aynı pencerede birbirinin yerine geçer."""
import tkinter as tk
from tkinter import messagebox

from . import stil as s
from .musteri import Rezervasyonlarim, Sihirbaz
from .yonetici import GirisPenceresi, YoneticiPaneli


class Uygulama(tk.Tk):
    def __init__(self, otel):
        super().__init__()
        self.otel = otel
        self.geometry("1080x740")
        self.minsize(980, 700)
        self.configure(bg=s.ZEMIN)
        s.stilleri_kur(self)
        self.ekran = None
        self.acilis()
        uyarilar = otel.uyarilar()
        if uyarilar:   # eksik/bozuk JSON dosyası
            self.after(200, lambda: messagebox.showwarning("Veri dosyası", "\n".join(uyarilar), parent=self))

    def goster(self, sinif, baslik, *arg):
        if self.ekran is not None:
            self.ekran.destroy()
        self.config(menu="")        # yönetici menü çubuğu başka ekranda kalmasın
        self.title(baslik)
        self.ekran = sinif(self, *arg)
        self.ekran.pack(fill="both", expand=True)

    def acilis(self):
        self.goster(Acilis, "Otel Rezervasyon Sistemi")

    def yeni_rezervasyon(self):
        self.goster(Sihirbaz, "Otel Rezervasyon – Yeni Rezervasyon")

    def rezervasyonlarim(self, anahtar=""):
        self.goster(Rezervasyonlarim, "Otel Rezervasyon – Rezervasyonlarım", anahtar)

    def yonetici_girisi(self):
        GirisPenceresi(self, lambda: self.goster(
            YoneticiPaneli, "Otel Rezervasyon Sistemi – Yönetici Paneli (admin)"))


class Acilis(tk.Frame):
    def __init__(self, uyg):
        super().__init__(uyg, bg=s.ZEMIN)
        orta = tk.Frame(self, bg=s.ZEMIN)
        orta.place(relx=0.5, rely=0.45, anchor="center")
        s.etiket(orta, "Hoş geldiniz", font="Baslik").pack(anchor="w")
        s.etiket(orta, "Ne yapmak istersiniz?", s.SOLUK).pack(anchor="w", pady=(2, 18))
        secenekler = tk.Frame(orta, bg=s.ZEMIN)
        secenekler.pack()
        for baslik, aciklama, komut in [
                ("Yeni Rezervasyon", "Tarih seç, uygun odayı bul, rezervasyon yap.", uyg.yeni_rezervasyon),
                ("Rezervasyonlarım", "Rezervasyonunu görüntüle veya iptal et.", uyg.rezervasyonlarim)]:
            tk.Button(secenekler, text=f"{baslik}\n\n{aciklama}", command=komut, justify="left", anchor="nw",
                      bg="white", fg=s.METIN, activebackground=s.ACIK_YESIL, relief="solid", bd=1,
                      width=30, height=5, padx=16, pady=14, font="AraBaslik", wraplength=300,
                      cursor="hand2").pack(side="left", padx=8)
        tk.Button(orta, text="Yönetici girişi", command=uyg.yonetici_girisi, bg=s.ZEMIN, fg=s.YESIL,
                  activebackground=s.ZEMIN, activeforeground=s.YESIL_KOYU, relief="flat", bd=0,
                  font="Baglanti", cursor="hand2").pack(pady=(26, 0))
