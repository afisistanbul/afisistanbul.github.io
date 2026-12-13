"""data/etkinlikler.json -> site/index.html (veriyi sayfaya gömer)."""
import json
import re

AY = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"


def temiz(b):
    """Başlığın sonundaki "- 13 Aralık" gibi tarih eklerini atar."""
    return re.sub(rf"\s*[-–|]\s*\d{{1,2}}\s+({AY})\b.*$", "", b or "", flags=re.I).strip() or b


d = json.load(open("data/etkinlikler.json", encoding="utf-8"))
kisa = [{"d": e["tarih"], "t": e["saat"], "b": temiz(e["baslik"]), "k": e["kategori"], "m": e["mekan"],
         "s": e["semt"], "u": e["bilet_linki"], "src": e["kaynak"]} for e in d]
guncel = max(e["cekilme_zamani"] for e in d)
html = open("site/sablon.html", encoding="utf-8").read()
veri = json.dumps(kisa, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = html.replace("__DATA__", veri).replace("__GUNCEL__", guncel)
open("site/index.html", "w", encoding="utf-8").write(html)
print(len(kisa), "etkinlik,", len(html)//1024, "KB")
