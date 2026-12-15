"""Elle eklenen etkinlikler (ör. Müze Gazhane): data/manuel.json.

Dosya, ortak formattaki kayıtların listesi. Sadece tarih aralığına düşenler alınır.
Örnek kayıt:
  {"tarih": "2026-12-19", "saat": "20:00", "baslik": "...", "kategori": "Konser",
   "mekan": "Müze Gazhane", "semt": "Kadıköy", "bilet_linki": "https://muzegazhane.istanbul/etkinlikler/"}
"""
import json

from ortak import bos_kayit

DOSYA = "data/manuel.json"


def oku(baslangic, bitis):
    try:
        liste = json.load(open(DOSYA, encoding="utf-8"))
    except FileNotFoundError:
        return [], []
    kayitlar = []
    for k in liste:
        if baslangic.isoformat() <= k.get("tarih", "") <= bitis.isoformat():
            kayitlar.append(bos_kayit(**{**k, "kaynak": k.get("kaynak") or "manuel"}))
    return kayitlar, []
