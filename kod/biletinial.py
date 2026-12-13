"""Biletinial okuyucusu.

1. Sitenin kendi 'daha fazla yükle' uç noktası (/List/GetMoreItems) ile İstanbul'daki
   gösterileri ve seans tarihlerini sayfa sayfa alır.
2. Seansı tarih aralığına düşen gösterilerin sayfasındaki JSON-LD'den her seansın
   mekanını, saatini ve fiyatını okur (bir gösteri farklı salonlarda oynayabiliyor).
"""
import datetime as dt
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from ortak import USER_AGENT, Onbellek, olaylardan_kayitlar

LISTE = ("https://biletinial.com/List/GetMoreItems?region=tr-tr&cityId=147&cityUrl=istanbul&order=0"
         "&isKids={kids}&isCampaign=false&isForeign=false&organizerUrl={org}&page={sayfa}")
KATEGORILER = [("tiyatro", "false", "Tiyatro"), ("muzik", "false", "Konser"),
               ("opera-bale", "false", "Dans"), ("tiyatro", "true", "Çocuk")]


def _liste(org, kids, sayfa):
    istek = urllib.request.Request(LISTE.format(org=org, kids=kids, sayfa=sayfa),
                                   headers={"User-Agent": USER_AGENT, "X-Requested-With": "XMLHttpRequest"})
    with urllib.request.urlopen(istek, timeout=30) as y:
        return json.loads(y.read().decode("utf-8"))


def oku(baslangic, bitis, paralel=3):
    onb = Onbellek("biletinial")
    gosteriler, cocuk = {}, set()
    for org, kids, kat in KATEGORILER:
        sayfa = 1
        while sayfa <= 60:
            d = _liste(org, kids, sayfa)
            for g in d.get("items", []):
                url = f"https://biletinial.com/tr-tr/{g.get('organizerUrl') or org}/{g['seoUrl']}"
                if kids == "true":
                    cocuk.add(url)
                seanslar = sorted(s[:10] for s in g.get("seances") or [])
                # API seansların sadece bir kısmını veriyor: ilk ve son seans aralığa değiyorsa sayfaya bak
                if seanslar and seanslar[0] <= bitis.isoformat() and seanslar[-1] >= baslangic.isoformat():
                    gosteriler.setdefault(url, (g["id"], ",".join(sorted(g.get("seances") or [])), kat))
            if not d.get("hasMore"):
                break
            sayfa += 1
            time.sleep(0.5)
    gosteriler = {u: (i, imza, "Çocuk" if u in cocuk else k) for u, (i, imza, k) in gosteriler.items()}

    kayitlar, hatalar = [], []

    def is_(item):
        url, (gid, imza, kat) = item
        try:
            if onb.veri.get(url, {}).get("imza") != imza:
                time.sleep(0.3)
            olaylar = onb.olaylar(url, imza)
            return olaylardan_kayitlar(olaylar, "biletinial", baslangic, bitis, kat, str(gid), url)
        except Exception as e:
            hatalar.append((url, str(e)))
            return []

    with ThreadPoolExecutor(max_workers=paralel) as havuz:
        for s in havuz.map(is_, gosteriler.items()):
            kayitlar.extend(s)
    onb.kaydet()
    return kayitlar, hatalar, {"gosteri": len(gosteriler), "indirilen": onb.indirilen}
