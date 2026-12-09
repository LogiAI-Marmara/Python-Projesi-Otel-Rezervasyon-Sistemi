"""Ortak renkler, yazı tipleri ve küçük arayüz yardımcıları."""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# Müşteri sihirbazı (yeşil tema)
YESIL = "#22663f"
YESIL_KOYU = "#174a2d"
ACIK_YESIL = "#eef6f0"
ZEMIN = "#f6f8f5"
KENAR = "#d5dcd6"
METIN = "#1f2a22"
SOLUK = "#4d5a51"
PASIF = "#e3e8e4"
HATA = "#a3261c"
TEST_ZEMIN = "#fff6e5"
TEST_METIN = "#6b4a00"

# Yönetici paneli (klasik ttk)
UYARI_ZEMIN = "#fde7e9"
UYARI_METIN = "#a4262c"
BILGI_METIN = "#555555"


def para(tutar):
    """5400 -> '5.400 TL'"""
    return f"{tutar:,.0f} TL".replace(",", ".")


def tarih(gun):
    return gun.strftime("%d.%m.%Y")


def yuzde(oran):
    """65.0 -> '%65', 2.58 -> '%2,6'"""
    metin = f"{oran:.1f}".rstrip("0").rstrip(".")
    return "%" + metin.replace(".", ",")


def stilleri_kur(kok):
    stil = ttk.Style(kok)
    if kok.tk.call("tk", "windowingsystem") == "x11":
        stil.theme_use("clam")      # Linux'ta varsayılan tema çok eski görünüyor
    aile = tkfont.nametofont("TkDefaultFont").actual("family")
    # Font nesneleri silinirse Tk adlı fontu da siler; bu yüzden pencerede saklanıyor.
    kok.fontlar = [
        tkfont.Font(name="Baslik", family=aile, size=15, weight="bold"),
        tkfont.Font(name="AraBaslik", family=aile, size=11, weight="bold"),
        tkfont.Font(name="Buyuk", family=aile, size=18, weight="bold"),
        tkfont.Font(name="Kalin", family=aile, size=10, weight="bold"),
        tkfont.Font(name="Kucuk", family=aile, size=9),
        tkfont.Font(name="Baglanti", family=aile, size=10, underline=True),
        tkfont.Font(name="Kart", family="Courier", size=15, weight="bold"),
    ]
    stil.configure("Treeview", rowheight=26)
    stil.configure("Kalin.TLabel", font="Kalin")
    stil.configure("Buyuk.TLabel", font="Buyuk")
    stil.configure("Soluk.TLabel", foreground=BILGI_METIN, font="Kucuk")


# ------------------------------------------------------------ sihirbaz parçaları (tk, yeşil tema)

def ana_buton(ust, metin, komut):
    return tk.Button(ust, text=metin, command=komut, bg=YESIL, fg="white", activebackground=YESIL_KOYU,
                     activeforeground="white", relief="flat", padx=22, pady=7, font="Kalin",
                     cursor="hand2", disabledforeground="#cfd8d1")


def ikincil_buton(ust, metin, komut):
    return tk.Button(ust, text=metin, command=komut, bg="white", fg=METIN, activebackground=ACIK_YESIL,
                     relief="solid", bd=1, highlightthickness=0, padx=18, pady=6, cursor="hand2")


def kart(ust, **kw):
    """Beyaz, ince kenarlı kutu."""
    kw = {"padx": 18, "pady": 14, **kw}
    return tk.Frame(ust, bg="white", highlightbackground=KENAR, highlightcolor=KENAR, highlightthickness=1, **kw)


def etiket(ust, metin="", renk=METIN, font=None, **kw):
    return tk.Label(ust, text=metin, bg=ust.cget("bg"), fg=renk, font=font, anchor="w", justify="left", **kw)


def alan(ust, baslik, degisken, satir, sutun, genislik=24, tur=ttk.Entry, sutun_say=1, **kw):
    """Üstte etiket, altında giriş kutusu. Giriş kutusunu döner."""
    kutu = tk.Frame(ust, bg=ust.cget("bg"))
    kutu.grid(row=satir, column=sutun, columnspan=sutun_say, sticky="we", padx=(0, 14), pady=5)
    etiket(kutu, baslik, SOLUK).pack(anchor="w")
    giris = tur(kutu, textvariable=degisken, width=genislik, **kw)
    giris.pack(fill="x", pady=(2, 0), ipady=2)
    return giris


def tablo(ust, sutunlar, yukseklik=10):
    """sutunlar: [(kimlik, başlık, genişlik, hiza)] -> (çerçeve, Treeview). Dikey kaydırma çubuklu."""
    cerceve = ttk.Frame(ust)
    agac = ttk.Treeview(cerceve, columns=[s[0] for s in sutunlar], show="headings",
                        height=yukseklik, selectmode="browse")
    for kimlik, baslik, genislik, hiza in sutunlar:
        agac.heading(kimlik, text=baslik, anchor=hiza)
        agac.column(kimlik, width=genislik, anchor=hiza, stretch=hiza == "w")
    kaydirma = ttk.Scrollbar(cerceve, orient="vertical", command=agac.yview)
    agac.configure(yscrollcommand=kaydirma.set)
    agac.pack(side="left", fill="both", expand=True)
    kaydirma.pack(side="right", fill="y")
    return cerceve, agac


def ortala(pencere, ust):
    pencere.update_idletasks()
    x = ust.winfo_rootx() + (ust.winfo_width() - pencere.winfo_width()) // 2
    y = ust.winfo_rooty() + (ust.winfo_height() - pencere.winfo_height()) // 3
    pencere.geometry(f"+{max(x, 0)}+{max(y, 0)}")
