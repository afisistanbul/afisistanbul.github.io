"""data/etkinlikler.json -> site/onizleme.html: yeni tasarımın önizleme sayfası.

Ana sayfaya (site/index.html) dokunmaz. Afişler sayfaya gömülmez; ziyaretçinin
tarayıcısı onları doğrudan kaynak sitelerden yükler.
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


def temiz(b):
    """Başlığın sonundaki "- 13 Aralık" gibi tarih eklerini atar."""
    return re.sub(rf"\s*[-–|]\s*\d{{1,2}}\s+({AY})\b.*$", "", b or "", flags=re.I).strip() or b


def kucuk(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


def salon_sirasi(e):
    m = kucuk(e["mekan"])
    return next((i for i, s in enumerate(BUYUK_SALONLAR) if s in m), None)


def kisa(e):
    return {"d": e["tarih"], "t": e["saat"], "b": temiz(e["baslik"]), "k": e["kategori"], "m": e["mekan"],
            "s": e["semt"], "u": e["bilet_linki"], "src": e["kaynak"],
            "g": quote(e["gorsel"], safe=":/?&=%#@+,;~") if e.get("gorsel") else "",
            "gs": [quote(g, safe=":/?&=%#@+,;~") for g in e.get("diger_gorseller") or []]}


def main():
    bugun = dt.datetime.now(IST).date().isoformat()
    with open(os.path.join(KOK, "data", "etkinlikler.json"), encoding="utf-8") as f:
        d = [e for e in json.load(f) if e["tarih"] >= bugun]

    # Vitrin: büyük salonlarda afişli etkinlikler, başlığa göre tekil, önce salonun önemi sonra tarih
    adaylar = sorted((e for e in d if e.get("gorsel") and salon_sirasi(e) is not None),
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

    veri = {"e": [kisa(e) for e in d], "secki": [kisa(e) for e in secki[:9]], "img": {},
            "guncel": max((e["cekilme_zamani"] for e in d), default="")}
    js = json.dumps(veri, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    with open(os.path.join(KOK, "site", "sablon_onizleme.html"), encoding="utf-8") as f:
        html = f.read().replace("__VERI__", js)
    with open(os.path.join(KOK, "site", "onizleme.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(len(d), "etkinlik, vitrin:", len(veri["secki"]), ",", len(html) // 1024, "KB")


if __name__ == "__main__":
    main()
