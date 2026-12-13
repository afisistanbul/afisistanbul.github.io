"""Biletix okuyucusu.

1. Etkinlik sitemap'inden İstanbul'daki ve tarih aralığındaki adresleri seçer
   (adreste kategori, tarih ve şehir yazıyor).
2. Her etkinlik sayfasındaki yapılandırılmış veriyi (schema.org JSON-LD) okur:
   başlık, başlangıç saati, mekan, semt, fiyat, görsel.
"""
import datetime as dt
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from ortak import anahtar_kelime_kategori, bos_kayit, getir, istanbul_zamani, tr_baslik

SITEMAP_URL = "https://www.biletix.com/wbtxapi/api/v1/siteMap/event"
URL_DESENI = re.compile(
    r"/etkinlik/(?P<kod>[^/]+)/TURKIYE/tr/(?P<kat>[a-z]+)-.*-(?P<g>\d\d)-(?P<a>\d\d)-(?P<y>\d{4})-istanbul$"
)
ALINMAYAN_KATEGORILER = {"sport", "other"}  # spor ve atölye/tadım/sergi gibi "diğer"ler kapsam dışı
TUR_KATEGORI = {
    "MusicEvent": "Konser",
    "TheaterEvent": "Tiyatro",
    "ComedyEvent": "Stand-up",
    "DanceEvent": "Dans",
    "ChildrensEvent": "Çocuk",
    "Festival": "Festival",
    "ExhibitionEvent": None,  # sergiler ilk aşamada kapsam dışı
    "VisualArtsEvent": None,
}
URL_KATEGORI = {"music": "Konser", "art": "Sahne", "family": "Çocuk", "other": "Diğer"}


def adresleri_sec(baslangic, bitis):
    xml = getir(SITEMAP_URL)
    secilen = {}
    for url in re.findall(r"<loc>(.*?)</loc>", xml):
        m = URL_DESENI.search(url)
        if not m or m["kat"] in ALINMAYAN_KATEGORILER:
            continue
        tarih = dt.date(int(m["y"]), int(m["a"]), int(m["g"]))
        if baslangic <= tarih <= bitis:
            secilen[m["kod"]] = (url, m["kat"])
    return secilen


def sayfadan_oku(kod, url, url_kat):
    html = getir(url)
    olaylar = []
    for blok in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            veri = json.loads(blok)
        except json.JSONDecodeError:
            continue
        for v in veri if isinstance(veri, list) else [veri]:
            if isinstance(v, dict) and v.get("startDate"):
                olaylar.append(v)
    kayitlar = []
    for v in olaylar:
        tur = v.get("@type")
        if tur in TUR_KATEGORI and TUR_KATEGORI[tur] is None:
            continue  # sergi vb.
        kategori = TUR_KATEGORI.get(tur) or URL_KATEGORI.get(url_kat, "Diğer")
        if url_kat == "family":
            kategori = "Çocuk"
        kategori = anahtar_kelime_kategori((v.get("name") or ""), kategori)
        if kategori is None:
            continue
        z = istanbul_zamani(v["startDate"])
        yer = v.get("location") or {}
        adres = yer.get("address") or {}
        teklif = v.get("offers") or {}
        if isinstance(teklif, list):
            teklif = teklif[0] if teklif else {}
        if v.get("eventStatus", "").endswith("EventCancelled"):
            continue
        kayitlar.append(bos_kayit(
            tarih=z.strftime("%Y-%m-%d"),
            saat=z.strftime("%H:%M"),
            baslik=(v.get("name") or "").strip(),
            kategori=kategori,
            mekan=yer.get("name"),
            semt=tr_baslik(adres.get("streetAddress")),
            fiyat_baslangic=teklif.get("price"),
            bilet_linki=v.get("url") or url,
            kaynak="biletix",
            kaynak_id=kod,
            gorsel=v.get("image") if isinstance(v.get("image"), str) else None,
        ))
    return kayitlar


def oku(baslangic: dt.date, bitis: dt.date, paralel=3):
    adresler = adresleri_sec(baslangic, bitis)
    kayitlar, hatalar = [], []

    def is_(item):
        kod, (url, kat) = item
        time.sleep(0.3)  # siteyi yormamak için
        try:
            return sayfadan_oku(kod, url, kat)
        except Exception as hata:
            hatalar.append((url, str(hata)))
            return []

    with ThreadPoolExecutor(max_workers=paralel) as havuz:
        for sonuc in havuz.map(is_, adresler.items()):
            kayitlar.extend(sonuc)
    # Sayfa, aralık dışına düşen bir seansı gösteriyorsa ele
    kayitlar = [k for k in kayitlar if baslangic.isoformat() <= k["tarih"] <= bitis.isoformat()]
    return kayitlar, hatalar
