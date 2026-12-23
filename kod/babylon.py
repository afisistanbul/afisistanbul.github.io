"""Babylon (Bomontiada) okuyucusu: babylon.com.tr.

1. Sitenin kendi sitemap'inden (/sitemap/event-N.xml) etkinlik adreslerini alır; adreste tarih yazıyor
   (/tr/etkinlik-detay/22-ocak-2027/bugy), aralık dışındakiler hiç açılmaz.
2. Etkinlik sayfasından başlığı, "Etkinlik Programı"ndaki saatleri, bilet bağlantılarını ve görseli okur.
   Programda sahne saati varsa o, yoksa kapı açılış saatinin bir saat sonrası alınır
   (Biletix/Passo'daki başlangıç saatiyle eşleşmesi için; tekilleştirme saate bakıyor).
"""
import datetime as dt
import html as htmlmod
import json
import re
import time

from ortak import anahtar_kelime_kategori, bos_kayit, getir, tr_kucuk

KOK = "https://babylon.com.tr"
AY = {"ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6, "temmuz": 7,
      "agustos": 8, "eylul": 9, "ekim": 10, "kasim": 11, "aralik": 12}
ADRES = re.compile(r"/tr/etkinlik-detay/(\d{1,2})-([a-z]+)-(\d{4})/([^<\s]+)")
GECE = re.compile(r"\b(parti|party|partisi|dj|selects|algorave|gecesi|wedding|techno|house)\b")


def _rsc(h):
    """Next.js sayfasının içindeki veri parçalarını tek metin olarak döndürür."""
    parcalar = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', h, re.S)
    return "".join(json.loads('"' + p + '"') for p in parcalar)


def _saat(rsc):
    satirlar = re.findall(r'"event-detail__schedule-event-time","children":"(\d{1,2}[:.]\d{2})"\}\],"([^"]*)"', rsc)
    sahne = [s for s, ad in satirlar if not re.search(r"kap[ıi]|door", tr_kucuk(ad))]
    if sahne:
        return sahne[0].replace(".", ":").zfill(5)
    if satirlar:  # yalnızca kapı saati var: gösteri genelde bir saat sonra
        s, d = map(int, satirlar[0][0].replace(".", ":").split(":"))
        return f"{(s + 1) % 24:02d}:{d:02d}"
    return None


PLATFORM = {"biletix": "biletix", "passo": "passo", "bubilet": "bubilet", "bugece": "bugece",
            "mobilet": "mobilet", "biletinial": "biletinial", "biletino": "biletino", "paribu": "paribu"}


def _platform(url):
    return next((ad for k, ad in PLATFORM.items() if k in url), "babylon")


def oku(baslangic, bitis):
    adresler = {}
    for n in range(1, 10):
        try:
            xml = getir(f"{KOK}/sitemap/event-{n}.xml", deneme=1)
        except Exception:
            break
        for g, ay, y, slug in ADRES.findall(xml):
            if ay not in AY:
                continue
            tarih = dt.date(int(y), AY[ay], int(g))
            if baslangic <= tarih <= bitis:
                adresler[f"/tr/etkinlik-detay/{g}-{ay}-{y}/{slug}"] = tarih
    kayitlar, hatalar = [], []
    for yol, tarih in sorted(adresler.items(), key=lambda x: x[1]):
        url = KOK + yol
        try:
            h = getir(url)
            rsc = _rsc(h)
            m = re.search(r'"event-detail__section-header".*?"__html":"(.*?)"\}', rsc)
            baslik = htmlmod.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else None
            if not baslik:
                og = re.search(r'<meta property="og:title" content="([^"]*)"', h)
                baslik = htmlmod.unescape(og.group(1)).rsplit(" - Babylon", 1)[0].strip() if og else slug
            biletler = re.findall(r'"event-detail__ticket-link-anchor","href":"(https://[^"]+)"', rsc)
            gor = re.search(r'<img[^>]*src="(https://www\.babylon\.com\.tr/static/uploads/[^"]+)"', h)
            baslik = re.sub(r"^[^:]{2,40}\bsunar\s*:\s*", "", baslik, flags=re.I)  # "Modundayız Sunar: Bugy" -> "Bugy"
            kat = anahtar_kelime_kategori(baslik, "Gece / DJ" if GECE.search(tr_kucuk(baslik)) else "Konser")
            if kat is None:
                continue
            kayitlar.append(bos_kayit(
                tarih=tarih.isoformat(), saat=_saat(rsc), baslik=baslik, kategori=kat,
                mekan="Babylon", semt="Şişli", bilet_linki=url, kaynak="babylon",
                kaynak_id=yol.rsplit("/", 1)[-1], gorsel=htmlmod.unescape(gor.group(1)) if gor else None,
                diger_linkler=[{"kaynak": _platform(b), "link": b.split("?utm_")[0]} for b in dict.fromkeys(biletler)],
            ))
            time.sleep(0.5)
        except Exception as e:
            hatalar.append((url, str(e)))
    return kayitlar, hatalar
