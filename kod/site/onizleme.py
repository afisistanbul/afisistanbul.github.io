"""data/etkinlikler.json -> site/onizleme.html + site/onizleme-veri.json (yeni tasarım).

Veri sayfaya gömülmez, onizleme-veri.json'dan yüklenir (60 günlük veri büyük).
Afişler ziyaretçinin tarayıcısına doğrudan kaynak sitelerden gelir.
Tarihi/saati geçenler burada ve sayfada (dakikada bir) atılır.
"""
import datetime as dt
import json
import os
import re
import sys
from urllib.parse import quote

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
from ortak import IST  # noqa: E402

AY = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık"

# Vitrin ve kapak için büyük salonlar, önem sırasıyla
BUYUK_SALONLAR = ["volkswagen arena", "ülker sports", "cemil topuzlu", "harbiye açık", "bostancı gösteri", "zorlu psm - turkcell sahnesi",
                  "maximum uniq hall", "atatürk kültür merkezi", "crr", "lütfi kırdar", "zorlu psm",
                  "jolly joker", "bkm", "paribu art", "tersane"]
if os.environ.get("AFIS_DEMO"):  # sunum verisindeki hayali büyük salonlar
    BUYUK_SALONLAR += ["liman arena", "fener konser", "haliç fabrika", "mavi kubbe", "çamlık açık", "kristal opera"]


DEMO_SERIDI = ('<div class="demo-serit band" role="note"><div class="w">Tanıtım sürümü: bu sayfadaki etkinlikler, '
               'mekanlar ve afişler hayali örneklerdir; gerçek bir etkinliği göstermez.</div></div>')


def temiz(b):
    """Başlığın sonundaki "- 13 Aralık" gibi tarih eklerini atar."""
    return re.sub(rf"\s*[-–|]\s*\d{{1,2}}\s+({AY})\b.*$", "", b or "", flags=re.I).strip() or b


def kucuk(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


def salon_sirasi(e):
    m = kucuk(e["mekan"])
    return next((i for i, s in enumerate(BUYUK_SALONLAR) if s in m), None)


def kisa(e):
    r = {"d": e["tarih"], "t": e["saat"], "b": temiz(e["baslik"]), "k": e["kategori"], "m": e["mekan"],
            "s": e["semt"], "u": e["bilet_linki"], "src": e["kaynak"],
            "g": quote(e["gorsel"], safe=":/?&=%#@+,;~") if e.get("gorsel") else "",
            "gs": [quote(g, safe=":/?&=%#@+,;~") for g in e.get("diger_gorseller") or []]}
    if not r["gs"]:
        del r["gs"]
    o, gorulen = [], {e["kaynak"]}
    for x in e.get("diger_linkler") or []:
        if x.get("link") and x.get("kaynak") not in gorulen:
            gorulen.add(x["kaynak"])
            o.append([x["kaynak"], x["link"]])
    if o:
        r["o"] = o
    return r


def main():
    simdi = dt.datetime.now(IST)
    bugun, saat = simdi.date().isoformat(), simdi.strftime("%H:%M")
    hafta_sonu = (simdi.date() + dt.timedelta(days=7)).isoformat()
    with open(os.path.join(KOK, "data", "etkinlikler.json"), encoding="utf-8") as f:
        d = [e for e in json.load(f)
             if e["tarih"] > bugun or (e["tarih"] == bugun and (not e.get("saat") or e["saat"] >= saat))]

    # Vitrin: büyük salonlarda afişli etkinlikler, başlığa göre tekil, önce salonun önemi sonra tarih
    adaylar = sorted((e for e in d if e.get("gorsel") and e["tarih"] <= hafta_sonu and salon_sirasi(e) is not None),
                     key=lambda e: (salon_sirasi(e), e["tarih"], e["saat"] or ""))
    secki, gorulen = [], set()
    for e in adaylar:
        k = kucuk(temiz(e["baslik"]))
        if k not in gorulen:
            gorulen.add(k)
            secki.append(e)
    # Az kalırsa günün seçkisinden (puanlı) afişli olanlarla tamamla
    yol = os.path.join(KOK, "data", "secki", f"{bugun}.json")
    if len(secki) < 6 and os.path.exists(yol):
        with open(yol, encoding="utf-8") as f:
            for e in sorted(json.load(f)["secilen"], key=lambda e: -e["puan"]):
                if e.get("gorsel") and kucuk(temiz(e["baslik"])) not in gorulen:
                    gorulen.add(kucuk(temiz(e["baslik"])))
                    secki.append(e)

    guncel = max((e["cekilme_zamani"] for e in d), default="")
    try:
        guncel = dt.datetime.strptime(guncel, "%Y-%m-%d %H:%M").strftime("%d.%m.%Y %H:%M")
    except ValueError:
        pass
    veri = {"e": [kisa(e) for e in d], "secki": [kisa(e) for e in secki[:9]], "guncel": guncel}
    js = json.dumps(veri, ensure_ascii=False, separators=(",", ":"))
    eposta = os.environ.get("AFIS_EPOSTA", "info@afisistanbul.com").strip()
    with open(os.path.join(KOK, "site", "sablon_onizleme.html"), encoding="utf-8") as f:
        html = (f.read().replace("__SURUM__", simdi.strftime("%Y%m%d%H%M"))
                .replace("__DEMO__", DEMO_SERIDI if os.environ.get("AFIS_DEMO") else "")
                .replace("__EPOSTA__", f'<p class="ilet-l"><a href="mailto:{eposta}">{eposta}</a></p>' if eposta else ""))
    with open(os.path.join(KOK, "site", "onizleme.html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(KOK, "site", "onizleme-veri.json"), "w", encoding="utf-8") as f:
        f.write(js)
    print(len(d), "etkinlik, vitrin:", len(veri["secki"]), ",", len(js) // 1024, "KB veri")


if __name__ == "__main__":
    main()
