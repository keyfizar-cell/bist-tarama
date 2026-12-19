#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
koc_karnesi.py  v1.0  (2026-12-19, Koç v2 — Alpay onayı "Koçun kendi karnesi")

Koçun öne çıkardığı hisselerin sonradan ne yaptığını ölçer; koç kendi isabetini bununla söyler.
  - Girdi: git geçmişindeki her günün data/adil_deger.json'u (gün başına son sürüm): one_cikanlar[] (K4, koçun
    her akşam öne çıkardığı ≤3 hisse) ve adaylar[] (⭐ inceleme adayları) + data/<tarih>.json kapanışları.
  - Gözlem = bir kodun listeye GİRDİĞİ gün (önceki gün listede değilse). Aynı hissenin her gün yeniden
    sayılması bağımsız gözlem değildir; bu yüzden yalnız giriş günleri sayılır.
  - Ölçü: H işlem günü (20 ve 60) sonraki getiri − aynı dönemde BIST evreninin eşit ağırlıklı ortalama getirisi
    (fazla getiri, puan). İsabet = fazla getirisi pozitif olan gözlem oranı.
  - Koçun e-postadaki K3.5 önerileri burada ölçülmez (kişisel veri; profil belgesinde "9.1 KOÇ ÖNERİ KARNESİ").
Sınır: işlem maliyeti yok; sermaye işlemi düzeltmesi yok (|günlük| ≥ %15 olan hisse-gün o gözlemi dışarıda bırakır).
Kullanım: python araclar/koc_karnesi.py [--json data/koc_karnesi.json]. Her durumda JSON yazar, exit(0).
"""
import argparse
import datetime as dt
import json
import os
import statistics
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agirlik_testi import git  # noqa: E402

SURUM = "1.0"
UFUKLAR = (20, 60)
SON_SATIR = 12


def anliklar_git(yol="data/adil_deger.json"):
    """{tarih: {"one_cikanlar": [kod], "adaylar": [kod]}} — her tarihin son sürümü."""
    out = {}
    for h in reversed(git("log", "--format=%H", "--", yol).split()):
        try:
            d = json.loads(git("show", "%s:%s" % (h, yol)))
        except Exception:
            continue
        t = (d.get("uretim_zamani_utc") or "")[:10]
        if not t or d.get("hata"):
            continue
        out[t] = {"one_cikanlar": [x.get("kod") for x in d.get("one_cikanlar") or [] if x.get("kod")],
                  "adaylar": [a if isinstance(a, str) else a.get("kod") for a in d.get("adaylar") or []]}
    return out


def fiyatlar(veri="data"):
    """{tarih: {kod: (kapanış, günlük%)}}"""
    out = {}
    for ad in sorted(os.listdir(veri)):
        if len(ad) == 15 and ad[:4].isdigit() and ad.endswith(".json"):
            try:
                with open(os.path.join(veri, ad), encoding="utf-8") as f:
                    d = json.load(f)
                out[ad[:10]] = {h["kod"]: (h["kapanis"], h.get("gunluk_yuzde") or 0) for h in d.get("tum_hisseler") or []
                                if h.get("kapanis")}
            except Exception:
                continue
    return out


def girisler(anlik, alan):
    """[(tarih, kod)] — kodun listeye girdiği günler."""
    out, onceki = [], set()
    for t in sorted(anlik):
        simdi = set(k for k in anlik[t].get(alan) or [] if k)
        out += [(t, k) for k in sorted(simdi - onceki)]
        onceki = simdi
    return out


def getiri(fy, gunler, t0, kod, ufuk):
    """(hisse getirisi %, evren ort. getirisi %) ya da None (veri yok / süre dolmadı / sermaye işlemi şüphesi)."""
    if t0 not in fy:
        sonra = [g for g in gunler if g >= t0]
        if not sonra:
            return None
        t0 = sonra[0]
    i = gunler.index(t0)
    if i + ufuk >= len(gunler):
        return None
    t1 = gunler[i + ufuk]
    a, b = fy[t0], fy[t1]
    if kod not in a or kod not in b:
        return None
    if any(abs((fy[g].get(kod) or (0, 0))[1]) >= 15 for g in gunler[i + 1:i + ufuk + 1]):
        return None
    r = 100.0 * (b[kod][0] / a[kod][0] - 1)
    ev = [100.0 * (b[k][0] / a[k][0] - 1) for k in a if k in b and a[k][0] > 0]
    return r, (statistics.mean(ev) if ev else 0.0)


def ozet(gozlemler):
    if not gozlemler:
        return {"gozlem": 0}
    fz = [g["fazla_puan"] for g in gozlemler]
    return {"gozlem": len(fz), "isabet_yuzde": round(100.0 * sum(x > 0 for x in fz) / len(fz), 1),
            "ort_fazla_puan": round(statistics.mean(fz), 2), "ortanca_fazla_puan": round(statistics.median(fz), 2),
            "ort_getiri_yuzde": round(statistics.mean(g["getiri_yuzde"] for g in gozlemler), 2)}


def karne(anlik, fy):
    gunler = sorted(fy)
    sonuc = {}
    for alan in ("one_cikanlar", "adaylar"):
        gir = girisler(anlik, alan)
        blok = {"giris_sayisi": len(gir)}
        for u in UFUKLAR:
            gz = []
            for t, k in gir:
                r = getiri(fy, gunler, t, k, u)
                if r:
                    gz.append({"tarih": t, "kod": k, "getiri_yuzde": round(r[0], 2), "fazla_puan": round(r[0] - r[1], 2)})
            blok[str(u)] = ozet(gz)
        son = []
        for t, k in gir[-SON_SATIR:]:
            s = {"tarih": t, "kod": k}
            for u in UFUKLAR:
                r = getiri(fy, gunler, t, k, u)
                s["fazla_%d" % u] = round(r[0] - r[1], 2) if r else None
            son.append(s)
        blok["son_girisler"] = son
        sonuc[alan] = blok
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="data/koc_karnesi.json")
    a = ap.parse_args()
    cikti = {"surum": SURUM, "tarih": dt.date.today().isoformat(), "hata": None, "ufuklar_is_gunu": list(UFUKLAR),
             "not": ("Gözlem = hissenin listeye girdiği gün. Fazla getiri = hisse − BIST evreni eşit ağırlıklı ortalama. "
                     "Geçmiş isabet geleceği garanti etmez; yatırım tavsiyesi değildir.")}
    try:
        an = anliklar_git()
        cikti["anlik_gun"] = len(an)
        cikti.update(karne(an, fiyatlar()))
    except Exception:
        traceback.print_exc()
        cikti["hata"] = traceback.format_exc().strip().splitlines()[-1][:300]
    os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    for alan in ("one_cikanlar", "adaylar"):
        b = cikti.get(alan) or {}
        print(alan, "giriş", b.get("giris_sayisi"), "| 20g", b.get("20"), "| 60g", b.get("60"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    sys.exit(0)
