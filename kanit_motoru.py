#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kanit_motoru.py  v1.5  (2026-12-28; v1.4: 2026-12-28; v1.3: 2026-12-25; v1.0-1.2: 2026-12-22, Alpay isteği "bana daha çok ipucu ver, alım satım kararıma yardımcı ol")

Soru: bültende görünen teknik durumlar BIST'te geçmişte gerçekten işe yaradı mı?
Yahoo'dan 5 yıllık günlük fiyatla (tüm hisseler) her durumun SONRAKİ getirisi ölçülür -> data/kanit.json

Yöntem (sonuçlar görülmeden sabitlendi; sonuca bakıp değiştirme):
  - Getiri, sinyalin ERTESİ günü kapanışından başlar (sinyal günü kapanışından alınabildiği varsayılmaz).
  - Fazla getiri = hisse - aynı gün aynı evrenin ortalaması (piyasa yönü ve TL enflasyonu ayıklanır).
  - Aynı hissede aynı durum 20 iş günü içinde bir kez sayılır.
  - Gözlemler aylık kümelenir; t değeri ay ortalamalarından hesaplanır (aynı ayın sinyalleri bağımsız değildir).
  - KARAR yalnız 20 günlük ufukla: güçlü = |t|>=3, orta = |t|>=2; ikisinde de >=24 ay, >=150 gözlem ve
    dönemin iki yarısında aynı işaret şart. Diğerleri "kanıt yok". (|t|>=3: 18 durum birden sınandığı için.)
v1.1 GÜÇ KIRILIMI (deneme): Bozkurt kuralına alternatif. 10 aday kural 2017-2023'te kıyaslandı, 20 günlük t'si en yüksek
  olan (t=2,2) seçildi; 2024-2026 sınavında +2,3 puan ama t=1,8 -> KESİN DEĞİL, "deneme" etiketi kalkmaz. Asıl hakem CANLI
  karnedir: yalnız CANLI_ILK tarihinden sonraki sinyaller. Kural ve tarih sonuca bakılarak DEĞİŞTİRİLMEZ; değişirse yeni
  adla ve yeni tarihle başlar. "Genişlik >= %60 iken daha iyi" bulgusu sonradan görüldü (sınanmamış).
v1.2 CANLI DEFTER (data/kural_karnesi.json): sinyal yalnız çıktığı gün eklenir, sonradan eklenmez/silinmez; 20 günlük sonucu
  dolunca dondurulur. Güven = P(gerçek avantaj > MALIYET), normal önsel: geçmiş sonucun YARISI (seçim yanlılığı payı).
  Belirsizlik 20/karekök(n) puan (10 yıllık ay-blok örneklemesi). 30 sinyal karar için YETMEZ: avantaj varken eksi çıkma %31,
  yokken +2 çıkma %31. Bu yüzden ELEME en erken 30, GÜVEN en erken 100 sonuçlanmış sinyalde. Eşikler değiştirilmez.
v1.3 data/model_izleme.json'daki son kontrol noktası (Chronos-2 sessiz izlemesi) kanit.json "model_izleme" alanına geçer;
  bülten yalnız karar haftasında tek kutu gösterir.
v1.5 DÜŞÜK FİYAT, NOMİNAL (dusuk_nominal; yalnız geçmiş sınaması): o günkü pay fiyatı likit evrenin en düşük %20'sinde.
  v1.4'teki dusuk_fiyat'ın yerine geçti: o sıra geriye düzeltilmiş fiyatla kuruluyordu, sonradan bedelsiz yapan (çoğu yükselmiş)
  hisse geçmişte ucuz görünüyordu (gelecek bilgisi). Son sonucu +0,71 puan, t=2,26 "orta ↑" idi; kanıt sayılmaz.
  Nominal fiyat Yahoo'nun bölünme kayıtlarından geri kurulur; her çalışmada taramanın o gün kaydettiği kapanışlarla denetlenir
  (nominal_uyum). Denetim geçmezse karar "veri yetersiz" olur. SINIR: denetim yalnız 21.09.2026 sonrasını görür; daha eski
  bölünmelerde Yahoo kaydı eksikse yanlılık kısmen sürer. Eşikler (%20 dilim, 20 gün, ertesi gün giriş, denetim oranları) sonuç
  görülmeden sabittir. Canlı karneye ve hisse başına "durum" listesine GİRMEZ; yalnız durumlar{} ve haftalık karne tablosunda çıkar.
  Kaynak fikir: Kaldırım 2017 (BIST 100, 2008-2015); arama özetine göre o çalışma düşük fiyat için bulgu elde edemedi (doğrulanmadı).
Sınırlar: bugün işlem gören hisselerle sınanır (borsadan çıkanlar yok -> sonuçlar biraz iyimser); işlem maliyeti yok.
Her durumda JSON yazar, exit(0). Portföy bilgisi KULLANMAZ. Yatırım tavsiyesi değildir.
"""
import bisect
import datetime as dt
import glob
import json
import math
import os
import sys
import time
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

SURUM = "1.5"
CIKTI = os.path.join("data", "kanit.json")
UFUKLAR = (5, 20, 60)
KARAR_UFKU = 20
MIN_AY, MIN_GOZLEM = 24, 150
LIKIT_TL = 20e6          # sınama evreni: 60 günlük ortanca işlem hacmi (bugünkü TL'ye göre değil, o günkü)
KOPUK = 0.22             # günlük |getiri| bundan büyükse bölünme/veri hatası sayılır (fiyat sınırı %10-20)
HAFTA = 52
CANLI_ILK = "2026-12-22"     # canlı karne başlangıcı; değiştirme
CANLI_KURAL = ("bozkurt", "guc_kirilimi")
IZLEME_GUN = 60
DEFTER = os.path.join("data", "kural_karnesi.json")
KONTROLLER = (30, 60, 100, 200)
NOMINAL_DUZELEN, NOMINAL_BOZULAN = 0.90, 0.01     # nominal fiyat denetimi; sonuç görülmeden sabitlendi (28.12.2026)
DURUM_DISI = {"dusuk_nominal"}   # yalnız karne; hisse başına durum listesine girmez
ONSEL = {"guc_kirilimi": (0.9, 1.0), "bozkurt": (-0.4, 1.0)}     # geçmiş ortalamanın yarısı (puan), standart sapma
SINYAL_SAPMA, MALIYET = 20.0, 0.5
GUVEN_ESIK, ELEME_ESIK, GUVEN_MIN, ELEME_MIN = 85, 40, 100, 30

DURUMLAR = {
    "asiri_satim_trend_ustu": "RSI 30 altı, 200 günlük ortalamanın üstünde",
    "asiri_satim_trend_alti": "RSI 30 altı, 200 günlük ortalamanın altında",
    "asiri_alim": "RSI 75 üstü",
    "zirve_kirilimi": "52 haftanın en yüksek kapanışı",
    "yeni_dip": "52 haftanın en düşük kapanışı",
    "altin_kesisim": "50 günlük ortalama 200 günlüğü yukarı kesti",
    "olum_kesisimi": "50 günlük ortalama 200 günlüğü aşağı kesti",
    "ort200_geri_alindi": "200 günlük ortalamanın üstüne çıktı",
    "ort200_kaybedildi": "200 günlük ortalamanın altına indi",
    "hacimli_yukselis": "Tek günde ≥%5 yükseliş, hacim ≥2 kat",
    "hacimli_dusus": "Tek günde ≥%5 düşüş, hacim ≥2 kat",
    "trendde_geri_cekilme": "Yükselen trendde 50 günlük ortalamaya geri çekilme",
    "sert_dusus_20g": "20 günde ≥%25 düşüş",
    "guclu_momentum": "6 aylık getiride en iyi %10",
    "zayif_momentum": "6 aylık getiride en kötü %10",
    "macd_al": "MACD sinyalini 0'ın üstünde yukarı kesti",
    # 7a/7b kuralının çekirdeği (tarama.py TAM_KURULUM; RSI/MACD uyumsuzluğu ve piyasa değeri süzgeci hariç)
    "bozkurt": "Emir Bozkurt kurulumu (aşırı satım + MACD dönüşü + hacim ≥2 kat)",
    "guc_kirilimi": "Güç kırılımı (52 hafta zirvesi + 6 ayda ilk %30 + 50G>200G + son 3 günde +%5'lik gün yok)",
    "dusuk_nominal": "O günkü pay fiyatı likit evrenin en düşük %20'lik diliminde (yalnız geçmiş sınaması)",
}


# ---------- veri ----------
def yarim_gun(simdi=None):
    """Kapanış mumu oluşmadıysa (15:10 UTC öncesi) bugünün tarihi; gün içi yarım mum sınamaya girmez."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc)
    return simdi.date().isoformat() if (simdi.hour, simdi.minute) < (15, 10) else None


def yahoo(sembol, aralik="5y", deneme=3, bolunme=None):
    """{gun: (c,h,l,v)}; bolunme sözlüğü verilirse {gun: oran} olarak bölünme/bedelsiz kayıtlarını da doldurur."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{sembol}?range={aralik}&interval=1d&events=split"
    for i in range(deneme):
        try:
            r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(r, timeout=25) as f:
                j = json.load(f)["chart"]["result"][0]
            q = j["indicators"]["quote"][0]
            tarih = lambda t: dt.datetime.fromtimestamp(t + 10800, dt.timezone.utc).date().isoformat()  # noqa: E731
            gun = [tarih(t) for t in j["timestamp"]]
            if bolunme is not None:
                bolunme.update({tarih(b["date"]): b["numerator"] / b["denominator"]
                                for b in ((j.get("events") or {}).get("splits") or {}).values() if b.get("numerator") and b.get("denominator")})
            return {g: (c, h, l, v) for g, c, h, l, v in zip(gun, q["close"], q["high"], q["low"], q["volume"])
                    if c and g != yarim_gun()}
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (i + 1))
    return None


def matrisler(seriler):
    """{kod: {gun: (c,h,l,v)}} -> gunler, kodlar, C,H,L,V (gun x hisse; eksik = nan)."""
    kodlar = sorted(seriler)
    say = {}
    for s in seriler.values():
        for g in s:
            say[g] = say.get(g, 0) + 1
    # hisselerin en az %20'sinde veri olan günler (tatil/hatalı damga ayıklanır)
    esik = 0.2 * max(say.values())
    gunler = sorted(g for g, n in say.items() if n >= esik)
    yer = {g: i for i, g in enumerate(gunler)}
    M = np.full((4, len(gunler), len(kodlar)), np.nan)
    for j, k in enumerate(kodlar):
        for g, d in seriler[k].items():
            if g in yer:
                M[:, yer[g], j] = [np.nan if x is None else x for x in d]
    return gunler, kodlar, M[0], M[1], M[2], M[3]


# ---------- göstergeler ----------
def kay(X, n):
    Y = np.full_like(X, np.nan)
    if n < len(X):
        Y[n:] = X[:-n]
    return Y


def pencere(X, n, f):
    """Son n günün f istatistiği (pencerede eksik varsa nan)."""
    Y = np.full_like(X, np.nan)
    if len(X) >= n:
        Y[n - 1:] = f(np.lib.stride_tricks.sliding_window_view(X, n, axis=0), axis=-1)
    return Y


def ussel(X, a):
    Y, son = np.full_like(X, np.nan), np.full(X.shape[1], np.nan)
    for i in range(len(X)):
        x = X[i]
        son = np.where(np.isnan(son), x, np.where(np.isnan(x), son, a * x + (1 - a) * son))
        Y[i] = np.where(np.isnan(x), np.nan, son)
    return Y


def getiri(C):
    G = C / kay(C, 1) - 1
    G[np.abs(G) > KOPUK] = np.nan
    return G


def duzelt(C, G):
    """Bölünme/veri kopuklarını ayıklanmış fiyat: getirilerden geriye doğru kurulur, son değer gerçek kapanış.
    Düzeltilmemiş bölünme sahte "yeni dip / ortalama kaybı" üretmesin diye göstergeler bununla hesaplanır."""
    S = np.cumsum(np.nan_to_num(np.log1p(G)), axis=0)
    son = np.array([C[~np.isnan(C[:, j]), j][-1] if (~np.isnan(C[:, j])).any() else np.nan for j in range(C.shape[1])])
    return np.where(np.isnan(C), np.nan, son * np.exp(S - S[-1]))


def nominal(C, gunler, kodlar, bolunme):
    """Geriye düzeltilmiş kapanıştan o günkü pay fiyatı: her bölünmeden ÖNCEKİ günler oranla çarpılır.
    Yahoo o bölünmeyi fiyata işlememişse (kapanışta kopuk duruyorsa) fiyat zaten nominaldir, çarpılmaz."""
    N = C.copy()
    for j, k in enumerate(kodlar):
        for g, oran in (bolunme.get(k) or {}).items():
            i = bisect.bisect_left(gunler, g)
            once, sonra = C[:i, j][~np.isnan(C[:i, j])], C[i:, j][~np.isnan(C[i:, j])]
            if len(once) and len(sonra):
                r = sonra[0] / once[-1]
                if abs(r - 1) > KOPUK and abs(np.log(r * oran)) < abs(np.log(r)):
                    continue
            N[:i, j] *= oran
    return N


def nominal_uyum(N, C, gunler, kodlar, gunluk):
    """Kurulan nominal fiyat, taramanın o gün kaydettiği kapanışla (gunluk = {gun: {kod: kapanis}}) tutuyor mu? (±%2)
    gereken: düzeltilmiş fiyatın tutmadığı kayıtlar; duzelen: bunlardan nominalin tutturduğu; bozulan: nominalin bozduğu."""
    yer, sut = {g: i for i, g in enumerate(gunler)}, {k: j for j, k in enumerate(kodlar)}
    top = gereken = duzelen = bozulan = 0
    kotu = set()
    for g, fiyat in gunluk.items():
        for k, f in fiyat.items():
            if g not in yer or k not in sut or not f or np.isnan(C[yer[g], sut[k]]):
                continue
            c, n = (bool(abs(X[yer[g], sut[k]] / f - 1) <= 0.02) for X in (C, N))
            top, gereken, duzelen, bozulan = top + 1, gereken + (not c), duzelen + (n and not c), bozulan + (c and not n)
            if not n:
                kotu.add(k)
    return {"kayit": top, "gereken": gereken, "duzelen": duzelen, "bozulan": bozulan, "tutmayan": sorted(kotu)[:20],
            "gecti": bool(gereken and duzelen >= NOMINAL_DUZELEN * gereken and bozulan <= NOMINAL_BOZULAN * top)}


def rsi(G, n=14):
    yuk, dus = ussel(np.where(np.isnan(G), np.nan, np.maximum(G, 0)), 1 / n), ussel(np.where(np.isnan(G), np.nan, np.maximum(-G, 0)), 1 / n)
    return 100 * yuk / (yuk + dus)


def yuzdelik_sira(X, evren):
    """Her gün evren içindeki sıra (0-1)."""
    Y = np.full_like(X, np.nan)
    for i in range(len(X)):
        m = evren[i] & ~np.isnan(X[i])
        if m.sum() >= 30:
            Y[i, m] = np.argsort(np.argsort(X[i, m])) / (m.sum() - 1)
    return Y


def durumlar(C, V, G, evren, N=None):
    """N: o günkü pay fiyatı (nominal); yalnız dusuk_nominal kullanır, verilmezse C."""
    s50, s200 = pencere(C, 50, np.mean), pencere(C, 200, np.mean)
    r = rsi(G)
    zir, dip = pencere(C, 250, np.max), pencere(C, 250, np.min)
    hac = V / kay(pencere(V, 20, np.mean), 1)
    hat = ussel(C, 2 / 13) - ussel(C, 2 / 27)
    sin = ussel(hat, 2 / 10)
    m6 = yuzdelik_sira(C / kay(C, 126) - 1, evren)
    fs = yuzdelik_sira(C if N is None else N, evren)      # günlük fiyat sırası (0 = en ucuz)
    b20, sd20 = pencere(C, 20, np.mean), pencere(C, 20, np.std)
    hac10 = V / kay(pencere(V, 10, np.mean), 1)
    son3 = pencere(np.nan_to_num(G), 3, np.max)
    kes = lambda a, b: (a > b) & (kay(a, 1) <= kay(b, 1))  # noqa: E731
    with np.errstate(invalid="ignore"):
        return {
            "asiri_satim_trend_ustu": (r < 30) & (C > s200),
            "asiri_satim_trend_alti": (r < 30) & (C < s200),
            "asiri_alim": r > 75,
            "zirve_kirilimi": C >= zir,
            "yeni_dip": C <= dip,
            "altin_kesisim": kes(s50, s200),
            "olum_kesisimi": kes(s200, s50),
            "ort200_geri_alindi": kes(C, s200),
            "ort200_kaybedildi": kes(s200, C),
            "hacimli_yukselis": (G >= 0.05) & (hac >= 2),
            "hacimli_dusus": (G <= -0.05) & (hac >= 2),
            "trendde_geri_cekilme": (s50 > s200) & (np.abs(C / s50 - 1) <= 0.02) & (kay(C, 10) / kay(s50, 10) > 1.05),
            "sert_dusus_20g": C / kay(C, 20) - 1 <= -0.25,
            "guclu_momentum": m6 >= 0.9,
            "zayif_momentum": m6 <= 0.1,
            "macd_al": kes(hat, sin) & (hat > 0),
            "bozkurt": ((C <= b20 - 2 * sd20) | (r < 30)) & (hat > sin) & (hac10 >= 2),
            "dusuk_nominal": fs <= 0.2,
            "guc_kirilimi": (C >= zir) & (m6 >= 0.7) & (s50 > s200) & ~(son3 >= 0.05),
        }, {"rsi": r, "s50": s50, "s200": s200, "m6": m6}


# ---------- sınama ----------
def ileri(G, n):
    """Ertesi gün kapanışından başlayan n günlük bileşik getiri; pencerede veri kopuğu varsa nan."""
    L = np.log1p(G)
    T = pencere(L, n, np.sum)              # T[i] = i-n+1..i toplamı
    Y = np.full_like(G, np.nan)
    if len(G) > n + 1:
        Y[:-(n + 1)] = T[n + 1:]           # i+2..i+1+n
    return np.expm1(Y)


def seyrelt(M, ara=20):
    """Aynı hissede 'ara' iş günü içinde yinelenen sinyali at."""
    Y, son = np.zeros_like(M), np.full(M.shape[1], -10 ** 6)
    for i in range(len(M)):
        yeni = M[i] & (i - son >= ara)
        Y[i], son = yeni, np.where(yeni, i, son)
    return Y


def olc(sinyal, F, FZ, ay):
    """Sinyal matrisi + mutlak/fazla getiri -> özet (aylık kümeli t)."""
    m = sinyal & ~np.isnan(FZ)
    n = int(m.sum())
    if n < 30:
        return {"gozlem": n}
    x, a = FZ[m], np.broadcast_to(ay[:, None], m.shape)[m]
    aylar = np.unique(a)
    ort = np.array([x[a == k].mean() for k in aylar])
    t = float(ort.mean() / (ort.std(ddof=1) / np.sqrt(len(ort)))) if len(ort) > 2 and ort.std(ddof=1) > 0 else 0.0
    y = len(ort) // 2
    return {"gozlem": n, "ay": len(aylar), "ort_fazla": round(100 * float(ort.mean()), 2),
            "ortanca_fazla": round(100 * float(np.median(x)), 2), "gecti_yuzde": round(100 * float((x > 0).mean()), 1),
            "arti_yuzde": round(100 * float((F[m] > 0).mean()), 1), "t": round(t, 2),
            "yari1": round(100 * float(ort[:y].mean()), 2), "yari2": round(100 * float(ort[y:].mean()), 2)}


def karar(o):
    if o.get("gozlem", 0) < MIN_GOZLEM or o.get("ay", 0) < MIN_AY:
        return "az veri"
    if abs(o["t"]) < 2 or o["yari1"] * o["yari2"] <= 0:
        return "kanıt yok"
    return ("güçlü" if abs(o["t"]) >= 3 else "orta") + (" ↑" if o["ort_fazla"] > 0 else " ↓")


# ---------- olası aralık ve gürültü ----------
def oynaklik(G):
    return np.sqrt(ussel(G ** 2, 0.06))


def aralik_carpanlari(G, vol, C, L, evren, n=20):
    """Oynaklığa bölünmüş n günlük getirinin %10/%50/%90'ı ve en derin düşüşün ortancası + örneklem dışı kapsama."""
    F = np.log1p(ileri(G, n))
    Z = np.where(evren & (vol > 0), F / (vol * np.sqrt(n)), np.nan)
    # en derin düşüş: ertesi günden itibaren n günün en düşüğü / sinyal kapanışı
    enalt = np.full_like(C, np.nan)
    if len(C) > n:
        enalt[:-n] = pencere(L, n, np.min)[n:]
    D = np.where(evren & (vol > 0) & ~np.isnan(F), np.log(enalt / C) / (vol * np.sqrt(n)), np.nan)
    y = len(Z) // 2
    q = np.nanpercentile(Z[:y], [10, 90])
    z2 = Z[y:][~np.isnan(Z[y:])]
    q3 = np.nanpercentile(Z, [10, 50, 90])
    return {"alt": float(q3[0]), "orta": float(q3[1]), "ust": float(q3[2]), "gurultu": float(np.nanmedian(D)),
            "kapsama_disi_yuzde": round(100 * float(((z2 >= q[0]) & (z2 <= q[1])).mean()), 1)}


# ---------- canlı izleme ----------
def izle(M, G, A, s50, evren, gunler, kodlar):
    """Son IZLEME_GUN iş gününün sinyalleri: ertesi gün kapanışından bugüne getiri ve evrene göre fark (puan)."""
    LG, son, out = np.nan_to_num(np.log1p(G)), len(gunler) - 1, []
    ev = np.nan_to_num(np.nanmean(np.where(evren, np.expm1(LG), np.nan), axis=1))
    for i, j in zip(*np.where(seyrelt(M & evren))):
        if i < son - IZLEME_GUN:
            continue
        gun = int(son - i - 1)
        r = float(np.expm1(LG[i + 2:, j].sum())) if gun > 0 else None
        out.append({"kod": kodlar[j], "sinyal": gunler[i], "gun": max(gun, 0),
                    "getiri": None if r is None else round(100 * r, 1),
                    "fazla": None if r is None else round(100 * (r - float(np.prod(1 + ev[i + 2:]) - 1)), 1),
                    "ort50_alti": bool(son > 0 and A[son, j] < s50[son, j] and A[son - 1, j] < s50[son - 1, j])})
    return sorted(out, key=lambda x: x["sinyal"], reverse=True)


def karne(liste):
    x = [s["fazla"] for s in liste if s["fazla"] is not None]
    return {"sinyal": len(x), "ort_fazla": round(sum(x) / len(x), 1) if x else None, "gecen": sum(v > 0 for v in x)}


def guven(kural, fazlalar):
    """P(gerçek avantaj > maliyet), yüzde — önsel + canlı ortalama (normal-normal)."""
    m0, s0 = ONSEL[kural]
    n = len(fazlalar)
    w0, w1 = 1 / s0 ** 2, n / SINYAL_SAPMA ** 2
    ort = (w0 * m0 + w1 * (sum(fazlalar) / n if n else 0)) / (w0 + w1)
    return round(50 * math.erfc((MALIYET - ort) * math.sqrt((w0 + w1) / 2)))


def hukum(n, g):
    if n >= GUVEN_MIN and g >= GUVEN_ESIK:
        return "güvenilir"
    if n >= ELEME_MIN and g <= ELEME_ESIK:
        return "elendi"
    return "karar için erken"


def defter_isle(defter, M, F, FE, gunler, kodlar):
    """Defteri günceller: son işlenen günden sonraki sinyalleri ekler, 20 günü dolanı dondurur, kontrol noktasını yazar."""
    yer, sut, son = {g: i for i, g in enumerate(gunler)}, {k: j for j, k in enumerate(kodlar)}, defter.get("son_gun") or ""
    piyasa = np.nanmean(FE, axis=1)
    for kural, S in M.items():
        d = defter.setdefault("kurallar", {}).setdefault(kural, {"sinyaller": [], "kontroller": []})
        for i, j in zip(*np.where(S)):
            if gunler[i] >= CANLI_ILK and gunler[i] > son:
                d["sinyaller"].append({"kod": kodlar[j], "sinyal": gunler[i], "fazla20": None})
        for s in d["sinyaller"]:
            i, j = yer.get(s["sinyal"]), sut.get(s["kod"])
            if s["fazla20"] is None and not s.get("veri_yok") and i is not None and len(gunler) > i + KARAR_UFKU + 1:
                x = float(F[i, j] - piyasa[i]) if j is not None else float("nan")
                if x == x:
                    s["fazla20"] = round(100 * x, 2)
                elif len(gunler) > i + KARAR_UFKU + 11:       # 10 gün daha beklendi: işlem durdu/borsadan çıktı
                    s["veri_yok"] = True
        x = [s["fazla20"] for s in d["sinyaller"] if s["fazla20"] is not None]
        g = guven(kural, x)
        d["ozet"] = {"toplam": len(d["sinyaller"]), "sonuclanan": len(x), "veri_yok": sum(bool(s.get("veri_yok")) for s in d["sinyaller"]),
                     "ort_fazla": round(sum(x) / len(x), 1) if x else None, "gecen": sum(v > 0 for v in x),
                     "guven": g, "hukum": hukum(len(x), g),
                     "sonraki_kontrol": next((k for k in KONTROLLER if k > len(x)), None)}
        gecilen = [k for k in KONTROLLER if k <= len(x) and k not in {y["esik"] for y in d["kontroller"]}]
        if gecilen:
            d["kontroller"].append(dict(d["ozet"], esik=gecilen[-1], tarih=gunler[-1]))
    defter["son_gun"] = max(son, gunler[-1])
    return defter


# ---------- ana ----------
def hesapla(seriler, defter=None, bolunme=None, gunluk=None):
    gunler, kodlar, C, H, L, V = matrisler(seriler)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        G = getiri(C)
        evren = kay(pencere(C * V, 60, np.median), 1) >= LIKIT_TL
        A = duzelt(C, G)
        L = L * A / C
        N = nominal(C, gunler, kodlar, bolunme or {})
        uyum = nominal_uyum(N, C, gunler, kodlar, gunluk or {})
        D, g = durumlar(A, V, G, evren, N)
        ay = np.array([int(x[:4]) * 12 + int(x[5:7]) for x in gunler])
        tablo = {k: {"ad": DURUMLAR[k]} for k in D}
        taban = {}
        for n in UFUKLAR:
            F = ileri(G, n)
            FE = np.where(evren, F, np.nan)
            FZ = FE - np.nanmean(FE, axis=1, keepdims=True)
            taban[str(n)] = {"gecti_yuzde": round(100 * float((FZ[~np.isnan(FZ)] > 0).mean()), 1),
                             "arti_yuzde": round(100 * float((FE[~np.isnan(FE)] > 0).mean()), 1)}
            for k, M in D.items():
                tablo[k][str(n)] = olc(seyrelt(M & evren), FE, FZ, ay)
        for k in tablo:
            tablo[k]["karar"] = karar(tablo[k][str(KARAR_UFKU)])
        # aynı geçmişten SEÇİLDİĞİ için kendi 5 yıllık sonucu iyimserdir: "güçlü" etiketi alamaz
        tablo["guc_kirilimi"]["karar"] = tablo["guc_kirilimi"]["karar"].replace("güçlü", "orta")
        if not uyum["gecti"]:
            tablo["dusuk_nominal"]["karar"] = "veri yetersiz"
        vol = oynaklik(G)
        F20 = ileri(G, KARAR_UFKU)
        defter = defter_isle(defter if defter is not None else {}, {k: seyrelt(D[k] & evren) for k in CANLI_KURAL},
                             F20, np.where(evren, F20, np.nan), gunler, kodlar)
        car = aralik_carpanlari(G, vol, A, L, evren)
        z1 = np.where(evren, np.log1p(G) / kay(vol, 1), np.nan)
        q1 = np.nanpercentile(z1, [10, 90])
        izleme = {k: izle(D[k], G, A, g["s50"], evren, gunler, kodlar) for k in CANLI_KURAL}
        ust = evren[-1] & ~np.isnan(g["s50"][-1])
        genislik = round(100 * float((A[-1] > g["s50"][-1])[ust].mean()), 1) if ust.any() else None
        # haftalık getiriler (5 iş günlük, sondan geriye) — portföy bağımlılığı görev oturumunda hesaplanır
        LG = np.log1p(G)
        hisseler = {}
        son = len(gunler) - 1
        kok = np.sqrt(20)
        for j, kod in enumerate(kodlar):
            if np.isnan(C[son, j]) or np.isnan(vol[son, j]):
                continue
            v = vol[son, j] * kok
            haf = [LG[son - 5 * i - 4: son - 5 * i + 1, j] for i in range(HAFTA) if son - 5 * i - 4 >= 0]
            hisseler[kod] = {
                "kapanis": round(float(C[son, j]), 2), "likit": bool(evren[son, j]),
                "durum": [k for k in D if k not in DURUM_DISI and D[k][son, j]],
                "aralik20": [round(100 * float(np.expm1(car[q] * v)), 1) for q in ("alt", "orta", "ust")],
                "aralik1": [round(100 * float(np.expm1(q * vol[son, j])), 1) for q in q1],
                "gurultu20": round(100 * float(np.expm1(car["gurultu"] * v)), 1),
                "guc6ay": None if np.isnan(g["m6"][son, j]) else int(round(100 * g["m6"][son, j])),
                "haftalik": [None if np.isnan(h).all() else int(round(1e3 * float(np.nansum(h)))) for h in haf],
            }
    return {"surum": SURUM, "tarih": gunler[-1], "ilk_gun": gunler[0], "hisse_sayisi": len(hisseler),
            "sinama_evreni_bugun": int(evren[-1].sum()), "aralik_carpan": {k: round(v, 3) for k, v in car.items()},
            "genislik50_yuzde": genislik, "canli_ilk": CANLI_ILK,
            "izleme": {k: {"liste": v, "son60": karne(v)} for k, v in izleme.items()},
            "canli": {k: dict(v["ozet"], kontroller=v["kontroller"]) for k, v in defter["kurallar"].items()},
            "nominal_uyum": uyum, "taban": taban, "durumlar": tablo, "hisseler": hisseler,
            "not": "Fazla getiri = aynı gün likit BIST ortalamasına göre puan. Geçmiş geleceği garanti etmez; "
                   "borsadan çıkan hisseler ve işlem maliyeti yok. Yatırım tavsiyesi değildir."}


def model_kontrolu(yol=os.path.join("data", "model_izleme.json")):
    """Sessiz model izlemesinin son kontrol noktası (yoksa None)."""
    try:
        with open(yol, encoding="utf-8") as f:
            return (json.load(f).get("kontroller") or [None])[-1]
    except Exception:  # noqa: BLE001 — dosya henüz yoksa ya da bozuksa bülteni etkilemez
        return None


def gunluk_kapanis(klasor="data", ara=10):
    """Taramanın o gün kaydettiği kapanışlar (her 10 dosyadan biri yeter: bölünme o günden sonraysa düzeltme sınanmış olur)."""
    out = {}
    for yol in sorted(glob.glob(os.path.join(klasor, "20??-??-??.json")))[::ara]:
        try:
            with open(yol, encoding="utf-8") as f:
                d = json.load(f)
            out[d["tarih"]] = {h["kod"]: h.get("kapanis") for h in d["tum_hisseler"]}
        except Exception:  # noqa: BLE001 — tek bozuk dosya denetimi durdurmaz
            continue
    return out


def main():
    sonuc = {"surum": SURUM, "hata": None}
    try:
        with open(os.path.join("data", "latest.json"), encoding="utf-8") as f:
            kodlar = sorted({h["kod"] for h in json.load(f)["tum_hisseler"] if h.get("kod")})
        with ThreadPoolExecutor(6) as p:
            bolunme = {k: {} for k in kodlar}
            seriler = {k: s for k, s in zip(kodlar, p.map(lambda k: yahoo(k + ".IS", bolunme=bolunme[k]), kodlar)) if s}
        if len(seriler) < 0.6 * len(kodlar):
            raise RuntimeError(f"Yahoo yalnız {len(seriler)}/{len(kodlar)} hisse verdi")
        defter = {}
        if os.path.exists(DEFTER):                      # bozuksa hata ver: canlı kaydın üstüne ASLA boş defter yazma
            with open(DEFTER, encoding="utf-8") as f:
                defter = json.load(f)
        sonuc = dict(hesapla(seriler, defter, bolunme, gunluk_kapanis()), hata=None, model_izleme=model_kontrolu())
        with open(DEFTER + ".yeni", "w", encoding="utf-8") as f:
            json.dump(defter, f, ensure_ascii=False, indent=1)
        os.replace(DEFTER + ".yeni", DEFTER)
    except Exception as e:  # noqa: BLE001 — ana hattı bozma; önceki dosyayı koru, hatayı işaretle
        try:
            with open(CIKTI, encoding="utf-8") as f:
                sonuc = json.load(f)
        except Exception:  # noqa: BLE001
            pass
        sonuc["hata"] = f"{type(e).__name__}: {e}"[:200]
    sonuc["uretim_zamani_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    os.makedirs("data", exist_ok=True)
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, separators=(",", ":"))
    print("kanit:", sonuc.get("tarih"), sonuc.get("hisse_sayisi"), "hata:", sonuc["hata"])


if __name__ == "__main__":
    main()
    sys.exit(0)
