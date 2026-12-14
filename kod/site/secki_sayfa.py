"""Günün seçkisi sayfası: data/secki/ içindeki bugün ve yarın dosyalarından site/secki.html üretir.
Bu sayfa yalnızca kontrol içindir; ana sitede bağlantısı yok ve arama motorlarına kapalı."""
import datetime as dt
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ortak import IST  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AYLAR = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GOSTER = {"Dans": "Dans & Opera", "Çocuk": "Çocuk & Aile", "Gece / DJ": "Gece"}


def tarih_yaz(t):
    d = dt.date.fromisoformat(t)
    return f"{d.day} {AYLAR[d.month]} {GUNLER[d.weekday()]}"


def satir(e, yedek=False):
    e_ = {k: html.escape(str(v or "")) for k, v in e.items() if k != "neden"}
    neden = html.escape(", ".join(e.get("neden") or []))
    kat = html.escape(GOSTER.get(e["kategori"], e["kategori"]))
    return (f'<tr class="{"yedek" if yedek else ""}"><td class="saat">{e_["saat"] or "--:--"}</td>'
            f'<td><a href="{e_["bilet_linki"]}" target="_blank" rel="noopener">{e_["baslik"]}</a>'
            f'<div class="alt">{e_["mekan"]}{" · " + e_["semt"] if e.get("semt") else ""}</div></td>'
            f'<td class="kat">{kat}</td><td class="puan">{e["puan"]}<div class="alt">{neden}</div></td></tr>')


def story_bolumu(tarih):
    klasor = os.path.join(KOK, "site", "story", tarih)
    if not os.path.isdir(klasor):
        return ""
    kartlar = sorted(f for f in os.listdir(klasor) if f.endswith(".png"))
    ogeler = "".join(f'<a href="story/{tarih}/{f}" download="afis-{tarih}-{f}"><img src="story/{tarih}/{f}" alt="Story kartı {f[:-4]}" loading="lazy"></a>'
                     for f in kartlar)
    return f'<h3>Story kartları <span>(dokunarak indir, sırayla paylaş)</span></h3><div class="kartlar">{ogeler}</div>'


def carousel_bolumu():
    kok = os.path.join(KOK, "site", "story")
    if not os.path.isdir(kok):
        return ""
    parcalar = []
    for on_ek, baslik in (("hafta-", "Haftalık carousel (pazartesi)"), ("haftasonu-", "Hafta sonu carousel'i: Çıkıyor muyuz? (perşembe)")):
        klasorler = sorted(d for d in os.listdir(kok) if d.startswith(on_ek))
        if not klasorler:
            continue
        d = klasorler[-1]
        dosyalar = sorted(f for f in os.listdir(os.path.join(kok, d)) if f.endswith(".png"))
        ogeler = "".join(f'<a href="story/{d}/{f}" download="afis-{d}-{f}"><img src="story/{d}/{f}" alt="Carousel sayfası {f[:-4]}" loading="lazy"></a>'
                         for f in dosyalar)
        parcalar.append(f'<h3>{baslik} <span>({len(dosyalar)} sayfa, sırayla tek gönderide paylaş)</span></h3><div class="kartlar">{ogeler}</div>')
    return ("<h2>Carousel'ler</h2>" + "".join(parcalar)) if parcalar else ""


def gun_bolumu(veri):
    s = [f'<h2>{tarih_yaz(veri["tarih"])} <span>{veri["toplam_etkinlik"]} etkinlik içinden {len(veri["secilen"])} seçildi</span></h2>',
         story_bolumu(veri["tarih"]),
         '<h3>Seçilen etkinlikler</h3><table>', *[satir(e) for e in veri["secilen"]], '</table>']
    if veri.get("yedek"):
        s += ['<h3>Yedekler (seçilmeyen en yüksek puanlılar)</h3><table>',
              *[satir(e, True) for e in veri["yedek"]], '</table>']
    return "\n".join(s)


def main():
    bugun = dt.datetime.now(IST).date()
    bolumler = []
    for t in (bugun, bugun + dt.timedelta(days=1)):
        yol = os.path.join(KOK, "data", "secki", f"{t.isoformat()}.json")
        if os.path.exists(yol):
            with open(yol, encoding="utf-8") as f:
                bolumler.append(gun_bolumu(json.load(f)))
    guncel = dt.datetime.now(IST).strftime("%d.%m.%Y %H:%M")
    sayfa = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Günün seçkisi · Afiş İstanbul</title>
<style>
body{{margin:0;font-family:Inter,system-ui,sans-serif;background:#fff3e3;color:#141414}}
header{{background:#e8352b;color:#fff3e3;padding:20px 24px}}
header h1{{margin:0;font-size:26px}} header p{{margin:6px 0 0;font-size:14px}}
main{{max-width:960px;margin:0 auto;padding:12px 16px 48px}}
h2{{font-size:22px;margin:28px 0 8px}} h2 span{{font-size:14px;font-weight:500;color:#555}}
h3{{font-size:15px;margin:18px 0 6px;color:#555}}
table{{width:100%;border-collapse:collapse;background:#fff;font-size:14px}}
td{{padding:8px 10px;border-bottom:1px solid #eee;vertical-align:top}}
td.saat{{font-weight:700;white-space:nowrap;width:52px}} td.kat{{white-space:nowrap;width:100px}}
td.puan{{width:200px;font-weight:700}} .alt{{font-size:12px;font-weight:400;color:#666;margin-top:2px}}
tr.yedek{{background:#fafafa;color:#444}} a{{color:#141414;font-weight:600}}
h3 span{{font-weight:500;font-size:13px}}
.kartlar{{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px}}
.kartlar img{{width:150px;height:auto;display:block;border:1px solid #ddd}}
.not{{background:#fff;border-left:4px solid #e8352b;padding:10px 14px;font-size:14px;margin-top:16px}}
</style></head><body>
<header><h1>Günün seçkisi</h1><p>Story adayları · son güncelleme {guncel}</p></header>
<main>
<div class="not">Değiştirmek istediğin bir şey varsa Claude'a yaz, örneğin: <b>"Kayhan Kalhor'u ekle, buz patenini çıkar"</b>.</div>
{"".join(bolumler) or "<p>Henüz seçki yok.</p>"}
{carousel_bolumu()}
</main></body></html>"""
    with open(os.path.join(KOK, "site", "secki.html"), "w", encoding="utf-8") as f:
        f.write(sayfa)
    print("site/secki.html yazıldı")


if __name__ == "__main__":
    main()
