"""Ortak etkinlik formatı ve yardımcılar.

Her kaynak okuyucusu, etkinlikleri bu alanlarla bir sözlük olarak döndürür.
"""
import datetime as dt
import json
import re
import time
import urllib.request
from zoneinfo import ZoneInfo

IST = ZoneInfo("Europe/Istanbul")
USER_AGENT = "Mozilla/5.0 (compatible; IstanbulEtkinlikRehberi/0.1)"

ALANLAR = [
    "tarih",          # YYYY-MM-DD, İstanbul saatiyle
    "saat",           # HH:MM
    "baslik",
    "kategori",       # Konser, Tiyatro, Stand-up, Dans, Çocuk, Gece / DJ, Festival, Diğer
    "mekan",
    "semt",
    "fiyat_baslangic",  # TL, en düşük görünen fiyat (bilinmiyorsa boş)
    "bilet_linki",
    "kaynak",         # biletix, bugece, ...
    "kaynak_id",
    "gorsel",
    "cekilme_zamani",
]


def bos_kayit(**alanlar):
    kayit = {a: None for a in ALANLAR}
    kayit["cekilme_zamani"] = dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M")
    kayit.update(alanlar)
    return kayit


def istanbul_zamani(iso_metin):
    """ISO tarih-saat metnini İstanbul saatine çevirir."""
    z = dt.datetime.fromisoformat(iso_metin.replace("Z", "+00:00"))
    if z.tzinfo is None:
        z = z.replace(tzinfo=IST)
    return z.astimezone(IST)


def getir(url, deneme=3, bekle=2.0, json_mu=False):
    """Kibar bir GET: kendini tanıtan User-Agent, hata olursa birkaç kez dener."""
    son_hata = None
    for i in range(deneme):
        try:
            istek = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(istek, timeout=30) as yanit:
                veri = yanit.read().decode("utf-8", errors="replace")
            return json.loads(veri) if json_mu else veri
        except Exception as hata:  # ağ hataları, 5xx vb.
            son_hata = hata
            time.sleep(bekle * (i + 1))
    raise son_hata


def tr_kucuk(metin):
    return metin.replace("I", "ı").replace("İ", "i").lower()


def tr_baslik(metin):
    """'KADIKÖY' -> 'Kadıköy', 'MALTEPE/KARTAL' -> 'Maltepe/Kartal' (Türkçe İ/ı kurallarıyla)."""
    if not metin:
        return None
    def kelime(k):
        k = tr_kucuk(k)
        if not k:
            return k
        ilk = {"i": "İ", "ı": "I"}.get(k[0], k[0].upper())
        return ilk + k[1:]
    return re.sub(r"[^\s/\-]+", lambda m: kelime(m.group(0)), metin.strip())


# Başlıktaki anahtar kelimelere göre kategori düzeltmesi.
# None dönerse etkinlik kapsam dışı sayılır.
_KURALLAR = [
    (r"stand[\s\-]?up|tek kişilik gösteri|tek kişilik show", "Stand-up"),
    (r"\bbale\b|ballet|nutcracker|fındıkkıran|\bopera\b", "Dans"),
    (r"çocuk tiyatro|çocuk oyunu|çocuk müzikali|masal|\b\d+\s*[-–]\s*\d+\s*yaş", "Çocuk"),
    (r"quiz|bilgi yarışması|parti(si)?\b|party|bingo|summit|zirve(si)?\b|konferans|kongre|seminer|workshop|atölye", None),
]


def anahtar_kelime_kategori(baslik, mevcut):
    b = tr_kucuk(baslik)
    for desen, kategori in _KURALLAR:
        if re.search(desen, b):
            return kategori
    return mevcut


# ---------------------------------------------------------------------------
# schema.org JSON-LD yardımcıları (Biletix, Paribu, Biletinial, Passo... hepsi kullanıyor)

def jsonld_bloklari(html):
    bloklar = []
    for ham in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            veri = json.loads(ham.strip(), strict=False)
        except json.JSONDecodeError:
            continue
        bloklar.append(veri)
    return bloklar


def _duzlestir(v):
    if isinstance(v, list):
        for x in v:
            yield from _duzlestir(x)
    elif isinstance(v, dict):
        if "@graph" in v:
            yield from _duzlestir(v["@graph"])
        else:
            yield v


def jsonld_olaylari(html):
    """Sayfadaki tüm Event kayıtlarını, alt seanslar (subEvent) dahil, düz liste olarak döndürür.
    Alt seans; adı, türü, adresi, görseli üst etkinlikten devralır."""
    olaylar = []
    for blok in jsonld_bloklari(html):
        for v in _duzlestir(blok):
            tur = v.get("@type")
            tur = tur[0] if isinstance(tur, list) else tur
            if not isinstance(tur, str) or not (tur.endswith("Event") or tur == "Festival"):
                continue
            alt = v.get("subEvent")
            if alt:
                for s in alt if isinstance(alt, list) else [alt]:
                    birlesik = {**{k: v.get(k) for k in ("name", "@type", "url", "image", "location", "offers", "eventStatus")}, **{k: x for k, x in s.items() if x}}
                    if birlesik.get("startDate"):
                        olaylar.append(birlesik)
            elif v.get("startDate"):
                olaylar.append(v)
    return olaylar


def adres_metni(yer):
    adres = (yer or {}).get("address") or {}
    if isinstance(adres, str):
        return adres
    return " ".join(str(adres.get(k) or "") for k in ("streetAddress", "addressLocality", "addressRegion"))


def istanbul_mu(yer):
    a = tr_kucuk(adres_metni(yer) + " " + str((yer or {}).get("name") or ""))
    return "istanbul" in a or "i̇stanbul" in a


def semt_bul(yer):
    """'..., 34848 Maltepe/İstanbul' -> 'Maltepe'."""
    a = adres_metni(yer)
    m = re.search(r"([A-Za-zÇĞİÖŞÜçğıöşüİı\.\s]+)\s*/\s*[İI]stanbul", a)
    if m:
        semt = re.sub(r"^\d+\s*", "", m.group(1).strip().split(",")[-1].strip())
        return tr_baslik(semt) if semt else None
    return None


def gorsel_sec(v):
    g = v.get("image")
    if isinstance(g, list):
        g = g[0] if g else None
    if isinstance(g, dict):
        g = g.get("url")
    return g


def fiyat_sec(v):
    o = v.get("offers")
    if isinstance(o, list):
        fiyatlar = [x.get("price") or x.get("lowPrice") for x in o if isinstance(x, dict)]
    elif isinstance(o, dict):
        fiyatlar = [o.get("price") or o.get("lowPrice")]
    else:
        return None
    sayilar = []
    for f in fiyatlar:
        try:
            sayilar.append(float(str(f).replace(",", ".")))
        except (TypeError, ValueError):
            pass
    sayilar = [s for s in sayilar if s > 0]
    return min(sayilar) if sayilar else None


def iptal_mi(v):
    s = str(v.get("eventStatus") or "")
    return s.endswith("EventCancelled") or s.endswith("EventPostponed")


def jsonld_kayitlari(html, kaynak, baslangic, bitis, kategori, kaynak_id=None, url=None):
    """Bir sayfadaki İstanbul ve tarih aralığındaki seansları ortak formatta döndürür."""
    kayitlar = []
    for v in jsonld_olaylari(html):
        yer = v.get("location") or {}
        if isinstance(yer, list):
            yer = yer[0] if yer else {}
        if iptal_mi(v) or not istanbul_mu(yer):
            continue
        z = istanbul_zamani(v["startDate"])
        if not (baslangic <= z.date() <= bitis):
            continue
        baslik = (v.get("name") or "").strip()
        kat = kategori(v) if callable(kategori) else kategori
        if "çocuk" in tr_kucuk(yer.get("name") or "") and kat in ("Tiyatro", "Konser", "Dans"):
            kat = "Çocuk"
        kat = anahtar_kelime_kategori(baslik, kat)
        if kat is None:
            continue
        kayitlar.append(bos_kayit(
            tarih=z.strftime("%Y-%m-%d"), saat=z.strftime("%H:%M"), baslik=baslik, kategori=kat,
            mekan=(yer.get("name") or "").strip() or None, semt=semt_bul(yer),
            fiyat_baslangic=fiyat_sec(v), bilet_linki=v.get("url") or url, kaynak=kaynak,
            kaynak_id=kaynak_id, gorsel=gorsel_sec(v),
        ))
    # aynı sayfada aynı seans iki kez geçebiliyor
    tekil = {(k["tarih"], k["saat"], k["mekan"], k["baslik"]): k for k in kayitlar}
    return list(tekil.values())


class Onbellek:
    """Sayfa başına JSON-LD olaylarını saklar; sayfa değişmediyse tekrar indirmeyiz.
    'imza' değişince (ör. sitemap lastmod, seans listesi) sayfa yeniden indirilir."""

    def __init__(self, ad):
        import os
        os.makedirs("data/onbellek", exist_ok=True)
        self.yol = f"data/onbellek/{ad}.json"
        try:
            self.veri = json.load(open(self.yol, encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            self.veri = {}
        self.indirilen = 0

    def olaylar(self, url, imza):
        k = self.veri.get(url)
        if k and k.get("imza") == imza and imza is not None:
            return k["olaylar"]
        html = getir(url)
        self.indirilen += 1
        olaylar = jsonld_olaylari(html)
        self.veri[url] = {"imza": imza, "olaylar": olaylar}
        return olaylar

    def kaydet(self):
        json.dump(self.veri, open(self.yol, "w", encoding="utf-8"), ensure_ascii=False)


def olaylardan_kayitlar(olaylar, kaynak, baslangic, bitis, kategori, kaynak_id=None, url=None):
    """jsonld_kayitlari ile aynı, ama önceden ayrıştırılmış olay listesinden."""
    html = "".join(f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in olaylar)
    return jsonld_kayitlari(html, kaynak, baslangic, bitis, kategori, kaynak_id, url)
