"""Ortak renkler, yazı tipleri ve küçük arayüz parçaları (taslaktaki renkler)."""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

# Müşteri sihirbazı (Seçenek 4, yeşil)
YESIL = "#22663f"
YESIL_KOYU = "#174a2d"
ACIK_YESIL = "#eef6f0"
ZEMIN = "#f6f8f5"
KENAR = "#d5dcd6"
ALAN_KENAR = "#9aa69d"
METIN = "#1f2a22"
SOLUK = "#4d5a51"
PASIF = "#e3e8e4"
CIZGI = "#cdd5cf"
HATA = "#a3261c"

# Yönetici paneli (Seçenek 1, klasik ttk)
Y_ZEMIN = "#f0f0f0"
Y_BASLIK = "#f3f3f3"
Y_KENAR = "#c9c9c9"
Y_SECILI = "#cce8ff"
Y_LEJANT = "#1f4e9a"
Y_DUGME = "#e1e1e1"
Y_DUGME_KENAR = "#adadad"
UYARI_ZEMIN = "#fde7e9"
UYARI_METIN = "#a4262c"
UYARI_CIZGI = "#c42b1c"
PASIF_SATIR = "#767676"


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
    stil.theme_use("clam")      # her işletim sisteminde aynı görünsün diye
    aile = tkfont.nametofont("TkDefaultFont").actual("family")
    for ad in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(ad).configure(size=10, weight="normal")
    # Font nesneleri silinirse Tk adlı fontu da siler; bu yüzden pencerede saklanıyor.
    kok.fontlar = [
        tkfont.Font(name="Normal", family=aile, size=10),
        tkfont.Font(name="Orta", family=aile, size=12),
        tkfont.Font(name="Baslik", family=aile, size=16, weight="bold"),
        tkfont.Font(name="Baslik2", family=aile, size=13, weight="bold"),
        tkfont.Font(name="AraBaslik", family=aile, size=12, weight="bold"),
        tkfont.Font(name="Buyuk", family=aile, size=17, weight="bold"),
        tkfont.Font(name="Kalin", family=aile, size=10, weight="bold"),
        tkfont.Font(name="Kucuk", family=aile, size=9),
        tkfont.Font(name="KucukKalin", family=aile, size=9, weight="bold"),
        tkfont.Font(name="Baglanti", family=aile, size=10, underline=True),
        tkfont.Font(name="Kart", family="Courier", size=15, weight="bold"),
        tkfont.Font(name="KartMarka", family=aile, size=17, weight="bold", slant="italic"),
    ]

    # ---- yönetici: Windows'un klasik görünümüne yakın, açık gri ttk
    stil.configure(".", background=Y_ZEMIN, foreground="#1a1a1a", font="Normal")
    stil.configure("TButton", background=Y_DUGME, bordercolor=Y_DUGME_KENAR, lightcolor=Y_DUGME,
                   darkcolor=Y_DUGME, padding=(8, 3), width=-6)
    stil.map("TButton", background=[("active", "#e5f1fb")], bordercolor=[("active", "#0078d7")])
    stil.configure("Tehlike.TButton", foreground=UYARI_CIZGI)
    stil.configure("TEntry", fieldbackground="white", bordercolor="#7a7a7a", padding=3)
    stil.configure("TCombobox", fieldbackground="white", bordercolor="#7a7a7a", padding=2)
    stil.map("TCombobox", fieldbackground=[("readonly", "white")])
    stil.configure("TSpinbox", fieldbackground="white", bordercolor="#7a7a7a", padding=2)
    stil.configure("TLabelframe", background=Y_ZEMIN, bordercolor=Y_KENAR)
    stil.configure("TLabelframe.Label", background=Y_ZEMIN, foreground=Y_LEJANT)
    stil.configure("TNotebook", background=Y_ZEMIN, bordercolor="#c8c8c8")
    stil.configure("TNotebook.Tab", background="#e6e6e6", bordercolor="#c8c8c8", padding=(14, 4))
    stil.map("TNotebook.Tab", background=[("selected", "white")])
    stil.configure("Treeview", background="white", fieldbackground="white", rowheight=25, bordercolor="#9a9a9a")
    stil.map("Treeview", background=[("selected", Y_SECILI)], foreground=[("selected", "#1a1a1a")])
    stil.configure("Treeview.Heading", background=Y_BASLIK, bordercolor="#d4d4d4", relief="flat", padding=(6, 3))
    stil.map("Treeview.Heading", background=[("active", "#e5f1fb")])
    stil.configure("Kalin.TLabel", font="Kalin")
    stil.configure("Buyuk.TLabel", font="Buyuk")
    stil.configure("Soluk.TLabel", foreground="#555555")
    stil.configure("Hata.TLabel", foreground=UYARI_METIN)
    # müşteri ekranındaki açılır listeler
    stil.configure("Yesil.TCombobox", fieldbackground="white", background="white", bordercolor=ALAN_KENAR,
                   padding=5)


# ------------------------------------------------------------ sihirbaz parçaları (tk, yeşil tema)

def ana_buton(ust, metin, komut, renk=YESIL, koyu=YESIL_KOYU):
    return tk.Button(ust, text=metin, command=komut, bg=renk, fg="white", activebackground=koyu,
                     activeforeground="white", relief="flat", bd=0, highlightthickness=0, padx=22, pady=7,
                     font="Kalin", cursor="hand2")


def ikincil_buton(ust, metin, komut, fg=METIN):
    return tk.Button(ust, text=metin, command=komut, bg="white", fg=fg, activebackground=ACIK_YESIL,
                     activeforeground=fg, relief="flat", bd=0, highlightthickness=1,
                     highlightbackground=ALAN_KENAR, padx=20, pady=6, cursor="hand2")


def baglanti(ust, metin, komut):
    return tk.Button(ust, text=metin, command=komut, bg=ust.cget("bg"), fg=YESIL, activebackground=ust.cget("bg"),
                     activeforeground=YESIL_KOYU, relief="flat", bd=0, highlightthickness=0, font="Baglanti",
                     padx=0, pady=0, cursor="hand2")


def kart(ust, **kw):
    """Beyaz, ince kenarlı kutu."""
    kw = {"padx": 24, "pady": 18, **kw}
    return tk.Frame(ust, bg="white", highlightbackground=KENAR, highlightcolor=KENAR, highlightthickness=1, **kw)


def etiket(ust, metin="", renk=METIN, font=None, **kw):
    return tk.Label(ust, text=metin, bg=ust.cget("bg"), fg=renk, font=font, anchor="w", justify="left", **kw)


def giris_kutusu(ust, degisken, genislik=24, **kw):
    return tk.Entry(ust, textvariable=degisken, width=genislik, relief="flat", bd=0, bg="white", fg=METIN,
                    highlightthickness=1, highlightbackground=ALAN_KENAR, highlightcolor=YESIL,
                    insertbackground=METIN, **kw)


def kenar_rengi(giris, hata):
    if giris.winfo_class() in ("Entry", "Text"):     # ttk kutularında bu seçenek yok
        # Kalınlık hep 1: hata anında kalınlaşırsa kutu büyür ve yanındaki kutular kayar.
        giris.config(highlightbackground=HATA if hata else ALAN_KENAR, highlightcolor=HATA if hata else YESIL)


class Alan:
    """Üstte etiket, altta giriş kutusu ve altında ipucu/hata satırı (taslaktaki form alanı)."""

    def __init__(self, ust, baslik, degisken, satir, sutun, genislik=24, ipucu="", tur=None, sutun_say=1,
                 padx=(0, 24), doldur=True, **kw):
        bg = ust.cget("bg")
        self.cerceve = tk.Frame(ust, bg=bg)
        self.cerceve.grid(row=satir, column=sutun, columnspan=sutun_say, sticky="we", padx=padx, pady=(0, 4))
        etiket(self.cerceve, baslik).pack(anchor="w", pady=(0, 4))
        self.giris = self.kutu_olustur(degisken, genislik, tur, doldur, **kw)
        self.ipucu = ipucu
        self.alt = etiket(self.cerceve, ipucu, SOLUK, font="Kucuk")
        self.alt.pack(anchor="w", pady=(2, 0))
        # Uzun hata mesajı alanın sütunundan geniş olmasın, alt satıra geçsin; yoksa sütun genişler, yandakiler kayar.
        self.cerceve.bind("<Configure>", lambda olay: self.alt.config(wraplength=olay.width))
        # Kullanıcı düzeltmeye başlayınca kırmızı hata silinir (add="+": diğer bağlar korunur)
        self.giris.bind("<Key>", self._tus_basildi, add="+")
        for olay_adi in ("<<ComboboxSelected>>", "<<Paste>>", "<<Cut>>"):      # seçme, Ctrl+V, Ctrl+X
            self.giris.bind(olay_adi, lambda olay: self.hata(), add="+")

    def _tus_basildi(self, olay):
        """Harf yazılınca veya silinince hata kalkar; Tab gibi tuşlar hatayı silmez."""
        if (olay.char and olay.char.isprintable()) or olay.keysym in ("BackSpace", "Delete"):
            self.hata()

    def kutu_olustur(self, degisken, genislik, tur, doldur, **kw):
        """tur verilmezse düz giriş kutusu, verilirse o bileşen (ör. ttk.Combobox) kullanılır."""
        if tur is None:
            kutu = giris_kutusu(self.cerceve, degisken, genislik, **kw)
            kutu.pack(fill="x" if doldur else None, anchor="w", ipady=6, ipadx=6)
        else:
            kutu = tur(self.cerceve, textvariable=degisken, width=genislik, **kw)
            kutu.pack(fill="x" if doldur else None, anchor="w")
        return kutu

    def hata(self, mesaj=""):
        """Kutunun altında kırmızı mesaj gösterir; mesaj boşsa ipucuna döner."""
        kenar_rengi(self.giris, bool(mesaj))
        if mesaj:
            self.alt.config(text=mesaj, fg=HATA)
        else:
            self.alt.config(text=self.ipucu, fg=SOLUK)


class MetinAlani(Alan):
    """Alan'ın çok satırlı hâli (Not, Adres). Sadece kutusu farklı, hata gösterimi aynı."""

    def kutu_olustur(self, degisken, genislik, tur, doldur, **kw):
        kutu = tk.Text(self.cerceve, width=genislik, wrap="word", relief="flat", bd=0, padx=8, pady=6,
                       highlightthickness=1, highlightbackground=ALAN_KENAR, highlightcolor=YESIL,
                       fg=METIN, font="Normal", **kw)
        kutu.insert("1.0", degisken.get())

        # Text bileşeni StringVar'a bağlanamaz; yazılanı her tuşta biz aktarırız.
        def degiskene_yaz(olay):
            degisken.set(kutu.get("1.0", "end-1c"))

        kutu.bind("<KeyRelease>", degiskene_yaz)
        kutu.pack(fill="x")
        return kutu


class KaydirmaliAlan(tk.Frame):
    """İçeriği dikey kaydırılabilen çerçeve. Öğeler .ic içine konur."""

    def __init__(self, ust, bg, **kw):
        super().__init__(ust, bg=bg, **kw)
        self.tuval = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.cubuk = ttk.Scrollbar(self, orient="vertical", command=self.tuval.yview)
        self.ic = tk.Frame(self.tuval, bg=bg)
        self.pencere = self.tuval.create_window(0, 0, window=self.ic, anchor="nw")
        self.tuval.configure(yscrollcommand=self.cubuk.set)
        self.tuval.pack(side="left", fill="both", expand=True)
        self.ic.bind("<Configure>", lambda olay: self._ayarla())
        self.tuval.bind("<Configure>", self._boyut_degisti)
        for olay in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.tuval.bind_all(olay, self._tekerlek, add="+")

    def _boyut_degisti(self, olay):
        self.tuval.itemconfigure(self.pencere, width=olay.width)     # içerik tuval kadar geniş olsun
        self._ayarla()

    def _ayarla(self):
        """Kaydırma çubuğu sadece içerik sığmadığında görünür."""
        self.tuval.configure(scrollregion=self.tuval.bbox("all"))
        tuval_cizildi = self.tuval.winfo_height() > 1        # Tk, çizilmemiş bileşene 1 piksel der
        sigmiyor = tuval_cizildi and self.ic.winfo_reqheight() > self.tuval.winfo_height()
        if sigmiyor and not self.cubuk.winfo_ismapped():
            self.cubuk.pack(side="right", fill="y", before=self.tuval)
        elif not sigmiyor and self.cubuk.winfo_ismapped():
            self.cubuk.pack_forget()
            self.tuval.yview_moveto(0)

    def _tekerlek(self, olay):
        if not self.winfo_exists() or self.ic.winfo_reqheight() <= self.tuval.winfo_height():
            return
        yukari = olay.num == 4 or olay.delta > 0      # Linux'ta 4 numaralı düğme, Windows'ta artı delta
        if yukari:
            self.tuval.yview_scroll(-1, "units")
        else:
            self.tuval.yview_scroll(1, "units")


def tablo(ust, sutunlar, yukseklik=10):
    """sutunlar: [(kimlik, başlık, genişlik)] -> (çerçeve, Treeview). Dikey kaydırma çubuklu."""
    cerceve = ttk.Frame(ust)
    agac = ttk.Treeview(cerceve, columns=[sutun[0] for sutun in sutunlar], show="headings",
                        height=yukseklik, selectmode="browse")
    for kimlik, baslik, genislik in sutunlar:
        agac.heading(kimlik, text=baslik, anchor="w")
        agac.column(kimlik, width=genislik, minwidth=40, anchor="w", stretch=True)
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


def onay_sor(ust, baslik, kalin, metin, alt_metin, evet="Evet", hayir="Hayır"):
    """Taslaktaki onay penceresi: beyaz kutu, Hayır + kırmızı Evet. True/False döner."""
    pencere = tk.Toplevel(ust)
    pencere.title(baslik)
    pencere.configure(bg="white")
    pencere.resizable(False, False)
    pencere.transient(ust.winfo_toplevel())
    sonuc = {"evet": False}
    ic = tk.Frame(pencere, bg="white", padx=20, pady=18)
    ic.pack()
    satir = tk.Frame(ic, bg="white")
    satir.pack(anchor="w")
    etiket(satir, kalin, font="Kalin").pack(side="left")
    etiket(satir, metin).pack(side="left")
    etiket(ic, alt_metin, SOLUK).pack(anchor="w", pady=(4, 16))
    dugmeler = tk.Frame(ic, bg="white")
    dugmeler.pack(anchor="e")

    def kapat(cevap):
        sonuc["evet"] = cevap
        pencere.destroy()

    ikincil_buton(dugmeler, hayir, lambda: kapat(False)).pack(side="left", padx=(0, 8))
    ana_buton(dugmeler, evet, lambda: kapat(True), renk=HATA, koyu="#7f1d15").pack(side="left")
    pencere.bind("<Escape>", lambda olay: kapat(False))
    ortala(pencere, ust.winfo_toplevel())
    pencere.grab_set()
    pencere.wait_window()
    return sonuc["evet"]
