"""Basit .xlsx yazıcı: yalnızca standart kütüphane (zipfile + XML).

Bir .xlsx dosyası, içinde birkaç XML dosyası olan bir zip arşividir. Burada sadece
raporun ihtiyacı olan özellikler var: birden çok sayfa, kalın ve sabit başlık satırı,
sütun genişlikleri, TL / yüzde / tarih / ondalık biçimleri, gri ve kalın satırlar.
Grafik yoktur.

sayfa = {"ad": "Özet",
         "sutunlar": [("Başlık", "metin", 20), ("Tutar", "tl", 14)],   # (başlık, biçim, genişlik)
         "satirlar": [["Gelir", 5400], ...],
         "gri": {satır indeksleri}, "kalin": {satır indeksleri}}
Bir hücre (değer, biçim) ikilisi de olabilir; o zaman sütunun biçimi yerine bu biçim kullanılır.
"""
import re
import zipfile
from datetime import date, datetime
from xml.sax.saxutils import escape

# biçim adı -> Excel sayı biçimi kimliği (164+ özel biçimlerdir)
BICIMLER = {"metin": 0, "sayi": 1, "tl": 164, "yuzde": 165, "tarih": 166, "ondalik": 167}
OZEL = {164: '#,##0 "TL"', 165: "0.0%", 166: "dd.mm.yyyy", 167: "0.0"}
SURUMLER = ["normal", "kalin", "gri", "baslik"]          # yazı tipi çeşitleri
YASAK_KARAKTER = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _stil(bicim, surum):
    """styles.xml'deki cellXfs sırası: her biçim için 4 sürüm, sırasıyla."""
    return list(BICIMLER).index(bicim) * len(SURUMLER) + SURUMLER.index(surum)


def _sutun_harfi(i):
    harf = ""
    i += 1
    while i:
        i, kalan = divmod(i - 1, 26)
        harf = chr(65 + kalan) + harf
    return harf


def _hucre(ref, deger, stil):
    if deger is None or deger == "":
        return f'<c r="{ref}" s="{stil}"/>'
    if isinstance(deger, (date, datetime)):
        gun = deger.date() if isinstance(deger, datetime) else deger
        deger = (gun - date(1899, 12, 30)).days        # Excel tarihleri gün sayısıdır
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        metin = escape(YASAK_KARAKTER.sub("", str(deger)))
        return f'<c r="{ref}" s="{stil}" t="inlineStr"><is><t xml:space="preserve">{metin}</t></is></c>'
    return f'<c r="{ref}" s="{stil}"><v>{deger}</v></c>'


def _sayfa_xml(sayfa):
    sutunlar = sayfa["sutunlar"]
    gri, kalin = sayfa.get("gri", set()), sayfa.get("kalin", set())
    satirlar = [f'<row r="1">' + "".join(
        _hucre(f"{_sutun_harfi(j)}1", baslik, _stil("metin", "baslik"))
        for j, (baslik, _, _) in enumerate(sutunlar)) + "</row>"]
    for i, satir in enumerate(sayfa["satirlar"]):
        surum = "kalin" if i in kalin else "gri" if i in gri else "normal"
        hucreler = []
        for j, deger in enumerate(satir):
            bicim = sutunlar[j][1]
            if isinstance(deger, tuple):
                deger, bicim = deger
            hucreler.append(_hucre(f"{_sutun_harfi(j)}{i + 2}", deger, _stil(bicim, surum)))
        satirlar.append(f'<row r="{i + 2}">' + "".join(hucreler) + "</row>")
    genislikler = "".join(f'<col min="{j + 1}" max="{j + 1}" width="{g}" customWidth="1"/>'
                          for j, (_, _, g) in enumerate(sutunlar))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>'
            f'<cols>{genislikler}</cols><sheetData>{"".join(satirlar)}</sheetData></worksheet>')


def _stiller_xml():
    bicimler = "".join(f'<numFmt numFmtId="{k}" formatCode="{escape(v, {chr(34): "&quot;"})}"/>'
                       for k, v in OZEL.items())
    # yazı tipleri: 0 normal, 1 kalın, 2 gri; dolgular: 0-1 zorunlu, 2 başlık zemini
    xfs = []
    for kimlik in BICIMLER.values():
        for surum in SURUMLER:
            font = {"normal": 0, "kalin": 1, "gri": 2, "baslik": 1}[surum]
            dolgu = 2 if surum == "baslik" else 0
            xfs.append(f'<xf numFmtId="{kimlik}" fontId="{font}" fillId="{dolgu}" borderId="0" '
                       f'applyNumberFormat="1" applyFont="1" applyFill="1"/>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<numFmts count="{len(OZEL)}">{bicimler}</numFmts>'
            '<fonts count="3"><font><sz val="11"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><name val="Calibri"/></font>'
            '<font><sz val="11"/><color rgb="FF808080"/><name val="Calibri"/></font></fonts>'
            '<fills count="3"><fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFE6EFE8"/></patternFill></fill></fills>'
            '<borders count="1"><border/></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            f'<cellXfs count="{len(xfs)}">{"".join(xfs)}</cellXfs>'
            '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def xlsx_yaz(yol, sayfalar):
    adlar = [escape(s["ad"][:31]) for s in sayfalar]      # Excel sayfa adı en fazla 31 karakter
    sayfa_listesi = "".join(f'<sheet name="{ad}" sheetId="{i + 1}" r:id="rId{i + 1}"/>'
                            for i, ad in enumerate(adlar))
    iliskiler = "".join(
        f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        f'relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(sayfalar)))
    iliskiler += (f'<Relationship Id="rId{len(sayfalar) + 1}" Type="http://schemas.openxmlformats.org/'
                  'officeDocument/2006/relationships/styles" Target="styles.xml"/>')
    turler = "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/'
                     'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                     for i in range(len(sayfalar)))
    with zipfile.ZipFile(yol, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/'
                   'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/'
                   'vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   f'{turler}</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                   'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   f'<sheets>{sayfa_listesi}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   f'{iliskiler}</Relationships>')
        z.writestr("xl/styles.xml", _stiller_xml())
        for i, sayfa in enumerate(sayfalar):
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", _sayfa_xml(sayfa))
