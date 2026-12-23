"""KüçükÇiftlik Park okuyucusu: kucukciftlikpark.com.

"Yakında KüçükÇiftlik'te" sayfasındaki etkinlik listesinden tarih-saat (datetime özniteliği), başlık ve
adresi; etkinlik sayfasından "Bilet Al!" bağlantısını ve görseli okur. Mekan her zaman KüçükÇiftlik Park.
"""
import datetime as dt
import html as htmlmod
import re
import time

from ortak import anahtar_kelime_kategori, bos_kayit, getir, tr_kucuk

KOK = "https://kucukciftlikpark.com"
OGE = re.compile(
    r'<li id="post-(\d+)"[^>]*class="[^"]*\bevent\b.*?<time class="datetime" datetime="([^"]+)".*?'
    r'<span class="location">(.*?)</span>.*?<a href="(https://kucukciftlikpark\.com/event/[^"]+)"', re.S)
FESTIVAL = re.compile(r"şölen|festival|fest\b|kasabası: \d")


def oku(baslangic, bitis):
    h = getir(f"{KOK}/etkinlikler/yakinda/")
    kayitlar, hatalar = [], []
    if not OGE.search(h):  # liste bulunamadı: sayfa değişmiş ya da başka bir sayfa (engel vb.) gelmiş
        baslik = re.search(r"<title>(.*?)</title>", h, re.S)
        hatalar.append((f"{KOK}/etkinlikler/yakinda/", f"liste yok; {len(h)} bayt, başlık: {baslik.group(1).strip()[:80] if baslik else '-'}"))
    for pid, zaman, baslik, url in OGE.findall(h):
        try:
            z = dt.datetime.fromisoformat(zaman)
            if not (baslangic <= z.date() <= bitis):
                continue
            baslik = htmlmod.unescape(re.sub(r"<[^>]+>", "", baslik)).strip()
            sayfa = getir(url)
            bilet = re.search(r'class="event-ticket">\s*<a[^>]*href="([^"]+)"', sayfa)
            # etkinlik afişi (.jpg/.webp); site logoları (.png) ve küçük boyutlar dışarıda
            gor = re.search(r'(https://kucukciftlikpark\.com/wp-content/uploads/\d{4}/\d\d/[^"\' )]+?(?<!-\d{3}x\d{3})(?<!-\d{3}x\d{4})\.(?:jpe?g|webp))', sayfa)
            kat = anahtar_kelime_kategori(baslik, "Festival" if FESTIVAL.search(tr_kucuk(baslik)) else "Konser")
            if kat is None:
                continue
            diger = [{"kaynak": "kucukciftlik", "link": htmlmod.unescape(bilet.group(1))}] if bilet else []
            kayitlar.append(bos_kayit(
                tarih=z.strftime("%Y-%m-%d"), saat=z.strftime("%H:%M"), baslik=baslik, kategori=kat,
                mekan="KüçükÇiftlik Park", semt="Şişli", bilet_linki=url, kaynak="kucukciftlik",
                kaynak_id=pid, gorsel=gor.group(1) if gor else None, diger_linkler=diger,
            ))
            time.sleep(0.5)
        except Exception as e:
            hatalar.append((url, str(e)))
    return kayitlar, hatalar
