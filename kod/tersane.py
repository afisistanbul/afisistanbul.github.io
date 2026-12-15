"""Tersane İstanbul okuyucusu: tersaneistanbul.com.tr/deneyimler sayfasındaki deneyim kayıtları.

Sayfa Next.js ile yapılmış; veriler sayfanın içine gömülü JSON parçalarında duruyor.
Tersane'nin büyük konserleri zaten Biletix/BUGECE'den geliyor; burada sadece kendi
sitesinde satılan/duyurulan konser, tiyatro ve stand-up'ları alıyoruz.
"""
import datetime as dt
import json
import re

from ortak import anahtar_kelime_kategori, bos_kayit, getir, tr_kucuk

URL = "https://www.tersaneistanbul.com.tr/deneyimler"
KATEGORI = {"concert": "Konser", "music": "Konser", "theater": "Tiyatro", "theatre": "Tiyatro",
            "stand-up": "Stand-up", "standup": "Stand-up", "comedy": "Stand-up", "dance": "Dans"}
AY_EN = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}
AY_EN.update({m: i + 1 for i, m in enumerate(["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz",
                                               "ağustos", "eylül", "ekim", "kasım", "aralık"])})


def _deneyimler(html):
    parcalar = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.S)
    ham = "".join(json.loads('"' + p + '"') for p in parcalar)
    coz, bulunan = json.JSONDecoder(), {}
    for m in re.finditer(r'\{"id":"[A-Za-z0-9]+","slug":', ham):
        try:
            o, _ = coz.raw_decode(ham, m.start())
        except json.JSONDecodeError:
            continue
        if "category" in o:
            bulunan[o["id"]] = o
    return list(bulunan.values())


def _gorsel(o):
    for g in [o.get("cardImage")] + list(o.get("images") or []):
        url = g.get("url") if isinstance(g, dict) else g
        if isinstance(url, str) and url.startswith("http"):
            return url
    return None


def oku(baslangic, bitis):
    kayitlar = []
    for o in _deneyimler(getir(URL)):
        kats = [str(c).lower() for c in [o.get("category")] + list(o.get("categories") or [])]
        kat = next((KATEGORI[c] for c in kats if c in KATEGORI), None)
        if not kat or o.get("status") not in (None, "active"):
            continue
        # Takvim rozetleri ('4 December') varsa tek tek o günler; yoksa tek günlük etkinlikse o gün.
        gunler = []
        for b in o.get("displayBadges") or []:
            lab = b.get("label") or {}
            etiket = tr_kucuk((lab.get("tr") or lab.get("en") or "").strip())
            m = re.match(r"(\d{1,2})\s+(\w+)", etiket)
            if b.get("icon") == "calendar" and m and m.group(2) in AY_EN:
                yil = int((o.get("startDate") or str(baslangic.year))[:4])
                ay = AY_EN[m.group(2)]
                if o.get("startDate") and ay < int(o["startDate"][5:7]):
                    yil += 1
                gunler.append(dt.date(yil, ay, int(m.group(1))))
        if not gunler and o.get("startDate") and o.get("startDate") == o.get("endDate"):
            gunler = [dt.date.fromisoformat(o["startDate"])]
        ad = o.get("name") or {}
        baslik = (ad.get("tr") or ad.get("en") or "").strip()
        kat = anahtar_kelime_kategori(baslik, kat)
        if not kat:
            continue
        for g in gunler:
            if baslangic <= g <= bitis:
                kayitlar.append(bos_kayit(
                    tarih=g.isoformat(), saat=o.get("startTime") or None, baslik=baslik, kategori=kat,
                    mekan=f"Tersane İstanbul - {o.get('place')}" if o.get("place") else "Tersane İstanbul",
                    semt="Beyoğlu", bilet_linki=f"https://www.tersaneistanbul.com.tr/deneyimler/{(o.get('localizedSlugs') or {}).get('tr') or o['slug']}",
                    kaynak="tersane", kaynak_id=o.get("id"), gorsel=_gorsel(o),
                ))
    return kayitlar, []
