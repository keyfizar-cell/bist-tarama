#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
piyasa_rejimi.py  v1.0  (2026-12-19, Koç v2 — Alpay onayı "Piyasa rejimi")

BIST genişlik (breadth) göstergesi: taramanın tum_hisseler[] alanlarından ağ kullanmadan hesaplanır.
  - ema50_ustu_yuzde  : kapanışı 50 günlük üssel ortalamanın üstündeki hisse oranı
  - sma200_ustu_yuzde : kapanışı 200 günlük basit ortalamanın üstündeki hisse oranı
  - zirveye_yakin / dibe_yakin : 52 hafta zirvesine / dibine %3'ten yakın hisse sayısı
  - yukselen / dusen  : günlük değişimi pozitif / negatif hisse sayısı
Eşikler (StockCharts / MarketInOut genel kullanımı, BIST'e uyarlanmadı — geriye dönük sınanmadı):
  🟢 güçlü katılım   : EMA50 üstü ≥ %60 ve SMA200 üstü ≥ %50
  🔴 zayıf katılım   : EMA50 üstü ≤ %25 ya da SMA200 üstü ≤ %25 (EMA50 ≤ %15 → "aşırı satım bölgesi" notu)
  🟡 karışık         : diğerleri
Geçmiş: data/<tarih>.json dosyalarından son 20 iş günü EMA50 oranı (eğilim ve 5 günlük değişim).
Yatırım tavsiyesi değildir; koç bunu "tempo" göstergesi olarak kullanır.
"""
import json
import os

SURUM = "1.0"
GECMIS_GUN = 20


def _sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _oran(pay, payda):
    return round(100.0 * pay / payda, 1) if payda else None


def genislik(tum):
    """tum_hisseler listesinden genişlik ölçüleri (saf fonksiyon)."""
    tum = [h for h in tum or [] if _sayi(h.get("kapanis")) and h["kapanis"] > 0 and not h.get("olasi_sermaye_islemi")]
    e50 = [h for h in tum if _sayi(h.get("ema50")) and h["ema50"] > 0]
    s200 = [h for h in tum if _sayi(h.get("sma200")) and h["sma200"] > 0]
    zir = [h for h in tum if _sayi(h.get("h52_zirve")) and h["h52_zirve"] > 0]
    dip = [h for h in tum if _sayi(h.get("h52_dip")) and h["h52_dip"] > 0]
    rsi = [h["rsi"] for h in tum if _sayi(h.get("rsi"))]
    return {
        "hisse_sayisi": len(tum),
        "ema50_ustu_yuzde": _oran(sum(h["kapanis"] > h["ema50"] for h in e50), len(e50)),
        "sma200_ustu_yuzde": _oran(sum(h["kapanis"] > h["sma200"] for h in s200), len(s200)),
        "zirveye_yakin": sum(h["kapanis"] >= 0.97 * h["h52_zirve"] for h in zir),
        "dibe_yakin": sum(h["kapanis"] <= 1.03 * h["h52_dip"] for h in dip),
        "yukselen": sum(1 for h in tum if _sayi(h.get("gunluk_yuzde")) and h["gunluk_yuzde"] > 0),
        "dusen": sum(1 for h in tum if _sayi(h.get("gunluk_yuzde")) and h["gunluk_yuzde"] < 0),
        "rsi70_ustu_yuzde": _oran(sum(r > 70 for r in rsi), len(rsi)),
        "rsi30_alti_yuzde": _oran(sum(r < 30 for r in rsi), len(rsi)),
    }


def etiketle(g):
    e, s = g.get("ema50_ustu_yuzde"), g.get("sma200_ustu_yuzde")
    if e is None or s is None:
        return "⚪ veri yok", "Genişlik hesaplanamadı."
    if e >= 60 and s >= 50:
        return "🟢 güçlü katılım", "Yükseliş geniş tabana yayılmış; trend takibi daha güvenilir."
    if e <= 25 or s <= 25:
        not_ = ("Satış çok geniş tabana yayılmış (aşırı satım bölgesi); dönüşler buradan başlayabilir ama zamanlaması belirsiz."
                if e <= 15 else "Hisselerin çoğu ortalamalarının altında; yeni pozisyonlarda acele etmemek, kademeli ilerlemek daha temkinli.")
        return "🔴 zayıf katılım", not_
    return "🟡 karışık", "Piyasa ayrışıyor; hisse seçimi endeksten daha belirleyici."


def gecmis(veri="data", bugun=None, gun=GECMIS_GUN):
    """data/<tarih>.json dosyalarından son 'gun' iş gününün EMA50/SMA200 oranı (bugün hariç)."""
    try:
        adlar = sorted(a for a in os.listdir(veri) if len(a) == 15 and a[:4].isdigit() and a.endswith(".json"))
    except OSError:
        return []
    if bugun:
        adlar = [a for a in adlar if a[:10] < bugun]
    out = []
    for ad in adlar[-gun:]:
        try:
            with open(os.path.join(veri, ad), encoding="utf-8") as f:
                g = genislik(json.load(f).get("tum_hisseler"))
            out.append({"tarih": ad[:10], "ema50_ustu_yuzde": g["ema50_ustu_yuzde"], "sma200_ustu_yuzde": g["sma200_ustu_yuzde"]})
        except Exception:
            continue
    return out


def hesapla(tum, bugun, veri="data"):
    """latest.json 'rejim' alanı. Hata olursa {'hata': ...} döner; taramayı bozmaz."""
    try:
        g = genislik(tum)
        etiket, aciklama = etiketle(g)
        gg = gecmis(veri, bugun)
        seri = [x["ema50_ustu_yuzde"] for x in gg if x["ema50_ustu_yuzde"] is not None] + [g["ema50_ustu_yuzde"]]
        d5 = round(seri[-1] - seri[-6], 1) if len(seri) >= 6 and seri[-1] is not None else None
        egilim = None if d5 is None else ("iyileşiyor" if d5 >= 5 else ("bozuluyor" if d5 <= -5 else "yatay"))
        return dict(g, surum=SURUM, tarih=bugun, etiket=etiket, aciklama=aciklama,
                    ema50_degisim_5g=d5, egilim=egilim, gecmis=gg)
    except Exception as e:  # noqa: BLE001
        return {"hata": str(e)[:200], "surum": SURUM}
