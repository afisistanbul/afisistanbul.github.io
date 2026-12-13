"""data/etkinlikler.json -> site/index.html (veriyi sayfaya gömer)."""
import json
d = json.load(open("data/etkinlikler.json", encoding="utf-8"))
kisa = [{"d": e["tarih"], "t": e["saat"], "b": e["baslik"], "k": e["kategori"], "m": e["mekan"],
         "s": e["semt"], "f": e["fiyat_baslangic"], "u": e["bilet_linki"], "src": e["kaynak"]} for e in d]
guncel = max(e["cekilme_zamani"] for e in d)
html = open("site/sablon.html", encoding="utf-8").read()
veri = json.dumps(kisa, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = html.replace("__DATA__", veri).replace("__GUNCEL__", guncel)
open("site/index.html", "w", encoding="utf-8").write(html)
print(len(kisa), "etkinlik,", len(html)//1024, "KB")
