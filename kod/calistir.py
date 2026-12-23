"""Tüm okuyucuları çalıştırır, tekrarları ayıklar, data/etkinlikler.json ve .csv'ye yazar.

Kullanım: python3 calistir.py [gün_sayısı]
Bir okuyucu hata verirse diğerleri çalışmaya devam eder; rapor sonunda yazılır.
"""
import csv
import datetime as dt
import json
import sys
import time
import traceback

import biletinial
import biletix
import bugece
import paribu
import sehirtiyatrolari
import tersane
import manuel
import babylon
import kucukciftlik
import mobilet
import passo
import zorlu
from ortak import ALANLAR, IST
from tekillestir import tekillestir

OKUYUCULAR = {
    "biletix": biletix.oku, "bugece": bugece.oku, "biletinial": biletinial.oku, "paribu": paribu.oku,
    "zorlupsm": zorlu.oku, "tersane": tersane.oku, "sehirtiyatrolari": sehirtiyatrolari.oku,
    "passo": passo.oku, "babylon": babylon.oku, "mobilet": mobilet.oku, "kucukciftlik": kucukciftlik.oku, "manuel": manuel.oku,
}


def main():
    gun = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    bugun = dt.datetime.now(IST).date()
    bitis = bugun + dt.timedelta(days=gun)
    tum, rapor = [], {}
    for ad, oku in OKUYUCULAR.items():
        t = time.time()
        try:
            sonuc = oku(bugun, bitis)
            kayitlar = sonuc[0] if isinstance(sonuc, tuple) else sonuc
            hatalar = sonuc[1] if isinstance(sonuc, tuple) and len(sonuc) > 1 else []
            rapor[ad] = {"etkinlik": len(kayitlar), "hata": len(hatalar), "sure_sn": round(time.time() - t)}
            if hatalar:
                rapor[ad]["hata_ornek"] = hatalar[:2]
            tum += kayitlar
        except Exception:
            rapor[ad] = {"etkinlik": 0, "COKTU": traceback.format_exc(limit=2)[-400:]}
    ham = len(tum)
    tum = tekillestir(tum)
    tum.sort(key=lambda x: (x["tarih"], x["saat"] or "", x["baslik"]))
    with open("data/etkinlikler.json", "w", encoding="utf-8") as f:
        json.dump(tum, f, ensure_ascii=False, indent=1)
    with open("data/etkinlikler.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR + ["diger_linkler"], extrasaction="ignore")
        w.writeheader()
        w.writerows({**k, "diger_linkler": " ".join(d["link"] for d in k["diger_linkler"])} for k in tum)
    json.dump(rapor, open("data/rapor.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(rapor, ensure_ascii=False, indent=1))
    print(f"ham: {ham}  tekilleştirilmiş: {len(tum)}  ({bugun} - {bitis})")


if __name__ == "__main__":
    main()
