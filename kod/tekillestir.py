"""Farklı kaynaklardaki aynı seansı tek kayda indirir.

Aynı gün + aynı saat + başlıkları (sadeleştirilmiş hâliyle) aynı ya da biri diğerini içeriyorsa
aynı etkinlik sayılır. Hangi kaydın kalacağına ÖNCELIK karar verir; diğer kaynakların bilet
linkleri 'diger_linkler' alanında saklanır.
"""
import re
from difflib import SequenceMatcher

from ortak import tr_kucuk

ONCELIK = ["manuel", "bubilet", "zorlupsm", "sehirtiyatrolari", "tersane", "kucukciftlik", "paribu", "passo", "biletix", "biletinial", "mobilet", "bugece", "babylon"]
# Afişte bilet platformlarının görseli önce gelir: mekan siteleri (ör. Zorlu PSM) zaman zaman
# bir etkinliğe başka bir oyunun afişini koyabiliyor.
GORSEL_ONCELIK = ["manuel", "biletix", "passo", "biletinial", "paribu", "bugece", "sehirtiyatrolari", "tersane", "zorlupsm", "mobilet", "babylon", "kucukciftlik"]
KATEGORI_ONCELIK = ["Stand-up", "Çocuk", "Dans", "Tiyatro", "Konser", "Festival", "Gece / DJ"]


def _sade(baslik):
    b = tr_kucuk(baslik or "")
    b = re.sub(r"\b(stand[\s\-]?up|konseri?|oyunu|tiyatro|gösterisi?|show|presents|sunar)\b", " ", b)
    return re.sub(r"[^a-z0-9çğıöşü]+", "", b)


def _dakika(saat):
    s, d = saat.split(":")
    return int(s) * 60 + int(d)


def _ayni_mekan(a, b):
    ma, mb = _sade(a.get("mekan")), _sade(b.get("mekan"))
    n = min(len(ma), len(mb), 10)
    return n >= 4 and ma[:n] == mb[:n]  # 'Blind' / 'Blind İstanbul'


def ayni_mi(a, b):
    if a["tarih"] != b["tarih"]:
        return False
    x, y = _sade(a["baslik"]), _sade(b["baslik"])
    if a["saat"] and b["saat"] and a["saat"] != b["saat"]:
        # BUGECE çoğu zaman kapı saatini yazıyor (20:00), Biletix/Passo başlangıcı (21:00). Yalnızca
        # BUGECE ile başka bir site arasında, aynı mekanda, 75 dakikaya kadar farkta ve başlıklar
        # birebir/içerme ile tutuyorsa aynı etkinlik say (aynı sitedeki iki seans hiç birleşmez).
        bugece_cifti = (a["kaynak"] == "bugece") != (b["kaynak"] == "bugece")
        baslik_tutar = bool(x and y) and (x == y or (min(len(x), len(y)) >= 5 and (x in y or y in x)))
        return (bugece_cifti and baslik_tutar and _ayni_mekan(a, b)
                and abs(_dakika(a["saat"]) - _dakika(b["saat"])) <= 75)
    if not x or not y:
        return False
    if x == y or (min(len(x), len(y)) >= 6 and (x in y or y in x)):
        return True
    # Aynı saatte aynı mekanda, başlıklar yazımca biraz farklıysa (ör. 'Hrisantos'u' / 'Hrisantosu'u')
    ma, mb = _sade(a.get("mekan"))[:10], _sade(b.get("mekan"))[:10]
    return bool(ma) and ma == mb and SequenceMatcher(None, x, y).ratio() >= 0.6


def _gorsel_sira(kaynak):
    return GORSEL_ONCELIK.index(kaynak) if kaynak in GORSEL_ONCELIK else len(GORSEL_ONCELIK)


def tekillestir(kayitlar):
    sirali = sorted(kayitlar, key=lambda k: ONCELIK.index(k["kaynak"]) if k["kaynak"] in ONCELIK else 99)
    kalan, gruplar = [], {}
    for k in sirali:
        gun = gruplar.setdefault(k["tarih"], [])
        es = next((g for g in gun if ayni_mi(g, k)), None)
        if es is None:
            k = dict(k, diger_linkler=list(k.get("diger_linkler") or []), _gorseller=[(_gorsel_sira(k["kaynak"]), k["gorsel"])] if k.get("gorsel") else [])
            gun.append(k)
            kalan.append(k)
            continue
        es["diger_linkler"].append({"kaynak": k["kaynak"], "link": k["bilet_linki"]})
        es["diger_linkler"].extend(k.get("diger_linkler") or [])  # ör. Babylon sayfasındaki bilet siteleri
        for alan in ("saat", "semt", "fiyat_baslangic", "mekan"):
            if not es.get(alan) and k.get(alan):
                es[alan] = k[alan]
        if k.get("gorsel"):
            es["_gorseller"].append((_gorsel_sira(k["kaynak"]), k["gorsel"]))
        if k["fiyat_baslangic"] and es["fiyat_baslangic"] and k["fiyat_baslangic"] < es["fiyat_baslangic"]:
            es["fiyat_baslangic"] = k["fiyat_baslangic"]
        # Daha özel kategori kazanır (ör. Biletix 'Tiyatro' der, Biletinial 'Stand-up')
        ka, kb = es["kategori"], k["kategori"]
        if kb in KATEGORI_ONCELIK and (ka not in KATEGORI_ONCELIK or KATEGORI_ONCELIK.index(kb) < KATEGORI_ONCELIK.index(ka)):
            es["kategori"] = kb
    # En öncelikli kaynağın afişi asıl afiş; diğerleri, açılmazsa denensin diye yedek
    for k in kalan:
        sirali_gorseller = list(dict.fromkeys(u for _, u in sorted(k.pop("_gorseller"), key=lambda x: x[0])))
        k["gorsel"] = sirali_gorseller[0] if sirali_gorseller else k.get("gorsel")
        k["diger_gorseller"] = sirali_gorseller[1:]
    return kalan
