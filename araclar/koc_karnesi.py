#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
koc_karnesi.py  v1.1  (2026-12-19, Koç v2 — Alpay onayı "Koçun kendi karnesi")

Koçun öne çıkardığı hisselerin sonradan ne yaptığını ölçer; koç kendi isabetini bununla söyler.
  - Girdi: git geçmişindeki her günün data/adil_deger.json'u (gün başına son sürüm): one_cikanlar[] (K4, koçun
    her akşam öne çıkardığı ≤3 hisse) ve adaylar[] (⭐ inceleme adayları) + data/<tarih>.json kapanışları.
  - Gözlem = bir kodun listeye GİRDİĞİ gün (önceki gün listede değilse). Aynı hissenin her gün yeniden
    sayılması bağımsız gözlem değildir; bu yüzden yalnız giriş günleri sayılır.
  - Ölçü: H işlem günü (20 ve 60) sonraki getiri − aynı dönemde BIST evreninin eşit ağırlıklı ortalama getirisi
    (fazla getiri, puan). İsabet = fazla getirisi pozitif olan gözlem oranı.
  - Koçun e-postadaki K3.5 önerileri burada ölçülmez (kişisel veri; profil belgesinde "9.1 KOÇ ÖNERİ KARNESİ").
v1.1 (25.12.2026, öneri 2026-H52-3): (1) aynı hisse 20 iş günü içinde listeye yeniden girerse YENİ gözlem sayılmaz (v1.0'da 7
  "gözlem" yalnız 3 hisseydi); (2) "siralama": her gün değerlenen tüm hisselerde adil değer potansiyeli ile sonraki 20 günlük
  getirinin sıra ilişkisi (IC), yanında momentum; (3) "golge": aynı ⭐ adaylardan yalnız 5 faktör momentumu ≥ 50 olanların
  potansiyele göre ilk 3'ü — bültendeki seçimi DEĞİŞTİRMEZ, yan yana ölçülür. Kural 25.12.2026'da sabitlendi; hüküm yalnız
  bu tarihten sonra listeye girenlerle ("canli") ve en az KARAR_GOZLEM gözlemle verilir.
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
from agirlik_testi import git, spearman  # noqa: E402

SURUM = "1.1"
UFUKLAR = (20, 60)
SON_SATIR = 12
TEKRAR_GUN = 20
GOLGE_MOMENTUM = 50
CANLI_ILK, KARAR_GOZLEM = "2026-12-25", 20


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
                  "adaylar": [a if isinstance(a, str) else a.get("kod") for a in d.get("adaylar") or []],
                  "potansiyel": {x["kod"]: x["potansiyel_yuzde"] for x in d.get("hisseler") or []
                                 if x.get("adil_baz") and x.get("potansiyel_yuzde") is not None
                                 and "düşük likidite" not in (x.get("evren") or "")}}
    return out


def momentum_git(yol="data/faktor_skor.json"):
    """{tarih: {kod: momentum puanı}}"""
    out = {}
    for h in reversed(git("log", "--format=%H", "--", yol).split()):
        try:
            d = json.loads(git("show", "%s:%s" % (h, yol)))
            out[d["tarih"][:10]] = {k: v["momentum"] for k, v in d["tum"].items() if v.get("momentum") is not None}
        except Exception:
            continue
    return out


def golge_ekle(anlik, mom):
    for t, a in anlik.items():
        m, p = mom.get(t) or {}, a.get("potansiyel") or {}
        a["golge"] = sorted((k for k in a["adaylar"] if (m.get(k) or 0) >= GOLGE_MOMENTUM and k in p), key=lambda k: -p[k])[:3]


def tekil(gir, gunler):
    """Aynı kodun son SAYILAN girişinden TEKRAR_GUN iş günü geçmeden gelen girişlerini atar."""
    son, out = {}, []
    for t, k in gir:
        if k in son and sum(son[k] < g <= t for g in gunler) < TEKRAR_GUN:
            continue
        son[k] = t
        out.append((t, k))
    return out


def siralama(anlik, mom, fy, ufuk=20):
    """Günlük sıra ilişkisi: potansiyel ve momentum → sonraki 'ufuk' günün getirisi (değerlenen tüm hisseler)."""
    gunler, ic = sorted(fy), {"potansiyel": [], "momentum": []}
    for t in sorted(anlik):
        if t not in fy:
            continue
        p, m = anlik[t].get("potansiyel") or {}, mom.get(t) or {}
        g = {k: r[0] for k in p if (r := getiri(fy, gunler, t, k, ufuk))}
        if len(g) < 40:
            continue
        for ad, v in (("potansiyel", p), ("momentum", m)):
            ks = [k for k in g if v.get(k) is not None]
            x = spearman([v[k] for k in ks], [g[k] for k in ks])
            if x is not None:
                ic[ad].append(x)
    n = len(ic["potansiyel"])
    out = {"ufuk": ufuk, "gun": n, "bagimsiz_donem": round(n / ufuk, 1),
           "ic": {a: round(statistics.mean(v), 3) if v else None for a, v in ic.items()}}
    o = out["ic"]["potansiyel"]
    if o is not None:
        yon = "ters çalıştı (ucuz görünenler geride kaldı)" if o <= -0.05 else ("işe yaradı" if o >= 0.05 else "ayırt edici olmadı")
        out["hukum"] = "Ucuzluk sıralaması bu dönemde %s: ilişki %+.2f; momentum %s. %s bağımsız dönem var%s." % (
            yon, o, "%+.2f" % out["ic"]["momentum"] if out["ic"]["momentum"] is not None else "veri yok",
            ("%.1f" % (n / ufuk)).replace(".", ","), ", hüküm için erken" if n / ufuk < 6 else "")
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
    for alan in ("one_cikanlar", "adaylar", "golge"):
        gir = tekil(girisler(anlik, alan), gunler)
        blok = {"giris_sayisi": len(gir)}
        for u in UFUKLAR:
            gz = []
            for t, k in gir:
                r = getiri(fy, gunler, t, k, u)
                if r:
                    gz.append({"tarih": t, "kod": k, "getiri_yuzde": round(r[0], 2), "fazla_puan": round(r[0] - r[1], 2)})
            blok[str(u)] = ozet(gz)
            if u == 20:
                blok["canli"] = ozet([x for x in gz if x["tarih"] >= CANLI_ILK])
        son = []
        for t, k in gir[-SON_SATIR:]:
            s = {"tarih": t, "kod": k}
            for u in UFUKLAR:
                r = getiri(fy, gunler, t, k, u)
                s["fazla_%d" % u] = round(r[0] - r[1], 2) if r else None
            son.append(s)
        blok["son_girisler"] = son
        sonuc[alan] = blok
    a, b = sonuc["one_cikanlar"]["canli"], sonuc["golge"]["canli"]
    if min(a["gozlem"], b["gozlem"]) >= KARAR_GOZLEM:
        fark = round(b["ort_fazla_puan"] - a["ort_fazla_puan"], 1)
        sonuc["golge_hukum"] = {"fark_puan": fark, "oneri": "gölge seçime geçmeyi Alpay'a öner" if fark >= 2 else "seçim aynı kalsın"}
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
        mom, fy = momentum_git(), fiyatlar()
        golge_ekle(an, mom)
        cikti.update(karne(an, fy))
        cikti["siralama"] = siralama(an, mom, fy)
    except Exception:
        traceback.print_exc()
        cikti["hata"] = traceback.format_exc().strip().splitlines()[-1][:300]
    os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    for alan in ("one_cikanlar", "adaylar", "golge"):
        b = cikti.get(alan) or {}
        print(alan, "giriş", b.get("giris_sayisi"), "| 20g", b.get("20"), "| 60g", b.get("60"))
    print(cikti.get("siralama"), cikti.get("golge_hukum"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    sys.exit(0)
