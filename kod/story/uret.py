"""Günlük story kartlarını üretir: data/secki/<tarih>.json → site/story/<tarih>/1.png … 5.png

Kullanım:  python story/uret.py               (bugün ve yarın)
           python story/uret.py 2026-12-19    (belirli gün)

Kartlar 1080×1920 PNG. Tasarım, "Afiş İstanbul günlük story şablonu" tuvalindeki
kartların aynısıdır. Yazı tipleri (Anton, Inter) story/fonts klasöründe durur.
Gerekenler: pip install playwright && python -m playwright install --with-deps chromium
"""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys

KOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOD)
from ortak import IST, tr_baslik, tr_kucuk  # noqa: E402

BURASI = os.path.dirname(os.path.abspath(__file__))
SITE_ADRESI = "afisistanbul.github.io"   # alan adı alınınca: afisistanbul.com.tr
KIRMIZI, MUREKKEP, KREM = "#e8352b", "#141414", "#fff3e3"
KAT = {  # kategori: (görünen ad, bant rengi, bant yazı rengi, saat rengi)
    "Konser": ("KONSER", "#e8352b", KREM, "#e8352b"),
    "Tiyatro": ("TİYATRO", "#1f3fbf", KREM, "#1f3fbf"),
    "Stand-up": ("STAND-UP", "#d9a400", MUREKKEP, MUREKKEP),
    "Dans": ("DANS & OPERA", "#c2187a", KREM, "#c2187a"),
    "Çocuk": ("ÇOCUK & AİLE", "#0f8a8a", KREM, "#0f8a8a"),
    "Gece / DJ": ("GECE", "#3a2a6b", KREM, "#3a2a6b"),
    "Festival": ("FESTİVAL", "#e26a00", MUREKKEP, "#b35400"),
}
CIP_ADI = {"Konser": "Konser", "Tiyatro": "Tiyatro", "Stand-up": "Stand-up", "Dans": "Dans & Opera",
           "Çocuk": "Çocuk & Aile", "Gece / DJ": "Gece", "Festival": "Festival"}
AYLAR = ["", "OCAK", "ŞUBAT", "MART", "NİSAN", "MAYIS", "HAZİRAN", "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK"]
GUNLER = ["PAZARTESİ", "SALI", "ÇARŞAMBA", "PERŞEMBE", "CUMA", "CUMARTESİ", "PAZAR"]

e_ = html.escape


def tarih_yazisi(t):
    d = dt.date.fromisoformat(t)
    return f"{d.day} {AYLAR[d.month]} {GUNLER[d.weekday()]}"


def temiz_baslik(b, mekan=""):
    m = tr_kucuk(mekan or "").split(" - ")[0].strip()
    if m:   # "Sanatçı | Mekan" gibi sonlardaki mekan adını at
        b = re.sub(r"\s*[|–-]\s*([^|–-]+)$", lambda x: "" if tr_kucuk(x.group(1)).strip() in m or m in tr_kucuk(x.group(1)) else x.group(0), b or "")
    b = re.sub(r"\s*[-–|]\s*\d{1,2}\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\b.*$", "", b or "", flags=re.I)
    return re.sub(r"\s+", " ", b).strip()


def yer(e):
    m, s = (e.get("mekan") or "").strip(), (e.get("semt") or "").strip()
    return f"{m} · {s}" if s and s.lower() not in m.lower() else m


def logo(renk, boyut=72):
    return (f'<div class="logo"><div class="logo-a" style="font-size:{boyut}px;color:{renk}">AFİ<span class="s">S'
            f'<svg viewBox="0 0 100 100"><path fill="none" stroke="{renk}" stroke-width="28" stroke-linecap="round" '
            f'stroke-linejoin="round" d="M48 0 V18 C72 20 82 34 81 50 C80 66 66 76 44 75"/></svg></span></div>'
            f'<div class="logo-b" style="color:{renk}">İSTANBUL</div></div>')


CSS = """
*{box-sizing:border-box} body{margin:0}
.kart{width:1080px;height:1920px;overflow:hidden;font-family:AfisInter,sans-serif;display:flex;flex-direction:column;--k:1}
.anton{font-family:AfisAnton,sans-serif;font-weight:400}
.logo{display:flex;flex-direction:column;align-items:center}
.logo-a{font-family:AfisAnton;line-height:1;margin-bottom:.2em;white-space:nowrap}
.logo .s{position:relative;display:inline-block}
.logo svg{position:absolute;left:50%;top:.9em;width:.26em;height:.26em;transform:translateX(-48%);overflow:visible}
.logo-b{font-size:13px;font-weight:800;letter-spacing:7px;margin-right:-7px}
.satir{display:flex;gap:32px;padding:calc(20px*var(--k)) 0;border-bottom:3px solid #141414}
.saat{font-family:AfisAnton;font-size:calc(54px*var(--k));line-height:1;width:150px;flex-shrink:0}
.icerik{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px}
.ad{font-size:calc(36px*var(--k));font-weight:800;line-height:1.15;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.yer{font-size:calc(26px*var(--k));font-weight:500;color:#4a4a4a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bant{display:flex;justify-content:space-between;align-items:flex-end;padding:26px 72px 22px}
.bant .baslik{font-family:AfisAnton;font-size:calc(120px*var(--k));line-height:.9}
.bant .sayi{font-size:28px;font-weight:700;padding-bottom:8px}
.liste{padding:8px 72px 0}
.alt{margin-top:auto;padding:24px 72px 250px;display:flex;justify-content:space-between;font-size:26px;font-weight:700}
.govde{flex:1;min-height:0;display:flex;flex-direction:column;gap:calc(36px*var(--k));overflow:hidden}
"""

SIGDIR = """
<script>
document.fonts.ready.then(() => {
  const g = document.querySelector('.govde');
  if (g) { let k = 1; while (g.scrollHeight > g.clientHeight + 1 && k > 0.62) { k -= 0.03; document.querySelector('.kart').style.setProperty('--k', k); } }
  document.body.dataset.hazir = '1';
});
</script>"""


def sayfa(govde):
    return (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><link rel="stylesheet" href="fontlar.css">'
            f'<style>{CSS}</style></head><body>{govde}{SIGDIR}</body></html>')


def kapak(tarih, toplam, sayilar):
    cipler = "".join(
        f'<div style="display:flex;align-items:center;gap:14px;background:{KREM};color:{MUREKKEP};padding:14px 24px 14px 18px;'
        f'border-radius:999px;font-size:34px;font-weight:700"><span style="width:22px;height:22px;border-radius:50%;'
        f'background:{KAT[k][1]}"></span>{CIP_ADI[k]} <span class="anton">{n}</span></div>'
        for k, n in sayilar)
    return sayfa(f"""
<div class="kart" style="background:{KIRMIZI};color:{KREM};padding:220px 88px 260px;justify-content:space-between">
  <div style="display:flex;justify-content:space-between;align-items:center">{logo(KREM)}<div style="font-size:30px;font-weight:700">@afis.ist</div></div>
  <div style="display:flex;flex-direction:column;gap:28px">
    <div class="anton" style="font-size:300px;line-height:.9;letter-spacing:2px">BUGÜN</div>
    <div class="anton" style="font-size:150px;line-height:.95;color:{MUREKKEP}">İSTANBUL'DA</div>
    <div style="align-self:flex-start;background:{MUREKKEP};color:{KREM};font-size:44px;font-weight:800;padding:16px 28px;letter-spacing:2px">{e_(tarih_yazisi(tarih))}</div>
    <div style="font-size:40px;font-weight:600;line-height:1.3;margin-top:12px">{toplam} etkinlik arasından<br>bugün için seçtiklerimiz:</div>
    <div style="display:flex;flex-wrap:wrap;gap:16px">{cipler}</div>
  </div>
  <div style="display:flex;justify-content:space-between;align-items:center;font-size:34px;font-weight:700">
    <span>Çıkıyor muyuz?</span>
    <span style="display:flex;align-items:center;gap:14px">Kaydır<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="{KREM}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span>
  </div>
</div>""")


def satirlar(liste, saat_renk):
    return "".join(
        f'<div class="satir"><div class="saat" style="color:{saat_renk}">{e_(e.get("saat") or "")}</div>'
        f'<div class="icerik"><div class="ad">{e_(temiz_baslik(e["baslik"], e.get("mekan")))}</div><div class="yer">{e_(yer(e))}</div></div></div>'
        for e in liste)


def kategori_karti(gruplar, tarih):
    alt = f'<div class="alt"><span>Biletler için bağlantıya dokun</span><span>{SITE_ADRESI}</span></div>'
    if len(gruplar) == 1 and gruplar[0][0] == "Konser":   # büyük başlıklı konser kartı
        k, liste = gruplar[0]
        ad, renk, yazi, saat_renk = KAT[k]
        d = dt.date.fromisoformat(tarih)
        govde = f"""
<div class="kart" style="background:{KREM};color:{MUREKKEP}">
  <div style="background:{renk};color:{yazi};padding:210px 72px 40px;display:flex;justify-content:space-between;align-items:flex-end">
    <div class="anton" style="font-size:190px;line-height:.9">{ad}</div>
    <div style="text-align:right;font-size:30px;font-weight:700;line-height:1.35;padding-bottom:12px">{len(liste)} etkinlik<br>{d.day} {tr_baslik(tr_kucuk(AYLAR[d.month]))} {tr_baslik(tr_kucuk(GUNLER[d.weekday()]))}</div>
  </div>
  <div class="govde"><div class="liste" style="padding-top:20px">{satirlar(liste, saat_renk)}</div></div>
  {alt}
</div>"""
        return sayfa(govde)
    bolumler = []
    for i, (k, liste) in enumerate(gruplar):
        ad, renk, yazi, saat_renk = KAT[k]
        bolumler.append(
            f'<div><div class="bant" style="background:{renk};color:{yazi};padding-top:{210 if i == 0 else 26}px">'
            f'<div class="baslik">{ad}</div><div class="sayi">{len(liste)} etkinlik</div></div>'
            f'<div class="liste">{satirlar(liste, saat_renk)}</div></div>')
    return sayfa(f'<div class="kart" style="background:{KREM};color:{MUREKKEP}"><div class="govde">{"".join(bolumler)}</div>{alt}</div>')


def kapanis(toplam):
    return sayfa(f"""
<div class="kart" style="background:{MUREKKEP};color:{KREM};padding:260px 88px 270px;justify-content:space-between">
  <div style="display:flex;flex-direction:column;gap:32px">
    <div class="anton" style="font-size:210px;line-height:.92">HEPSİ<br>SİTEDE</div>
    <div style="font-size:42px;font-weight:600;line-height:1.35">Bugün İstanbul'daki <b style="color:{KIRMIZI}">{toplam} etkinliğin</b> tamamı saat, mekan ve bilet bağlantısıyla tek sayfada.</div>
    <div style="align-self:flex-start;display:flex;align-items:center;gap:18px;background:{KREM};color:{MUREKKEP};padding:22px 34px;border-radius:18px;font-size:40px;font-weight:800;margin-top:12px">
      <svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="{KIRMIZI}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.07 0l3-3a5 5 0 0 0-7.07-7.07l-1.5 1.5"/><path d="M14 11a5 5 0 0 0-7.07 0l-3 3a5 5 0 0 0 7.07 7.07l1.5-1.5"/></svg>{SITE_ADRESI}</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:22px">
    <div class="anton" style="font-size:130px;line-height:.95;color:{KIRMIZI}">ÇIKIYOR<br>MUYUZ?</div>
    <div style="font-size:36px;font-weight:600;line-height:1.35">Bu story'yi birlikte gideceğin kişiye gönder.</div>
  </div>
  <div style="display:flex;justify-content:space-between;align-items:center">{logo(KREM)}
    <div style="text-align:right;font-size:30px;font-weight:700;line-height:1.4">Her sabah yeni liste<br><span style="color:{KIRMIZI}">@afis.ist</span></div>
  </div>
</div>""")


KAPASITE = 10.5        # bir kartta en fazla: etkinlik satırı + bant başına 1,5
KONSER_TEK_KART = 5    # bu kadar ve daha çok konser varsa konser kendi büyük kartını alır


def kartlara_dagit(gruplu):
    """Kategorileri sırayla kartlara yerleştirir; az etkinlikli günlerde boş kart kalmaz."""
    sira = [k for k in KAT if gruplu.get(k)]
    kartlar = []
    if len(gruplu.get("Konser", [])) >= KONSER_TEK_KART:
        kartlar.append([("Konser", gruplu["Konser"])])
        sira.remove("Konser")
    simdiki, doluluk = [], 0.0
    for k in sira:
        yuk = len(gruplu[k]) + 1.5
        if simdiki and doluluk + yuk > KAPASITE:
            kartlar.append(simdiki)
            simdiki, doluluk = [], 0.0
        simdiki.append((k, gruplu[k]))
        doluluk += yuk
    if simdiki:
        kartlar.append(simdiki)
    return kartlar


def kart_sayfalari(veri):
    tarih, toplam, secilen = veri["tarih"], veri["toplam_etkinlik"], veri["secilen"]
    gruplu = {}
    for e in secilen:
        gruplu.setdefault(e["kategori"], []).append(e)
    sayilar = [(k, len(gruplu[k])) for k in KAT if gruplu.get(k)]
    sayfalar = [kapak(tarih, toplam, sayilar)]
    for gruplar in kartlara_dagit(gruplu):
        sayfalar.append(kategori_karti(gruplar, tarih))
    sayfalar.append(kapanis(toplam))
    return sayfalar


def uret(tarihler):
    from playwright.sync_api import sync_playwright
    calisma = os.path.join(BURASI, "_tmp")
    os.makedirs(calisma, exist_ok=True)
    shutil.copy(os.path.join(BURASI, "fontlar.css"), calisma)
    if not os.path.exists(os.path.join(calisma, "fonts")):
        shutil.copytree(os.path.join(BURASI, "fonts"), os.path.join(calisma, "fonts"))
    kok = os.path.join(KOD, "site", "story")
    with sync_playwright() as pw:
        tarayici = pw.chromium.launch()
        sayfa_ = tarayici.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for tarih in tarihler:
            yol = os.path.join(KOD, "data", "secki", f"{tarih}.json")
            if not os.path.exists(yol):
                print(f"{tarih}: seçki yok, atlandı")
                continue
            with open(yol, encoding="utf-8") as f:
                veri = json.load(f)
            hedef = os.path.join(kok, tarih)
            shutil.rmtree(hedef, ignore_errors=True)
            os.makedirs(hedef)
            for i, icerik in enumerate(kart_sayfalari(veri), 1):
                dosya = os.path.join(calisma, f"kart{i}.html")
                with open(dosya, "w", encoding="utf-8") as f:
                    f.write(icerik)
                sayfa_.goto("file://" + dosya)
                sayfa_.wait_for_selector("body[data-hazir='1']", timeout=15000)
                sayfa_.screenshot(path=os.path.join(hedef, f"{i}.png"), clip={"x": 0, "y": 0, "width": 1080, "height": 1920})
            print(f"{tarih}: {i} kart → site/story/{tarih}/")
        tarayici.close()
    shutil.rmtree(calisma, ignore_errors=True)
    # yalnızca bugün ve sonrası kalsın
    bugun = dt.datetime.now(IST).date().isoformat()
    for ad in os.listdir(kok):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ad) and ad < bugun:
            shutil.rmtree(os.path.join(kok, ad), ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        uret(sys.argv[1:])
    else:
        b = dt.datetime.now(IST).date()
        uret([b.isoformat(), (b + dt.timedelta(days=1)).isoformat()])
