"""data/etkinlikler.json -> site/index.html + site/veri.json

Sayfa veriyi veri.json'dan yükler (60 günlük veri sayfaya gömülemeyecek kadar büyük).
Geçmiş etkinlikler hem burada hem sayfada (dakikada bir) atılır.
"""
import json
import os
import re
from datetime import datetime, timedelta, timezone

AY = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"
IST = timezone(timedelta(hours=3))
EPOSTA = os.environ.get("AFIS_EPOSTA", "info@afisistanbul.com").strip()  # iletişim e-postası, belli olunca doldurulur


def temiz(b):
    """Başlığın sonundaki "- 13 Aralık" gibi tarih eklerini atar."""
    return re.sub(rf"\s*[-–|]\s*\d{{1,2}}\s+({AY})\b.*$", "", b or "", flags=re.I).strip() or b


def https(u):
    return u if u and u.startswith("https://") else None


d = json.load(open("data/etkinlikler.json", encoding="utf-8"))
simdi = datetime.now(IST)
bugun, saat = simdi.strftime("%Y-%m-%d"), simdi.strftime("%H:%M")

kisa = []
for e in d:
    if e["tarih"] < bugun or (e["tarih"] == bugun and e.get("saat") and e["saat"] < saat):
        continue
    r = {"d": e["tarih"], "t": e["saat"], "b": temiz(e["baslik"]), "k": e["kategori"], "m": e["mekan"],
         "s": e["semt"], "u": e["bilet_linki"], "src": e["kaynak"]}
    g = https(e.get("gorsel")) or next((https(x) for x in e.get("diger_gorseller") or [] if https(x)), None)
    if g:
        r["g"] = g
    o, gorulen = [], {e["kaynak"]}
    for x in e.get("diger_linkler") or []:
        if x.get("link") and x.get("kaynak") not in gorulen:
            gorulen.add(x.get("kaynak"))
            o.append([x["kaynak"], x["link"]])
    if o:
        r["o"] = o
    kisa.append(r)

kisa.sort(key=lambda r: (r["d"], r["t"] or "99"))
guncel = max(e["cekilme_zamani"] for e in d)
try:
    guncel_yazi = datetime.strptime(guncel, "%Y-%m-%d %H:%M").strftime("%d.%m.%Y %H:%M")  # zaten İstanbul saati
except ValueError:
    guncel_yazi = guncel

eposta = (f'<p class="ilet-l"><a href="mailto:{EPOSTA}">{EPOSTA}</a></p>' if EPOSTA else "")
html = open("site/sablon.html", encoding="utf-8").read()
html = (html.replace("__GUNCEL__", guncel_yazi).replace("__SURUM__", simdi.strftime("%Y%m%d%H%M"))
        .replace("__EPOSTA__", eposta))
open("site/index.html", "w", encoding="utf-8").write(html)
veri = json.dumps(kisa, ensure_ascii=False, separators=(",", ":"))
open("site/veri.json", "w", encoding="utf-8").write(veri)
print(len(kisa), "etkinlik,", len(veri) // 1024, "KB veri,", len(html) // 1024, "KB sayfa")
