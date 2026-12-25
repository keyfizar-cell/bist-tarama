#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/model_izleme.py  v1.0  (2026-12-25, Alpay onayı "önerilerini yap")

Chronos-2 (Amazon, Apache-2.0) fiyat tahmin modelinin SESSİZ canlı izlemesi -> data/model_izleme.json
Bültene GİRMEZ; al/sat sinyali değildir. Portföy bilgisi KULLANMAZ.

Neden izleniyor: 25.12.2026 sınamasında (modelin görmediği 13 örtüşmesiz tarih) sıra korelasyonu +0,050 (t=2,7), en düşük
%20 evrenin 1,63 puan altında; ama önceden yazılan "en yüksek %20 ≥ +0,50 puan" şartı tutmadı (+0,38). Yani GEÇMEDİ, umut verdi.

Kurallar (ilk canlı sonuçtan ÖNCE yazıldı; sonuca bakıp değiştirme, değişirse yeni adla ve yeni tarihle başla):
  - Haftada bir, son kapanıştan sonra, BIST likit evreni (kanit_motoru.LIKIT_TL), son 400 günün log kapanışı.
  - Puan = 21. gün ortanca tahmini − 1. gün ortanca tahmini (20 iş günlük beklenen değişim, log).
  - Tahmin yalnız üretildiği gün eklenir; sonradan eklenmez, silinmez, düzeltilmez. Sonuç dolunca dondurulur.
  - Sonuç = ertesi gün kapanışından 20 iş günlük getiri. Ölçü: tarih başına sıra korelasyonu (IC), en düşük/yüksek %20'nin
    evrene göre fazla getirisi (puan). Haftalık tahminler örtüştüğü için t değeri Newey-West (gecikme 4) ile hesaplanır.
  - KARAR yalnız 26, 52 ve 78 sonuçlanmış haftada verilir:
      IC ≤ 0                                                            -> "bırak" (her kontrolde)
      ≥52 hafta, IC ≥ 0,03, t ≥ 2,5, iki yarıda IC > 0, alt %20 ≤ −0,5 -> "aday" (Alpay'a sorulur: "uzak dur" uyarısı olsun mu?)
      78 haftada hâlâ aday değilse                                      -> "bırak"
    Diğer her durumda "izleniyor". İşlem maliyeti dahil değildir.
Model ağırlığı iş akışında sabit sürüm ve sha256 ile iner. Hata olursa önceki kayıtlar korunur, "hata" yazılır, exit(0).
"""
import datetime as dt
import json
import os
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kanit_motoru as km  # noqa: E402

SURUM = "1.0"
CIKTI = os.path.join("data", "model_izleme.json")
MODEL = {"ad": "amazon/chronos-2", "revizyon": "95a9710e2596287d08352589f42634fa5abdf0a7",
         "sha256": "ddcda3c7508bf2528087723e98a20707cc04b7f370ae275a9fd88078ddba4f42"}
PENCERE, UFUK, EN_AZ_HISSE, MOMENTUM = 400, 20, 150, 126
KONTROLLER, ADAY_MIN = (26, 52, 78), 52
IC_ESIK, T_ESIK, ALT_ESIK, GECIKME = 0.03, 2.5, -0.5, 4


def sira(x):
    return np.argsort(np.argsort(x)).astype(float)


def ic(a, b):
    return float(np.corrcoef(sira(a), sira(b))[0, 1])


def hazirla(seriler):
    gunler, kodlar, C0, _, _, V = km.matrisler(seriler)
    G = km.getiri(C0)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        likit = km.pencere(C0 * V, 60, np.median) >= km.LIKIT_TL
    return {"gunler": gunler, "kodlar": kodlar, "C": km.duzelt(C0, G), "G": G, "V": V, "likit": likit}


def girdi(m, t):
    """t günü için (hisse sütunları, log kapanış matrisi hisse x 400). Eksik günü ya da veri kopuğu olan hisse girmez."""
    if t + 1 < PENCERE:
        raise RuntimeError(f"yalnız {t + 1} günlük geçmiş var ({PENCERE} gerekli)")
    a = slice(t + 1 - PENCERE, t + 1)
    tamam = m["likit"][t] & ~np.isnan(m["C"][a]).any(0) & ~np.isnan(m["G"][a]).any(0) & ~np.isnan(m["V"][a]).any(0)
    j = np.where(tamam)[0]
    return j, np.log(m["C"][a][:, j].T).astype(np.float32)


def tahmin_ekle(defter, m, tahminci, bugun):
    """Son kapanış için TEK kayıt ekler; o güne ait kayıt varsa dokunmaz. Eklediyse True."""
    t, gun = len(m["gunler"]) - 1, m["gunler"][-1]
    if (bugun - dt.date.fromisoformat(gun)).days > 5:
        raise RuntimeError(f"son fiyat günü eski: {gun}")
    if any(k["tarih"] >= gun for k in defter["kayitlar"]):
        return False
    j, X = girdi(m, t)
    if len(j) < EN_AZ_HISSE:
        raise RuntimeError(f"yalnız {len(j)} hisse uygun ({EN_AZ_HISSE} gerekli)")
    s = np.asarray(tahminci(X), float)
    if s.shape != (len(j),) or not np.isfinite(s).all():
        raise RuntimeError("model çıktısı bozuk")
    defter["kayitlar"].append({"tarih": gun, "n": len(j), "puan": {m["kodlar"][i]: round(float(x), 5) for i, x in zip(j, s)},
                               "sonuc": None})
    return True


def sonuclandir(defter, m):
    """20 iş günü dolan kayıtları ölçer ve dondurur."""
    yer, sut, F = {g: i for i, g in enumerate(m["gunler"])}, {k: i for i, k in enumerate(m["kodlar"])}, km.ileri(m["G"], UFUK)
    for k in defter["kayitlar"]:
        i = yer.get(k["tarih"])
        if k["sonuc"] is not None or i is None or len(m["gunler"]) <= i + UFUK + 1:
            continue
        kod = [x for x in k["puan"] if x in sut]
        s, f = np.array([k["puan"][x] for x in kod]), np.array([F[i, sut[x]] for x in kod])
        mom = np.array([m["C"][i, sut[x]] / m["C"][i - MOMENTUM, sut[x]] if i >= MOMENTUM else np.nan for x in kod])
        v = ~np.isnan(f)
        if v.sum() < 0.6 * k["n"]:
            if len(m["gunler"]) > i + UFUK + 11:          # 10 gün daha beklendi
                k["sonuc"] = {"veri_yok": True}
            continue
        s, f, mom = s[v], f[v], mom[v]
        z = 100 * (f - f.mean())
        k["sonuc"] = {"n": int(v.sum()), "ic": round(ic(s, f), 4), "ust20": round(float(z[s >= np.quantile(s, .8)].mean()), 2),
                      "alt20": round(float(z[s <= np.quantile(s, .2)].mean()), 2),
                      "momentum_ic": None if np.isnan(mom).any() else round(ic(mom, f), 4)}


def nw_t(x, gecikme=GECIKME):
    """Ortalamanın Newey-West t değeri (örtüşen haftalar bağımsız sayılmaz)."""
    x = np.asarray(x, float)
    n = len(x)
    if n <= gecikme + 1:
        return None
    e = x - x.mean()
    s = (e @ e) / n + 2 * sum((1 - g / (gecikme + 1)) * (e[g:] @ e[:-g]) / n for g in range(1, gecikme + 1))
    return round(float(x.mean() / (s / n) ** .5), 2) if s > 0 else None


def olc(sonuclar):
    if not sonuclar:
        return {"sonuclanan": 0}
    x = np.array([s["ic"] for s in sonuclar])
    y = len(x) // 2
    mom = [s["momentum_ic"] for s in sonuclar if s.get("momentum_ic") is not None]
    return {"sonuclanan": len(x), "ic": round(float(x.mean()), 4), "t": nw_t(x),
            "yarilar": [round(float(x[:y].mean()), 4), round(float(x[y:].mean()), 4)] if y else None,
            "ust20": round(float(np.mean([s["ust20"] for s in sonuclar])), 2),
            "alt20": round(float(np.mean([s["alt20"] for s in sonuclar])), 2),
            "momentum_ic": round(float(np.mean(mom)), 4) if mom else None}


def hukum(o):
    n = o["sonuclanan"]
    if n < KONTROLLER[0]:
        return "izleniyor"
    if o["ic"] <= 0:
        return "bırak"
    if (n >= ADAY_MIN and o["ic"] >= IC_ESIK and (o["t"] or 0) >= T_ESIK and min(o["yarilar"]) > 0 and o["alt20"] <= ALT_ESIK):
        return "aday"
    return "bırak" if n >= KONTROLLER[-1] else "izleniyor"


def ozetle(defter, tarih):
    """Özet her hafta yenilenir; HÜKÜM yalnız kontrol noktasında, o ana kadarki ilk N sonuçla verilir."""
    s = [k["sonuc"] for k in defter["kayitlar"] if k["sonuc"] and not k["sonuc"].get("veri_yok")]
    for esik in KONTROLLER:
        if len(s) >= esik and esik not in {y["esik"] for y in defter["kontroller"]}:
            o = olc(s[:esik])
            defter["kontroller"].append(dict(o, esik=esik, tarih=tarih, hukum=hukum(o)))
    defter["ozet"] = dict(olc(s), toplam=len(defter["kayitlar"]),
                          hukum=defter["kontroller"][-1]["hukum"] if defter["kontroller"] else "izleniyor",
                          sonraki_kontrol=next((e for e in KONTROLLER if e > len(s)), None))


def chronos(X):
    """Gerçek model (yalnız iş akışında; testler sahte tahminci verir)."""
    import torch
    from chronos import Chronos2Pipeline
    torch.manual_seed(1)
    p, out = Chronos2Pipeline.from_pretrained(os.environ["MODEL_DIZINI"], device_map="cpu"), []
    for i in range(0, len(X), 64):
        q, _ = p.predict_quantiles([torch.tensor(a) for a in X[i:i + 64]], prediction_length=UFUK + 1, quantile_levels=[.5])
        for z in q:
            z = np.asarray(z).reshape(-1)
            out.append(z[UFUK] - z[0])
    return np.array(out)


def calistir(defter, seriler, tahminci, bugun):
    m = hazirla(seriler)
    eklendi = tahmin_ekle(defter, m, tahminci, bugun)
    sonuclandir(defter, m)
    ozetle(defter, m["gunler"][-1])
    defter["tarih"] = m["gunler"][-1]
    return eklendi


def main():
    bos = {"kayitlar": [], "kontroller": [], "ozet": {}}
    defter = bos
    if os.path.exists(CIKTI):                         # bozuksa burada durur: canlı kaydın üstüne ASLA boş defter yazma
        with open(CIKTI, encoding="utf-8") as f:
            defter = json.load(f)
    yedek, eklendi = json.dumps(defter), False
    try:
        with open(os.path.join("data", "latest.json"), encoding="utf-8") as f:
            kodlar = sorted({h["kod"] for h in json.load(f)["tum_hisseler"] if h.get("kod")})
        with ThreadPoolExecutor(6) as p:
            seriler = {k: s for k, s in zip(kodlar, p.map(lambda k: km.yahoo(k + ".IS", "2y"), kodlar)) if s}
        if len(seriler) < 0.6 * len(kodlar):
            raise RuntimeError(f"Yahoo yalnız {len(seriler)}/{len(kodlar)} hisse verdi")
        eklendi = calistir(defter, seriler, chronos, dt.datetime.now(dt.timezone.utc).date())
        defter["hata"] = None
    except Exception as e:  # noqa: BLE001
        defter = json.loads(yedek)
        defter["hata"] = f"{type(e).__name__}: {e}"[:200]
    defter.update(surum=SURUM, model=MODEL, uretim_zamani_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    with open(CIKTI + ".yeni", "w", encoding="utf-8") as f:
        json.dump(defter, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(CIKTI + ".yeni", CIKTI)
    print("model izleme:", defter.get("tarih"), "yeni tahmin:", eklendi, "özet:", defter.get("ozet"), "hata:", defter["hata"])


if __name__ == "__main__":
    main()
    sys.exit(0)
