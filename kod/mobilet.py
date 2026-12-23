"""Mobilet okuyucusu: sitenin kendi içerik servisi (cms.mobilet.com/graphql).

Servisin tarih filtresi çalışmıyor; mekan adresinde "İstanbul" geçen etkinlikler en yeniden eskiye
100'erli sayfalarla alınır. Yaklaşan etkinlikler en yeni ~2.000 kayıt içinde; art arda BOS_SAYFA sayfada
hiç yaklaşan etkinlik çıkmazsa durulur. Satışı biten (OUTOFSTOCK) etkinlikler alınmaz.
"""
import datetime as dt
import json
import re
import time
import urllib.request

from ortak import USER_AGENT, anahtar_kelime_kategori, bos_kayit, istanbul_zamani, tr_baslik

URL = "https://cms.mobilet.com/graphql"
BOS_SAYFA, EN_FAZLA = 8, 60
SORGU = '''query ($p: Int) { events(pagination: {page: $p, pageSize: 100}, publicationState: LIVE, locale: "tr",
  sort: "id:desc", filters: {eventLocation: {or: [{locationAddress: {containsi: "istanbul"}},
  {locationAddress: {contains: "İstanbul"}}, {locationAddress: {contains: "İSTANBUL"}}]}}) {
  meta { pagination { pageCount } }
  data { id attributes { eventName eventTag eventDates { eventStartDate }
    eventType { data { attributes { eventTypeName } } } eventTags { eventTagName }
    eventHorizontalImage { data { attributes { url } } }
    eventLocation { data { attributes { locationName locationAddress } } } } } } }'''
DISARIDA_TUR = {"Eğitim", "Sinema", "Sergi", "Spor", "Müze", "Gastronomi"}
DISARIDA_ETIKET = {"EVENT_WORKSHOP", "EVENT_CINEMA", "EVENT_EXHIBITION", "EDUCATION_TRAINING", "HEALTH_YOGA",
                   "HEALTH_MEDITATION", "ATTRACTIONS_GASTRONOMY", "EVENT_SPORTS_MATCH", "ARTS_MUSEUM"}


def _sayfa(p):
    istek = urllib.request.Request(URL, data=json.dumps({"query": SORGU, "variables": {"p": p}}).encode(),
                                   headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=60) as y:
        return json.loads(y.read())["data"]["events"]


def _kategori(tur, etiketler):
    if "LIFESTYLE_FOR_KIDS" in etiketler:
        return "Çocuk"
    if etiketler & {"ARTS_STAND_UP", "ARTS_COMEDY"}:
        return "Stand-up"
    if etiketler & {"EVENT_DJ_SET", "EVENT_PARTY"}:
        return "Gece / DJ"
    if etiketler & {"MUSIC_DANCE", "ARTS_BALLET", "ARTS_OPERA"}:
        return "Dans"
    if tur == "Müzik" or "EVENT_CONCERT" in etiketler or any(e.startswith("MUSIC_") for e in etiketler):
        return "Konser"
    if tur in ("Tiyatro", "Performans") or "VENUE_THEATRE" in etiketler or "ARTS_MUSICAL" in etiketler:
        return "Tiyatro"
    return None


MEKAN_SEMT = {"dasdas": "Ataşehir", "arter": "Beyoğlu", "alan cihangir": "Beyoğlu", "pizzaexpress nişantaşı": "Şişli",
              "yeldeğirmeni": "Kadıköy", "süreyya": "Kadıköy"}


def _semt(adres, mekan=""):
    for k, v in MEKAN_SEMT.items():
        if k in (mekan or "").lower():
            return v
    m = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşü]+)\s*/\s*[İi]stanbul", adres or "", re.I)
    return tr_baslik(m.group(1)) if m else None


def oku(baslangic, bitis):
    kayitlar, hatalar = [], []
    bos, p = 0, 1
    while p <= EN_FAZLA and bos < BOS_SAYFA:
        try:
            d = _sayfa(p)
        except Exception as e:
            hatalar.append((f"sayfa {p}", str(e)))
            break
        bulundu = False
        for olay in d["data"]:
            a = olay["attributes"]
            seanslar = [istanbul_zamani(x["eventStartDate"]) for x in a.get("eventDates") or [] if x.get("eventStartDate")]
            seanslar = [z for z in seanslar if baslangic <= z.date() <= bitis]
            if not seanslar:
                continue
            bulundu = True
            yer = ((a.get("eventLocation") or {}).get("data") or {}).get("attributes") or {}
            if "stanbul" not in (yer.get("locationAddress") or "").lower().replace("İ", "i") or a.get("eventTag") == "OUTOFSTOCK":
                continue
            tur = (((a.get("eventType") or {}).get("data") or {}).get("attributes") or {}).get("eventTypeName")
            etiketler = {t["eventTagName"] for t in a.get("eventTags") or []}
            if tur in DISARIDA_TUR or etiketler & DISARIDA_ETIKET:
                continue
            kat = _kategori(tur, etiketler)
            baslik = (a.get("eventName") or "").strip()
            kat = anahtar_kelime_kategori(baslik, kat) if kat else None
            if kat is None:
                continue
            gor = (((a.get("eventHorizontalImage") or {}).get("data") or {}).get("attributes") or {}).get("url")
            for z in seanslar:
                kayitlar.append(bos_kayit(
                    tarih=z.strftime("%Y-%m-%d"), saat=z.strftime("%H:%M"), baslik=baslik, kategori=kat,
                    mekan=(yer.get("locationName") or "").strip() or None, semt=_semt(yer.get("locationAddress"), yer.get("locationName")),
                    bilet_linki=f"https://mobilet.com/tr/event/{olay['id']}/", kaynak="mobilet",
                    kaynak_id=str(olay["id"]), gorsel=gor,
                ))
        bos = 0 if bulundu else bos + 1
        if p >= d["meta"]["pagination"]["pageCount"]:
            break
        p += 1
        time.sleep(0.5)
    return kayitlar, hatalar
