"""Sunum için HAYALİ etkinlik verisi üretir (tarama hukuki süreç bitene kadar durduruldu).

Bütün sanatçı, oyun ve mekan adları uydurmadır. Bilet düğmeleri yalnızca platformların ana
sayfalarına gider; hiçbir gerçek etkinlik sayfasına bağlanmaz. Afişler burada çizilir
(../../demo/afis/*.jpg), başka bir siteden görsel kullanılmaz.

Çalıştırma (kod/ klasöründe):  python3 demo/demo_uret.py
Sonra:  AFIS_DEMO=1 python3 site/onizleme.py && python3 secki.py && python3 story/uret.py ...
"""
import datetime as dt
import json
import os
import random
import sys
from zoneinfo import ZoneInfo

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPO = os.path.dirname(KOK)
AFIS_KLASORU = os.path.join(DEPO, "demo", "afis")
SITE = "https://afisistanbul.com"
IST = ZoneInfo("Europe/Istanbul")

MEKANLAR = {  # ad: (semt, tür)
    "Liman Arena": ("Beyoğlu", "buyuk"), "Fener Konser Salonu": ("Kadıköy", "buyuk"),
    "Haliç Fabrika Sahnesi": ("Eyüpsultan", "buyuk"), "Mavi Kubbe Salonu": ("Şişli", "buyuk"),
    "Kristal Opera Salonu": ("Şişli", "opera"), "Nar Sahne": ("Kadıköy", "tiyatro"),
    "Kuzey Sahne": ("Ataşehir", "tiyatro"), "Ayışığı Tiyatro Salonu": ("Beşiktaş", "tiyatro"),
    "Kule Kulüp": ("Beyoğlu", "kulup"), "Depo 34": ("Beyoğlu", "gece"),
    "Gülümse Komedi Kulübü": ("Kadıköy", "komedi"), "Papatya Çocuk Sahnesi": ("Beşiktaş", "cocuk"),
    "Çamlık Açık Hava": ("Sarıyer", "buyuk"),
}
ETKINLIKLER = [  # (başlık, kategori, uygun mekan türleri, renk, seans sıklığı)
    ("Kırmızı Balon", "Konser", ["buyuk", "kulup"], "#e8352b", 2), ("Deniz Aksoylu", "Konser", ["buyuk"], "#1f3fbf", 2),
    ("Gece Yarısı Orkestrası", "Konser", ["buyuk", "kulup"], "#3a2a6b", 2), ("Lale Ekinci", "Konser", ["kulup", "buyuk"], "#c2187a", 2),
    ("Pusula", "Konser", ["kulup"], "#0f8a8a", 3), ("Mavi Sokak", "Konser", ["kulup", "buyuk"], "#1f3fbf", 2),
    ("Ece Tunalı Trio", "Konser", ["kulup"], "#a67c00", 3), ("Rüzgâr Gülü", "Konser", ["buyuk", "kulup"], "#e26a00", 2),
    ("Kara Kedi Caz Topluluğu", "Konser", ["kulup"], "#141414", 3), ("Selim Varol", "Konser", ["buyuk"], "#e8352b", 1),
    ("Yıldız Tozu", "Konser", ["kulup", "buyuk"], "#3a2a6b", 2), ("Anadolu Ekspresi", "Konser", ["buyuk", "kulup"], "#c45a00", 2),
    ("Melis Arda", "Konser", ["kulup", "buyuk"], "#c2187a", 2), ("Bulut Kuartet", "Konser", ["kulup", "opera"], "#0f8a8a", 2),
    ("Neon Köprü", "Konser", ["kulup", "buyuk"], "#1f3fbf", 2), ("Boğaz Oda Orkestrası", "Konser", ["opera"], "#141414", 2),
    ("Kayıp Anahtar", "Tiyatro", ["tiyatro"], "#1f3fbf", 5), ("Uykusuz Şehir", "Tiyatro", ["tiyatro"], "#3a2a6b", 5),
    ("Bir Bavul Dolusu Mektup", "Tiyatro", ["tiyatro"], "#c2187a", 4), ("Son Vapur", "Tiyatro", ["tiyatro"], "#0f8a8a", 5),
    ("Ayna", "Tiyatro", ["tiyatro"], "#141414", 4), ("Kırk Kapılı Ev", "Tiyatro", ["tiyatro"], "#e26a00", 4),
    ("Sessiz Komşu", "Tiyatro", ["tiyatro"], "#1f3fbf", 4), ("Mavi Defter", "Tiyatro", ["tiyatro"], "#e8352b", 4),
    ("Can Ergin: Kendime Not", "Stand-up", ["komedi", "tiyatro"], "#a67c00", 3),
    ("Selin Toprak: Ben Böyleyim", "Stand-up", ["komedi"], "#e26a00", 3),
    ("Murat Ilgaz: Trafikte Felsefe", "Stand-up", ["komedi", "tiyatro"], "#a67c00", 3),
    ("Ozan Pekin: Ufak Tefek", "Stand-up", ["komedi"], "#c45a00", 3),
    ("Kuğu Rüyası", "Dans", ["opera"], "#c2187a", 3), ("Ateş Ritmi Dans Topluluğu", "Dans", ["buyuk", "opera"], "#e8352b", 2),
    ("Kış Masalı Balesi", "Dans", ["opera"], "#1f3fbf", 3),
    ("Uçan Fil Pıtırcık", "Çocuk", ["cocuk"], "#0f8a8a", 4), ("Minik Kaşifler", "Çocuk", ["cocuk"], "#e26a00", 4),
    ("Sihirli Orman", "Çocuk", ["cocuk"], "#0f8a8a", 4), ("Bulutların Şarkısı", "Çocuk", ["cocuk"], "#c2187a", 3),
    ("Gece Treni: DJ Arven", "Gece / DJ", ["gece"], "#3a2a6b", 2), ("Depo Seansları: Kael & Mira", "Gece / DJ", ["gece"], "#141414", 2),
    ("Neon Gece: Lumo", "Gece / DJ", ["gece"], "#3a2a6b", 2),
    ("Kış Işıkları Festivali", "Festival", ["buyuk"], "#e26a00", 1),
]
PLATFORMLAR = {"biletix": "https://www.biletix.com/", "passo": "https://www.passo.com.tr/",
               "biletinial": "https://biletinial.com/", "bugece": "https://bugece.co/", "mobilet": "https://mobilet.com/"}
SAATLER = {"Konser": ["20:30", "21:00", "21:30"], "Tiyatro": ["19:30", "20:00", "20:30"], "Stand-up": ["20:00", "21:00", "21:30"],
           "Dans": ["19:00", "20:00"], "Çocuk": ["11:00", "13:00", "14:00"], "Gece / DJ": ["23:00", "23:30"], "Festival": ["16:00"]}


def slug(s):
    t = str.maketrans("çğıöşüÇĞİÖŞÜâ", "cgiosuCGIOSUa")
    return "".join(c if c.isalnum() else "-" for c in s.translate(t).lower()).strip("-").replace("--", "-")


def afis_html(baslik, kategori, renk, i):
    sekil = [
        '<div style="position:absolute;right:-120px;top:-120px;width:520px;height:520px;border-radius:50%;background:rgba(255,243,227,.18)"></div>',
        '<div style="position:absolute;left:-80px;bottom:-160px;width:640px;height:320px;transform:rotate(-12deg);background:rgba(20,20,20,.22)"></div>',
        '<div style="position:absolute;right:60px;bottom:60px;width:260px;height:260px;border:14px solid rgba(255,243,227,.35)"></div>',
        '<div style="position:absolute;inset:0;background:repeating-linear-gradient(135deg,rgba(255,255,255,.07) 0 22px,transparent 22px 44px)"></div>',
    ][i % 4]
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><link rel="stylesheet" href="file://{DEPO}/fonts/fontlar.css">
<style>body{{margin:0}}.a{{position:relative;width:960px;height:720px;overflow:hidden;background:{renk};color:#fff3e3;font-family:Inter,sans-serif}}
.k{{position:absolute;left:56px;top:48px;font-weight:800;letter-spacing:.2em;font-size:22px;text-transform:uppercase}}
.b{{position:absolute;left:56px;right:56px;bottom:72px;font-family:Anton,Impact,sans-serif;font-size:{96 if len(baslik) < 16 else 72 if len(baslik) < 26 else 58}px;line-height:1.05;text-transform:uppercase}}
.o{{position:absolute;right:56px;top:48px;font-size:16px;font-weight:700;letter-spacing:.15em;opacity:.75}}</style></head>
<body><div class="a">{sekil}<div class="k">{kategori}</div><div class="o">ÖRNEK AFİŞ</div><div class="b">{baslik}</div></div></body></html>"""


def afisleri_ciz():
    from playwright.sync_api import sync_playwright
    os.makedirs(AFIS_KLASORU, exist_ok=True)
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page(viewport={"width": 960, "height": 720})
        for i, (baslik, kat, _, renk, _) in enumerate(ETKINLIKLER):
            sayfa.set_content(afis_html(baslik, kat, renk, i), wait_until="networkidle")
            sayfa.screenshot(path=os.path.join(AFIS_KLASORU, f"{slug(baslik)}.jpg"), type="jpeg", quality=82)
        tarayici.close()


def veri(gun_sayisi=60, tohum=2026):
    rnd = random.Random(tohum)
    bugun = dt.datetime.now(IST).date()
    simdi = dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M")
    kayitlar = []
    for i, (baslik, kat, turler, _, siklik) in enumerate(ETKINLIKLER):
        uygun = [m for m, (_, t) in MEKANLAR.items() if t in turler]
        mekan = uygun[i % len(uygun)]
        platformlar = rnd.sample(list(PLATFORMLAR), k=rnd.choice([1, 1, 2, 3]))
        saat = rnd.choice(SAATLER[kat])
        gunler = set()
        # seans sıklığı: 1 = 60 günde bir-iki gece, 5 = haftada birkaç gün
        for g in range(gun_sayisi):
            gun = bugun + dt.timedelta(days=g)
            hafta_sonu = gun.weekday() >= 4
            olasilik = {1: 0.02, 2: 0.06, 3: 0.12, 4: 0.22, 5: 0.32}[siklik] * (1.6 if hafta_sonu else 1)
            if kat == "Çocuk" and not gun.weekday() >= 5:
                olasilik *= 0.15
            if rnd.random() < olasilik:
                gunler.add(gun)
        if not gunler:
            gunler.add(bugun + dt.timedelta(days=rnd.randrange(2, gun_sayisi)))
        for gun in sorted(gunler):
            ana = platformlar[0]
            kayitlar.append({
                "tarih": gun.isoformat(), "saat": saat, "baslik": baslik, "kategori": kat, "mekan": mekan,
                "semt": MEKANLAR[mekan][0], "fiyat_baslangic": None, "bilet_linki": PLATFORMLAR[ana], "kaynak": ana,
                "kaynak_id": f"demo-{slug(baslik)}-{gun.isoformat()}", "gorsel": f"{SITE}/demo/afis/{slug(baslik)}.jpg",
                "cekilme_zamani": simdi, "diger_gorseller": [],
                "diger_linkler": [{"kaynak": p, "link": PLATFORMLAR[p]} for p in platformlar[1:]],
            })
    # bugünün ve yarının dolu görünmesi için birkaç kesin gece
    for g, baslik in [(0, "Kırmızı Balon"), (0, "Kayıp Anahtar"), (0, "Can Ergin: Kendime Not"), (1, "Deniz Aksoylu"),
                      (1, "Son Vapur"), (1, "Gece Treni: DJ Arven"), (0, "Pusula"), (1, "Ece Tunalı Trio")]:
        gun = (bugun + dt.timedelta(days=g)).isoformat()
        if not any(k["tarih"] == gun and k["baslik"] == baslik for k in kayitlar):
            ornek = next(k for k in kayitlar if k["baslik"] == baslik)
            kayitlar.append(dict(ornek, tarih=gun, kaynak_id=f"demo-{slug(baslik)}-{gun}"))
    kayitlar.sort(key=lambda k: (k["tarih"], k["saat"], k["baslik"]))
    return kayitlar


if __name__ == "__main__":
    if "--afissiz" not in sys.argv:
        afisleri_ciz()
    k = veri()
    json.dump(k, open(os.path.join(KOK, "data", "etkinlikler.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"demo": {"etkinlik": len(k), "hata": 0}}, open(os.path.join(KOK, "data", "rapor.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(len(k), "hayali etkinlik,", len({x["baslik"] for x in k}), "farklı etkinlik")
