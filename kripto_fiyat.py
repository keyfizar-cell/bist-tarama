#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kripto_fiyat.py v1.0 (25.12.2026, Alpay onayı)

Bültenlerdeki kripto fiyatı artık web sayfasından değil koddan gelir: BTCTurk'ün herkese açık, anahtarsız fiyat servisi
(birincil) ve Paribu'nun herkese açık fiyat listesi (yedek + çapraz kontrol) → data/kripto.json
Her kod için: TL fiyat, dolar karşılığı (USDT/TRY ile), son 24 saat %, son 7 gün %, kaynak, zaman; iki kaynak %3'ten fazla
ayrışırsa "uyari". Kod listesi portföy bilgisi değildir (adet/maliyet yok). Hatada önceki fiyat "bayat" işaretiyle kalır.
Yalnız standart kütüphane; her durumda JSON yazar, exit(0). Yatırım tavsiyesi değildir.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

SURUM = "1.0"
CIKTI = os.path.join("data", "kripto.json")
KODLAR = ("AVAX", "XRP", "FLOKI", "BTC")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
TICKER = "https://api.btcturk.com/api/v2/ticker"
GRAFIK = "https://graph-api.btcturk.com/v1/klines/history?symbol=%s&resolution=1D&from=%d&to=%d"
PARIBU = "https://www.paribu.com/ticker"
AYRISMA = 3.0


def getir(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=25) as r:
        return json.load(r)


def yuv(x, n=6):
    """Çok küçük fiyatlarda (FLOKI) anlamlı basamak korunur."""
    return None if x is None else float(f"{x:.{n}g}")


def btcturk(d):
    """ticker yanıtı → {kod: (TL fiyat, 24s %)}; USDT dahil."""
    return {x["numeratorSymbol"]: (float(x["last"]), float(x["dailyPercent"])) for x in d.get("data") or []
            if x.get("denominatorSymbol") == "TRY" and x.get("last")}


def paribu(d):
    """{"AVAX_TL": {"last":…, "percentChange":…}} → {kod: (TL fiyat, 24s %)}"""
    return {k[:-3]: (float(v["last"]), float(v.get("percentChange") or 0)) for k, v in d.items() if k.endswith("_TL") and v.get("last")}


def hafta(g, simdi_fiyat):
    """Günlük mumlar → 7 gün önceki kapanışa göre %; veri yetersizse None."""
    c = [x for x in g.get("c") or [] if x]
    return round(100 * (simdi_fiyat / c[-8] - 1), 2) if len(c) >= 8 else None


def birlestir(b, p, haftalar, eski, zaman):
    """Saf birleştirme: birincil BTCTurk, yoksa Paribu, o da yoksa önceki kayıt (bayat)."""
    usdt = (b.get("USDT") or p.get("USDT") or (None,))[0]
    out = {}
    for k in KODLAR:
        kaynak, (tl, gun) = ("BTCTurk", b[k]) if k in b else ("Paribu", p[k]) if k in p else (None, (None, None))
        if not kaynak:
            if k in eski:
                out[k] = dict(eski[k], bayat=True)
            continue
        out[k] = {"tl": yuv(tl), "usd": yuv(tl / usdt) if usdt else None, "gun24_yuzde": round(gun, 2), "hafta_yuzde": haftalar.get(k),
                  "kaynak": kaynak, "zaman_utc": zaman, "bayat": False}
        if k in b and k in p and abs(b[k][0] / p[k][0] - 1) * 100 > AYRISMA:
            out[k]["uyari"] = "BTCTurk ve Paribu fiyatı %%%.1f ayrışıyor" % (abs(b[k][0] / p[k][0] - 1) * 100)
    return out, yuv(usdt)


def main():
    simdi = dt.datetime.now(dt.timezone.utc)
    try:
        with open(CIKTI, encoding="utf-8") as f:
            eski = json.load(f).get("fiyatlar") or {}
    except (OSError, ValueError):
        eski = {}
    hatalar, veri = [], {}
    for ad, url, cevir in (("btcturk", TICKER, btcturk), ("paribu", PARIBU, paribu)):
        try:
            veri[ad] = cevir(getir(url))
        except Exception as e:  # noqa: BLE001 — bir kaynak diğerini durdurmaz
            veri[ad] = {}
            hatalar.append("%s: %s: %s" % (ad, type(e).__name__, str(e)[:100]))
    haftalar, t = {}, int(simdi.timestamp())
    for k in KODLAR:
        fiyat = (veri["btcturk"].get(k) or veri["paribu"].get(k) or (None,))[0]
        try:
            haftalar[k] = hafta(getir(GRAFIK % (k + "TRY", t - 12 * 86400, t)), fiyat) if fiyat else None
        except Exception as e:  # noqa: BLE001
            hatalar.append("%s 7g: %s" % (k, type(e).__name__))
    fiyatlar, usdt = birlestir(veri["btcturk"], veri["paribu"], haftalar, eski, simdi.isoformat())
    eksik = [k for k in KODLAR if k not in fiyatlar or fiyatlar[k].get("bayat")]
    cikti = {"surum": SURUM, "uretim_zamani_utc": simdi.isoformat(), "usdt_try": usdt, "fiyatlar": fiyatlar, "eksik": eksik,
             "hata": "; ".join(hatalar) or None}
    os.makedirs("data", exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    print(json.dumps(cikti, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
