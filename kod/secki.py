"""Günlük seçki: bir günün tüm etkinlikleri içinden story'ye girecek adayları seçer.

Kullanım:  python3 secki.py 2026-12-18      (tarih verilmezse bugün)
Çıktı:     data/secki/<tarih>.json  ve ekrana okunur bir liste

Kurallar (hepsi aşağıdaki ayarlardan değiştirilebilir):
  1. Her etkinliğe puan verilir: büyük mekan, birden çok bilet sitesinde satılması,
     o hafta tek gece olması artı puan; aynı oyunun hafta boyu çok seansı eksi puan.
  2. Kategori kotaları: her kategoriden en fazla belli sayıda etkinlik girer.
  3. Çeşitlilik: aynı mekandan en fazla 1, aynı semtten en fazla 3 etkinlik.
  4. Puanı çok düşük olanlar (sürekli tekrarlanan seanslar gibi) kota boş kalsa da girmez.
  5. Çocuk etkinlikleri yalnızca gündüz (18:00 öncesi) seansları.
  6. data/secki_ayar.json içindeki "one_cikar" listesi her zaman girer,
     "cikar" listesi hiç girmez (başlıkta geçen kelimeye göre).
"""
import collections
import datetime as dt
import json
import os
import re
import sys

from ortak import IST, tr_kucuk

KOTA = {"Konser": 8, "Tiyatro": 4, "Stand-up": 3, "Dans": 2, "Çocuk": 2, "Gece / DJ": 2, "Festival": 1}
SIRA = ["Konser", "Tiyatro", "Stand-up", "Dans", "Çocuk", "Gece / DJ", "Festival"]
MEKAN_BASINA = 1
SEMT_BASINA = 3
EN_DUSUK_PUAN = 1.0   # bunun altındaki etkinlikler kota boş kalsa bile girmez

# Büyük / bilinen mekanlar (mekan adında geçen parça → puan)
MEKAN_PUANI = {
    "zorlu": 3, "volkswagen arena": 3, "harbiye cemil topuzlu": 3, "küçükçiftlik": 3,
    "akm": 3, "atatürk kültür merkezi": 3, "crr": 3, "cemal reşit rey": 3,
    "bostancı gösteri": 3, "uniq": 3, "ünıq": 3, "lütfi kırdar": 3, "salon iksv": 3,
    "babylon": 3, "if performance": 2, "dorock": 2, "jolly joker": 2, "tersane": 3,
    "gazhane": 2, "beykoz kundura": 3, "paribu art": 2, "leyla gencer": 2,
    "süreyya": 2, "blind": 2, "kadıköy sahne": 2, "moda sahnesi": 2,
    "harbiye muhsin ertuğrul": 2, "duru tiyatro": 1, "trump sahne": 1, "maximum": 2,
    "yaşar kemal": 1, "caddebostan kültür": 2, "kuruçeşme": 2, "sapphire": 1,
}
if os.environ.get("AFIS_DEMO"):  # sunum verisindeki hayali salonlar
    MEKAN_PUANI.update({"liman arena": 3, "fener konser": 3, "haliç fabrika": 3, "mavi kubbe": 3, "çamlık açık": 2,
                        "kristal opera": 3, "nar sahne": 2, "kuzey sahne": 1, "ayışığı": 2, "kule kulüp": 2})

AYAR_DOSYASI = os.path.join(os.path.dirname(__file__), "data", "secki_ayar.json")
CIKTI_KLASORU = os.path.join(os.path.dirname(__file__), "data", "secki")


def sade_baslik(b):
    b = tr_kucuk(b or "")
    b = re.sub(r"\b\d{1,2}\s*(ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık)\b.*", "", b)
    b = re.sub(r"[^a-zçğıöşü ]", " ", b)
    b = re.sub(r"\b(konseri|konser|gösterisi|oyunu|tiyatro|istanbul)\b", " ", b)
    return " ".join(b.split())[:40]


def mekan_anahtari(m):
    m = tr_kucuk(m or "")
    return " ".join(m.replace("-", " ").split()[:2])


def ayarlari_oku():
    try:
        with open(AYAR_DOSYASI, encoding="utf-8") as f:
            a = json.load(f)
    except FileNotFoundError:
        a = {}
    return [tr_kucuk(x) for x in a.get("one_cikar", [])], [tr_kucuk(x) for x in a.get("cikar", [])]


def puanla(e, seans_sayisi):
    puan, nedenler = 0.0, []
    m = tr_kucuk(e.get("mekan") or "")
    mp = max((p for k, p in MEKAN_PUANI.items() if k in m), default=0)
    if mp:
        puan += mp
        nedenler.append("büyük mekan" if mp >= 3 else "bilinen mekan")
    ek = len(e.get("diger_linkler") or [])
    if ek:
        puan += 1.5 * ek
        nedenler.append(f"{ek + 1} sitede satışta")
    n = seans_sayisi
    if n == 1:
        puan += 2
        nedenler.append("haftada tek gece")
    elif n <= 3:
        puan += 1
    elif n >= 6:
        puan -= 1.5
        nedenler.append(f"haftada {n} seans")
    if e.get("saat") and "19:00" <= e["saat"] <= "21:30":
        puan += 0.5
    return round(puan, 1), nedenler


def secki(etkinlikler, tarih):
    one_cikar, cikar = ayarlari_oku()
    seanslar = collections.Counter(sade_baslik(e["baslik"]) for e in etkinlikler)
    gunun = [e for e in etkinlikler if e["tarih"] == tarih]
    adaylar = []
    for e in gunun:
        b = tr_kucuk(e["baslik"])
        if any(k in b for k in cikar):
            continue
        if e["kategori"] == "Çocuk" and e.get("saat") and e["saat"] >= "18:00":
            continue
        p, ned = puanla(e, seanslar[sade_baslik(e["baslik"])])
        if any(k in b for k in one_cikar):
            p += 100
            ned.insert(0, "sen öne çıkardın")
        adaylar.append({**e, "puan": p, "neden": ned})
    adaylar.sort(key=lambda x: (-x["puan"], x.get("saat") or "99"))

    secilen, kat_say, mekan_say, semt_say, gorulen = [], collections.Counter(), collections.Counter(), collections.Counter(), set()
    for e in adaylar:
        k, mk, s, sb = e["kategori"], mekan_anahtari(e["mekan"]), e.get("semt"), sade_baslik(e["baslik"])
        zorla = e["puan"] >= 100
        if sb in gorulen or (not zorla and e["puan"] < EN_DUSUK_PUAN):
            continue
        if not zorla and (kat_say[k] >= KOTA.get(k, 0) or mekan_say[mk] >= MEKAN_BASINA
                          or (s and semt_say[s] >= SEMT_BASINA)):
            continue
        secilen.append(e)
        kat_say[k] += 1
        mekan_say[mk] += 1
        gorulen.add(sb)
        if s:
            semt_say[s] += 1
    secilen.sort(key=lambda x: (SIRA.index(x["kategori"]) if x["kategori"] in SIRA else 99, x.get("saat") or "99"))
    secilen_idler = {id(e) for e in secilen}
    yedek = [e for e in adaylar if id(e) not in secilen_idler and e["puan"] >= EN_DUSUK_PUAN
             and sade_baslik(e["baslik"]) not in gorulen][:15]
    return secilen, len(gunun), yedek


def main():
    if len(sys.argv) > 1:
        tarihler = sys.argv[1:]
    else:   # bugün ve yarın
        bugun = dt.datetime.now(IST).date()
        tarihler = [bugun.isoformat(), (bugun + dt.timedelta(days=1)).isoformat()]
    for tarih in tarihler:
        tek_gun(tarih)


def tek_gun(tarih):
    with open(os.path.join(os.path.dirname(__file__), "data", "etkinlikler.json"), encoding="utf-8") as f:
        etkinlikler = json.load(f)
    secilen, toplam, yedek = secki(etkinlikler, tarih)
    os.makedirs(CIKTI_KLASORU, exist_ok=True)
    with open(os.path.join(CIKTI_KLASORU, f"{tarih}.json"), "w", encoding="utf-8") as f:
        json.dump({"tarih": tarih, "toplam_etkinlik": toplam, "secilen": secilen, "yedek": yedek}, f, ensure_ascii=False, indent=1)
    print(f"{tarih}: {toplam} etkinlik içinden {len(secilen)} seçildi")
    son = None
    for e in secilen:
        if e["kategori"] != son:
            print(f"\n[{e['kategori']}]")
            son = e["kategori"]
        print(f"  {e.get('saat') or '--:--'}  {e['baslik'][:45]:45}  {(e['mekan'] or '')[:32]:32}  {e.get('semt') or '':10} {e['puan']:>5}  {', '.join(e['neden'])}")


if __name__ == "__main__":
    main()
