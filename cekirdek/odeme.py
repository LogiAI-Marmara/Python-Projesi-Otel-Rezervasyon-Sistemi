"""Odeme: kart kontrolleri ve sahte (test) ödeme.

Gerçek para çekilmez. Kart numarasının tamamı ve CVV hiçbir yere yazılmaz;
dışarıya sadece kart türü, son 4 hane ve işlem numarası verilir.
"""
import uuid
from datetime import date

from .modeller import AlanHatasi

SAGLAYICILAR = ["iyzico", "PayTR", "Param", "Sipay", "Stripe"]  # hepsi taklit edilir, gerçek ödeme yok


def kart_turu_bul(numara):
    """BIN (ilk haneler) ile kart türü: Visa 4 ile, Mastercard 51–55 veya 2221–2720 ile başlar."""
    if numara.startswith("4"):
        return "Visa"
    if 51 <= int(numara[:2]) <= 55 or 2221 <= int(numara[:4]) <= 2720:
        return "Mastercard"
    return None


def luhn_gecerli(numara):
    """Luhn: sağdan her ikinci hane 2 ile çarpılır (9'dan büyükse 9 çıkarılır), toplam 10'a bölünmeli."""
    toplam = 0
    for i, hane in enumerate(reversed(numara)):
        rakam = int(hane)
        if i % 2 == 1:
            rakam *= 2
            if rakam > 9:
                rakam -= 9
        toplam += rakam
    return toplam % 10 == 0


def son_kullanma_gecerli(skt, bugun):
    """'AA/YY' biçimi; kart o ayın sonuna kadar geçerlidir."""
    parca = skt.strip().split("/")
    if len(parca) != 2 or not all(kisim.isdigit() and len(kisim) == 2 for kisim in parca):
        return False
    ay, yil = int(parca[0]), 2000 + int(parca[1])
    return 1 <= ay <= 12 and (yil, ay) >= (bugun.year, bugun.month)


class Odeme:
    def __init__(self, bugun=None):
        self._bugun = bugun

    @property
    def bugun(self):
        return self._bugun or date.today()

    def kart_kontrol(self, kart_no, skt, cvv):
        """Hatalıysa AlanHatasi; geçerliyse (temiz numara, kart türü) döner."""
        numara = str(kart_no).replace(" ", "").replace("-", "")
        if not numara.isdigit() or len(numara) != 16:
            raise AlanHatasi("Kart numarası 16 rakam olmalı.", "kart_no")
        tur = kart_turu_bul(numara)
        if tur is None:
            raise AlanHatasi("Sadece Visa ve Mastercard kabul edilir.", "kart_no")
        if not luhn_gecerli(numara):
            raise AlanHatasi("Kart numarası geçersiz.", "kart_no")
        if not son_kullanma_gecerli(str(skt), self.bugun):
            raise AlanHatasi("Son kullanma tarihi AA/YY biçiminde ve geçmemiş olmalı.", "skt")
        cvv = str(cvv).strip()
        if not cvv.isdigit() or len(cvv) != 3:
            raise AlanHatasi("CVV 3 rakam olmalı.", "cvv")
        return numara, tur

    def ode(self, saglayici, kart_no, skt, cvv, tutar):
        """Sahte ödeme. Başarılıysa kaydedilecek özet bilgiyi döner (kart no ve CVV yok)."""
        if saglayici not in SAGLAYICILAR:
            raise ValueError("Geçerli bir ödeme sağlayıcısı seçin.")
        if tutar <= 0:
            raise ValueError("Ödeme tutarı pozitif olmalı.")
        numara, tur = self.kart_kontrol(kart_no, skt, cvv)
        return {
            "saglayici": saglayici,
            "kart_turu": tur,
            "son4": numara[-4:],
            "islem_no": "ISL-" + uuid.uuid4().hex[:8].upper(),
        }
