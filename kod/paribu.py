"""Paribu Pass okuyucusu (Paribu Art, Paribu Vadi ve Paribu Pass'te satılan diğer etkinlikler).

Kategori sitemap'lerindeki her etkinlik sayfasının JSON-LD'sini okur; bir etkinliğin
tüm seansları (şehir ve mekanlarıyla) 'subEvent' olarak sayfada duruyor.
Sitemap'teki 'lastmod' değişmediyse sayfa yeniden indirilmez.
"""
import re
import time
from concurrent.futures import ThreadPoolExecutor

from ortak import Onbellek, getir, olaylardan_kayitlar

KATEGORILER = {"muzik": "Konser", "tiyatro": "Tiyatro", "gosteri": "Tiyatro", "festival": "Festival"}
TUR = {"MusicEvent": "Konser", "TheaterEvent": "Tiyatro", "ComedyEvent": "Stand-up",
       "DanceEvent": "Dans", "ChildrensEvent": "Çocuk", "Festival": "Festival"}


def oku(baslangic, bitis, paralel=3):
    onb = Onbellek("paribu")
    isler, hatalar, kayitlar = [], [], []
    for slug, kat in KATEGORILER.items():
        xml = getir(f"https://pass.paribu.com/{slug}/sitemap.xml")
        for url, lastmod in re.findall(r"<loc>(https://pass\.paribu\.com/[^<]+/[^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", xml):
            isler.append((url, lastmod or None, kat))

    def is_(item):
        url, lastmod, kat = item
        try:
            if url not in onb.veri or onb.veri[url].get("imza") != lastmod:
                time.sleep(0.3)
            olaylar = onb.olaylar(url, lastmod)
            return olaylardan_kayitlar(olaylar, "paribu", baslangic, bitis,
                                       lambda v: TUR.get(v.get("@type"), kat), url.rsplit("/", 1)[-1], url)
        except Exception as e:
            hatalar.append((url, str(e)))
            return []

    with ThreadPoolExecutor(max_workers=paralel) as havuz:
        for s in havuz.map(is_, isler):
            kayitlar.extend(s)
    onb.kaydet()
    return kayitlar, hatalar, {"sayfa": len(isler), "indirilen": onb.indirilen}
