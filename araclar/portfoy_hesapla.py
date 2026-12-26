#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/portfoy_hesapla.py  v1.4  (2026-12-25; v1.2: 2026-12-19; v1.1: 2026-12-08; v1.0: 2026-11-07)  — Aşama 2 (portföy)

"Alpay - Porfoy Takip" tablosunun xlsx dışa aktarımından portföy hesaplarını yapar.
GİZLİLİK: Bu repo herkese açıktır. Betik YALNIZ zamanlanmış görevin kendi oturumunda,
görevin Drive'dan indirdiği dosya üzerinde çalışır; sonucu yerel bir dosyaya (/tmp)
yazar. Portföy verisi ASLA repoya, data/ klasörüne veya Actions günlüğüne yazılmaz.

Kullanım (bülten görevinde):
  python3 portfoy_hesapla.py --xlsx /tmp/portfoy.xlsx --latest /tmp/bist.json \
      --bulten-girdi /tmp/bg.json --cikti /tmp/portfoy_hesap.json

Sayfa yapısı (07.11.2026 itibarıyla doğrulandı):
  Kar-Zarar : 2. satır başlık; A="İlk Alım" DOLU → açık pozisyon; C=Kod, D=Tür, E=Yatırılan TL
  DB - VEri : 3. satırdan itibaren A=Kod, B=Tür, C=Sektör, D=Maliyet TL, E=Güncel TL, F=K/Z TL,
              I=Kod, J=Pay, K=Ortalama, L=GüncelFiy (bayat olabilir), M=Değişim
  Veri      : işlem defteri; A=Tarih, B=Sahip, D=Durum, E=İşlem(Alış/Satış), F=Kod, G=Tür, H=Adet,
              I=Birim fiyat, J=Top. TL Maliyet (Satış satırında NEGATİF), O=TL K/Z (cari fiyatla;
              KAPALI lotta anlamsız), R=Sonuç (Açık/Kapalı)

Kurallar:
  - Kapalı lotların gerçekleşmiş kârı = −Σ J (yalnız Sonuç=Kapalı satırlar). O sütunu KULLANILMAZ.
  - Açık lotların anlık K/Z = Σ O (yalnız Sonuç=Açık ve İşlem=Alış satırları).
  - Aynı kodda hem kapalı hem açık lot varsa ikisi AYRI raporlanır (eski bülten kuralı bunları
    karıştırıp açık alışları da −ΣJ'ye katıyordu).
  - Mantık denetimi: kapalı lotlarda ortalama satış > ortalama alış ise realize kâr POZİTİF olmalı.
  v1.1: KOD_ESLEME (dosya kodu → tarama kodu; ALTIN.S1 → ALTIN) ile bugünkü kapanış bulunur;
        DashBoard "Aktif Portföy" toplamları (TL Maliyet / Aktif TL; kripto dahil) toplam.aktif_portfoy'a,
        DB - VEri'de olmayan pozisyonun (ör. AVAX) dosyadaki güncel değeri işlem defterinden (N) okunur.
  v1.2 (Koç v2, Alpay onayı 19.12.2026): davranis (davranış karnesi — işlem defterinden kazanan/kaybeden elde
        tutma süresi, gerçekleşen/kâğıt kâr-zarar oranları (Odean PGR/PLR yaklaşığı), aynı gün al-sat, işlem sıklığı),
        son_islemler (son 7 gün; karar günlüğü için), reel (--tufe verilirse Veri sayfasındaki açık lotlardan, her lot kendi
        alım tarihinden: reel getiri % ve enflasyona göre kazanç/kayıp TL; bülten 3. bölüm sütunu ve aylık karne).
  v1.3 (24.12.2026, Alpay teyidi): kripto ortalama maliyetleri TL'dir → pozisyona "ortalama_birimi": "TL" yazılır;
        DB - VEri'de olmayan pozisyonun (AVAX) dosyadaki K/Z'si de hesaplanır (kz_tl_dosya, kz_yuzde_dosya).
  v1.4 (25.12.2026, Alpay onayı "önerilerini yap"): deger_gunlugu — "Değer Günlüğü" sayfasına yazılacak TEK satır
        (--kripto verilirse). Açık lotlar adet x taze fiyat: BIST kapanışı --latest'ten, kripto --kripto'dan, fon ve yabancı
        hisse dosyadan. Net yatırılan = Σ J (alış − satış, birikimli); iki satırın farkı o aradaki para girişidir, böylece
        alım/satım getiri sayılmaz. Aynı gün yeniden çalışırsa aynı satırın üstüne yazılır. Taze fiyat yoksa satır verilmez.
"""
import argparse
import datetime as dt
import json
import sys

SURUM = "1.5"
KOD_ESLEME = {"ALTIN.S1": "ALTIN"}  # dosyadaki kod → tarama (latest.json) kodu
YENI_POZISYON_GUN = 7
GUNLUK_SAYFA, GUNLUK_ILK_SATIR = "Değer Günlüğü", 8   # A..I ham değer (kod yazar); J..N sayfadaki formüller


def sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def yuv(x, n=2):
    return round(x, n) if sayi(x) else None


def tarih(x):
    if isinstance(x, dt.datetime):
        return x.date()
    if isinstance(x, dt.date):
        return x
    return None


# ── sayfa okuyucular (openpyxl Workbook alır; testler sahte çalışma kitabıyla çağırır) ──
def acik_pozisyonlar(wb, bugun):
    ws = wb["Kar-Zarar"]
    out = []
    for r in ws.iter_rows(min_row=3, max_col=5, values_only=True):
        ilk, _gecen, kod, tur, yatirilan = (list(r) + [None] * 5)[:5]
        if not kod or tarih(ilk) is None:
            continue
        ilk_t = tarih(ilk)
        out.append({"kod": str(kod).strip(), "tur": tur, "ilk_alim": ilk_t.isoformat(),
                    "yeni_pozisyon": (bugun - ilk_t).days <= YENI_POZISYON_GUN,
                    "yatirilan_tl": yuv(yatirilan)})
    return out


def db_veri(wb):
    ws = wb["DB - VEri"]
    out = {}
    for r in ws.iter_rows(min_row=3, max_col=13, values_only=True):
        r = list(r) + [None] * 13
        kod = r[0]
        if not kod:
            continue
        kod = str(kod).strip()
        maliyet, guncel, kz = r[3], r[4], r[5]
        out[kod] = {"tur": r[1], "sektor": r[2], "maliyet_tl": yuv(maliyet), "guncel_tl_dosya": yuv(guncel),
                    "kz_tl_dosya": yuv(kz), "kz_yuzde_dosya": yuv(100.0 * kz / maliyet) if sayi(kz) and sayi(maliyet) and maliyet else None}
    for r in ws.iter_rows(min_row=3, max_col=13, values_only=True):
        r = list(r) + [None] * 13
        kod = r[8]
        if kod and str(kod).strip() in out:
            d = out[str(kod).strip()]
            d["pay_yuzde"] = yuv(100.0 * r[9], 2) if sayi(r[9]) else None
            d["ortalama"] = yuv(r[10], 6)
    return out


def defter(wb):
    ws = wb["Veri"]
    out = []
    for r in ws.iter_rows(min_row=2, max_col=18, values_only=True):
        r = list(r) + [None] * 18
        if not r[5]:
            continue
        out.append({"tarih": tarih(r[0]), "sahip": r[1], "islem": r[4], "kod": str(r[5]).strip(), "tur": r[6],
                    "adet": r[7], "birim": r[8], "j": r[9], "n": r[13], "o": r[14], "sonuc": r[17]})
    return out


# ── hesaplar (saf) ──
def kod_kar(satirlar, kod):
    s = [x for x in satirlar if x["kod"] == kod]
    if not s:
        return {"kod": kod, "etiket": "işlem yok"}
    kap = [x for x in s if x["sonuc"] == "Kapalı"]
    acik = [x for x in s if x["sonuc"] == "Açık" and x["islem"] == "Alış"]
    sonuc = {"kod": kod}
    if kap:
        alis = [x for x in kap if x["islem"] == "Alış"]
        satis = [x for x in kap if x["islem"] == "Satış"]
        realize = -sum(x["j"] for x in kap if sayi(x["j"]))
        alis_tl = sum(x["j"] for x in alis if sayi(x["j"]))
        def ort(liste):
            a = sum(x["adet"] for x in liste if sayi(x["adet"]))
            t = sum(abs(x["j"]) for x in liste if sayi(x["j"]))
            return t / a if a else None
        ort_alis, ort_satis = ort(alis), ort(satis)
        mantik = True
        if ort_alis and ort_satis:
            mantik = (ort_satis > ort_alis) == (realize > 0) or abs(realize) < 0.01
        sonuc["kapali"] = {"realize_tl": yuv(realize), "alis_tl": yuv(alis_tl),
                           "kar_yuzde": yuv(100.0 * realize / alis_tl) if alis_tl else None,
                           "ort_alis": yuv(ort_alis, 4), "ort_satis": yuv(ort_satis, 4),
                           "mantik_denetimi_gecti": mantik}
    if acik:
        maliyet = sum(x["j"] for x in acik if sayi(x["j"]))
        kz = sum(x["o"] for x in acik if sayi(x["o"]))
        sonuc["acik"] = {"maliyet_tl": yuv(maliyet), "anlik_kz_tl_dosya": yuv(kz),
                         "kz_yuzde_dosya": yuv(100.0 * kz / maliyet) if maliyet else None,
                         "adet": yuv(sum(x["adet"] for x in acik if sayi(x["adet"])), 4)}
    sonuc["etiket"] = "+".join(e for e, v in (("kapalı", kap), ("açık", acik)) if v) or "işlem yok"
    return sonuc


def aktif_portfoy(wb):
    """DashBoard "Aktif Portföy" bloğu: ilk "TL Maliyet" ve "Aktif TL" satırlarının Toplam sütunu."""
    if "DashBoard" not in wb.sheetnames:
        return None
    sonuc = {}
    basliklar = None
    for r in wb["DashBoard"].iter_rows(values_only=True):
        v = [x for x in r if x is not None]
        if not v:
            continue
        if "Toplam" in v and "Kripto" in v and basliklar is None:
            basliklar = [x for x in v]
            continue
        if basliklar and isinstance(v[0], str) and v[0].strip() in ("TL Maliyet", "Aktif TL", "Aktif $"):
            ad = {"TL Maliyet": "maliyet_tl", "Aktif TL": "aktif_tl", "Aktif $": "aktif_usd"}[v[0].strip()]
            if ad in sonuc:
                continue
            sayilar = [x for x in v[1:] if sayi(x)]
            if len(sayilar) == len(basliklar):
                sonuc[ad] = {str(b): yuv(x) for b, x in zip(basliklar, sayilar)}
        if len(sonuc) == 3:
            break
    if not sonuc:
        return None
    m, a = (sonuc.get("maliyet_tl") or {}).get("Toplam"), (sonuc.get("aktif_tl") or {}).get("Toplam")
    usd = (sonuc.pop("aktif_usd", None) or {}).get("Toplam")
    sonuc["usdtry"] = yuv(a / usd, 4) if sayi(a) and sayi(usd) and usd else None
    sonuc["kz_tl"] = yuv(a - m) if sayi(a) and sayi(m) else None
    sonuc["kz_yuzde"] = yuv(100.0 * (a - m) / m) if sayi(a) and sayi(m) and m else None
    return sonuc


def defterden_ortalama(satirlar, kod):
    acik = [x for x in satirlar if x["kod"] == kod and x["sonuc"] == "Açık" and x["islem"] == "Alış"]
    a = sum(x["adet"] for x in acik if sayi(x["adet"]))
    t = sum(x["j"] for x in acik if sayi(x["j"]))
    return (t / a if a else None), t


# ── v1.2: davranış karnesi, son işlemler, reel getiri ──
def _medyan(xs):
    xs = sorted(x for x in xs if sayi(x))
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def davranis(satirlar, pozisyonlar, bugun):
    """İşlem defterinden davranış ölçüleri (saf). Kişisel veri: yalnız /tmp çıktısına yazılır."""
    kapali_kodlar = sorted({x["kod"] for x in satirlar if x["sonuc"] == "Kapalı"})
    turlar = []
    for kod in kapali_kodlar:
        k = kod_kar(satirlar, kod).get("kapali") or {}
        kap = [x for x in satirlar if x["kod"] == kod and x["sonuc"] == "Kapalı" and x["tarih"]]
        alis = [x["tarih"] for x in kap if x["islem"] == "Alış"]
        satis = [x["tarih"] for x in kap if x["islem"] == "Satış"]
        if not alis or not satis or not sayi(k.get("kar_yuzde")):
            continue
        turlar.append({"kod": kod, "kar_yuzde": k["kar_yuzde"], "gun": (max(satis) - min(alis)).days})
    kaz = [t for t in turlar if t["kar_yuzde"] > 0]
    kay = [t for t in turlar if t["kar_yuzde"] <= 0]
    kagit = [p["bugun"]["maliyete_gore_kz_yuzde"] for p in pozisyonlar
             if p.get("bugun") and sayi(p["bugun"].get("maliyete_gore_kz_yuzde"))]
    kagit_kaz, kagit_kay = sum(x > 0 for x in kagit), sum(x <= 0 for x in kagit)
    pgr = len(kaz) / (len(kaz) + kagit_kaz) if (len(kaz) + kagit_kaz) else None
    plr = len(kay) / (len(kay) + kagit_kay) if (len(kay) + kagit_kay) else None
    ayni_gun = set()
    for x in satirlar:
        if x["islem"] == "Satış" and x["tarih"] and any(y["kod"] == x["kod"] and y["islem"] == "Alış" and y["tarih"] == x["tarih"] for y in satirlar):
            ayni_gun.add((x["kod"], x["tarih"]))
    tarihli = [x for x in satirlar if x["tarih"]]
    son30 = sum(1 for x in tarihli if 0 <= (bugun - x["tarih"]).days <= 30)
    son90 = sum(1 for x in tarihli if 0 <= (bugun - x["tarih"]).days <= 90)
    mk, mky = _medyan([t["gun"] for t in kaz]), _medyan([t["gun"] for t in kay])
    bulgular = []
    if mk is not None and mky is not None and mky > 1.5 * max(mk, 1):
        bulgular.append("Kaybedenler kazananlardan belirgin uzun tutulmuş (medyan %d gün / %d gün) — 'kaybedeni bekletme' eğilimi olabilir." % (mky, mk))
    if pgr is not None and plr is not None and pgr > plr + 0.15:
        bulgular.append("Kârı gerçekleştirme oranı zararı gerçekleştirme oranından yüksek (%.0f%% / %.0f%%) — disposition etkisi işareti (yaklaşık ölçü)." % (100 * pgr, 100 * plr))
    if ayni_gun:
        bulgular.append("%d kez aynı gün al-sat yapılmış — planlı mı, dürtüsel mi?" % len(ayni_gun))
    if son90 and son30 > 0.6 * son90:
        bulgular.append("Son 30 günün işlem sayısı son 90 günün %%%.0f'i — işlem temposu hızlanmış." % (100.0 * son30 / son90))
    return {"kapali_tur": len(turlar), "kazanan": len(kaz), "kaybeden": len(kay),
            "isabet_yuzde": yuv(100.0 * len(kaz) / len(turlar), 1) if turlar else None,
            "ort_kazanc_yuzde": yuv(sum(t["kar_yuzde"] for t in kaz) / len(kaz)) if kaz else None,
            "ort_kayip_yuzde": yuv(sum(t["kar_yuzde"] for t in kay) / len(kay)) if kay else None,
            "odul_risk": yuv(abs((sum(t["kar_yuzde"] for t in kaz) / len(kaz)) / (sum(t["kar_yuzde"] for t in kay) / len(kay))))
            if kaz and kay and sum(t["kar_yuzde"] for t in kay) else None,
            "medyan_gun_kazanan": mk, "medyan_gun_kaybeden": mky,
            "pgr_yuzde": yuv(100 * pgr, 1) if pgr is not None else None, "plr_yuzde": yuv(100 * plr, 1) if plr is not None else None,
            "kagit_kazanan": kagit_kaz, "kagit_kaybeden": kagit_kay,
            "ayni_gun_al_sat": len(ayni_gun), "islem_son30": son30, "islem_son90": son90,
            "en_iyi": sorted(turlar, key=lambda t: -t["kar_yuzde"])[:3], "en_kotu": sorted(turlar, key=lambda t: t["kar_yuzde"])[:3],
            "bulgular": bulgular,
            "not": "Yaklaşık ölçüler: kapalı tur = kodun kapalı lotlarının toplamı; PGR/PLR bugünkü açık pozisyonlarla kıyaslanır."}


def son_islemler(satirlar, bugun, gun=7):
    return [{"tarih": x["tarih"].isoformat(), "islem": x["islem"], "kod": x["kod"], "adet": x["adet"], "birim": yuv(x["birim"], 6)}
            for x in satirlar if x["tarih"] and 0 <= (bugun - x["tarih"]).days <= gun]


def _ay_ekle(y, m, k=1):
    m += k
    return y + (m - 1) // 12, (m - 1) % 12 + 1


def birikimli_tufe(tufe, bas, bitis, tahmin=True):
    """Birikimli TÜFE % (bas → bitis). tufe: {"YYYY-AA": aylık %}.
    Alım ayı kalan gün oranıyla, bitiş ayı geçen gün oranıyla sayılır. Açıklanmamış aylar (son veriden sonra)
    tahmin=True ise SON açıklanan aylık oranla doldurulur. Döner: (yüzde, son_açıklanan_ay, tahmini_ay_sayısı)."""
    import calendar
    if not tufe or bitis < bas:
        return None, None, 0
    son_ay = max(tufe)
    son_oran = tufe[son_ay]
    y, m = bas.year, bas.month
    carpan, tahmini = 1.0, 0
    while (y, m) <= (bitis.year, bitis.month):
        ay = "%04d-%02d" % (y, m)
        a = tufe.get(ay)
        if a is None:
            if ay < son_ay or not tahmin:
                if ay > son_ay:
                    break
                return None, None, 0
            a = son_oran
            tahmini += 1
        gunler = calendar.monthrange(y, m)[1]
        ilk = bas.day - 1 if (y, m) == (bas.year, bas.month) else 0
        son = bitis.day if (y, m) == (bitis.year, bitis.month) else gunler
        oran = max(0, son - ilk) / gunler
        carpan *= (1 + a / 100.0) ** oran
        y, m = _ay_ekle(y, m)
    return 100.0 * (carpan - 1), son_ay, tahmini


def reel(satirlar, pozisyonlar, tufe, bugun, mevduat_yillik=None):
    """Veri sayfasındaki AÇIK alış lotlarından, her lot kendi alım tarihinden: nominal getiri, aynı dönemin TÜFE'si,
    reel getiri % ve enflasyona göre kazanç/kayıp TL (= güncel − maliyet × (1 + TÜFE)).
    Güncel değer: bugünkü kapanış × adet (taramada varsa), yoksa dosyadaki 'Toplam Güncel' (N)."""
    fiyat = {}
    for p in pozisyonlar:
        b = p.get("bugun") or {}
        if sayi(b.get("kapanis")):
            fiyat[p["kod"]] = b["kapanis"]
    kodlar, tahmini_ay, dislanan = {}, 0, {}
    son_ay = None
    for x in satirlar:
        if x["sonuc"] != "Açık" or x["islem"] != "Alış" or not x["tarih"] or not sayi(x["j"]) or x["j"] <= 0:
            continue
        if x["kod"] in fiyat and sayi(x["adet"]):
            guncel = fiyat[x["kod"]] * x["adet"]
        elif sayi(x.get("n")):
            guncel = x["n"]
        else:
            dislanan[x["kod"]] = "güncel değer yok"
            continue
        t, sa, th = birikimli_tufe(tufe, x["tarih"], bugun)
        if t is None:
            dislanan[x["kod"]] = "TÜFE serisi %s alımını kapsamıyor" % x["tarih"].isoformat()
            continue
        son_ay = sa
        tahmini_ay = max(tahmini_ay, th)
        gun = (bugun - x["tarih"]).days
        mv = (1 + mevduat_yillik / 100.0) ** (gun / 365.0) if sayi(mevduat_yillik) else None
        k = kodlar.setdefault(x["kod"], {"kod": x["kod"], "tur": x["tur"], "ilk_alim": x["tarih"], "lot": 0,
                                         "maliyet": 0.0, "guncel": 0.0, "enf_maliyet": 0.0, "mevduat_deger": 0.0})
        k["ilk_alim"] = min(k["ilk_alim"], x["tarih"])
        k["lot"] += 1
        k["maliyet"] += x["j"]
        k["guncel"] += guncel
        k["enf_maliyet"] += x["j"] * (1 + t / 100.0)
        k["mevduat_deger"] += x["j"] * mv if mv else 0.0

    def satir(k):
        m, g, e = k["maliyet"], k["guncel"], k["enf_maliyet"]
        return {"kod": k["kod"], "tur": k["tur"], "ilk_alim": k["ilk_alim"].isoformat(), "lot": k["lot"],
                "gun": (bugun - k["ilk_alim"]).days, "maliyet_tl": yuv(m), "guncel_tl": yuv(g),
                "getiri_yuzde": yuv(100.0 * (g / m - 1)), "tufe_yuzde": yuv(100.0 * (e / m - 1)),
                "reel_yuzde": yuv(100.0 * (g / e - 1)), "reel_tl": yuv(g - e),
                "mevduat_yuzde": yuv(100.0 * (k["mevduat_deger"] / m - 1)) if sayi(mevduat_yillik) else None,
                "tufe_yendi": g > e}
    liste = sorted((satir(k) for k in kodlar.values()), key=lambda r: r["reel_yuzde"])
    ozet = None
    if kodlar:
        m = sum(k["maliyet"] for k in kodlar.values())
        g = sum(k["guncel"] for k in kodlar.values())
        e = sum(k["enf_maliyet"] for k in kodlar.values())
        mv = sum(k["mevduat_deger"] for k in kodlar.values())
        ozet = {"maliyet_tl": yuv(m), "guncel_tl": yuv(g), "enf_maliyet_tl": yuv(e),
                "getiri_yuzde": yuv(100.0 * (g / m - 1)), "tufe_yuzde": yuv(100.0 * (e / m - 1)),
                "reel_yuzde": yuv(100.0 * (g / e - 1)), "reel_tl": yuv(g - e),
                "mevduat_yuzde": yuv(100.0 * (mv / m - 1)) if sayi(mevduat_yillik) else None,
                "tufe_yenen": sum(r["tufe_yendi"] for r in liste), "pozisyon": len(liste)}
    return {"ozet": ozet, "pozisyonlar": liste, "kodlar": {r["kod"]: r for r in liste},
            "tufe_son_ay": son_ay, "tahmini_ay": tahmini_ay,
            "dislanan": {k: v for k, v in dislanan.items() if k not in kodlar},
            "not": ("Veri sayfasındaki açık alış lotları; her lot kendi alım tarihinden. TÜFE aylık (TCMB/TÜİK), alım ve bugünün ayı "
                    "gün oranıyla; açıklanmamış aylar son açıklanan aylık oranla tahmin edilir. Reel TL = güncel − maliyet×(1+TÜFE). "
                    "Mevduat brüt ve sabit oran varsayımıyla yaklaşıktır.")}


def deger_gunlugu(wb, satirlar, bugun, latest, kripto):
    """"Değer Günlüğü" sayfasının bugünkü satırı: {"aralik", "degerler"} ya da {"neden"} (satır yazılmaz)."""
    if GUNLUK_SAYFA not in wb.sheetnames:
        return {"neden": "sayfa yok"}
    if (latest or {}).get("tarih") != bugun.isoformat():
        return {"neden": "bugünün kapanış verisi yok (tatil ya da gecikme)"}
    bist = {h["kod"]: h.get("kapanis") for h in latest.get("tum_hisseler", [])}
    fiyatlar = (kripto or {}).get("fiyatlar") or {}
    toplam, maliyet = {"Hisse": 0.0, "Kripto": 0.0, "Diğer": 0.0}, 0.0
    for x in satirlar:
        if x["sonuc"] != "Açık" or x["islem"] != "Alış":
            continue
        fiyat = None
        if x["tur"] == "Kripto":
            k = fiyatlar.get(x["kod"]) or {}
            fiyat = k.get("tl")
            if not sayi(fiyat) or k.get("bayat"):
                return {"neden": "%s için taze kripto fiyatı yok" % x["kod"]}
        elif x["tur"] == "Hisse":
            fiyat = bist.get(KOD_ESLEME.get(x["kod"], x["kod"]))
        deger = x["adet"] * fiyat if sayi(fiyat) and sayi(x["adet"]) else x["n"]
        if not sayi(deger):
            return {"neden": "%s için değer okunamadı" % x["kod"]}
        toplam[x["tur"] if x["tur"] in toplam else "Diğer"] += deger
        maliyet += x["j"] if sayi(x["j"]) else 0
    ap = aktif_portfoy(wb) or {}
    kur = ap.get("usdtry")
    xu = ((latest.get("endeks") or {}).get("XU100") or {}).get("kapanis")
    if not sayi(xu) or not sum(toplam.values()):
        return {"neden": "BIST100 ya da portföy değeri yok"}
    satir, son = GUNLUK_ILK_SATIR, None
    for i, r in enumerate(wb[GUNLUK_SAYFA].iter_rows(min_row=GUNLUK_ILK_SATIR, max_col=1, values_only=True), GUNLUK_ILK_SATIR):
        t = tarih(r[0])
        if t is None:
            continue
        satir, son = (i if t == bugun else i + 1), t
    if son and son > bugun:
        return {"neden": "günlükte daha yeni bir satır var (%s)" % son}
    seri = (bugun - dt.date(1899, 12, 30)).days          # E-Tablo tarih sayısı: yerel tarih biçiminden etkilenmez
    return {"aralik": "'%s'!A%d:I%d" % (GUNLUK_SAYFA, satir, satir),
            "degerler": [[seri, yuv(sum(toplam.values())), yuv(maliyet),
                          yuv(sum(x["j"] for x in satirlar if sayi(x["j"]))), xu, yuv(kur, 4) if kur else "",
                          yuv(toplam["Hisse"]), yuv(toplam["Kripto"]), yuv(toplam["Diğer"])]]}


def hesapla(wb, bugun, latest=None, kodlar_7c=None, tufe=None, mevduat_yillik=None, kripto=None):
    acik = acik_pozisyonlar(wb, bugun)
    db = db_veri(wb)
    satirlar = defter(wb)
    fiyat = {h["kod"]: h for h in (latest or {}).get("tum_hisseler", [])} if latest else {}
    uyarilar = []
    pozisyonlar = []
    for p in acik:
        kod = p["kod"]
        d = dict(db.get(kod) or {})
        if not d:
            ort, maliyet = defterden_ortalama(satirlar, kod)
            guncel = sum(x["n"] for x in satirlar if x["kod"] == kod and x["sonuc"] == "Açık"
                         and x["islem"] == "Alış" and sayi(x.get("n")))
            d = {"ortalama": yuv(ort, 6), "maliyet_tl": yuv(maliyet), "pay_yuzde": None,
                 "guncel_tl_dosya": yuv(guncel) if guncel else None,
                 "kz_tl_dosya": yuv(guncel - maliyet) if guncel and maliyet else None,
                 "kz_yuzde_dosya": yuv(100.0 * (guncel / maliyet - 1)) if guncel and maliyet else None,
                 "kaynak": "işlem defteri (DB - VEri'de yok)"}
            uyarilar.append("%s: DB - VEri sayfasında yok; ortalama/maliyet işlem defterinden hesaplandı" % kod)
        if p["tur"] == "Kripto":
            d["ortalama_birimi"] = "TL"
            k = ((kripto or {}).get("fiyatlar") or {}).get(kod) or {}
            adet = sum(x["adet"] for x in satirlar if x["kod"] == kod and x["sonuc"] == "Açık" and x["islem"] == "Alış" and sayi(x["adet"]))
            if not (sayi(d.get("guncel_tl_dosya")) and d["guncel_tl_dosya"] > 0) and sayi(k.get("tl")) and not k.get("bayat") and adet:
                # öneri 2026-H48-2: tablo "Kripto hatası" verince değer 0 kalıyordu
                d["guncel_tl_dosya"] = yuv(adet * k["tl"])
                if sayi(d.get("maliyet_tl")) and d["maliyet_tl"]:
                    d["kz_tl_dosya"] = yuv(d["guncel_tl_dosya"] - d["maliyet_tl"])
                    d["kz_yuzde_dosya"] = yuv(100.0 * (d["guncel_tl_dosya"] / d["maliyet_tl"] - 1))
                d["fiyat_kaynagi"] = "kripto.json (tabloda fiyat hatası)"
                uyarilar.append("%s: tabloda fiyat yok; güncel değer kripto.json'dan hesaplandı" % kod)
        h = fiyat.get(KOD_ESLEME.get(kod, kod))
        bugunku = None
        d["tarama_kodu"] = KOD_ESLEME.get(kod, kod)
        if h and sayi(h.get("kapanis")) and sayi(d.get("ortalama")) and d["ortalama"]:
            bugunku = {"kapanis": h["kapanis"], "gunluk_yuzde": yuv(h.get("gunluk_yuzde")),
                       "maliyete_gore_kz_yuzde": yuv(100.0 * (h["kapanis"] / d["ortalama"] - 1))}
        pozisyonlar.append(dict(p, **d, bugun=bugunku))
    # öneri 2026-H46-1: ağırlık TÜM varlıklar üzerinden ("DB - VEri" payı listede olmayan pozisyonu saymaz)
    deger = {p["kod"]: p["guncel_tl_dosya"] if sayi(p.get("guncel_tl_dosya")) and p["guncel_tl_dosya"] > 0 else p.get("maliyet_tl")
             for p in pozisyonlar}
    toplam_deger = sum(v for v in deger.values() if sayi(v))
    for p in pozisyonlar:
        p["pay_yuzde_dosya"] = p.get("pay_yuzde")
        p["pay_yuzde"] = yuv(100.0 * deger[p["kod"]] / toplam_deger) if toplam_deger and sayi(deger[p["kod"]]) else None
    sayim = {}
    for p in acik:
        sayim[p["tur"] or "?"] = sayim.get(p["tur"] or "?", 0) + 1
    db_fazla = sorted(set(db) - {p["kod"] for p in acik})
    if db_fazla:
        uyarilar.append("DB - VEri'de olup Kar-Zarar'da açık görünmeyen: " + ", ".join(db_fazla))
    sonuc = {
        "surum": SURUM, "hesap_zamani_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "acik_pozisyon_sayisi": len(acik), "tur_sayilari": sayim,
        "pozisyonlar": pozisyonlar,
        "toplam": {"maliyet_tl": yuv(sum(d["maliyet_tl"] for d in db.values() if sayi(d.get("maliyet_tl")))),
                   "guncel_tl_dosya": yuv(sum(d["guncel_tl_dosya"] for d in db.values() if sayi(d.get("guncel_tl_dosya")))),
                   "aktif_portfoy": aktif_portfoy(wb)},
        "sahipler": sorted({x["sahip"] for x in satirlar if x["sahip"]}),
        "uyarilar": uyarilar,
    }
    try:
        sonuc["davranis"] = davranis(satirlar, pozisyonlar, bugun)
        sonuc["son_islemler"] = son_islemler(satirlar, bugun)
        if tufe:
            sonuc["reel"] = reel(satirlar, pozisyonlar, tufe, bugun, mevduat_yillik)
    except Exception as e:  # noqa: BLE001 — ek ölçüler ana hesabı bozmaz
        uyarilar.append("davranış/reel hesabı: %s" % str(e)[:120])
    if kripto:
        try:
            sonuc["deger_gunlugu"] = deger_gunlugu(wb, satirlar, bugun, latest, kripto)
        except Exception as e:  # noqa: BLE001 — günlük satırı ana hesabı bozmaz
            sonuc["deger_gunlugu"] = {"neden": str(e)[:120]}
    if kodlar_7c:
        sonuc["kar_7c"] = {k: kod_kar(satirlar, k) for k in kodlar_7c}
        hatali = [k for k, v in sonuc["kar_7c"].items() if v.get("kapali") and not v["kapali"]["mantik_denetimi_gecti"]]
        if hatali:
            uyarilar.append("Mantık denetimi başarısız (kapalı lot): " + ", ".join(hatali))
    return sonuc


def main(argv=None):
    ap = argparse.ArgumentParser(description="Portföy hesapları (yerel; repoya yazmaz)")
    ap.add_argument("--xlsx", required=True)
    ap.add_argument("--latest", help="data/latest.json (bugünkü kapanışlar)")
    ap.add_argument("--bulten-girdi", help="data/bulten_girdi.json (7c kodları buradan)")
    ap.add_argument("--kodlar", help="virgülle ayrılmış ek kodlar (7c için)")
    ap.add_argument("--bugun", help="YYYY-AA-GG (varsayılan: bugün)")
    ap.add_argument("--tufe", help='data/tufe.json ya da {"YYYY-AA": aylık %} (reel getiri)')
    ap.add_argument("--kripto", help='data/kripto.json ("Değer Günlüğü" satırı için)')
    ap.add_argument("--mevduat-yillik", type=float, help="brüt yıllık mevduat faizi %% (isteğe bağlı)")
    ap.add_argument("--cikti", required=True, help="yerel çıktı yolu (ör. /tmp/portfoy_hesap.json)")
    a = ap.parse_args(argv)
    if a.cikti.startswith("data/") or "/data/" in a.cikti:
        sys.exit("GİZLİLİK: çıktı data/ altına yazılamaz")
    import openpyxl
    wb = openpyxl.load_workbook(a.xlsx, data_only=True)
    bugun = dt.date.fromisoformat(a.bugun) if a.bugun else dt.date.today()
    latest = json.load(open(a.latest, encoding="utf-8")) if a.latest else None
    kodlar = []
    if a.bulten_girdi:
        bg = json.load(open(a.bulten_girdi, encoding="utf-8"))
        kodlar += [s["kod"] for s in (bg.get("sinyal_gecmisi") or {}).get("satirlar", [])]
    if a.kodlar:
        kodlar += [k.strip() for k in a.kodlar.split(",") if k.strip()]
    tufe = json.load(open(a.tufe, encoding="utf-8")) if a.tufe else None
    if isinstance(tufe, dict) and "aylik" in tufe:      # data/tufe.json biçimi
        tufe = tufe["aylik"]
    kripto = json.load(open(a.kripto, encoding="utf-8")) if a.kripto else None
    sonuc = hesapla(wb, bugun, latest, sorted(set(kodlar)) or None, tufe, a.mevduat_yillik, kripto)
    with open(a.cikti, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=1, default=str)
    print("YAZILDI:", a.cikti, "| açık pozisyon:", sonuc["acik_pozisyon_sayisi"], sonuc["tur_sayilari"],
          "| uyarı:", len(sonuc["uyarilar"]))


if __name__ == "__main__":
    main()
