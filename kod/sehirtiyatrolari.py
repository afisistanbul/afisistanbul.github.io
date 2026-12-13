"""İBB Şehir Tiyatroları okuyucusu: sehirtiyatrolari.ibb.istanbul/takvim ('Oyun Programı').

Takvim bir tablo: satırlar gün+saat, sütunlar sahneler, hücrede oyun adı ve
'Yetişkin/Çocuk', 'TÜKENDİ' etiketleri var. Sonraki ay ?addMount=1 ile geliyor.
Tükenen seanslar listeye alınmaz (bilet alınamıyor).
"""
import datetime as dt
import html as htmlmod
import re
import time

from ortak import anahtar_kelime_kategori, bos_kayit, getir

KOK = "https://sehirtiyatrolari.ibb.istanbul"
AY = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7,
      "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
SEMT = {"Harbiye": "Şişli", "Gazhane": "Kadıköy", "Üsküdar": "Üsküdar", "Ümraniye": "Ümraniye",
        "Kağıthane": "Kağıthane", "Fatih": "Fatih", "Gaziosmanpaşa": "Gaziosmanpaşa", "Kadıköy": "Kadıköy",
        "Kartal": "Kartal", "Beyoğlu": "Beyoğlu", "Sultanbeyli": "Sultanbeyli", "Rıza Kardaş": "Gaziosmanpaşa"}


def _metin(s):
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _ay(ek):
    h = getir(f"{KOK}/takvim" + (f"?addMount={ek}" if ek else ""))
    tablo = h[h.find('<table class="yn_calendar-table"'):]
    tablo = tablo[:tablo.find("</table>")]
    satirlar = re.findall(r"<tr[^>]*>(.*?)</tr>", tablo, re.S)
    sahneler = [_metin(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", satirlar[0], re.S)][3:]
    sonuc, tarih = [], None
    for s in satirlar[1:]:
        h_ = re.findall(r"<td[^>]*>(.*?)</td>", s, re.S)
        if len(h_) >= 3 and re.fullmatch(r"\d{1,2}", _metin(h_[0])):
            m = re.match(r"(\w+)\s+(\d{4})", _metin(h_[1]))
            tarih = dt.date(int(m.group(2)), AY[m.group(1)], int(_metin(h_[0])))
            saat, hucreler = _metin(h_[2]), h_[3:]
        else:
            saat, hucreler = _metin(h_[0]), h_[1:]
        for sahne, hucre in zip(sahneler, hucreler):
            a = re.search(r'<a href="(/oyun/[^"]+)">(.*?)</a>', hucre, re.S)
            if not a or "yn_tukendi" in hucre:
                continue
            sonuc.append((tarih, saat, _metin(a.group(2)), KOK + a.group(1), sahne, "yn_cocuk" in hucre))
    return sonuc


def oku(baslangic, bitis):
    seanslar = _ay(0)
    if bitis.month != baslangic.month:
        time.sleep(0.5)
        seanslar += _ay(1)
    kayitlar = []
    for tarih, saat, ad, url, sahne, cocuk in seanslar:
        if not (baslangic <= tarih <= bitis):
            continue
        kat = anahtar_kelime_kategori(ad, "Çocuk" if cocuk else "Tiyatro")
        if not kat:
            continue
        semt = next((v for k, v in SEMT.items() if k in sahne), None)
        kayitlar.append(bos_kayit(
            tarih=tarih.isoformat(), saat=saat or None, baslik=ad, kategori=kat,
            mekan=f"Şehir Tiyatroları - {sahne}", semt=semt, bilet_linki=url,
            kaynak="sehirtiyatrolari", kaynak_id=url.rsplit("/", 1)[-1],
        ))
    tekil = {(k["tarih"], k["saat"], k["mekan"], k["baslik"]): k for k in kayitlar}
    return list(tekil.values()), []
