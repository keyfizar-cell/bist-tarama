#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
agirlik_testi.py — 5 faktör ağırlıklarının geriye dönük testi (öneri 2026-H51-2, Alpay onayı 19.12.2026).

Neden: model sepet karnesi 0/6 (ort. −2,4 puan) ama 6 sepetin 5'i aynı 5 hisse → bağımsız gözlem ~1.
Karneye bakıp ağırlık değiştirmek aşırı uyum olur. Bu betik daha geniş bir test yapar:
  - Girdi: git geçmişindeki her günün data/faktor_skor.json "tum" faktör puanları (gün başına son sürüm) +
    o günün ve H işlem günü sonrasının data/<tarih>.json kapanışları (tarama.py).
  - (1) Sıra IC: her faktör ve her ağırlık setinin toplam skoru ile H günlük ileri getiri arasındaki Spearman
    korelasyonu (ana liste). Ortalama, isabet (IC>0 gün oranı) ve örtüşmeyen günlerle t değeri.
  - (2) Sepet testi: her gün her ağırlık setiyle faktor_skor.py kuralı (ilk 5, sektör başına ≤2) → H günlük getiri −
    ana liste eşit ağırlıklı ortalaması (fazla getiri). Farklı sepet sayısı da yazılır (etkin gözlem).
  - Karar kuralı (aşırı uyuma karşı): ≥ 60 test günü (~12 hafta) VE örtüşmeyen dönemlerin ≥ %70'inde mevcut
    ağırlığı yenen VE ortalama IC farkı t ≥ 2 olan set varsa "değişiklik önerilir"; yoksa "mevcut ağırlık kalır".
    Betik ağırlığı kendisi DEĞİŞTİRMEZ; öneri bültene/Alpay'a gider.
Sınırlar: adil değer 🔴 elemesi geçmişte bilinmediği için uygulanmaz; sektör bilgisi yalnız geçmiş listelerde
görünen hisseler için vardır (bilinmeyen = kendi sektörü); işlem maliyeti yok. Ağ kullanmaz.
Kullanım: python araclar/agirlik_testi.py [--ufuk 5] [--json data/agirlik_testi.json]
Her durumda JSON yazar (hata alanıyla) ve exit(0).
"""
import argparse
import datetime as dt
import json
import math
import os
import statistics
import subprocess
import sys
import traceback

FAKTORLER = ("buyume", "nakit", "degerleme", "borc", "momentum")
SETLER = {
    "mevcut (40/20/20/10/10)": {"buyume": .40, "nakit": .20, "degerleme": .20, "borc": .10, "momentum": .10},
    "eşit (20×5)": {f: .20 for f in FAKTORLER},
    "değer ağırlıklı": {"buyume": .20, "nakit": .20, "degerleme": .40, "borc": .10, "momentum": .10},
    "momentum ağırlıklı": {"buyume": .30, "nakit": .15, "degerleme": .15, "borc": .10, "momentum": .30},
    "kalite (nakit+borç)": {"buyume": .25, "nakit": .30, "degerleme": .20, "borc": .25, "momentum": .0},
}
MEVCUT = "mevcut (40/20/20/10/10)"
SEPET_BOYUT, SEKTOR_SINIR = 5, 2
MIN_GUN, MIN_YENME, MIN_T = 60, 0.70, 2.0


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def anliklar_git(yol="data/faktor_skor.json"):
    """{tarih: faktor_skor json} — git geçmişinde her tarihin SON sürümü."""
    out = {}
    for satir in reversed(git("log", "--format=%H", "--", yol).split()):
        try:
            d = json.loads(git("show", "%s:%s" % (satir, yol)))
        except Exception:
            continue
        if d.get("tarih") and d.get("tum"):
            out[d["tarih"]] = d          # eski→yeni sırayla, aynı gün sonuncusu kalır
    return out


def fiyatlar(veri="data"):
    """{tarih: {kod: kapanış}} — tarama.py günlük dosyaları."""
    out = {}
    for ad in sorted(os.listdir(veri)):
        if len(ad) == 15 and ad[:4].isdigit() and ad.endswith(".json"):
            try:
                with open(os.path.join(veri, ad), encoding="utf-8") as f:
                    d = json.load(f)
                out[ad[:10]] = {h["kod"]: h["kapanis"] for h in d.get("tum_hisseler") or [] if h.get("kapanis")}
            except Exception:
                continue
    return out


def sektor_haritasi(anliklar):
    s = {}
    for d in anliklar.values():
        listeler = (d.get("ana_ilk20") or []) + (d.get("kucuk_ilk10") or []) + (d.get("en_cok_yukselen") or []) \
            + (d.get("en_cok_gerileyen") or []) + [x for v in (d.get("faktor_liderleri") or {}).values() for x in v]
        for x in listeler:
            if x.get("kod") and x.get("sektor"):
                s[x["kod"]] = x["sektor"]
    return s


def siralar(degerler):
    """Ortalama sıra (eşitlerde ortalama)."""
    idx = sorted(range(len(degerler)), key=lambda i: degerler[i])
    r = [0.0] * len(degerler)
    j = 0
    while j < len(idx):
        k = j
        while k + 1 < len(idx) and degerler[idx[k + 1]] == degerler[idx[j]]:
            k += 1
        for t in range(j, k + 1):
            r[idx[t]] = (j + k) / 2.0
        j = k + 1
    return r


def spearman(x, y):
    if len(x) < 10:
        return None
    rx, ry = siralar(x), siralar(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return sxy / (sx * sy) if sx and sy else None


def skor(v, agirlik):
    return sum(agirlik[f] * (v.get(f) or 0.0) for f in FAKTORLER)


def sepet(tum, agirlik, sektor, uygun):
    secim, say = [], {}
    for kod in sorted(uygun, key=lambda k: -skor(tum[k], agirlik)):
        s = sektor.get(kod, "?" + kod)
        if say.get(s, 0) >= SEKTOR_SINIR:
            continue
        secim.append(kod)
        say[s] = say.get(s, 0) + 1
        if len(secim) == SEPET_BOYUT:
            break
    return secim


def t_degeri(xs):
    if len(xs) < 3:
        return None
    sd = statistics.stdev(xs)
    return statistics.mean(xs) / (sd / math.sqrt(len(xs))) if sd else None


def test_et(anliklar, fiyat, ufuk=5, sektor=None):
    sektor = sektor if sektor is not None else sektor_haritasi(anliklar)
    gunler = sorted(fiyat)
    kayit = []
    for t in sorted(anliklar):
        if t not in fiyat:
            continue
        i = gunler.index(t)
        if i + ufuk >= len(gunler):
            continue
        p0, p1 = fiyat[t], fiyat[gunler[i + ufuk]]
        tum = anliklar[t]["tum"]
        uygun = [k for k, v in tum.items() if v.get("ana_liste") and p0.get(k) and p1.get(k)]
        if len(uygun) < 20:
            continue
        getiri = {k: (p1[k] / p0[k] - 1) * 100 for k in uygun}
        evren_ort = statistics.mean(getiri.values())
        g = [getiri[k] for k in uygun]
        ic = {f: spearman([tum[k].get(f) or 0.0 for k in uygun], g) for f in FAKTORLER}
        ic_set, fazla, sepetler = {}, {}, {}
        for ad, a in SETLER.items():
            ic_set[ad] = spearman([skor(tum[k], a) for k in uygun], g)
            s = sepet(tum, a, sektor, uygun)
            sepetler[ad] = s
            fazla[ad] = statistics.mean(getiri[k] for k in s) - evren_ort if s else None
        kayit.append({"tarih": t, "cikis": gunler[i + ufuk], "n": len(uygun), "evren_ort": round(evren_ort, 2),
                      "ic_faktor": ic, "ic_set": ic_set, "fazla_getiri": fazla, "sepetler": sepetler})
    return ozetle(kayit, ufuk)


def ozetle(kayit, ufuk):
    ortusmeyen = kayit[::ufuk]
    def ort(xs):
        xs = [x for x in xs if x is not None]
        return round(statistics.mean(xs), 3) if xs else None
    faktor = {f: {"ort_ic": ort(k["ic_faktor"][f] for k in kayit),
                  "isabet": round(sum(1 for k in kayit if (k["ic_faktor"][f] or 0) > 0) / len(kayit), 2) if kayit else None,
                  "t_ortusmeyen": (lambda t: round(t, 2) if t is not None else None)(
                      t_degeri([k["ic_faktor"][f] for k in ortusmeyen if k["ic_faktor"][f] is not None]))}
              for f in FAKTORLER}
    setler = {}
    for ad in SETLER:
        fg = [k["fazla_getiri"][ad] for k in kayit if k["fazla_getiri"][ad] is not None]
        dif = [k["ic_set"][ad] - k["ic_set"][MEVCUT] for k in ortusmeyen
               if k["ic_set"][ad] is not None and k["ic_set"][MEVCUT] is not None]
        yenme = [1 if (k["fazla_getiri"][ad] or 0) > (k["fazla_getiri"][MEVCUT] or 0) else 0 for k in ortusmeyen]
        setler[ad] = {"ort_ic": ort(k["ic_set"][ad] for k in kayit),
                      "sepet_ort_fazla_getiri_puan": ort(fg),
                      "sepet_evreni_gecme_orani": round(sum(1 for x in fg if x > 0) / len(fg), 2) if fg else None,
                      "farkli_sepet_sayisi": len({tuple(sorted(k["sepetler"][ad])) for k in kayit}),
                      "mevcudu_yenme_orani_ortusmeyen": (round(sum(yenme) / len(yenme), 2) if yenme else None)
                      if ad != MEVCUT else None,
                      "ic_farki_t_ortusmeyen": (lambda t: round(t, 2) if t is not None else None)(t_degeri(dif))}
    aday = [ad for ad, s in setler.items() if ad != MEVCUT and len(kayit) >= MIN_GUN
            and (s["mevcudu_yenme_orani_ortusmeyen"] or 0) >= MIN_YENME and (s["ic_farki_t_ortusmeyen"] or 0) >= MIN_T]
    if len(kayit) < MIN_GUN:
        karar = "veri yetersiz: %d test günü var, karar için en az %d gerekir; mevcut ağırlık kalır" % (len(kayit), MIN_GUN)
    elif aday:
        karar = "değişiklik önerilir (Alpay onayıyla): " + ", ".join(aday)
    else:
        karar = "mevcut ağırlık kalır: hiçbir set kararlı biçimde daha iyi değil"
    return {"ufuk_islem_gunu": ufuk, "test_gunu": len(kayit), "ortusmeyen_donem": len(ortusmeyen),
            "ilk": kayit[0]["tarih"] if kayit else None, "son": kayit[-1]["tarih"] if kayit else None,
            "faktor_ic": faktor, "setler": setler, "karar": karar,
            "karar_kurali": "≥%d gün, örtüşmeyen dönemlerin ≥%%%d'inde mevcudu yenme ve IC farkı t≥%.0f" % (MIN_GUN, MIN_YENME * 100, MIN_T)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ufuk", type=int, nargs="+", default=[5, 10])
    ap.add_argument("--json", default="data/agirlik_testi.json")
    a = ap.parse_args()
    cikti = {"tarih": dt.date.today().isoformat(), "hata": None, "setler": SETLER,
             "not": "Geriye dönük test; geçmiş getiri geleceği garanti etmez. Ağırlık otomatik değişmez."}
    try:
        an, fy = anliklar_git(), fiyatlar()
        sek = sektor_haritasi(an)
        cikti["sonuc"] = {str(u): test_et(an, fy, u, sek) for u in a.ufuk}
        cikti["anlik_gun"] = len(an)
    except Exception:
        traceback.print_exc()
        cikti["hata"] = traceback.format_exc().strip().splitlines()[-1][:300]
    os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
    with open(a.json, "w", encoding="utf-8") as f:
        json.dump(cikti, f, ensure_ascii=False, indent=1)
    for u, s in (cikti.get("sonuc") or {}).items():
        print("ufuk %s gün · %d test günü · %s" % (u, s["test_gunu"], s["karar"]))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    sys.exit(0)
