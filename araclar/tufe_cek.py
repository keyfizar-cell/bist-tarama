#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tufe_cek.py  v1.1  (2026-12-19; v1.1: tufe_endeks.csv, Koç v2 — reel getiri; Alpay isteği "ilk alımdan bu yana reel getiri/kayıp")

TCMB "Enflasyon Verileri" sayfasındaki TÜFE tablosunu (ay · yıllık % · aylık %) okur ve data/tufe.json'a yazar.
Kullananlar: araclar/portfoy_hesapla.py --tufe (akşam bülteni 3. bölüm "Reel" sütunu) ve portföy dosyasındaki
"Reel Getiri" sayfası (araclar/reel_getiri_apps_script.gs). Kamuya açık veri; kişisel veri içermez.
Ayrıştırma yöntemi borsapy (Apache-2.0, _providers/tcmb.py) ile aynıdır; bağımlılık eklememek için stdlib ile yazıldı.
v1.1: data/tufe_endeks.csv — E-Tablo formülleri için (IMPORTDATA; Türkçe yerel ayarda ondalık sorunu olmasın diye
TAMSAYI): yil, ay, endeks_x1e6 (ay BAŞI birikimli endeks, ilk ay = 1.000.000), aylik_x10000 (o ayın aylık %'si ×10000),
tahmin (1 = açıklanmamış ay, son açıklanan oranla; son aydan sonra 3 ay). Portföy dosyasındaki "Reel Getiri" sayfası kullanır.
Sayfa okunamazsa mevcut dosyadaki seri KORUNUR, yalnız "hata" alanı yazılır. Her durumda exit(0).
Kullanım: python araclar/tufe_cek.py [--json data/tufe.json] [--html yerel.html]
"""
import argparse
import datetime as dt
import html as _html
import json
import os
import re
import sys
import traceback
import urllib.request

SURUM = "1.1"
TAHMIN_AY = 3
URL = "https://www.tcmb.gov.tr/wps/wcm/connect/tr/tcmb+tr/main+menu/istatistikler/enflasyon+verileri"
EN_AZ_AY = 24          # ayrıştırma bundan az ay verirse sayfa bozuk sayılır


def _yuzde(x):
    x = re.sub(r"[^\d\-,\.]", "", (x or "").replace("%", "")).replace(",", ".")
    try:
        return float(x)
    except ValueError:
        return None


def ayristir(metin):
    """HTML → {"YYYY-AA": (yıllık %, aylık %)}. Satırı ayrışan ilk uygun tablo kullanılır."""
    for tablo in re.findall(r"<table.*?</table>", metin, re.S | re.I):
        satirlar = re.findall(r"<tr.*?</tr>", tablo, re.S | re.I)
        if not satirlar:
            continue
        hucre = lambda s: [_html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh].*?</t[dh]>", s, re.S | re.I)]
        baslik = " ".join(hucre(satirlar[0])).lower()
        if not any(k in baslik for k in ("tüfe", "üfe", "enflasyon", "yıllık", "%")):
            continue
        out = {}
        for s in satirlar[1:]:
            c = hucre(s)
            if len(c) < 3 or "ÜFE" in c[0]:
                continue
            m = re.search(r"(\d{1,2})-(\d{4})", c[0].replace(".", ""))
            if not m:
                continue
            ay, yil = int(m.group(1)), int(m.group(2))
            yillik, aylik = _yuzde(c[1]), _yuzde(c[2])
            if 1 <= ay <= 12 and yillik is not None and aylik is not None:
                out["%04d-%02d" % (yil, ay)] = (yillik, aylik)
        if out:              # satırı ayrışmayan başlık tablosu atlanır (borsapy'den farkı)
            return out
    return {}


def endeks_csv(aylik, tahmin_ay=TAHMIN_AY):
    """aylik {"YYYY-AA": %} → CSV metni (tamsayı). Endeks ay başı; sonraki ayın başı = bu ay × (1 + aylık)."""
    if not aylik:
        return "yil,ay,endeks_x1e6,aylik_x10000,tahmin\n"
    aylar = sorted(aylik)
    y, m = map(int, aylar[0].split("-"))
    son = aylar[-1]
    satir, e = ["yil,ay,endeks_x1e6,aylik_x10000,tahmin"], 1.0
    while True:
        k = "%04d-%02d" % (y, m)
        tahmin = k > son
        if tahmin and int(k[:4]) * 12 + int(k[5:]) > int(son[:4]) * 12 + int(son[5:]) + tahmin_ay:
            break
        a = aylik.get(k, aylik[son] if tahmin else None)
        if a is None:
            raise ValueError("TÜFE serisinde boşluk: %s" % k)
        satir.append("%d,%d,%d,%d,%d" % (y, m, round(e * 1e6), round(a * 1e4), 1 if tahmin else 0))
        e *= 1 + a / 100.0
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return "\n".join(satir) + "\n"


def indir(url=URL):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (bist-tarama tufe_cek)", "Accept-Language": "tr-TR,tr;q=0.9"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="data/tufe.json")
    ap.add_argument("--html", help="yerel HTML (test)")
    ap.add_argument("--csv", default="data/tufe_endeks.csv")
    a = ap.parse_args()
    eski = {}
    if os.path.exists(a.json):
        try:
            with open(a.json, encoding="utf-8") as f:
                eski = json.load(f)
        except Exception:
            eski = {}
    cikti = {"surum": SURUM, "kaynak": "TCMB Enflasyon Verileri (TÜİK TÜFE)", "url": URL,
             "aylik": eski.get("aylik") or {}, "yillik": eski.get("yillik") or {},
             "guncelleme_utc": eski.get("guncelleme_utc"), "hata": None,
             "not": "aylik = bir önceki aya göre %, yillik = 12 aylık %. Anahtar YYYY-AA."}
    try:
        veri = ayristir(open(a.html, encoding="utf-8").read() if a.html else indir())
        if len(veri) < EN_AZ_AY:
            raise ValueError("tabloda yalnız %d ay bulundu (sayfa yapısı değişmiş olabilir)" % len(veri))
        cikti["aylik"] = {k: v[1] for k, v in sorted(veri.items())}
        cikti["yillik"] = {k: v[0] for k, v in sorted(veri.items())}
        cikti["guncelleme_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    except Exception:
        traceback.print_exc()
        cikti["hata"] = traceback.format_exc().strip().splitlines()[-1][:300]
    cikti["son_ay"] = max(cikti["aylik"]) if cikti["aylik"] else None
    cikti["ilk_ay"] = min(cikti["aylik"]) if cikti["aylik"] else None
    os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1, sort_keys=False)
    try:
        if cikti["aylik"]:
            with open(a.csv, "w", encoding="utf-8") as f:
                f.write(endeks_csv(cikti["aylik"]))
    except Exception:
        traceback.print_exc()
    print("TÜFE:", cikti["ilk_ay"], "→", cikti["son_ay"], "|", len(cikti["aylik"]), "ay | hata:", cikti["hata"])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    sys.exit(0)
