"""Zorlu PSM okuyucusu: zorlupsm.com/etkinlikler?date=YYYY-MM-DD günlük listesi.

Her kartta etiketler (STAND-UP, KONSER...), başlık, tarih, saat, sahne ve bilet linki var.
Zorlu biletlerinin çoğunu Passo üzerinden satıyor; bilet linki doğrudan oraya gider.
"""
import datetime as dt
import html as htmlmod
import re
import time

from ortak import anahtar_kelime_kategori, bos_kayit, getir, tr_baslik

ETIKET = {"konser": "Konser", "müzik": "Konser", "caz": "Konser", "klasik müzik": "Konser",
          "tiyatro": "Tiyatro", "müzikal": "Tiyatro", "stand-up": "Stand-up", "dans": "Dans",
          "bale": "Dans", "opera": "Dans", "çocuk": "Çocuk", "aile": "Çocuk", "festival": "Festival",
          "gösteri": "Tiyatro"}
KAPSAM_DISI = {"atölye", "sergi", "söyleşi", "eğitim", "workshop"}
AY = {"OCAK": 1, "ŞUBAT": 2, "MART": 3, "NİSAN": 4, "MAYIS": 5, "HAZİRAN": 6, "TEMMUZ": 7,
      "AĞUSTOS": 8, "EYLÜL": 9, "EKİM": 10, "KASIM": 11, "ARALIK": 12}


def _temiz(s):
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def oku(baslangic, bitis):
    kayitlar, hatalar = [], []
    gun = baslangic
    while gun <= bitis:
        try:
            h = getir(f"https://www.zorlupsm.com/etkinlikler?date={gun.isoformat()}")
        except Exception as e:
            hatalar.append((gun.isoformat(), str(e)))
            gun += dt.timedelta(days=1)
            continue
        for kart in h.split('<div class="event-list-card-item">')[1:]:
            etiketler = [_temiz(x).lower() for x in re.findall(r'<span class="btn label">(.*?)</span>', kart)]
            etiketler = [e.replace("i̇", "i") for e in etiketler]
            if any(e in KAPSAM_DISI for e in etiketler):
                continue
            baslik = _temiz((re.search(r"<h2[^>]*>(.*?)</h2>", kart, re.S) or [None, ""])[1])
            tarih = re.search(r'<p class="date">\s*(\d+)\s+([^<]+?)\s*</p>', kart)
            saat = re.search(r'<b class="hour">\s*([\d:\.]+)\s*</b>', kart)
            yer = re.search(r'<div class="location place">\s*<p>(.*?)</p>', kart, re.S)
            bilet = re.search(r'href="(https?://[^"]+)"[^>]*>\s*BİLET AL', kart)
            # Yalnızca etkinlik görseli: son kartın içine sayfa altındaki logo/captcha görselleri de düşüyor
            resim = re.search(r'<img[^>]+src="([^"]*/Activity/Image/[^"]+)"', kart)
            detay = re.search(r'href="(/etkinlikler/[^"]+)"[^>]*class="btn btn-primary"', kart)
            if not (baslik and tarih):
                continue
            ay = AY.get(tarih.group(2).strip().upper())
            if not ay:
                continue
            yil = gun.year + (1 if ay < gun.month - 6 else 0)
            t = dt.date(yil, ay, int(tarih.group(1)))
            if t != gun:  # sayfa başka günlerin öne çıkanlarını da gösterebiliyor
                continue
            kat = next((ETIKET[e] for e in etiketler if e in ETIKET), "Konser")
            kat = anahtar_kelime_kategori(baslik, kat)
            if kat is None:
                continue
            sahne = _temiz(yer.group(1)) if yer else ""
            kayitlar.append(bos_kayit(
                tarih=t.isoformat(), saat=saat.group(1).replace(".", ":") if saat else None,
                baslik=tr_baslik(baslik) if baslik.isupper() else baslik, kategori=kat,
                mekan=f"Zorlu PSM - {tr_baslik(sahne)}" if sahne and sahne.upper() != "ZORLU PSM" else "Zorlu PSM", semt="Beşiktaş",
                bilet_linki=htmlmod.unescape(bilet.group(1)).replace("passo.com.tr/tr/event/", "passo.com.tr/tr/etkinlik/") if bilet else (f"https://www.zorlupsm.com{detay.group(1)}" if detay else None),
                gorsel=(resim.group(1) if resim.group(1).startswith("http") else "https://www.zorlupsm.com" + resim.group(1)) if resim else None,
                kaynak="zorlupsm", kaynak_id=detay.group(1).split("?")[0].rsplit("/", 1)[-1] if detay else None,
            ))
        gun += dt.timedelta(days=1)
        time.sleep(0.5)
    tekil = {(k["tarih"], k["saat"], k["baslik"]): k for k in kayitlar}
    return list(tekil.values()), hatalar
