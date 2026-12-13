"""BUGECE okuyucusu: sitenin herkese açık API'sinden İstanbul etkinlikleri."""
import datetime as dt

from ortak import bos_kayit, getir, istanbul_zamani

LISTE_URL = "https://bugece.co/api/list?city=istanbul&pageSize=50&page={sayfa}"
ETKINLIK_URL = "https://bugece.co/tr/event/{slug}"


def oku(baslangic: dt.date, bitis: dt.date):
    kayitlar, sayfa = [], 1
    while True:
        veri = getir(LISTE_URL.format(sayfa=sayfa), json_mu=True)["data"]
        hits = veri.get("hits", [])
        for h in hits:
            zaman = h.get("start_time") or h.get("date")
            if not zaman:
                continue
            z = istanbul_zamani(zaman)
            if not (baslangic <= z.date() <= bitis):
                continue
            durum = ((h.get("notice") or {}).get("status") or "").lower()
            if durum in {"cancelled", "canceled", "postponed"}:
                continue
            mekan = (h.get("venue") or {}).get("name")
            kayitlar.append(bos_kayit(
                tarih=z.strftime("%Y-%m-%d"),
                saat=z.strftime("%H:%M"),
                baslik=h.get("name", "").strip(),
                kategori="Gece / DJ",
                mekan=mekan,
                fiyat_baslangic=h.get("starting_from") if h.get("show_price") else None,
                bilet_linki=ETKINLIK_URL.format(slug=h["slug"]),
                kaynak="bugece",
                kaynak_id=h.get("_id"),
                gorsel=h.get("image"),
            ))
        if sayfa * 50 >= veri.get("totalHits", 0) or not hits:
            break
        sayfa += 1
    return kayitlar
