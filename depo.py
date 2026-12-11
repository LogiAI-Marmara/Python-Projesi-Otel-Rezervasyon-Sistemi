"""JsonDepo: bir JSON dosyasını okur ve yazar."""
import json
import os
import shutil


class JsonDepo:
    def __init__(self, yol, varsayilan):
        self.yol = yol
        self.varsayilan = varsayilan  # dosya yoksa/bozuksa dönecek değer ([] veya {})
        self.uyari = None             # arayüz bunu messagebox ile gösterebilir

    def yukle(self):
        try:
            with open(self.yol, encoding="utf-8") as f:
                veri = json.load(f)
        except FileNotFoundError:
            self.uyari = f"{os.path.basename(self.yol)} bulunamadı, boş veriyle başlanıyor."
            return self.varsayilan
        except ValueError:            # JSON biçimi veya karakter kodlaması bozuk
            self.bozuk_bildir("bozuk, boş veriyle başlanıyor")
            return self.varsayilan
        if not isinstance(veri, type(self.varsayilan)):      # liste beklenirken sözlük gelmesi gibi
            self.bozuk_bildir("bozuk, boş veriyle başlanıyor")
            return self.varsayilan
        return veri

    def bozuk_bildir(self, sorun):
        """Uyarı yazar ve dosyayı .bozuk adıyla kopyalar; sonraki kayıt eski veriyi yok etmesin."""
        yedek = self.yol + ".bozuk"
        shutil.copy(self.yol, yedek)
        self.uyari = f"{os.path.basename(self.yol)} {sorun}. Eski dosya: {os.path.basename(yedek)}"

    def kaydet(self, veri):
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        # Önce geçici dosyaya yaz, sonra değiştir: yazarken program kapanırsa asıl dosya bozulmaz.
        gecici = self.yol + ".tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        os.replace(gecici, self.yol)
