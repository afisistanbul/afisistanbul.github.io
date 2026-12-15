"""Passo okuyucusu: passo.com.tr'nin kendi sayfalarının kullandığı herkese açık
etkinlik listesinden (allevents) İstanbul'daki müzik ve sahne etkinlikleri.

Passo sayfaları tarayıcıda doldurulduğu için HTML'de bilgi yok; site aynı bilgiyi
ticketingweb.passo.com.tr/api/passoweb/allevents adresinden JSON olarak alıyor.
"""
import datetime as dt
import json
import re
import time
import urllib.request

from ortak import USER_AGENT, anahtar_kelime_kategori, bos_kayit, tr_kucuk

API = "https://ticketingweb.passo.com.tr/api/passoweb/allevents"
ETKINLIK_URL = "https://www.passo.com.tr/tr/etkinlik/{seo}/{id}"
GORSEL_TABANI = "https://image.passo.com.tr/api/r/tr/p/event/"   # passo.com.tr ortam ayarındaki homepage_event_images_base_uri
ISTANBUL = 101          # Passo'nun şehir kodu
SAYFA = 200

# Passo tür kodları. Diğer (atölye, tadım, go-kart...), spor, müze/sergi ve
# hediye kartları kapsam dışı.
TURLER = {8615: "Konser", 11615: "Tiyatro"}

# Passo'ya özgü ek kurallar (ortak kurallardan önce bakılır)
_EK_KURALLAR = [
    (r"karaoke|trivia|quiz|tv yayını|dans gecesi|90'lar gecesi|atölye|workshop|parti(si)?\b|party", None),
    (r"stand[\s\-]?up|açık mikrofon|komedi gecesi|komedi kulübü|talk show|doğaçlama|doğaç", "Stand-up"),
    (r"\bçocuk\b|masal", "Çocuk"),
    (r"semazen|\bbale\b|ballet|nutcracker|fındıkkıran|\bopera\b", "Dans"),
    (r"\bfest\b|festival", "Festival"),
]
_KOMEDI_MEKAN = re.compile(r"comedy|komedi")

SEMTLER = [
    ("zorlu", "Beşiktaş"), ("beşiktaş", "Beşiktaş"), ("bebek", "Beşiktaş"), ("kuruçeşme", "Beşiktaş"),
    ("ortaköy", "Beşiktaş"), ("akatlar", "Beşiktaş"), ("swissotel", "Beşiktaş"), ("four seasons", "Beşiktaş"),
    ("kadıköy", "Kadıköy"), ("caddebostan", "Kadıköy"), ("moda", "Kadıköy"), ("koşuyolu", "Kadıköy"),
    ("bostancı", "Kadıköy"), ("acıbadem", "Kadıköy"),
    ("beyoğlu", "Beyoğlu"), ("taksim", "Beyoğlu"), ("pera", "Beyoğlu"), ("galata", "Beyoğlu"),
    ("babylon", "Beyoğlu"), ("kasımpaşa", "Beyoğlu"), ("atatürk kültür merkezi", "Beyoğlu"),
    ("lütfi kırdar", "Şişli"), ("harbiye", "Şişli"), ("volkswagen arena", "Sarıyer"), ("maslak", "Sarıyer"),
    ("uniq", "Sarıyer"), ("istinye", "Sarıyer"), ("küçükçiftlik", "Şişli"), ("ataşehir", "Ataşehir"),
    ("ülker", "Ataşehir"), ("mall of istanbul", "Başakşehir"), ("avcılar", "Avcılar"), ("tuzla", "Tuzla"),
    ("beykoz", "Beykoz"), ("beylikdüzü", "Beylikdüzü"), ("ataköy", "Bakırköy"),
]


def _istek(govde):
    istek = urllib.request.Request(
        API,
        data=json.dumps(govde).encode(),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT, "CurrentCulture": "tr-TR"},
    )
    for deneme in range(3):
        try:
            with urllib.request.urlopen(istek, timeout=40) as y:
                return json.loads(y.read().decode("utf-8"))
        except Exception:
            if deneme == 2:
                raise
            time.sleep(2 * (deneme + 1))


_GORSEL_ALANLARI = ("imageUrl", "image", "imagePath", "thumbnailImageUrl", "thumbnailUrl", "thumbnail",
                    "listImageUrl", "eventImageUrl", "bannerImageUrl", "mobileImageUrl", "posterUrl", "coverImageUrl")


def _gorsel(e):
    """Etkinliğin afiş adresi. Passo alan adını değiştirirse diye birkaç olası alana,
    sonra adında image/img/thumbnail/poster geçen her metin alanına bakar."""
    # Passo sitesi afişi homePageImagePath'teki dosya adını bu adresin sonuna ekleyerek gösteriyor
    yol = e.get("homePageImagePath")
    if isinstance(yol, str) and yol.strip():
        yol = yol.strip()
        if yol.startswith("//"):
            return "https:" + yol
        return yol if yol.startswith("http") else GORSEL_TABANI + yol.lstrip("/")
    adaylar = [e.get(a) for a in _GORSEL_ALANLARI]
    adaylar += [v for k, v in e.items() if re.search(r"image|img|thumb|poster|banner", k, re.I)]
    for v in adaylar:
        if isinstance(v, dict):
            v = v.get("url") or v.get("path")
        if isinstance(v, str) and re.search(r"\.(jpe?g|png|webp)(\?|$)|/image", v, re.I):
            v = v.strip()
            if v.startswith("//"):
                return "https:" + v
            if v.startswith("/"):
                return "https://www.passo.com.tr" + v
            if v.startswith("http"):
                return v
    return None


def _temiz(metin):
    metin = re.sub(r"\s*\|\s*[İI]stanbul\s*$", "", (metin or "").strip())
    metin = re.sub(r"\s*-\s*[İI]stanbul\s*$", "", metin)
    return re.sub(r"\s+", " ", metin).strip()


def _kategori(ad, mekan, tur):
    b, m = tr_kucuk(ad), tr_kucuk(mekan)
    for desen, kat in _EK_KURALLAR:
        if re.search(desen, b):
            return kat
    if tur == "Tiyatro" and _KOMEDI_MEKAN.search(m):
        return "Stand-up"
    return anahtar_kelime_kategori(ad, tur)


def _semt(mekan):
    m = tr_kucuk(mekan)
    for anahtar, semt in SEMTLER:
        if anahtar in m:
            return semt
    return None


def oku(baslangic: dt.date, bitis: dt.date):
    kayitlar, gorulen, bas, ornekler = [], set(), 0, []
    while True:
        veri = _istek({"from": bas, "size": SAYFA, "CityId": ISTANBUL})
        liste = veri.get("valueList") or []
        for e in liste:
            tur = TURLER.get(e.get("genreId"))
            if not tur or e.get("eventType") != 0 or e.get("cancelled"):
                continue
            try:
                zaman = dt.datetime.fromisoformat(e["date"])   # Passo saatleri zaten İstanbul saati
            except (KeyError, ValueError):
                continue
            if not (baslangic <= zaman.date() <= bitis) or e["id"] in gorulen:
                continue
            ad = _temiz(e.get("name"))
            mekan = _temiz(e.get("venueName"))
            kategori = _kategori(ad, mekan, tur)
            if kategori is None:
                continue
            gorulen.add(e["id"])
            kayitlar.append(bos_kayit(
                tarih=zaman.strftime("%Y-%m-%d"),
                saat=None if e.get("hideHour") else zaman.strftime("%H:%M"),
                baslik=ad,
                kategori=kategori,
                mekan=mekan,
                semt=_semt(mekan),
                bilet_linki=ETKINLIK_URL.format(seo=e.get("seoUrl") or "etkinlik", id=e["id"]),
                kaynak="passo",
                kaynak_id=str(e["id"]),
                gorsel=_gorsel(e),
            ))
            if not kayitlar[-1]["gorsel"] and len(ornekler) < 5:
                ornekler.append({k: v for k, v in e.items() if re.search(r"image|img|thumb|poster|banner", k, re.I)})
        bas += len(liste)
        if not liste or bas >= veri.get("totalItemCount", 0):
            break
        time.sleep(0.5)
    eksik = [k for k in kayitlar if not k["gorsel"]]
    if eksik and ornekler:
        print(f"UYARI: Passo'da {len(eksik)} kayıtta afiş yok; örnek görsel alanları:", ornekler[:5])
    return kayitlar


if __name__ == "__main__":
    from ortak import IST
    bugun = dt.datetime.now(IST).date()
    k = oku(bugun, bugun + dt.timedelta(days=7))
    import collections
    print(len(k), collections.Counter(x["kategori"] for x in k))
    for x in k[:15]:
        print(x["tarih"], x["saat"], x["kategori"], "|", x["baslik"], "|", x["mekan"], "|", x["semt"])
