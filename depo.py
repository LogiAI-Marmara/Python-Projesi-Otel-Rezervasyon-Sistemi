"""JsonDepo: bir JSON dosyasını okur ve yazar."""
import json
import os


class JsonDepo:
    def __init__(self, yol, varsayilan):
        self.yol = yol
        self.varsayilan = varsayilan  # dosya yoksa/bozuksa dönecek değer ([] veya {})
        self.uyari = None             # arayüz bunu messagebox ile gösterebilir

    def yukle(self):
        try:
            with open(self.yol, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            self.uyari = f"{os.path.basename(self.yol)} bulunamadı, boş veriyle başlanıyor."
        except json.JSONDecodeError:
            self.uyari = f"{os.path.basename(self.yol)} bozuk, boş veriyle başlanıyor."
        return self.varsayilan

    def kaydet(self, veri):
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        # Önce geçici dosyaya yaz, sonra değiştir: yazarken program kapanırsa asıl dosya bozulmaz.
        gecici = self.yol + ".tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        os.replace(gecici, self.yol)
