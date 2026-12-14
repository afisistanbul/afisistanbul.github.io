"""Instagram carousel'leri (1080×1350 PNG):

  haftalık   → pazartesi: kapak, haftanın yıldızları, 7 gün sayfası, kapanış (10 sayfa)
  hafta sonu → perşembe:  "Çıkıyor muyuz?" kapağı, Cuma/Cumartesi/Pazar sayfaları, kapanış (5 sayfa)

Kullanım:  python story/carousel.py              (bugün pazartesiyse haftalık, perşembeyse hafta sonu üretir)
           python story/carousel.py hafta 2026-12-14
           python story/carousel.py haftasonu 2026-12-17
Çıktı:     site/story/hafta-<başlangıç>/01.png …   ve   site/story/haftasonu-<cuma>/01.png …

Seçim, günlük seçkinin (secki.py) puanlarını kullanır; açık mikrofon, atölye gibi
rehber için zayıf etkinlikleri eler ve aynı oyunu hafta içinde bir kez gösterir.
data/secki_ayar.json içindeki "one_cikar" listesi yıldızlara ve gün sayfalarına girer.
"""
import collections
import datetime as dt
import html
import json
import os
import re
import shutil
import sys

KOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOD)
sys.path.insert(0, BURASI)
import secki  # noqa: E402
from ortak import IST, tr_kucuk  # noqa: E402
from uret import AYLAR, GUNLER, KAT, KIRMIZI, KREM, MUREKKEP, SITE_ADRESI, logo, temiz_baslik, yer  # noqa: E402

e_ = html.escape
GUN_BASINA = {"hafta": 4, "haftasonu": 5}
ZAYIF = re.compile(r"açık mikrofon|open mic|atölye|workshop|lego|seansı|seans\b|deneme|provası")
KISA_KAT = {"Konser": "KONSER", "Tiyatro": "TİYATRO", "Stand-up": "STAND-UP", "Dans": "DANS & OPERA",
            "Çocuk": "ÇOCUK & AİLE", "Gece / DJ": "GECE", "Festival": "FESTİVAL"}

CSS = """
*{box-sizing:border-box} body{margin:0}
.kare{width:1080px;height:1350px;overflow:hidden;font-family:AfisInter,sans-serif;display:flex;flex-direction:column;--k:1}
.anton{font-family:AfisAnton,sans-serif;font-weight:400}
.logo{display:flex;flex-direction:column;align-items:center}
.logo-a{font-family:AfisAnton;line-height:1;margin-bottom:.2em;white-space:nowrap}
.logo .s{position:relative;display:inline-block}
.logo svg{position:absolute;left:50%;top:.9em;width:.26em;height:.26em;transform:translateX(-48%);overflow:visible}
.logo-b{font-size:12px;font-weight:800;letter-spacing:6px;margin-right:-6px}
.govde{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column}
.satir{display:flex;gap:36px;padding:calc(40px*var(--k)) 0;border-bottom:3px solid #141414}
.saat{font-family:AfisAnton;font-size:calc(70px*var(--k));line-height:1;width:180px;flex-shrink:0}
.icerik{flex:1;min-width:0;display:flex;flex-direction:column;gap:calc(10px*var(--k))}
.etiket{align-self:flex-start;font-size:20px;font-weight:800;letter-spacing:1.5px;padding:5px 12px}
.ad{font-size:calc(44px*var(--k));font-weight:800;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.yer{font-size:calc(28px*var(--k));font-weight:500;color:#4a4a4a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.yildiz{display:flex;flex-direction:column;gap:12px;padding:calc(28px*var(--k)) 0;border-top:3px solid #fff3e3}
.yildiz .ad2{font-family:AfisAnton;font-size:calc(72px*var(--k));line-height:1.05;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
"""

SIGDIR = """
<script>
document.fonts.ready.then(() => {
  const g = document.querySelector('.govde');
  if (g) { let k = 1; while (g.scrollHeight > g.clientHeight + 1 && k > 0.6) { k -= 0.03; document.querySelector('.kare').style.setProperty('--k', k); } }
  document.body.dataset.hazir = '1';
});
</script>"""


def sayfa(govde):
    return (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><link rel="stylesheet" href="fontlar.css">'
            f'<style>{CSS}</style></head><body>{govde}{SIGDIR}</body></html>')


def ok_ikonu(renk, boyut=42):
    return (f'<svg width="{boyut}" height="{boyut}" viewBox="0 0 24 24" fill="none" stroke="{renk}" stroke-width="2.5" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')


def aralik_yazisi(gunler):
    a, b = gunler[0], gunler[-1]
    if a.month == b.month:
        return f"{a.day}–{b.day} {AYLAR[a.month]}"
    return f"{a.day} {AYLAR[a.month]} – {b.day} {AYLAR[b.month]}"


# ---------- seçim ----------

def secim(etkinlikler, gunler, adet):
    """Her gün için en iyi `adet` etkinlik ve haftanın yıldızları."""
    gorulen, sayfalar, havuz = set(), [], []
    for g in gunler:
        t = g.isoformat()
        secilen, _, yedek = secki.secki(etkinlikler, t)
        adaylar = sorted(secilen + yedek, key=lambda e: -e["puan"])
        adaylar = [e for e in adaylar if not ZAYIF.search(tr_kucuk(e["baslik"]))]
        gun, katlar = [], collections.Counter()
        for tur in (1, 2):   # önce kategori çeşitliliği, sonra kalan boşluklar
            for e in adaylar:
                sb = secki.sade_baslik(e["baslik"])
                if len(gun) >= adet or sb in gorulen or e in gun:
                    continue
                if tur == 1 and katlar[e["kategori"]] >= 1 and e["puan"] < 100:
                    continue
                gun.append(e)
                katlar[e["kategori"]] += 1
                gorulen.add(sb)
        gun.sort(key=lambda e: e.get("saat") or "99")
        sayfalar.append((g, gun))
        havuz += [dict(e, _gun=g) for e in gun]
    yildizlar, yildiz_gun = [], set()
    for e in sorted(havuz, key=lambda e: -e["puan"]):
        if e["_gun"] in yildiz_gun and len(yildiz_gun) < len(gunler):
            continue          # yıldızlar mümkünse farklı günlerden
        yildizlar.append(e)
        yildiz_gun.add(e["_gun"])
        if len(yildizlar) == 4:
            break
    yildizlar.sort(key=lambda e: (e["_gun"], e.get("saat") or ""))
    return sayfalar, yildizlar


# ---------- sayfalar ----------

def kutu(sayi, yazi):
    return (f'<div style="background:{KREM};color:{MUREKKEP};padding:18px 22px"><div class="anton" style="font-size:64px;line-height:1">{sayi}</div>'
            f'<div style="font-size:24px;font-weight:700">{yazi}</div></div>')


def kapak_hafta(gunler, secilen_sayi, toplam):
    return sayfa(f"""
<div class="kare" style="background:{KIRMIZI};color:{KREM};padding:72px 80px;justify-content:space-between">
  <div style="display:flex;justify-content:space-between;align-items:center">{logo(KREM, 64)}<div style="font-size:28px;font-weight:700">@afis.ist</div></div>
  <div style="display:flex;flex-direction:column;gap:22px">
    <div class="anton" style="font-size:250px;line-height:.88">BU HAFTA</div>
    <div class="anton" style="font-size:130px;line-height:.95;color:{MUREKKEP}">İSTANBUL'DA</div>
    <div style="align-self:flex-start;background:{MUREKKEP};color:{KREM};font-size:44px;font-weight:800;padding:14px 26px;letter-spacing:2px">{aralik_yazisi(gunler)}</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:26px">
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px">{kutu(len(gunler), "gün")}{kutu(secilen_sayi, "seçtiğimiz etkinlik")}{kutu(toplam, "etkinlik toplamda")}</div>
    <div style="display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:700">
      <span style="display:flex;align-items:center;gap:12px"><svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="{KREM}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>Kaydet, hafta boyu bak</span>
      <span style="display:flex;align-items:center;gap:12px">Kaydır{ok_ikonu(KREM)}</span>
    </div>
  </div>
</div>""")


def kapak_haftasonu(gunler, secilen_sayi, toplam):
    return sayfa(f"""
<div class="kare" style="background:{KIRMIZI};color:{KREM};padding:72px 80px;justify-content:space-between">
  <div style="display:flex;justify-content:space-between;align-items:center">{logo(KREM, 64)}<div style="font-size:28px;font-weight:700">@afis.ist</div></div>
  <div style="display:flex;flex-direction:column;gap:26px">
    <div style="font-size:40px;font-weight:800;letter-spacing:3px">HAFTA SONU İSTANBUL'DA</div>
    <div class="anton" style="font-size:230px;line-height:.98"><span style="position:relative;display:inline-block">C<svg viewBox="0 0 100 100" style="position:absolute;left:50%;top:.9em;width:.26em;height:.26em;transform:translateX(-48%);overflow:visible"><path fill="none" stroke="{KREM}" stroke-width="28" stroke-linecap="round" stroke-linejoin="round" d="M48 0 V18 C72 20 82 34 81 50 C80 66 66 76 44 75"/></svg></span>IKIYOR<br><span style="color:{MUREKKEP}">MUYUZ?</span></div>
    <div style="align-self:flex-start;background:{MUREKKEP};color:{KREM};font-size:44px;font-weight:800;padding:14px 26px;letter-spacing:2px">{aralik_yazisi(gunler)}</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:26px">
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px">{kutu(len(gunler), "gün")}{kutu(secilen_sayi, "seçtiğimiz etkinlik")}{kutu(toplam, "etkinlik toplamda")}</div>
    <div style="display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:700">
      <span>Cuma, cumartesi, pazar</span><span style="display:flex;align-items:center;gap:12px">Kaydır{ok_ikonu(KREM)}</span>
    </div>
  </div>
</div>""")


def etiket(e):
    _, renk, yazi, _ = KAT.get(e["kategori"], ("", MUREKKEP, KREM, MUREKKEP))
    return f'<div class="etiket" style="background:{renk};color:{yazi}">{KISA_KAT.get(e["kategori"], e["kategori"].upper())}</div>'


def yildizlar_sayfasi(yildizlar):
    ogeler = "".join(
        f'<div class="yildiz"><div style="display:flex;align-items:center;gap:14px;font-size:26px;font-weight:800;letter-spacing:1px">'
        f'{etiket(e).replace("etiket", "etiket")}<span>{GUNLER[e["_gun"].weekday()]} {e["_gun"].day} {AYLAR[e["_gun"].month]} · {e_(e.get("saat") or "")}</span></div>'
        f'<div class="ad2">{e_(tr_buyuk(temiz_baslik(e["baslik"], e.get("mekan"))))}</div>'
        f'<div style="font-size:calc(28px*var(--k));font-weight:500;color:#c9c2b8">{e_(yer(e))}</div></div>'
        for e in yildizlar)
    return sayfa(f"""
<div class="kare" style="background:{MUREKKEP};color:{KREM};padding:80px 80px 72px;gap:40px">
  <div class="anton" style="font-size:150px;line-height:.9">HAFTANIN<br><span style="color:{KIRMIZI}">YILDIZLARI</span></div>
  <div class="govde">{ogeler}</div>
</div>""")


def tr_buyuk(s):
    return (s or "").replace("i", "İ").replace("ı", "I").upper()


def gun_sayfasi(g, liste, sira, adet_gun):
    noktalar = "".join(f'<span style="width:16px;height:16px;border-radius:50%;background:{KIRMIZI if i == sira else "rgba(20,20,20,0.2)"}"></span>'
                       for i in range(adet_gun))
    satirlar = "".join(
        f'<div class="satir"><div class="saat">{e_(e.get("saat") or "")}</div><div class="icerik">{etiket(e)}'
        f'<div class="ad">{e_(temiz_baslik(e["baslik"], e.get("mekan")))}</div><div class="yer">{e_(yer(e))}</div></div></div>'
        for e in liste) or '<div style="padding:60px 0;font-size:36px;font-weight:600">Bugün için öne çıkan etkinlik yok, tüm liste sitede.</div>'
    return sayfa(f"""
<div class="kare" style="background:{KREM};color:{MUREKKEP}">
  <div style="display:flex;align-items:stretch;border-bottom:6px solid {MUREKKEP}">
    <div class="anton" style="flex:1;padding:64px 0 28px 80px;font-size:150px;line-height:.9">{GUNLER[g.weekday()]}</div>
    <div style="width:230px;background:{KIRMIZI};color:{KREM};display:flex;flex-direction:column;justify-content:flex-end;align-items:center;padding-bottom:28px">
      <div class="anton" style="font-size:110px;line-height:.9">{g.day}</div>
      <div style="font-size:28px;font-weight:800;letter-spacing:3px">{AYLAR[g.month]}</div>
    </div>
  </div>
  <div class="govde" style="padding:10px 80px 0">{satirlar}</div>
  <div style="padding:28px 80px 56px;display:flex;justify-content:space-between;align-items:center;font-size:26px;font-weight:700">
    <span>Günün tüm listesi: {SITE_ADRESI}</span><span style="display:flex;gap:10px">{noktalar}</span>
  </div>
</div>""")


def kapanis():
    satir = lambda b, y, alt=False: (f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:24px;padding:24px 0;'
                                     f'border-top:3px solid {KREM}{";border-bottom:3px solid " + KREM if alt else ""}">'
                                     f'<span class="anton" style="font-size:52px;line-height:1">{b}</span>'
                                     f'<span style="font-size:28px;font-weight:600;text-align:right">{y}</span></div>')
    return sayfa(f"""
<div class="kare" style="background:{MUREKKEP};color:{KREM};padding:90px 80px 72px;justify-content:space-between">
  <div style="display:flex;flex-direction:column;gap:24px">
    <div class="anton" style="font-size:180px;line-height:1.06">KAYDET,<br><span style="color:{KIRMIZI}">PLANI YAP.</span></div>
    <div style="font-size:38px;font-weight:600;line-height:1.35;max-width:860px">Programın elinin altında dursun. Birlikte gideceğin kişiye de gönder.</div>
  </div>
  <div style="display:flex;flex-direction:column">
    {satir("HER SABAH", "Story'de günün listesi")}{satir("PERŞEMBE", "“Çıkıyor muyuz?” hafta sonu seçkisi")}{satir("HER ZAMAN", "Tüm etkinlikler: " + SITE_ADRESI, True)}
  </div>
  <div style="display:flex;justify-content:space-between;align-items:center">{logo(KREM)}<div style="font-size:32px;font-weight:800;color:{KIRMIZI}">Takip et: @afis.ist</div></div>
</div>""")


# ---------- üretim ----------

def sayfalari_olustur(tur, baslangic, etkinlikler):
    gun_sayisi = 7 if tur == "hafta" else 3
    gunler = [baslangic + dt.timedelta(days=i) for i in range(gun_sayisi)]
    gun_listeleri, yildizlar = secim(etkinlikler, gunler, GUN_BASINA[tur])
    secilen_sayi = sum(len(l) for _, l in gun_listeleri)
    kume = {g.isoformat() for g in gunler}
    toplam = sum(1 for e in etkinlikler if e["tarih"] in kume)
    if tur == "hafta":
        sayfalar = [kapak_hafta(gunler, secilen_sayi, toplam), yildizlar_sayfasi(yildizlar)]
    else:
        sayfalar = [kapak_haftasonu(gunler, secilen_sayi, toplam)]
    sayfalar += [gun_sayfasi(g, l, i, gun_sayisi) for i, (g, l) in enumerate(gun_listeleri)]
    sayfalar.append(kapanis())
    return sayfalar


def uret(isler):
    from playwright.sync_api import sync_playwright
    with open(os.path.join(KOD, "data", "etkinlikler.json"), encoding="utf-8") as f:
        etkinlikler = json.load(f)
    calisma = os.path.join(BURASI, "_tmp_c")
    os.makedirs(calisma, exist_ok=True)
    shutil.copy(os.path.join(BURASI, "fontlar.css"), calisma)
    if not os.path.exists(os.path.join(calisma, "fonts")):
        shutil.copytree(os.path.join(BURASI, "fonts"), os.path.join(calisma, "fonts"))
    kok = os.path.join(KOD, "site", "story")
    with sync_playwright() as pw:
        tarayici = pw.chromium.launch()
        p = tarayici.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for tur, baslangic in isler:
            hedef = os.path.join(kok, f"{tur}-{baslangic.isoformat()}")
            # aynı türden eski klasörleri temizle
            if os.path.isdir(kok):
                for ad in os.listdir(kok):
                    if ad.startswith(tur + "-"):
                        shutil.rmtree(os.path.join(kok, ad), ignore_errors=True)
            os.makedirs(hedef)
            for i, icerik in enumerate(sayfalari_olustur(tur, baslangic, etkinlikler), 1):
                dosya = os.path.join(calisma, f"c{i}.html")
                with open(dosya, "w", encoding="utf-8") as f:
                    f.write(icerik)
                p.goto("file://" + dosya)
                p.wait_for_selector("body[data-hazir='1']", timeout=15000)
                p.screenshot(path=os.path.join(hedef, f"{i:02d}.png"), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            print(f"{tur} {baslangic}: {i} sayfa → site/story/{tur}-{baslangic}/")
        tarayici.close()
    shutil.rmtree(calisma, ignore_errors=True)


def bugunun_isleri(bugun):
    isler = []
    if bugun.weekday() == 0:                  # pazartesi: bu haftanın programı
        isler.append(("hafta", bugun))
    if bugun.weekday() == 3:                  # perşembe: hafta sonu (cuma–pazar)
        isler.append(("haftasonu", bugun + dt.timedelta(days=1)))
    return isler


if __name__ == "__main__":
    if len(sys.argv) == 3:
        uret([(sys.argv[1], dt.date.fromisoformat(sys.argv[2]))])
    else:
        isler = bugunun_isleri(dt.datetime.now(IST).date())
        if isler:
            uret(isler)
        else:
            print("Bugün carousel günü değil (pazartesi: haftalık, perşembe: hafta sonu).")
