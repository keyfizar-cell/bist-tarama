#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/sabah_hazirla.py  v1.0  (2026-12-08) — Sabah brifingi hazırlık betiği (kredi tasarrufu)

Amaç: Sabah brifinginin MEKANİK kısımlarını (portföy satırları, eşik işaretleri, portföy KAP süzmesi,
fon tabloları, BIST30 borçlanma bildirimleri, potansiyel hesabı) model yerine betik yapsın; model yalnız
kısa özeti okuyup haber araştırması + yorum yazsın. Çıktılar:
  /tmp/sabah_ozet.md        → modelin okuyacağı KISA özet (≈2–4 KB)
  /tmp/sabah_parcalar.html  → e-postaya aynen kopyalanacak hazır, KISA HTML tablolar
GİZLİLİK: Portföy verisi yalnız yerel /tmp'ye yazılır; repoya/data/'ya/Actions'a ASLA yazılmaz.
Güvenlik: her bölüm ayrı try/except; hata olsa da çıktı yazılır, exit(0).

Kullanım (görev oturumunda):
  python3 portfoy_hesapla.py --xlsx /tmp/p.xlsx --latest /tmp/latest.json --cikti /tmp/ph.json
  python3 sabah_hazirla.py --ph /tmp/ph.json --dir /tmp
  python3 sabah_hazirla.py --pot "AKBNK=93.7,VAKBN=48.7"      # potansiyel % + adil değer simgesi + 5F
"""
import argparse
import datetime as dt
import json
import os
import sys

SURUM = "1.3"
TATIL = {"2026-10-29", "2027-01-01", "2027-03-10", "2027-03-11", "2027-03-12", "2027-04-23",
         "2027-05-17", "2027-05-18", "2027-05-19", "2027-07-15", "2027-08-30", "2027-10-29"}
EUROBOND = ["DBH", "FPE", "GPA", "YBE", "FUB", "AKE", "IPV", "TPL"]
EUROBOND_AD = {"DBH": "Deniz Portföy Eurobond (Döviz)", "FPE": "Fiba Portföy Eurobond (Döviz)",
               "GPA": "Garanti Portföy Eurobond (Döviz)", "YBE": "Yapı Kredi Portföy Eurobond (Dolar)",
               "FUB": "QNB Portföy Eurobond (Döviz)", "AKE": "Ak Portföy Eurobond (ABD Doları)",
               "IPV": "İş Portföy Eurobond (Döviz)", "TPL": "TEB Portföy Eurobond (Döviz)",
               "TZV": "Ziraat Portföy Kısa Vadeli Borçlanma Araçları (TL)",
               "TSI": "İş Portföy Maksimum Hesap Kısa Vadeli Borçlanma Araçları (TL)"}
ERISIM = {"TZV": "yalnız Ziraat Bankası", "TSI": "yalnız İş Bankası (Maksimum Hesap)"}
BIST30 = set("AKBNK AEFES AKSEN ALARK ARCLK ASELS ASTOR BIMAS CCOLA DOAS EKGYO ENKAI EREGL FROTO GARAN "
             "GUBRF HALKB ISCTR KCHOL KRDMD MGROS PETKM PGSUS SAHOL SASA SISE TAVHL TCELL THYAO TOASO "
             "TSKB TTKOM TUPRS ULKER VAKBN YKBNK KONTR TRALT".split())
RUTIN = ("Kupon Ödemesi", "Kupon ödemesi", "İtfa", "itfa", "Şirket Genel Bilgi Formu", "Faaliyet Raporu",
         "Sorumluluk Beyanı", "Bağımsız Denetim Kuruluşu")
BORC_KELIME = ("Borçlanma", "borçlanma", "İhraç", "ihraç", "Tahvil", "tahvil", "Bono", "bono",
               "Sukuk", "Kira Sertifika", "Eurobond", "eurobond")

# ── kısa HTML yardımcıları (Gmail uyumlu, öznitelik tabanlı → inline stile göre ~%60 kısa) ──
TV = "https://tr.tradingview.com/chart/R7WkWdv4/?symbol="
TEFAS = "https://www.tefas.gov.tr/tr/fon-detayli-analiz/"


def tv(kod, borsa="BIST"):
    return '<a href="%s%s%%3A%s"><b>%s</b></a>' % (TV, borsa, kod, kod)


def tf(kod):
    return '<a href="%s%s"><b>%s</b></a>' % (TEFAS, kod, kod)


def sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def trs(v, n=2):
    if not sayi(v):
        return "veri yok"
    s = "{:,.{}f}".format(v, n)
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def yuz(v, n=2):
    """Renkli yüzde: +%1,23 yeşil / −%1,23 kırmızı."""
    if not sayi(v):
        return "veri yok"
    renk = "#0a7c2f" if v > 0 else ("#c0392b" if v < 0 else "#333")
    isaret = "+" if v > 0 else ("−" if v < 0 else "")
    return '<b style="color:%s">%s%%%s</b>' % (renk, isaret, trs(abs(v), n))


def tablo(basliklar, satirlar, lejant=""):
    h = "".join("<th align=left>%s</th>" % b for b in basliklar)
    g = ""
    for i, s in enumerate(satirlar):
        g += "<tr%s>" % ("" if i % 2 == 0 else ' bgcolor="#f7f9fb"') + "".join("<td>%s</td>" % c for c in s) + "</tr>"
    t = ('<table border=1 cellpadding=5 cellspacing=0 width="100%" style="border-collapse:collapse;'
         'border-color:#e2e8f0;font:12.5px Arial"><tr bgcolor="#d9e2ec">' + h + "</tr>" + g + "</table>")
    if lejant:
        t += '<div style="font-size:11px;color:#667;margin:2px 0 10px">%s</div>' % lejant
    return t


def oku(yol):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def ilk_is_gunu_mu(bugun):
    """Bugün haftanın ilk iş günü mü (Pazartesi; Pazartesi tatilse Salı...)."""
    pzt = bugun - dt.timedelta(days=bugun.weekday())
    g = pzt
    while g < bugun:
        if g.isoformat() not in TATIL:
            return False
        g += dt.timedelta(days=1)
    return True


def onceki_is_gunu(bugun):
    g = bugun - dt.timedelta(days=1)
    while g.weekday() >= 5 or g.isoformat() in TATIL:
        g -= dt.timedelta(days=1)
    return g


# ── değerleme yardımcıları ──
def degerleme_yukle(d):
    ad = oku(os.path.join(d, "adil_deger.json")) or {}
    fs = oku(os.path.join(d, "faktor_skor.json")) or {}
    A = {h.get("kod"): h for h in ad.get("hisseler", []) if isinstance(h, dict)}
    F = fs.get("tum", {}) if isinstance(fs.get("tum"), dict) else {}
    return A, F


def bizim(kod, A, F):
    h = A.get(kod) or {}
    sim = (h.get("durum") or "—").split()[0] if h.get("durum") else "—"
    s = (F.get(kod) or {}).get("sira")
    return "%s · 5F #%s" % (sim, s) if s else sim


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ph", default="/tmp/ph.json", help="portfoy_hesapla.py çıktısı")
    ap.add_argument("--dir", default="/tmp", help="latest/kap/fon/abd/adil_deger/faktor_skor .json klasörü")
    ap.add_argument("--bugun", help="YYYY-AA-GG (varsayılan: İstanbul bugünü)")
    ap.add_argument("--ozet", default="/tmp/sabah_ozet.md")
    ap.add_argument("--html", default="/tmp/sabah_parcalar.html")
    ap.add_argument("--pot", help='potansiyel hesabı: "KOD=hedef,KOD=hedef" (latest.json kapanışıyla)')
    a = ap.parse_args(argv)

    d = a.dir
    latest = oku(os.path.join(d, "latest.json")) or {}
    C = {x.get("kod"): x for x in latest.get("tum_hisseler", []) if isinstance(x, dict)}
    A, F = degerleme_yukle(d)

    if a.pot:
        print("KOD | hedef | kapanış (%s) | potansiyel | bizim" % latest.get("tarih"))
        for parca in a.pot.split(","):
            try:
                k, h = parca.split("=")
                k, h = k.strip().upper(), float(h.replace(",", "."))
                c = (C.get(k) or {}).get("kapanis")
                p = (h / c - 1) * 100 if sayi(c) and c else None
                print("%s | %s | %s | %s | %s" % (k, trs(h), trs(c), ("%+.1f%%" % p) if p is not None else "veri yok",
                                                  bizim(k, A, F)))
            except Exception as e:
                print("%s | hata: %s" % (parca, e))
        return 0

    if a.bugun:
        bugun = dt.date.fromisoformat(a.bugun)
    else:
        bugun = (dt.datetime.utcnow() + dt.timedelta(hours=3)).date()
    pzt = ilk_is_gunu_mu(bugun)
    oig = onceki_is_gunu(bugun)

    oz = []   # özet satırları
    ht = []   # html parçaları
    oz.append("# SABAH HAZIRLIK ÖZETİ v%s — %s (%s)" % (SURUM, bugun.strftime("%d.%m.%Y"),
              ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"][bugun.weekday()]))
    oz.append("haftanın ilk iş günü: %s · önceki iş günü: %s" % ("EVET" if pzt else "hayır", oig.strftime("%d.%m.%Y")))

    # ── veri tazeliği ──
    try:
        lt = latest.get("tarih")
        uz = latest.get("uretim_zamani_utc", "")
        gecerli = lt == oig.isoformat() and uz[11:16] >= "15:15"
        oz.append("latest.json: tarih %s, üretim %s → %s" % (lt, uz[:16], "GEÇERLİ kapanış" if gecerli else
                                                              "BAYAT/eksik → bigpara tekil sayfa yedeği"))
        for ad in ("kap", "fon", "abd"):
            j = oku(os.path.join(d, ad + ".json")) or {}
            oz.append("%s.json: üretim %s" % (ad, str(j.get("uretim_zamani_utc") or j.get("guncelleme") or "yok")[:16]))
    except Exception as e:
        oz.append("veri tazeliği hatası: %s" % e)

    # ── portföy ──
    ph = oku(a.ph) or {}
    poz = ph.get("pozisyonlar", [])
    if not poz:
        oz.append("\n⚠️ PORTFÖY OKUNAMADI → başlatıcıdaki YEDEK_LISTE kullanılır, e-posta başına uyarı yaz.")
    tur = {"Hisse": [], "Kripto": [], "Fon": []}
    for p in poz:
        tur.setdefault(p.get("tur") or "Diğer", []).append(p["kod"])
    oz.append("\n## PORTFÖY: %d hisse, %d kripto, %d fon (toplam %d)" % (
        len(tur["Hisse"]), len(tur["Kripto"]), len(tur["Fon"]), len(poz)))
    for t in ("Hisse", "Kripto", "Fon"):
        oz.append("- %s: %s" % (t, ", ".join(tur.get(t, []))))
    if ph.get("uyarilar"):
        oz.append("- uyarılar: " + " | ".join(ph["uyarilar"]))

    # hisse satırları + izlenecek adayları
    oz.append("\n## HİSSELER (kapanış %s)\nKOD | ağırlık | ort.maliyet | kapanış | gün%% | maliyete K/Z%% | RSI | 52H dip/zirve (dibe uzaklık) | hacim x10g | TV | bizim" % latest.get("tarih"))
    aday = []
    tedbir = (oku(os.path.join(d, "tedbir.json")) or {}).get("kodlar") or {}
    for p in poz:
        if p.get("tur") != "Hisse":
            continue
        k = p["kod"]
        c = C.get(k) or C.get(k.replace(".", ""))
        w = p.get("pay_yuzde")
        if not c:
            oz.append("%s | %%%s | %s | latest.json'da yok (NVO→abd.json; sertifika→web) | dosya K/Z %%%s" % (
                k, trs(w, 2), trs(p.get("ortalama"), 4), trs(p.get("kz_yuzde_dosya"), 1)))
            continue
        kap, gy, rsi = c.get("kapanis"), c.get("gunluk_yuzde"), c.get("rsi")
        dip, zir = c.get("h52_dip"), c.get("h52_zirve")
        ort = p.get("ortalama")
        kz = (kap / ort - 1) * 100 if sayi(kap) and sayi(ort) and ort else None
        dibe = (kap / dip - 1) * 100 if sayi(kap) and sayi(dip) and dip else None
        oz.append("%s | %%%s | %s | %s | %s | %s | %s | %s/%s (%s) | %s | %s | %s" % (
            k, trs(w, 2), trs(ort, 2), trs(kap), ("%+.2f" % gy) if sayi(gy) else "-",
            ("%+.1f" % kz) if kz is not None else "-", ("%.1f" % rsi) if sayi(rsi) else "-",
            trs(dip), trs(zir), ("%%%.1f" % dibe) if dibe is not None else "-", c.get("hacim_orani"),
            c.get("tv_sinyal"), bizim(k, A, F)))
        neden = []
        if dibe is not None and dibe <= 1.0:
            neden.append("52H dibe %%%.1f" % dibe)
        if sayi(zir) and sayi(kap) and kap >= zir * 0.99:
            neden.append("52H zirvede")
        if sayi(rsi) and rsi < 25:
            neden.append("RSI %.1f" % rsi)
        if sayi(rsi) and rsi > 75:
            neden.append("RSI %.1f" % rsi)
        if sayi(gy) and abs(gy) >= 5:
            neden.append("gün %+.1f%%" % gy)
        if sayi(c.get("hacim_orani")) and c["hacim_orani"] >= 2:
            neden.append("hacim %.1fx" % c["hacim_orani"])
        td = [x for x in tedbir.get(k.split(".")[0], []) if x.get("aktif")]
        if td:
            neden.append("⛔ borsa tedbiri: %s (bitiş %s) %s" % (td[0].get("ozet"), td[0].get("bitis") or "okunamadı", td[0].get("url")))
        if neden:
            aday.append((k, w or 0, neden))

    # bugünün olağan bandı (data/kanit.json, akşam üretilir)
    try:
        kn = oku(os.path.join(d, "kanit.json")) or {}
        ht.append("<!--BANT-->")
        if kn.get("tarih") == latest.get("tarih") and kn.get("hisseler"):
            br = []
            for k in tur["Hisse"]:
                k2 = k if k in kn["hisseler"] else k.split(".")[0]
                h, c = kn["hisseler"].get(k2), (C.get(k2) or {}).get("kapanis")
                if not h or not sayi(c) or not h.get("aralik1"):
                    continue
                al, us = h["aralik1"]
                isaret = [("🟢 " if "↑" in kn["durumlar"][x]["karar"] else "🔴 ") + kn["durumlar"][x]["ad"]
                          for x in h.get("durum", []) if kn["durumlar"][x]["karar"][-1:] in "↑↓"]
                br.append((us - al, [tv(k), trs(c), "%s – %s" % (trs(c * (1 + al / 100)), trs(c * (1 + us / 100))),
                                     "%s / %s" % (yuz(al, 1), yuz(us, 1)), "<br>".join(isaret) or "—"]))
            br.sort(key=lambda x: -x[0])
            ht.append(tablo(["Kod", "Dünkü kapanış", "Bugünün olağan bandı (TL)", "Bant %", "Geçmiş kanıtı olan durum"], [x for _, x in br],
                            "10 günün 8'inde kapanış bu bantta kalır; bandın İÇİNDEKİ hareket sıradan dalgalanmadır, dışına taşarsa haber/KAP ara. "
                            "🟢/🔴 = durumun 5 yıllık BIST sonucu (20 gün). Al/sat sinyali değildir."))
            oz.append("\n## 4 Olağan bant: %d satır → <!--BANT--> parçası hazır" % len(br))
        else:
            oz.append("\n## 4 Olağan bant: kanit.json yok/bayat (%s) → bölümü yazma" % kn.get("tarih"))
    except Exception as e:
        oz.append("Olağan bant hata: %s" % e)

    # portföy KAP
    kapj = oku(os.path.join(d, "kap.json")) or {}
    KK = kapj.get("kodlar", {}) if isinstance(kapj.get("kodlar"), dict) else {}
    oz.append("\n## PORTFÖY KAP (kap.json %s → %s; sonrası için ekonomist/web)" % (kapj.get("baslangic"), str(kapj.get("uretim_zamani_utc"))[:16]))
    kap_var = set()
    esik = "%sT19:00" % oig.isoformat()   # dün 16:00 UTC = 19:00 TR
    yeni_geri = []
    for k in tur["Hisse"]:
        for x in KK.get(k, [])[:8]:
            metin = (x.get("konu") or "") + " " + (x.get("ozet") or "")
            rutin = any(r in metin for r in RUTIN + ("Satış Sonuç",))
            if not rutin:
                kap_var.add(k)
            oz.append("- %s %s | %s | %s | %s%s" % (k, str(x.get("zaman"))[:16], x.get("konu"),
                                                    (x.get("ozet") or "")[:140], x.get("url"), " (rutin)" if rutin else ""))
            if "Geri Alın" in (x.get("konu") or "") and str(x.get("zaman")) >= esik:
                yeni_geri.append("%s %s %s" % (k, str(x.get("zaman"))[11:16], x.get("url")))
    if not kap_var:
        oz.append("- portföy kodlarında bildirim yok")
    oz.append("YENİ pay geri alım (dün 19:00 TR sonrası): " + (" · ".join(yeni_geri) if yeni_geri else "yok → yazma"))
    for k in kap_var:
        if k not in [x[0] for x in aday]:
            aday.append((k, next((p.get("pay_yuzde") or 0 for p in poz if p["kod"] == k), 0), ["KAP bildirimi"]))
        else:
            for x in aday:
                if x[0] == k:
                    x[2].append("KAP bildirimi")

    aday.sort(key=lambda x: -x[1])
    oz.append("\n## İZLENECEK ADAYLARI (yalnız bunlar için ayrı web araması; diğer hisseler tek toplu aramayla)")
    for k, w, n in aday:
        oz.append("- %s (ağırlık %%%s): %s" % (k, trs(w, 2), ", ".join(n)))
    sessiz = [k for k in tur["Hisse"] if k not in [x[0] for x in aday]]
    oz.append("- sessiz (eşik yok, KAP yok): " + (", ".join(sessiz) or "—"))

    # BIST30 borçlanma bildirimleri (7.5b)
    try:
        ir = []
        for k in sorted(set(BIST30) | set(tur["Hisse"])):
            for x in KK.get(k, []):
                metin = (x.get("konu") or "") + " " + (x.get("ozet") or "")
                if any(w in metin for w in BORC_KELIME) and "Geri Alın" not in metin and not any(r in metin for r in RUTIN):
                    ir.append([tv(k) + (" 🔵" if k in tur["Hisse"] else ""), (x.get("ozet") or x.get("konu") or "")[:110],
                               str(x.get("zaman"))[:10][8:10] + "." + str(x.get("zaman"))[5:7],
                               '<a href="%s">KAP</a>' % x.get("url")])
        ht.append("<!--IHRAC-->")
        ht.append(tablo(["İhraççı", "Bildirim", "Tarih", "Kaynak"], ir[:12],
                        "kap.json (%s→); tutar/vade/kupon bildirim içeriğinde, okunamadıysa 'veri yok'. 🔵 portföyde." % kapj.get("baslangic"))
                  if ir else "<p>Yeni ihraç bildirimi yok.</p>")
        oz.append("\n## 7.5(b) borçlanma bildirimi: %d satır → <!--IHRAC--> parçası hazır" % len(ir))
    except Exception as e:
        oz.append("7.5(b) hata: %s" % e)

    # fonlar
    fon = (oku(os.path.join(d, "fon.json")) or {}).get("fonlar", {})
    try:
        fr = []
        for p in poz:
            if p.get("tur") != "Fon":
                continue
            f = fon.get(p["kod"]) or {}
            nav, ort = f.get("son_fiyat"), p.get("ortalama")
            kz = (nav / ort - 1) * 100 if sayi(nav) and sayi(ort) and ort else None
            fr.append([tf(p["kod"]), trs(nav, 6), f.get("fiyat_tarih") or "veri yok", yuz(f.get("gunluk_getiri")),
                       yuz(f.get("getiri_1a")), yuz(kz), "%%%s" % trs(p.get("pay_yuzde"), 2)])
        ht.append("<!--FONLAR-->")
        ht.append(tablo(["Kod", "Son NAV", "NAV Tarihi", "Günlük", "1 Ay", "Maliyete K/Z", "Ağırlık"], fr,
                        "fon.json (TEFAS, tefasmak). K/Z = NAV ÷ ortalama maliyet − 1. Bayat/hatalı fon → veri yok."))
        oz.append("## 7 Fonlar: %d satır → <!--FONLAR--> parçası hazır" % len(fr))
    except Exception as e:
        oz.append("Fon tablosu hata: %s" % e)

    # 7.5(c) — haftalık
    try:
        ht.append("<!--TAHVIL_FON-->")
        eb = [(k, fon.get(k) or {}) for k in EUROBOND]
        eb_ok = [(k, f) for k, f in eb if sayi(f.get("getiri_1y"))]
        if pzt:
            rows = []
            enb = max(eb_ok, key=lambda x: x[1].get("buyukluk_tl") or 0)[0] if eb_ok else None
            eny = max(eb_ok, key=lambda x: x[1]["getiri_1y"])[0] if eb_ok else None
            for k, f in eb + [(k, fon.get(k) or {}) for k in ("TZV", "TSI")]:
                ic = " / ".join("%s %%%s" % (x, trs(y, 1)) for x, y in list((f.get("icerik") or {}).items())[:3]) or "veri yok"
                rows.append([tf(k) + (" 🔺" if k == eny else "") + (" 🏦" if k == enb else ""), EUROBOND_AD.get(k, k),
                             "Eurobond" if k in EUROBOND else "TL borçlanma (en büyük)",
                             "%s (%s)" % (trs(f.get("son_fiyat"), 4), str(f.get("fiyat_tarih"))[8:10] + "." + str(f.get("fiyat_tarih"))[5:7]),
                             yuz(f.get("getiri_1a")), yuz(f.get("getiri_1y")), trs((f.get("buyukluk_tl") or 0) / 1e6, 0),
                             trs(f.get("yatirimci_sayi"), 0), ic, ERISIM.get(k, "TEFAS (teyit edilmedi)")])
            ht.append(tablo(["Kod", "Fon", "Tür", "Fiyat", "1 Ay", "1 Yıl", "Büyüklük mn TL", "Yatırımcı", "İçerik (ilk 3)", "Alınabilir mi"],
                            rows, "🔺 en yüksek 1Y (eurobond) · 🏦 en büyük (eurobond). Eurobond fonları TL fiyatlıdır; getiri USD/TRY etkisini içerir. Haftalık tablo (ilk iş günü)."))
            oz.append("## 7.5(c) HAFTALIK TAM TABLO bugün → <!--TAHVIL_FON--> hazır")
        else:
            if eb_ok:
                eny = max(eb_ok, key=lambda x: x[1]["getiri_1y"])
                aralik = (min(f["getiri_1y"] for _, f in eb_ok), max(f["getiri_1y"] for _, f in eb_ok))
                ht.append('<p style="font-size:12px">Eurobond fonları (%s): 1Y getiri %%%s–%%%s; en yüksek %s %%%s. '
                          'Tam tablo haftanın ilk iş günü.</p>' % (str(eny[1].get("fiyat_tarih")), trs(aralik[0], 1),
                                                                    trs(aralik[1], 1), tf(eny[0]), trs(eny[1]["getiri_1y"], 1)))
            else:
                ht.append("<p>Eurobond fon verisi: veri yok.</p>")
            oz.append("## 7.5(c) bugün TEK SATIR (tam tablo yalnız ilk iş günü) → <!--TAHVIL_FON--> hazır")
    except Exception as e:
        oz.append("7.5(c) hata: %s" % e)

    # kripto & NVO girdileri (fiyatı model çeker)
    oz.append("\n## KRİPTO (fiyat: Paribu sayfaları — avax, xrp, usdt, floki)")
    for p in poz:
        if p.get("tur") == "Kripto":
            oz.append("- %s: ortalama %s TL, maliyet %s TL, ağırlık %s → K/Z = TL fiyat ÷ ortalama − 1" % (
                p["kod"], trs(p.get("ortalama"), 8 if (p.get("ortalama") or 1) < 0.01 else 4),
                trs(p.get("maliyet_tl"), 0), ("%" + trs(p.get("pay_yuzde"), 2)) if p.get("pay_yuzde") else "dosyada yok"))
    abd = (oku(os.path.join(d, "abd.json")) or {}).get("veriler", {})
    for k in ("NVO", "SPY", "QQQ", "DIA"):
        v = abd.get(k) or {}
        oz.append("- %s: %s $ (%s%%) mum %s%s" % (k, v.get("son"), v.get("gunluk_yuzde"), v.get("son_mum_tarihi"),
                                                 " BAYAT" if v.get("bayat") else ""))
    nvo = next((p for p in poz if p["kod"] == "NVO"), None)
    if nvo:
        oz.append("- NVO ortalama %s TL (K/Z = son$ × USDTRY ÷ ortalama − 1; USDTRY = BtcTurk USDTTRY)" % trs(nvo.get("ortalama"), 2))

    oz.append("\nPotansiyel hesabı için: python3 /tmp/sabah_hazirla.py --pot \"KOD=hedef,...\" --dir %s" % d)

    with open(a.ozet, "w", encoding="utf-8") as f:
        f.write("\n".join(oz) + "\n")
    with open(a.html, "w", encoding="utf-8") as f:
        f.write("\n".join(ht) + "\n")
    print("yazıldı: %s (%d bayt), %s (%d bayt)" % (a.ozet, os.path.getsize(a.ozet), a.html, os.path.getsize(a.html)))
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception as e:   # ana akışı asla bozma
        print("sabah_hazirla hata: %s" % e)
    sys.exit(0)
