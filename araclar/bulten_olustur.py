#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/bulten_olustur.py  v1.1  (2026-12-19; v1.0: 2026-12-08) — akşam bülteninin KURALLI tablolarını hazır HTML olarak üretir.

Amaç (Alpay isteği 08.12.2026, kredi tasarrufu): tabloları her akşam elle kurmak yerine bu betik üretir;
model yalnız yorum gerektiren bölümleri (2 Öne Çıkanlar, 5 Kripto notları, 7d–7f videolar, Pusula, Koç, 10)
yazar ve parçaları birleştirir. Gmail uyumlu, KOMPAKT stil (aynı görünüm, ~%40 daha kısa HTML):
  tablo cellpadding="6"; th bgcolor açık zemin + koyu yazı; td yalnız ince kenarlık; TV linklerinde stil yok.

GİZLİLİK: Repo açık. Betik yalnız görev oturumunda /tmp dosyalarıyla çalışır; çıktı repoya/data/'ya yazılamaz.

Kullanım (görevde):
  python3 bulten_olustur.py --latest /tmp/bist.json --bulten-girdi /tmp/bg.json --portfoy /tmp/portfoy_hesap.json \
      --adil /tmp/ad.json --faktor /tmp/fs.json --sepet /tmp/ms.json --abd /tmp/abd.json \
      [--nvo-kapanis 40.91 --nvo-onceki 41.23] [--usdtry 51.01] [--tam-k5] --cikti /tmp/tablolar.html
Çıktı: bölüm işaretli HTML parçaları (<!--BOLUM:3--> … <!--/BOLUM:3-->), sonda boyut özeti stdout'ta.
Bölümler: 3 (özet tablo + toplam satırı), 4 (teknik plan), 7abc (Emir Bozkurt 7a/7b/7c), 7g (adil değer),
K4 (öne çıkan 3 hisse; koç cümlesi için <!--KOC:KOD-->, karşı görüş için <!--KARSI:KOD--> yer tutucusu), K5 (faktör/sepet; --tam-k5 ile tam gösterim).
v1.1 (Koç v2, Alpay onayı 19.12.2026): KP (koç paneli: günün ipucu yer tutucusu <!--IPUCU-->, piyasa rejimi,
portföy sağlık puanı, koçun kendi karnesi — her gün), KM (haftalık karar masası, --karar-masasi; plan yer tutucusu
<!--PLAN:KOD-->), KK (karar kartı mekanik puanları, --karar-karti KOD[,KOD]), AY (aylık karne: reel getiri, davranış,
döngü termometresi; --aylik). Puan kuralları kodda sabittir; model yalnız yorum ve yer tutucuları yazar.
"""
import argparse
import html
import json
import sys

SURUM = "1.1"
TV = "https://tr.tradingview.com/chart/R7WkWdv4/?symbol="
TH = 'bgcolor="#d9e2ec" style="color:#0f2b46;border:1px solid #b9c6d4;text-align:left"'
TD = 'style="border:1px solid #e2e8f0"'
YESIL, KIRMIZI = "#0a7c2f", "#c0392b"
# Rutin KAP bildirimleri katalizör sayılmaz (kupon/itfa/borçlanma aracı/genel bilgi formu)
RUTIN_KAP = ("kupon", "itfa", "borçlanma araç", "finansman bono", "genel bilgi formu", "sermaye piyasası aracı")
EKSIK_TR = {"asiri_satim": "aşırı satım", "donus_teyidi": "dönüş teyidi", "hacim_patlamasi": "hacim patlaması",
            "NOT dusen_bicak": "düşen bıçak", "NOT olasi_sermaye_islemi": "sermaye işlemi"}


def sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def n(x, d=2):
    if not sayi(x):
        return "veri yok"
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, d=2):
    if not sayi(x):
        return "veri yok"
    c = YESIL if x > 0 else (KIRMIZI if x < 0 else "#333")
    return f'<b style="color:{c}">{"+" if x > 0 else ""}%{n(x, d)}</b>'


def tv(kod, borsa="BIST"):
    return f'<a href="{TV}{borsa}%3A{kod.replace(".", "")}">{html.escape(kod)}</a>'


def tablo(basliklar, satirlar, lejant=None):
    o = ['<table cellpadding="6" cellspacing="0" style="border-collapse:collapse;width:100%;font-size:12.5px;font-family:Arial"><tr>']
    o += [f"<th {TH}>{b}</th>" for b in basliklar]
    o.append("</tr>")
    for i, r in enumerate(satirlar):
        o.append("<tr>" if i % 2 == 0 else '<tr bgcolor="#f7f9fb">')
        o += [f"<td {TD}>{c}</td>" for c in r]
        o.append("</tr>")
    o.append("</table>")
    if lejant:
        o.append(f'<div style="font-size:11px;color:#666;margin:4px 0 10px">{lejant}</div>')
    return "".join(o)


def tr_tarih(iso):
    y, m, d = iso[:10].split("-")
    return f"{d}.{m}.{y}"


def yukle(yol):
    if not yol:
        return None
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# ── Bölüm 3: özet tablo ──
def sicaklik(g, konum, kap_var):
    if kap_var or (sayi(g) and abs(g) >= 5):
        return "🔥"
    if (sayi(g) and abs(g) >= 2) or (sayi(konum) and konum <= 2):
        return "🟡"
    return "⚪"


def aktif_tedbir(td):
    """{kod: "⛔ tedbir (→ gg.aa)"} — yalnız süren borsa tedbirleri (data/tedbir.json)."""
    out = {}
    for k, v in ((td or {}).get("kodlar") or {}).items():
        a = [x for x in v if x.get("aktif")]
        if a:
            b = max((x["bitis"] for x in a if x.get("bitis")), default=None)
            out[k] = f'<a href="{html.escape(a[0]["url"])}">⛔ {html.escape(a[0].get("tur") or "borsa")} tedbiri</a>' + (f" ({tr_tarih(b)}'e kadar)" if b else " (bitişi okunamadı)")
    return out


def bolum3(pf, th, tp, kap, abd, nvo_kap, nvo_onc, usdtry, tedbir=None):
    satir, sirali = [], []
    rl = pf.get("reel") or {}
    rk = rl.get("kodlar") or {}
    kodlar_kap = (kap or {}).get("kodlar", {})
    tarih = (kap or {}).get("tarih", "")
    for p in pf["pozisyonlar"]:
        if p.get("tur") != "Hisse":
            continue
        kod, tk, ort = p["kod"], p.get("tarama_kodu", p["kod"]), p.get("ortalama")
        bugun_kap = [b for b in kodlar_kap.get(tk, []) if str(b.get("zaman", "")).startswith(tarih)
                     and not any(r in (str(b.get("tur", "")) + " " + str(b.get("konu", "")) + " " + str(b.get("ozet", ""))).lower() for r in RUTIN_KAP)]
        notlar = []
        if kod == "NVO":
            v = ((abd or {}).get("veriler") or {}).get("NVO") or {}
            c = nvo_kap if sayi(nvo_kap) else v.get("son")
            onc = nvo_onc if sayi(nvo_onc) else v.get("onceki_kapanis")
            g = 100.0 * (c / onc - 1) if sayi(c) and sayi(onc) and onc else v.get("gunluk_yuzde")
            kz = 100.0 * (c * usdtry / ort - 1) if sayi(c) and sayi(usdtry) and sayi(ort) and ort else None
            konum, kod_h, kap_s = None, tv("NVO", "NYSE"), f"{n(c)} $"
        else:
            h = th.get(tk) or {}
            c, g = h.get("kapanis"), h.get("gunluk_yuzde")
            kz = 100.0 * (c / ort - 1) if sayi(c) and sayi(ort) and ort else None
            konum = (tp.get(tk) or {}).get("h52_konum_yuzde")
            kod_h = tv(tk) + (f'<br><span style="font-size:11px;color:#666">({kod})</span>' if tk != kod else "")
            kap_s = n(c)
            if sayi(konum) and konum <= 2:
                notlar.append("52H dip")
            if sayi(h.get("hacim_orani")) and h["hacim_orani"] >= 1.8:
                notlar.append(f"hacim ×{n(h['hacim_orani'])}")
        if bugun_kap:
            notlar.insert(0, "KAP: " + html.escape(str(bugun_kap[0].get("ozet") or bugun_kap[0].get("konu") or ""))[:70])
        if tedbir and (tedbir.get(p.get("tarama_kodu") or kod)):
            notlar.insert(0, tedbir[p.get("tarama_kodu") or kod])
        if p.get("yeni_pozisyon"):
            notlar.insert(0, "🆕 yeni pozisyon")
        s = sicaklik(g, konum, bool(bugun_kap))
        sirali.append((("🔥", "🟡", "⚪").index(s), -(abs(g) if sayi(g) else 0),
                       [s, kod_h, kap_s, pct(g), "%" + n(p.get("pay_yuzde")) if sayi(p.get("pay_yuzde")) else "—",
                        n(ort, 3 if sayi(ort) and ort < 10 else 2), pct(kz)]
                       + ([reel_hucre(rk.get(kod))] if rk else []) + [" · ".join(notlar) or "—"]))
    satir = [r for _, _, r in sorted(sirali, key=lambda x: (x[0], x[1]))]
    o = tablo(["Sıc.", "Kod", "Kapanış", "Günlük %", "Ağırlık %", "Ort. Maliyet", "Maliyete Göre K/Z %"]
              + (["Reel (ilk alımdan)"] if rk else []) + ["Katalizör"], satir,
              "Kapanış: GitHub taraması (BIST) · NVO: ABD kapanışı, K/Z TL bazında USD/TRY ile. Ağırlık %: tüm açık pozisyonların (hisse, kripto, fon) güncel değeri içindeki pay. "
              + (f"Reel: Veri sayfasındaki açık lotlar, her lot kendi alım tarihinden aynı dönemin TÜFE'sine göre (TÜFE son ay {rl.get('tufe_son_ay')}"
                 + (f", sonraki {rl['tahmini_ay']} ay son oranla tahmini" if rl.get("tahmini_ay") else "") + "); TL = enflasyona göre kazanç/kayıp. "
                 if rk else "")
              + "K/Z %: bugünkü kapanış ÷ ortalama maliyet. Sıcaklık ve katalizör otomatik ön dolumdur (|günlük| ≥%5 veya bugün KAP → 🔥; "
              "≥%2 veya 52H dibe ≤%2 → 🟡); model gerekirse düzeltir.")
    ap = (pf.get("toplam") or {}).get("aktif_portfoy") or {}
    m, a = (ap.get("maliyet_tl") or {}).get("Toplam"), (ap.get("aktif_tl") or {}).get("Toplam")
    if sayi(m) and sayi(a):
        o += (f'<p style="margin:6px 0"><b>Portföy toplamı</b> ("Aktif Portföy" özeti, dosya değerleri): maliyet <b>{n(m, 0)} TL</b> · '
              f'güncel <b>{n(a, 0)} TL</b> · K/Z {pct(ap.get("kz_yuzde"), 1)} ({n(ap.get("kz_tl"), 0)} TL)</p>')
    oz = rl.get("ozet")
    if oz:
        o += (f'<p style="margin:6px 0"><b>Enflasyona göre</b> (tüm açık lotlar, hisse+kripto+fon): nominal {pct(oz["getiri_yuzde"], 1)} · aynı dönemin TÜFE\'si '
              f'%{n(oz["tufe_yuzde"], 1)} · <b>reel {pct(oz["reel_yuzde"], 1)}</b> ({pct_tl(oz["reel_tl"])}) · TÜFE\'yi yenen {oz["tufe_yenen"]}/{oz["pozisyon"]}'
              + (f' · hesap dışı: {html.escape(", ".join(sorted(rl["dislanan"])))}' if rl.get("dislanan") else "") + "</p>")
    return o


def pct_tl(x):
    if not sayi(x):
        return "veri yok"
    c = YESIL if x > 0 else (KIRMIZI if x < 0 else "#333")
    return f'<b style="color:{c}">{"+" if x > 0 else ""}{n(x, 0)} TL</b>'


def reel_hucre(r):
    """Bölüm 3 / kripto tablosu: reel % ve enflasyona göre TL kazanç/kayıp."""
    if not r:
        return "veri yok"
    return f'{pct(r.get("reel_yuzde"), 1)}<br><span style="font-size:11px">{pct_tl(r.get("reel_tl"))}</span>'


# ── Bölüm 4: teknik plan ──
MACD_TR = [("satis baskisi", "satış baskısı"), ("erken donus", "erken dönüş"), ("0 alti", "0 altı"),
           ("0 ustu", "0 üstü"), ("sinyal alti", "sinyal altı"), ("sinyal ustu", "sinyal üstü")]


def bolum4(pf, tp, abd, nvo_kap):
    satir = []
    for p in pf["pozisyonlar"]:
        if p.get("tur") != "Hisse":
            continue
        tk = p.get("tarama_kodu", p["kod"])
        if p["kod"] == "NVO":
            v = ((abd or {}).get("veriler") or {}).get("NVO") or {}
            c = nvo_kap if sayi(nvo_kap) else v.get("son")
            z, d = v.get("h52_zirve"), v.get("h52_dip")
            if not sayi(c):
                satir.append([tv("NVO", "NYSE")] + ["veri yok"] * 9)
                continue
            stop = max(c * 0.93, d) if sayi(d) and d < c else c * 0.93
            tp1 = min(c * 1.08, z) if sayi(z) else c * 1.08
            konum = 100.0 * (c - d) / (z - d) if sayi(z) and sayi(d) and z > d else None
            md = v.get("macd") or {}
            satir.append([tv("NVO", "NYSE"), f"{n(c)} $", "%" + n(konum, 1), n(v.get("rsi14"), 1),
                          f'{md.get("yon", "veri yok")} (hist. {n(md.get("histogram"))})', n(c), n(stop), n(tp1), n(c * 1.15), "veri yok"])
            continue
        t = tp.get(tk)
        if not t:
            satir.append([tv(tk)] + ["veri yok"] * 9)
            continue
        md = t.get("macd_durum") or "veri yok"
        for a, b in MACD_TR:
            md = md.replace(a, b)
        sig = t.get("tv_sinyal") or "veri yok"
        renk = KIRMIZI if "SAT" in sig else (YESIL if "AL" in sig else "#333")
        satir.append([tv(tk), n(t.get("giris")), "%" + n(t.get("h52_konum_yuzde"), 1), n(t.get("rsi"), 1), md,
                      n(t.get("giris")), n(t.get("stop")), n(t.get("tp1")), n(t.get("tp2")), f'<b style="color:{renk}">{sig}</b>'])
    return tablo(["Kod", "Kapanış", "52H Konumu", "RSI", "MACD", "Giriş", "Stop", "TP1", "TP2", "TV Sinyal"], satir,
                 "Kaynak: bulten_girdi.json teknik_plan · NVO: abd.json. 52H konumu: 0 = dip, 100 = zirve. Seviye kuralı: Giriş = kapanış · "
                 "Stop = −%7 (52H dip daha yakınsa o) · TP1 = +%8 (52H zirveyi aşmaz) · TP2 = +%15 · İnvalidasyon = stop altında günlük kapanış. "
                 "<b>Bu seviyeler öneri değil, açıklanan kuralın mekanik uygulamasıdır.</b>")


# ── Bölüm 7a/7b/7c ──
def bolum7abc(bg, pf, hisse_sayisi, tedbir=None):
    tedbir = tedbir or {}
    eb = bg.get("emir_bozkurt") or {}
    o = []
    toplam = eb.get("toplam_sinyal", 0)
    o.append(f'<p style="margin:6px 0">Tüm BIST tarandı ({hisse_sayisi} hisse). Kural: aşırı satım + dönüş teyidi + hacim patlaması, '
             f'düşen bıçak ve sermaye işlemi hariç, bb_alt&gt;0 ve piyasa değeri ≥1 mlr TL güvenlik filtreleriyle. <b>Bugün {toplam} alım sinyali.</b></p>')

    def sinyal_tablosu(liste, temel):
        satir = []
        for s in liste:
            satir.append([tv(s["kod"]) + ("<br>" + tedbir[s["kod"]] if s["kod"] in tedbir else ""), html.escape(str(s.get("temel") or temel)),
                          f'{n(s.get("kapanis"))}<br>{pct(s.get("gunluk_yuzde"))}',
                          f'RSI {n(s.get("rsi"), 1)}<br>BB alt {n(s.get("bb_alt"))}',
                          f'{n(s.get("hacim_orani"))}×<br>≈ {n(s.get("hacim_mn_tl"), 1)} mn TL/gün',
                          html.escape(str(s.get("donus_kaynagi") or "—")),
                          f'{n(s.get("h52_dip"))} / {n(s.get("h52_zirve"))}', "<!--NOT:%s-->" % s["kod"]])
        return tablo(["Kod", "Temel Durum", "Kapanış / Günlük %", "Aşırı Satım", "Hacim ×", "Dönüş Teyidi", "Destek / Direnç", "Not"], satir)

    o.append('<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">7a · Temeli güçlü listede (watchlist A/B sinyaller)</h3>')
    o.append(sinyal_tablosu(eb["7a_watchlist"], "watchlist") if eb.get("7a_watchlist") else '<p style="margin:6px 0">Watchlist A/B\'de bugün sinyal yok.</p>')
    o.append('<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">7b · Diğer BIST hisseleri (temel kontrol edilmedi)</h3>')
    if eb.get("7b_diger"):
        o.append(sinyal_tablosu(eb["7b_diger"], "temel kontrol edilmedi"))
    elif not eb.get("7a_watchlist"):
        o.append(f'<p style="margin:6px 0">Bugün tüm BIST\'te ({hisse_sayisi} hisse tarandı) Emir Bozkurt kriterlerine uyan alım sinyali yok.</p>')
        ya = eb.get("yakin_adaylar") or []
        if ya:
            parca = [f'{tv(y["kod"])} (RSI {n(y.get("rsi"), 1)}, {pct(y.get("gunluk_yuzde"))}) — eksik: {", ".join(EKSIK_TR.get(e, e) for e in (y.get("eksik") or []))}' for y in ya[:2]]
            o.append('<p style="margin:6px 0;color:#555">En yakın adaylar (tabloya girmedi): ' + " · ".join(parca) + "</p>")
    else:
        o.append('<p style="margin:6px 0">Watchlist dışında bugün sinyal yok.</p>')
    # 7c
    sg = bg.get("sinyal_gecmisi") or {}
    satirlar = sorted(sg.get("satirlar") or [], key=lambda r: r["ilk_sinyal"], reverse=True)
    k7 = (pf or {}).get("kar_7c") or {}
    islemli = [r for r in satirlar[10:] if k7.get(r["kod"], {}).get("etiket", "işlem yok") != "işlem yok"]
    goster = satirlar[:10] + islemli
    o.append('<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">7c · 📒 Sinyal Geçmişi (son 30 gün, aynı filtre)</h3>')
    satir = []
    for r in goster:
        kk = k7.get(r["kod"], {})
        mavi = " 🔵" if kk.get("etiket", "işlem yok") != "işlem yok" else ""
        if kk.get("kapali"):
            kp, kt = pct(kk["kapali"].get("kar_yuzde")) + "<br>kapalı", pct(kk["kapali"].get("realize_tl")).replace("%", "") + " TL"
        elif kk.get("acik"):
            kp, kt = pct(kk["acik"].get("kz_yuzde_dosya")) + "<br>açık", pct(kk["acik"].get("anlik_kz_tl_dosya")).replace("%", "") + " TL"
        else:
            kp, kt = "işlem yok", "—"
        satir.append([tr_tarih(r["ilk_sinyal"]), tv(r["kod"]) + mavi + ("<br>" + tedbir[r["kod"]] if r["kod"] in tedbir else ""), html.escape(r.get("grup") or "—"), n(r.get("sinyal_gunu_kapanis")),
                      n(r.get("bugun_kapanis")), pct(r.get("sinyalden_bu_yana_yuzde")), kp, kt,
                      f'≈ {n(r.get("hacim_ort10_mn_tl"), 1)} mn TL<br>({n(r.get("hacim_ort10_mn_lot"))} mn lot)', str(r.get("sinyal_sayisi", "—")),
                      "🟢 SİNYAL" if r.get("bugun_sinyal") else "izleniyor"])
    o.append(tablo(["İlk Sinyal", "Kod", "Grup", "Sinyal Günü Kap.", "Bugünkü Kap.", "Sinyalden Bu Yana %", "Portföy Kâr %", "Portföy Kâr TL",
                    "Ort. Günlük Hacim (10g)", "Sinyal Sayısı", "Bugün"], satir,
                   "Portföy Kâr % / TL = bu kodda fiili alım-satım varsa gerçek kâr (kapalı=realize gerçekleşmiş/sabit, açık=anlık K/Z), yoksa işlem yok; "
                   "\"Sinyalden Bu Yana %\" ise taramanın teorik getirisidir, işlem kârından farklı olabilir. 🔵 = portföyde işlem görmüş."))
    oz = sg.get("ozet") or {}
    if oz:
        eniyi = oz.get("en_iyi") or {}
        en_eski = tr_tarih(min(r["ilk_sinyal"] for r in satirlar)) if satirlar else "—"
        o.append(f'<p style="margin:6px 0"><b>Özet:</b> {oz.get("toplam")} sinyal · {oz.get("pozitif")} pozitif / {oz.get("negatif")} negatif · '
                 f'ortalama getiri {pct(oz.get("ortalama_getiri_yuzde"))}'
                 + (f', ortanca {pct(oz["ortanca_getiri_yuzde"])}; aynı günlerde alınan ortalama BIST hissesine göre {pct(oz["ort_fark_puan"], 1).replace("%", "")} puan, '
                    f'{oz["piyasayi_gecen"]}/{oz["karsilastirilan"]} sinyal piyasayı geçti' if sayi(oz.get("ort_fark_puan")) else "")
                 + f'. En iyi: {eniyi.get("kod", "—")} '
                 f'({tr_tarih(eniyi["ilk_sinyal"]) if eniyi.get("ilk_sinyal") else "—"} → {pct(eniyi.get("getiri_yuzde"))}). '
                 f'Geçmiş {en_eski}\'den itibaren GitHub tarihli tarama dosyalarından aynı filtreyle yeniden kuruldu. '
                 f'(tabloda son 10; toplam {oz.get("toplam")} sinyal)</p>')
    return "".join(o)


# ── Bölüm 7g ──
def bolum7g(ad, pf):
    hs = {h["kod"]: h for h in ad.get("hisseler", [])}
    adaylar = [a if isinstance(a, str) else a.get("kod") for a in ad.get("adaylar", [])]
    port = [p.get("tarama_kodu", p["kod"]) for p in pf["pozisyonlar"] if p.get("tur") == "Hisse"]
    satir, disarida = [], []
    for k in port:
        h = hs.get(k)
        if not h:
            disarida.append(k)
            continue
        durum = "⭐ inceleme adayı" if k in adaylar else html.escape(str(h.get("durum") or "—"))
        u = (h.get("uyarilar") or [""])[0] or "—"
        th = (f'<br><span style="font-size:11px">tavanlı yöntem hariç baz: {n(h["adil_baz_tavan_haric"])} '
              f'({pct(h.get("potansiyel_tavan_haric_yuzde"), 1)})</span>') if h.get("adil_baz_tavan_haric") else ""
        satir.append([tv(k), n(h.get("kapanis")), f'{n(h.get("adil_kotumser"))} / <b>{n(h.get("adil_baz"))}</b> / {n(h.get("adil_iyimser"))}{th}',
                      n(h.get("inceleme_seviyesi")), pct(h.get("potansiyel_yuzde"), 1), durum, html.escape(u)])
    o = [tablo(["Kod", "Kapanış", "Adil değer (kötümser / BAZ / iyimser)", "İnceleme seviyesi", "Potansiyel %", "Durum", "Uyarı"], satir,
               ("BIST100 dışında, model kapsamı yok: " + ", ".join(disarida)) if disarida else None)]
    deg = [d for d in ad.get("degisimler", []) if d.get("kod") in port or d.get("yeni_aday")]
    if deg:
        o.append("<ul>" + "".join(f'<li>{d["kod"]}: {html.escape(str(d.get("eski_durum")))} → {html.escape(str(d.get("yeni_durum")))}</li>' for d in deg) + "</ul>")
    else:
        o.append('<p style="margin:6px 0"><b>Değişimler:</b> Bugün durum değişikliği yok.</p>')
    o.append('<p style="margin:6px 0"><b>⭐ Adaylar:</b> ' + ", ".join(a + (" 🔵" if a in port else "") for a in adaylar[:15]) + "</p>")
    o.append('<div style="font-size:11px;color:#666">Otomatik model (göreli çarpanlar + USD DCF + DDM + ROE ayarlı PD/DD); ⭐ = fiyat güven marjlı '
             "seviyenin altında, ⚠ uyarısı yok, ≥3 yöntem. Al/sat tavsiyesi değildir. Ayrıntı: portföy dosyasındaki 'Adil Değer' sayfası.</div>")
    return "".join(o)


# ── K4 / K5 ──
def karsi_veri(x, ad, kn, fs):
    """Öne çıkan hissenin elimizdeki verideki zayıf yanları (en çok 3): karşı görüş uydurma değil ölçülmüş şeyle başlar."""
    kod, o = x["kod"], []
    d = next((h for h in ad.get("hisseler") or [] if h.get("kod") == kod), {})
    if kn:
        o += [a.replace("*", " (sınanmamış ölçü)") for a in terazi(kod, kn, ad, fs)[1]]
    kalan = [p.split("✗")[0].strip() for p in (x.get("kalite_olcutleri") or "").split(":")[-1].split(",") if "✗" in p]
    if kalan:
        o.append("kalite süzgecinde kalan: " + ", ".join(kalan))
    if sayi(x.get("adil_kotumser")) and sayi(x.get("kapanis")) and x["adil_kotumser"] <= x["kapanis"]:
        o.append(f'kötümser değer ({n(x["adil_kotumser"])}) fiyatın altında')
    if sayi(d.get("analist_hedef")) and sayi(x.get("adil_baz")) and d["analist_hedef"] < 0.85 * x["adil_baz"]:
        o.append(f'analist hedefi ({n(d["analist_hedef"])}) modelden düşük')
    if sayi(d.get("guven_puani")) and d["guven_puani"] < 60:
        o.append(f'model güveni düşük ({n(d["guven_puani"], 0)}/100)')
    return o[:3]


def bolumK4(ad, kn=None, fs=None):
    o = []
    for x in (ad.get("one_cikanlar") or [])[:3]:
        o.append(f'<div style="margin:8px 0"><b>{tv(x["kod"])}</b> · {html.escape(str(x.get("sektor")))} · {"⭐" if x.get("aday") else "🟢"} · '
                 f'{n(x.get("kapanis"))} → baz {n(x.get("adil_baz"))} ({pct(x.get("potansiyel_yuzde"), 1)}) · bant {n(x.get("adil_kotumser"))}–{n(x.get("adil_iyimser"))}'
                 + "<ul>" + "".join(f"<li>{html.escape(a)}</li>" for a in (x.get("one_cikan_alanlar") or [])[:3]) + "</ul>"
                 + (f'<div style="font-size:12px">Dikkat: {html.escape(x["uyarilar"][0])}</div>' if x.get("uyarilar") else "")
                 + f'<div style="font-size:12px">Koç: <!--KOC:{x["kod"]}--></div>'
                 + f'<div style="font-size:12px"><b>Karşı görüş:</b> <!--KARSI:{x["kod"]}--> <span style="color:#666">Veride: '
                 + (html.escape("; ".join(karsi_veri(x, ad, kn, fs))) or "belirgin zayıflık görünmüyor") + "</span></div></div>")
    return "".join(o)


def bolumK5(fs, ms, pf, tam):
    port = {p.get("tarama_kodu", p["kod"]) for p in pf["pozisyonlar"]}
    o = []
    s = (ms.get("sepetler") or [{}])[-1]
    karne = ms.get("karne") or {}
    kodlar = ", ".join(h["kod"] + (" 🔵" if h["kod"] in port else "") for h in s.get("hisseler", []))
    o.append(f'<p style="margin:6px 0">Örnek sepet {s.get("hafta", "—")}: {kodlar} · başlangıçtan beri {pct(s.get("sepet_getiri_yuzde"))} '
             f'(BIST100 {pct(s.get("xu100_getiri_yuzde"))}, fark {n(s.get("fark_puan"))} puan) · karne: {karne.get("endeksi_gecen")}/{karne.get("sepet_sayisi")} sepet endeksi geçti</p>')
    ana = fs.get("ana_ilk20") or []
    pa = [f'{r["kod"]} 🔵 {r["sira"]}. sıra' for r in ana if r["kod"] in port]
    if pa:
        o.append('<p style="margin:6px 0">Portföyünden ana liste ilk 20\'de: ' + ", ".join(pa) + "</p>")
    if not tam:
        return "".join(o)

    def fc(x):
        bg = "#a8e0b5" if x >= 80 else ("#dcf3e1" if x >= 60 else ("#f8d7d3" if x < 40 else None))
        return f'<span style="background:{bg};padding:1px 4px">{n(x, 1)}</span>' if bg and sayi(x) else n(x, 1)
    satir = []
    for r in ana[:10]:
        d = r.get("sira_degisim")
        satir.append([str(r["sira"]), tv(r["kod"]), html.escape(r.get("sektor") or "—"), fc(r["buyume"]), fc(r["nakit"]), fc(r["degerleme"]),
                      fc(r["borc"]), fc(r["momentum"]), f'<b>{n(r["toplam"], 1)}</b>', "—" if d is None else f"{d:+d}"])
    o.append(tablo(["Sıra", "Kod", "Sektör", "Büyüme", "Nakit", "Değerleme", "Borç", "Momentum", "TOPLAM", "Δ sıra"], satir,
                   f'Ana liste ilk 10 (Sıra = genel sıra). Puanlar 0–100: ≥80 koyu yeşil, 60–80 açık yeşil, &lt;40 açık kırmızı. Δ sıra: {fs.get("karsilastirma_tarihi") or "—"}\'e göre.'))
    adlar = {"buyume": "Büyüme", "nakit": "Nakit", "degerleme": "Değerleme", "borc": "Borç", "momentum": "Momentum"}
    fl = fs.get("faktor_liderleri") or {}
    o.append('<p style="margin:6px 0"><b>Faktör liderleri:</b> ' + " · ".join(f'{v}: ' + ", ".join(x["kod"] for x in fl.get(k, [])[:3]) for k, v in adlar.items()) + "</p>")
    o.append(tablo(["Kod", "Sektör", "Giriş fiyatı", "Skor", "Ağırlık"],
                   [[tv(h["kod"]), html.escape(h.get("sektor") or "—"), n(h.get("giris")), n(h.get("skor"), 1), "%" + n(h.get("agirlik_yuzde"), 0)] for h in s.get("hisseler", [])]))
    yk = fs.get("en_cok_yukselen") or []
    if yk and fs.get("karsilastirma_tarihi"):
        o.append('<p style="margin:6px 0"><b>En çok sıra atlayanlar:</b> ' + " · ".join(f'{r["kod"]} +{r["sira_degisim"]}' for r in yk[:5]) + "</p>")
    kc = fs.get("kucuk_ilk10") or []
    if kc:
        o.append('<p style="margin:6px 0"><b>Küçük ölçek ilk 5:</b> ' + " · ".join(f'{r["kod"]} {n(r["toplam"], 1)}' for r in kc[:5]) + " — sığ tahta, momentum güvenilmez.</p>")
    o.append(f'<p style="margin:6px 0;font-size:12px;color:#555">Model notu: TMS 29 kısmi arındırma; {fs.get("tms29_kapsam")}/{fs.get("evren")} şirkette düzeltilmiş kâr.</p>')
    return "".join(o)


# ── v1.1 Koç v2 ──
def _dogru(x, x0, y0, x1, y1):
    """x0→y0, x1→y1 doğrusal; uçlarda kırpılır."""
    if not sayi(x):
        return None
    if x1 == x0:
        return y0
    t = max(0.0, min(1.0, (x - x0) / (x1 - x0)))
    return y0 + t * (y1 - y0)


def _agirliklar(pf):
    """{kod: (pozisyon, ağırlık 0-1)} — dosyadaki güncel TL (yoksa maliyet) ile."""
    deg = {}
    for p in pf.get("pozisyonlar", []):
        v = p.get("guncel_tl_dosya") if sayi(p.get("guncel_tl_dosya")) else p.get("maliyet_tl")
        if sayi(v) and v > 0:
            deg[p["kod"]] = (p, v)
    top = sum(v for _, v in deg.values())
    return {k: (p, v / top) for k, (p, v) in deg.items()} if top else {}


def _kz(p):
    b = p.get("bugun") or {}
    if sayi(b.get("maliyete_gore_kz_yuzde")):
        return b["maliyete_gore_kz_yuzde"]
    if sayi(p.get("guncel_tl_dosya")) and sayi(p.get("maliyet_tl")) and p["maliyet_tl"]:
        return 100.0 * (p["guncel_tl_dosya"] / p["maliyet_tl"] - 1)
    return None


def saglik_puani(pf, th, ad=None):
    """Portföy sağlık puanı 0–100 (kural sabit; veri olmayan bileşen ölçeğe katılmaz)."""
    w = _agirliklar(pf)
    if not w:
        return None
    adh = {h["kod"]: h for h in (ad or {}).get("hisseler", [])}
    b, bulgu = {}, []
    enb_kod, (enb_p, enb) = max(w.items(), key=lambda kv: kv[1][1])
    b["tek_pozisyon"] = (_dogru(100 * enb, 15, 15, 35, 0), 15, "en büyük %s %%%s" % (enb_kod, n(100 * enb, 1)))
    if enb > 0.15:
        bulgu.append("%s portföyün %%%s'i — tek pozisyon sınırı (%%15) aşılmış." % (enb_kod, n(100 * enb, 1)))
    neff = 1.0 / sum(a * a for _, a in w.values())
    b["cesitlilik"] = (_dogru(neff, 3, 0, 10, 10), 10, "etkin pozisyon sayısı %s" % n(neff, 1))
    sek = {}
    for k, (p, a) in w.items():
        if p.get("tur") == "Fon":
            continue
        s_ = "Kripto" if p.get("tur") == "Kripto" else (p.get("sektor") or (adh.get(p.get("tarama_kodu", k)) or {}).get("sektor") or k)
        sek[s_] = sek.get(s_, 0) + a
    if sek:
        ms, ma = max(sek.items(), key=lambda kv: kv[1])
        b["sektor"] = (_dogru(100 * ma, 30, 15, 60, 0), 15, "en yoğun tema %s %%%s" % (ms, n(100 * ma, 1)))
        if ma > 0.30:
            bulgu.append("%s teması %%%s — tema yoğunluğu yüksek." % (ms, n(100 * ma, 1)))
    tr_t, tr_a = 0.0, 0.0
    for k, (p, a) in w.items():
        h = th.get(p.get("tarama_kodu", k))
        if p.get("tur") != "Hisse" or not h or not sayi(h.get("kapanis")):
            continue
        if sayi(h.get("sma200")) and h["kapanis"] > h["sma200"]:
            tr_t += a
        elif sayi(h.get("ema50")) and h["kapanis"] > h["ema50"]:
            tr_t += 0.5 * a
        tr_a += a
    if tr_a:
        b["trend"] = (20 * tr_t / tr_a, 20, "hisselerin %%%s'i trend üstünde (200G=tam, yalnız 50G=yarım)" % n(100 * tr_t / tr_a, 0))
    zr = [(k, a, _kz(p)) for k, (p, a) in w.items() if sayi(_kz(p))]
    if zr:
        derin = [(k, a, z) for k, a, z in zr if z <= -20]
        pay = sum(a for _, a, _ in derin) / sum(a for _, a, _ in zr)
        b["zarar_disiplini"] = (max(0.0, 20 * (1 - 2 * pay)), 20, "maliyetten −%%20'den derin: %s" % (", ".join(k for k, _, _ in derin) or "yok"))
        if derin:
            bulgu.append("Maliyetten %%20'den fazla zararda: %s — vazgeçme ölçütün neydi?" % ", ".join("%s (%s)" % (k, pct(z, 0)) for k, _, z in derin))
    hs = [(k, a) for k, (p, a) in w.items() if p.get("tur") == "Hisse" and p.get("tarama_kodu", k) in adh]
    if hs:
        kir = [k for k, _ in hs if str(adh[w[k][0].get("tarama_kodu", k)].get("durum") or "").startswith("🔴")]
        pay = sum(a for k, a in hs if k in kir) / sum(a for _, a in hs)
        b["degerleme"] = (max(0.0, 10 * (1 - 2 * pay)), 10, "🔴 (iyimser üstü): %s" % (", ".join(kir) or "yok"))
    kr = sum(a for _, (p, a) in w.items() if p.get("tur") == "Kripto")
    b["spekulatif"] = (_dogru(100 * kr, 10, 10, 30, 0), 10, "kripto payı %%%s" % n(100 * kr, 1))
    kul = {k: v for k, v in b.items() if v[0] is not None}
    puan = round(100.0 * sum(v[0] for v in kul.values()) / sum(v[1] for v in kul.values()))
    et = "🟢" if puan >= 75 else ("🟡" if puan >= 55 else "🔴")
    return {"puan": puan, "etiket": et, "bilesen": {k: {"puan": round(v[0], 1), "en_cok": v[1], "aciklama": v[2]} for k, v in kul.items()},
            "bulgular": bulgu}


SAGLIK_AD = {"tek_pozisyon": "Tek pozisyon", "cesitlilik": "Çeşitlilik", "sektor": "Tema yoğunluğu", "trend": "Trend sağlığı",
             "zarar_disiplini": "Zarar disiplini", "degerleme": "Değerleme", "spekulatif": "Spekülatif pay"}


def bolumKP(rejim, saglik, kk, tam=False):
    o = ['<div style="border:2px solid #0f2b46;padding:8px 10px;margin:8px 0"><b>🎯 Günün ipucu:</b> <!--IPUCU--></div>']
    if rejim and not rejim.get("hata"):
        d5 = rejim.get("ema50_degisim_5g")
        o.append(f'<p style="margin:6px 0"><b>Piyasa rejimi:</b> {rejim.get("etiket")} · hisselerin %{n(rejim.get("ema50_ustu_yuzde"), 0)}\'i 50G, '
                 f'%{n(rejim.get("sma200_ustu_yuzde"), 0)}\'i 200G ortalamanın üstünde'
                 + (f' (5 günde {"+" if d5 > 0 else ""}{n(d5, 1)} puan, {rejim.get("egilim")})' if sayi(d5) else "")
                 + f' · 52H zirveye yakın {rejim.get("zirveye_yakin")}, dibe yakın {rejim.get("dibe_yakin")}<br>'
                 f'<span style="font-size:12px;color:#555">{html.escape(rejim.get("aciklama") or "")}</span></p>')
    if saglik:
        zayif = sorted(saglik["bilesen"].items(), key=lambda kv: kv[1]["puan"] / kv[1]["en_cok"])[:2]
        o.append(f'<p style="margin:6px 0"><b>Portföy sağlığı:</b> {saglik["etiket"]} <b>{saglik["puan"]}/100</b> · en zayıf: '
                 + "; ".join(f'{SAGLIK_AD.get(k, k)} {n(v["puan"], 0)}/{v["en_cok"]} ({html.escape(v["aciklama"])})' for k, v in zayif) + "</p>")
        if tam:
            o.append(tablo(["Bileşen", "Puan", "Ölçü"], [[SAGLIK_AD.get(k, k), f'{n(v["puan"], 1)} / {v["en_cok"]}', html.escape(v["aciklama"])]
                                                        for k, v in saglik["bilesen"].items()],
                           "Kural sabit (bulten_olustur.py v1.1): %15 tek pozisyon, %30 tema, −%20 zarar, 🔴 adil değer, %10 kripto eşikleri. Eğitim amaçlıdır."))
            if saglik["bulgular"]:
                o.append("<ul>" + "".join(f"<li>{x}</li>" for x in saglik["bulgular"]) + "</ul>")
    if kk and not kk.get("hata"):
        p = []
        for alan, ad_ in (("one_cikanlar", "öne çıkan 3"), ("golge", "gölge: yalnız momentumu güçlü ⭐"), ("adaylar", "⭐ adaylar")):
            z = (kk.get(alan) or {}).get("20") or {}
            if z.get("gozlem"):
                p.append(f'{ad_}: {z["gozlem"]} gözlemde isabet %{n(z["isabet_yuzde"], 0)}, evrene göre ort. {"+" if z["ort_fazla_puan"] > 0 else ""}{n(z["ort_fazla_puan"], 1)} puan')
        if p:
            o.append(f'<p style="margin:6px 0"><b>Koçun karnesi (20 iş günü):</b> ' + " · ".join(p)
                     + f' <span style="font-size:11px;color:#666">({kk.get("tarih")}; hisse başına 20 iş gününde bir gözlem)</span>'
                     + (f'<br><span style="font-size:12px;color:#555">{html.escape(kk["siralama"]["hukum"])}</span>' if (kk.get("siralama") or {}).get("hukum") else "") + "</p>")
    return "".join(o)


def bolumKM(pf, th, ad, bugun=None):
    import datetime as _dt
    bugun = _dt.date.fromisoformat(bugun) if bugun else _dt.date.today()
    adh = {h["kod"]: h for h in (ad or {}).get("hisseler", [])}
    satir = []
    for p in pf.get("pozisyonlar", []):
        if p.get("tur") != "Hisse":
            continue
        k = p.get("tarama_kodu", p["kod"])
        h, a, t = th.get(k) or {}, adh.get(k) or {}, []
        c = h.get("kapanis")
        if sayi(c) and sayi(h.get("h52_zirve")) and h["h52_zirve"] and c >= 0.97 * h["h52_zirve"]:
            t.append("52H zirveye yakın")
        if sayi(c) and sayi(h.get("h52_dip")) and h["h52_dip"] and c <= 1.05 * h["h52_dip"]:
            t.append("52H dibe yakın")
        if sayi(c) and sayi(h.get("sma200")) and c < h["sma200"]:
            t.append("200G altında")
        if sayi(h.get("rsi")) and h["rsi"] >= 70:
            t.append(f"RSI {n(h['rsi'], 0)} (aşırı alım)")
        if sayi(h.get("rsi")) and h["rsi"] <= 30:
            t.append(f"RSI {n(h['rsi'], 0)} (aşırı satım)")
        z = _kz(p)
        if sayi(z) and z <= -15:
            t.append(f"maliyetten {pct(z, 0)}")
        if sayi(z) and z >= 30:
            t.append(f"kârda {pct(z, 0)}")
        if str(a.get("durum") or "").startswith("🔴"):
            t.append("adil değer 🔴")
        olay = []
        for alan, ad_ in (("sonraki_bilanco", "bilanço"), ("sonraki_temettu", "temettü")):
            v = a.get(alan)
            try:
                g = (_dt.date.fromisoformat(str(v)[:10]) - bugun).days
            except ValueError:
                continue
            if 0 <= g <= 21:
                olay.append(f"{ad_} {tr_tarih(str(v))}")
        if t or olay:
            satir.append([tv(k), "<br>".join(t) or "—", ", ".join(olay) or "—", f"<!--PLAN:{k}-->"])
    if not satir:
        return '<p style="margin:6px 0">Karar masası: önümüzdeki hafta için tetik ya da yaklaşan olay yok.</p>'
    return tablo(["Kod", "Tetik", "Yaklaşan olay (21 gün)", "Eğer–ise planı"], satir,
                 "Tetikler kuraldan gelir (52H ±%3/%5, 200G, RSI 70/30, maliyete göre −%15/+%30, adil değer 🔴). "
                 "Plan sütunu koçun önceden düşünme önerisidir; emir değildir.")


KART_AG = {"temel": .25, "degerleme": .25, "teknik": .20, "uyum": .15, "zamanlama": .15}
KART_AD = {"temel": "Temel", "degerleme": "Değerleme", "teknik": "Teknik/trend", "uyum": "Portföye uyum", "zamanlama": "Zamanlama/rejim"}


def karar_karti(kod, th, ad, fs, pf, rejim):
    """Mekanik alt puanlar 0–100 (veri yoksa None) ve ağırlıklı toplam."""
    h = th.get(kod) or {}
    a = {x["kod"]: x for x in (ad or {}).get("hisseler", [])}.get(kod) or {}
    f = ((fs or {}).get("tum") or {}).get(kod) or {}
    p, gerekce = {}, {}
    if f:
        p["temel"] = 0.5 * f.get("buyume", 0) + 0.3 * f.get("nakit", 0) + 0.2 * f.get("borc", 0)
        gerekce["temel"] = f'5 faktör: büyüme {n(f.get("buyume"), 0)}, nakit {n(f.get("nakit"), 0)}, borç {n(f.get("borc"), 0)} (sıra {f.get("sira")})'
    dv = []
    if sayi(f.get("degerleme")):
        dv.append(f["degerleme"])
    if sayi(a.get("potansiyel_yuzde")):
        dv.append(_dogru(a["potansiyel_yuzde"], -30, 0, 50, 100))
    if dv:
        p["degerleme"] = sum(dv) / len(dv)
        gerekce["degerleme"] = (f'adil değer potansiyeli {pct(a.get("potansiyel_yuzde"), 0)} · {html.escape(str(a.get("durum") or "model kapsamı dışında"))}'
                                + (f' · faktör değerleme {n(f.get("degerleme"), 0)}' if f else ""))
    c = h.get("kapanis")
    if sayi(c):
        tk, g = 0, []
        if sayi(h.get("sma200")):
            tk += 30 if c > h["sma200"] else 0
            g.append("200G " + ("üstü" if c > h["sma200"] else "altı"))
        if sayi(h.get("ema50")):
            tk += 25 if c > h["ema50"] else 0
            g.append("50G " + ("üstü" if c > h["ema50"] else "altı"))
        tk += 15 if h.get("sma50_sma200_ustu") else 0
        r = h.get("rsi")
        if sayi(r):
            tk += 15 if 40 <= r <= 65 else (5 if r < 30 else (0 if r > 75 else 8))
            g.append(f"RSI {n(r, 0)}")
        tk += 15 if h.get("macd_yukseliyor") else 0
        p["teknik"], gerekce["teknik"] = tk, ", ".join(g)
    w = _agirliklar(pf or {})
    mevcut = sum(x for kk_, (pp, x) in w.items() if pp.get("tarama_kodu", kk_) == kod)
    sek = a.get("sektor")
    sek_pay = sum(x for kk_, (pp, x) in w.items() if sek and (pp.get("sektor") == sek or
                  ({y["kod"]: y for y in (ad or {}).get("hisseler", [])}.get(pp.get("tarama_kodu", kk_)) or {}).get("sektor") == sek))
    p["uyum"] = max(0.0, 100 - (40 if mevcut >= 0.10 else 0) - (30 if sek_pay >= 0.30 else (15 if sek_pay >= 0.20 else 0)))
    gerekce["uyum"] = f'portföyde %{n(100 * mevcut, 1)}; aynı sektör ({html.escape(str(sek or "?"))}) %{n(100 * sek_pay, 1)}'
    if rejim and not rejim.get("hata"):
        z = {"🟢": 80, "🟡": 60, "🔴": 40}.get(str(rejim.get("etiket"))[:1], 50)
        g = [str(rejim.get("etiket"))]
        if sayi(h.get("rsi")) and h["rsi"] > 70:
            z -= 20
            g.append("RSI>70: kovalama riski")
        if sayi(h.get("gunluk_yuzde")) and h["gunluk_yuzde"] > 5:
            z -= 10
            g.append("bugün +%5 üstü")
        p["zamanlama"], gerekce["zamanlama"] = max(0, z), ", ".join(g)
    kul = {k: v for k, v in p.items() if v is not None}
    top = round(sum(v * KART_AG[k] for k, v in kul.items()) / sum(KART_AG[k] for k in kul)) if kul else None
    return {"kod": kod, "alt": {k: round(v) for k, v in kul.items()}, "gerekce": gerekce, "mekanik": top,
            "olay": {"bilanco": a.get("sonraki_bilanco"), "temettu": a.get("sonraki_temettu")}}


def bolumKK(kodlar, th, ad, fs, pf, rejim, kn=None):
    o = []
    for kod in kodlar:
        k = karar_karti(kod, th, ad, fs, pf, rejim)
        o.append(f'<div style="border:1px solid #b9c6d4;padding:6px 8px;margin:8px 0"><b>🗂️ Karar kartı: {tv(kod)}</b> · mekanik puan '
                 f'<b>{k["mekanik"] if k["mekanik"] is not None else "veri yok"}/100</b> · süreç puanı <!--SUREC:{kod}-->/100 · '
                 f'<b>toplam <!--TOPLAM:{kod}-->/100</b>')
        o.append(tablo(["Boyut", "Puan", "Dayanak"], [[KART_AD[x], str(k["alt"].get(x, "veri yok")), k["gerekce"].get(x, "veri yok")] for x in KART_AG]))
        h = ((kn or {}).get("hisseler") or {}).get(kod)
        if h:
            o.append('<p style="margin:4px 0"><b>Geçmiş kanıt (puana girmez):</b> '
                     + ("; ".join(_kanit_cumle(kn, x) for x in h["durum"]) or "bugün sınanmış bir durum yok")
                     + f'. 20 günlük olağan aralık {pct(h["aralik20"][0], 0)} … {pct(h["aralik20"][2], 0)}, olağan geri çekilme {pct(h["gurultu20"], 0)}.</p>')
        o.append(f"<!--KART:{kod}--></div>")
    return "".join(o)


def termometre(latest, ad):
    """Döngü termometresi — kodla ölçülebilen 4 gösterge (1 = soğuk/korku/ucuz, 10 = sıcak/coşku/pahalı)."""
    r = (latest or {}).get("rejim") or {}
    g = {}
    if sayi(r.get("ema50_ustu_yuzde")):
        g["genislik"] = (_dogru(r["ema50_ustu_yuzde"], 0, 1, 80, 10), f'50G üstü %{n(r["ema50_ustu_yuzde"], 0)}')
    if sayi(r.get("rsi70_ustu_yuzde")) and sayi(r.get("rsi30_alti_yuzde")):
        f_ = r["rsi70_ustu_yuzde"] - r["rsi30_alti_yuzde"]
        g["rsi"] = (_dogru(f_, -20, 1, 20, 10), f'RSI>70 %{n(r["rsi70_ustu_yuzde"], 1)} − RSI<30 %{n(r["rsi30_alti_yuzde"], 1)}')
    if sayi(r.get("zirveye_yakin")) and sayi(r.get("dibe_yakin")) and (r["zirveye_yakin"] + r["dibe_yakin"]):
        o_ = r["zirveye_yakin"] / (r["zirveye_yakin"] + r["dibe_yakin"])
        g["zirve_dip"] = (_dogru(o_, 0, 1, 1, 10), f'zirveye yakın {r["zirveye_yakin"]} / dibe yakın {r["dibe_yakin"]}')
    oran = sorted(h["fk"] / h["fk_5y_ortanca"] for h in (ad or {}).get("hisseler", [])
                  if sayi(h.get("fk")) and sayi(h.get("fk_5y_ortanca")) and h["fk"] > 0 and h["fk_5y_ortanca"] > 0)
    if len(oran) >= 10:
        m = oran[len(oran) // 2]
        g["degerleme"] = (_dogru(m, 0.6, 1, 1.4, 10), f'BIST100 medyan F/K ÷ 5 yıl ortancası = {n(m, 2)} ({len(oran)} hisse)')
    if not g:
        return None
    return {"kod_puani": round(sum(v[0] for v in g.values()) / len(g), 1), "gosterge": {k: (round(v[0], 1), v[1]) for k, v in g.items()}}


TERM_AD = {"genislik": "Genişlik", "rsi": "RSI dağılımı", "zirve_dip": "Zirve/dip dengesi", "degerleme": "Değerleme (F/K)"}


def bolumAY(pf, latest, ad):
    o = []
    rl = pf.get("reel") or {}
    oz = rl.get("ozet")
    if oz:
        o.append(f'<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">💰 Reel getiri karnesi</h3><p style="margin:6px 0">Açık pozisyonlar ilk alımdan bu yana '
                 f'{pct(oz["getiri_yuzde"], 1)} · aynı dönemde TÜFE %{n(oz["tufe_yuzde"], 1)} · <b>reel {pct(oz["reel_yuzde"], 1)}</b>'
                 + (f' · brüt mevduat ≈%{n(oz["mevduat_yuzde"], 1)}' if sayi(oz.get("mevduat_yuzde")) else "")
                 + f' · TÜFE\'yi yenen: {oz["tufe_yenen"]}/{oz["pozisyon"]}</p>')
        o.append(tablo(["Kod", "Gün", "Getiri", "TÜFE", "Reel", "Reel TL", "Mevduat ≈"],
                       [[html.escape(x["kod"]), str(x["gun"]), pct(x["getiri_yuzde"], 1), "%" + n(x["tufe_yuzde"], 1), pct(x["reel_yuzde"], 1),
                         pct_tl(x.get("reel_tl")),
                         ("%" + n(x["mevduat_yuzde"], 1)) if sayi(x.get("mevduat_yuzde")) else "—"] for x in rl.get("pozisyonlar", [])],
                       html.escape(rl.get("not", "")) + " <!--REEL_TUIK-->"))
    dv = pf.get("davranis") or {}
    if dv.get("kapali_tur"):
        o.append('<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">🧠 Davranış karnesi</h3>')
        o.append(tablo(["Ölçü", "Değer"], [
            ["Kapanan tur / isabet", f'{dv["kapali_tur"]} · %{n(dv.get("isabet_yuzde"), 0)} ({dv["kazanan"]} kazanan, {dv["kaybeden"]} kaybeden)'],
            ["Ort. kazanç / kayıp", f'{pct(dv.get("ort_kazanc_yuzde"), 1)} / {pct(dv.get("ort_kayip_yuzde"), 1)} · ödül/risk {n(dv.get("odul_risk"), 2)}'],
            ["Medyan elde tutma (gün)", f'kazanan {dv.get("medyan_gun_kazanan", "—")} · kaybeden {dv.get("medyan_gun_kaybeden", "—")}'],
            ["Kâr/zarar gerçekleştirme oranı", f'%{n(dv.get("pgr_yuzde"), 0)} / %{n(dv.get("plr_yuzde"), 0)}'],
            ["İşlem temposu", f'son 30 gün {dv["islem_son30"]} · son 90 gün {dv["islem_son90"]} · aynı gün al-sat {dv["ayni_gun_al_sat"]}']],
            html.escape(dv.get("not", ""))))
        if dv.get("bulgular"):
            o.append("<ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in dv["bulgular"]) + "</ul>")
        o.append("<!--DAVRANIS_YORUM-->")
    t = termometre(latest, ad)
    if t:
        o.append(f'<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">🌡️ Döngü termometresi</h3><p style="margin:6px 0">Kodla ölçülen 4 gösterge: '
                 f'<b>{n(t["kod_puani"], 1)}/10</b> (1 soğuk-korku-ucuz · 10 sıcak-coşku-pahalı) · koçun nihai puanı <!--TERMO--></p>')
        o.append(tablo(["Gösterge", "Puan (1–10)", "Ölçü"], [[TERM_AD[k], n(v[0], 1), html.escape(v[1])] for k, v in t["gosterge"].items()],
                       "Howard Marks'ın 'döngünün neresindeyiz' sorusundan uyarlandı; eşikler sınanmamıştır, eğitim amaçlıdır."))
    return "".join(o)


# ── Kanıt Masası (kanit_motoru.py → data/kanit.json; portföyle birleştirme yalnız burada, yerelde) ──
KANIT_IKON = {"güçlü ↑": "🟢🟢", "orta ↑": "🟢", "güçlü ↓": "🔴🔴", "orta ↓": "🔴"}


def _kanit_cumle(kn, ad_):
    """Bir durumun 20 günlük geçmiş sonucu, tek satır."""
    d = kn["durumlar"][ad_]
    z, t = d.get("20") or {}, ((kn.get("taban") or {}).get("20") or {}).get("gecti_yuzde")
    if d["karar"] not in KANIT_IKON:
        return f'⚪ {html.escape(d["ad"])}: {d["karar"]}'
    return (f'{KANIT_IKON[d["karar"]]} {html.escape(d["ad"])}: 20 günde ortalama {pct(z["ort_fazla"], 1).replace("%", "")} puan, '
            f'%{n(z["gecti_yuzde"], 0)} ortalamayı geçti (sıradan hisse %{n(t, 0)})')


def terazi(kod, kn, ad, fs):
    """(lehte, aleyhte, puan). Kanıt satırları ölçülmüştür; adil değer/faktör henüz sınanmadı (*).
    Puan: kanıt her yönde yalnız EN GÜÇLÜSÜYLE sayılır (güçlü 2, orta 1; zirve ile momentum aynı şeyi iki kez saymasın), * ±1."""
    h = kn["hisseler"].get(kod) or {}
    art, eks, guc = [], [], {"↑": 0, "↓": 0}
    for x in h.get("durum", []):
        k = kn["durumlar"][x]
        if k["karar"] in KANIT_IKON:
            yon = k["karar"][-1]
            (art if yon == "↑" else eks).append(k["ad"])
            guc[yon] = max(guc[yon], 2 if k["karar"].startswith("güçlü") else 1)
    a = {x["kod"]: x for x in (ad or {}).get("hisseler", [])}.get(kod) or {}
    if str(a.get("durum") or "")[:1] in ("🟢", "⭐"):
        art.append("adil değer ucuz*")
    elif str(a.get("durum") or "").startswith("🔴"):
        eks.append("adil değer pahalı*")
    tum = (fs or {}).get("tum") or {}
    sira = (tum.get(kod) or {}).get("sira")
    if sira and tum:
        if sira <= len(tum) / 4:
            art.append(f"5 faktörde ilk çeyrek* ({sira}.)")
        elif sira > 3 * len(tum) / 4:
            eks.append(f"5 faktörde son çeyrek* ({sira}.)")
    yildiz = sum("*" in x for x in art) - sum("*" in x for x in eks)
    return art, eks, guc["↑"] - guc["↓"] + yildiz


def bagimlilik(pf, kn):
    """BIST hisselerinin haftalık getirilerinden: kaç bağımsız bahis, risk payları, birlikte oynayan çiftler."""
    w = {}
    for kod, (p, x) in _agirliklar(pf).items():
        k = p.get("tarama_kodu", kod)
        if p.get("tur") == "Hisse" and len([1 for r in (kn["hisseler"].get(k) or {}).get("haftalik", []) if r is not None]) >= 26:
            w[k] = w.get(k, 0) + x
    if len(w) < 3:
        return None
    top = sum(w.values())
    w = {k: v / top for k, v in w.items()}
    R = {k: kn["hisseler"][k]["haftalik"] for k in w}

    def kov(a, b):
        c = [(x, y) for x, y in zip(R[a], R[b]) if x is not None and y is not None]
        if len(c) < 26:
            return 0.0
        ma, mb = sum(x for x, _ in c) / len(c), sum(y for _, y in c) / len(c)
        return sum((x - ma) * (y - mb) for x, y in c) / (len(c) - 1)

    K = {(a, b): kov(a, b) for a in w for b in w}
    sd = {k: K[k, k] ** .5 for k in w}
    var = sum(w[a] * w[b] * K[a, b] for a in w for b in w)
    if var <= 0 or not all(sd.values()):
        return None
    pay = {a: w[a] * sum(w[b] * K[a, b] for b in w) / var for a in w}
    kod = sorted(w)
    cift = sorted(((K[a, b] / sd[a] / sd[b], a, b) for i, a in enumerate(kod) for b in kod[i + 1:]), reverse=True)
    return {"hisse": len(w), "bahis": sum(w[k] * sd[k] for k in w) ** 2 / var, "agirlik": w, "risk": pay, "cift": cift}


def bolumKN(kn, pf, ad, fs, veri_tarihi=None, tam=False):
    if not kn or not kn.get("hisseler"):
        return ""
    o = []
    if veri_tarihi and kn.get("tarih") != veri_tarihi:
        o.append(f'<p style="margin:6px 0;color:#c0392b">Kanıt dosyası {tr_tarih(kn["tarih"])} tarihli; bugünün durumu yansımamış olabilir.</p>')
    portfoy = list(dict.fromkeys(p.get("tarama_kodu", p["kod"]) for p in pf.get("pozisyonlar", []) if p.get("tur") == "Hisse"))
    satir = []
    for k in portfoy:
        h = kn["hisseler"].get(k)
        if not h:
            continue
        art, eks, fark = terazi(k, kn, ad, fs)
        satir.append((fark, [tv(k), "🟢 lehte ağır" if fark >= 2 else ("🔴 aleyhte ağır" if fark <= -2 else "🟡 karışık / nötr"),
                             "<br>".join(["＋ " + html.escape(x) for x in art] + ["－ " + html.escape(x) for x in eks]) or "—",
                             f'{h["guc6ay"]}/100' if sayi(h.get("guc6ay")) else "—",
                             f'{pct(h["aralik20"][0], 0)} … {pct(h["aralik20"][2], 0)}', pct(h["gurultu20"], 0)]))
    if satir:
        satir.sort(key=lambda x: x[0])
        o.append(tablo(["Kod", "Terazi", "Gerekçe", "6 ay güç", "20 günlük olağan aralık", "Olağan geri çekilme"], [r for _, r in satir],
                       "Terazi: güçlü kanıt 2, orta kanıt 1, * işaretliler 1 puan; fark ≥2 ise ağır. Al/sat sinyali değildir. * henüz geçmişle sınanmadı. "
                       "6 ay güç: likit hisseler içinde getiri sırası (100 = en güçlü). Olağan aralık: her 10 dönemin 8'inde fiyat bu bantta kaldı. "
                       "Olağan geri çekilme: 20 günde görülen en derin düşüşün ortancası; vazgeçme çizgin bundan yakınsa yarı ihtimalle sıradan dalgalanma tetikler."))
    b = bagimlilik(pf, kn)
    if b:
        asan = sorted(((b["risk"][k] - b["agirlik"][k], k) for k in b["agirlik"]), reverse=True)[:2]
        cift = [f'{tv(x)}–{tv(y)} ({n(r, 2)})' for r, x, y in b["cift"][:3] if r >= 0.6]
        o.append(f'<p style="margin:6px 0"><b>Gerçekte kaç ayrı bahis?</b> {b["hisse"]} BIST hissen, birlikte oynadıkları için '
                 f'<b>{n(b["bahis"], 1)} bağımsız bahis</b> gibi davranıyor. Riski ağırlığından fazla olan: '
                 + ", ".join(f'{tv(k)} (ağırlık %{n(100 * b["agirlik"][k], 0)}, risk %{n(100 * b["risk"][k], 0)})' for f_, k in asan if f_ > 0.01)
                 + (". Neredeyse aynı bahis: " + ", ".join(cift) if cift else "")
                 + '. <span style="font-size:11px;color:#666">(yalnız BIST hisseleri, son 1 yıl haftalık)</span></p>')
    # portföy dışı radar: ölçülmüş lehte kanıt var, aleyhte hiçbir gerekçe yok
    aday = []
    for k, h in kn["hisseler"].items():
        if k in portfoy or not h.get("likit"):
            continue
        art, eks, puan = terazi(k, kn, ad, fs)
        if not eks and puan >= 2 and any("*" not in x for x in art):
            aday.append((-puan, -(h.get("guc6ay") or 0), k, art, h))
    if aday:
        o.append('<p style="margin:8px 0 2px"><b>🔭 Portföy dışı inceleme listesi</b> (ölçülmüş lehte kanıt var, aleyhte gerekçe yok)</p><ul style="margin:2px 0">'
                 + "".join(f'<li>{tv(k)}: {html.escape(", ".join(art))} · olağan aralık {pct(h["aralik20"][0], 0)} … {pct(h["aralik20"][2], 0)}</li>'
                           for _, _, k, art, h in sorted(aday, key=lambda x: x[:3])[:5]) + "</ul>")
    else:
        o.append('<p style="margin:6px 0">🔭 Portföy dışında bugün bütün ölçütleri karşılayan hisse yok.</p>')
    bugun = {x for k in portfoy for x in (kn["hisseler"].get(k) or {}).get("durum", [])}
    goster = [k for k in kn["durumlar"] if tam or (k in bugun and kn["durumlar"][k]["karar"] in KANIT_IKON)]
    if goster:
        o.append(f'<p style="margin:8px 0 2px"><b>{"Bütün durumların 5 yıllık karnesi" if tam else "Bugün portföyünde görülen durumların 5 yıllık karnesi"}</b></p>'
                 '<ul style="margin:2px 0">' + "".join(f"<li>{_kanit_cumle(kn, k)}</li>" for k in goster) + "</ul>")
    o.append('<div style="font-size:11px;color:#666;margin:4px 0 10px">Puan = aynı gün likit BIST hisselerinin ortalamasına göre fark; alım ertesi gün kapanıştan varsayılır. '
             "🟢🟢/🔴🔴 güçlü, 🟢/🔴 orta kanıt. İşlem maliyeti ve borsadan çıkan hisseler yok. Geçmiş geleceği garanti etmez; yatırım tavsiyesi değildir.</div>")
    return "".join(o)


def bolum7d_kural(kn, pf):
    """7a/7b altı: iki kuralın yan yana karnesi + Güç Kırılımı (deneme) tablosu."""
    iz = (kn or {}).get("izleme") or {}
    if not iz.get("guc_kirilimi"):
        return ""

    def olcu(z):
        return f'{z["sinyal"]} sinyal, {z["gecen"]} tanesi ortalamayı geçti, ort. {pct(z["ort_fazla"], 1).replace("%", "")} puan' if z.get("sinyal") else "henüz sonuç yok"

    def canli(k):
        c = (kn.get("canli") or {}).get(k)
        if not c:
            return "veri yok"
        return (f'<b>{c["hukum"]}</b> · güven %{c["guven"]}<br>{c["sonuclanan"]} sonuçlandı, {c["toplam"] - c["sonuclanan"] - c["veri_yok"]} bekliyor'
                + (f'; {c["gecen"]} tanesi geçti, ort. {pct(c["ort_fazla"], 1).replace("%", "")} puan' if c["sonuclanan"] else "")
                + (f'<br>sonraki kontrol: {c["sonraki_kontrol"]} sonuç' if c.get("sonraki_kontrol") else ""))

    satir = []
    for ad_, k in (("🐺 Bozkurt (dipten dönüş)", "bozkurt"), ("🚀 Güç kırılımı (deneme)", "guc_kirilimi")):
        d, z = kn["durumlar"][k], (kn["durumlar"][k].get("20") or {})
        satir.append([ad_, f'{d["karar"]}<br>{z.get("gozlem", 0)} sinyal, ort. {pct(z.get("ort_fazla"), 1).replace("%", "")} puan',
                      olcu(iz[k]["son60"]), canli(k)])
    o = ['<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">⚖️ Kural karnesi: Bozkurt ve Güç Kırılımı</h3>',
         tablo(["Kural", "5 yıl (20 gün sonra)", "Son 60 iş günü", f'Canlı ({tr_tarih(kn["canli_ilk"])} sonrası)'], satir,
               "Puan = likit BIST hisselerinin ortalamasına göre fark. Bozkurt satırı kuralın çekirdeğidir (yalnız MACD dönüşü; en likit hisseler), bu yüzden 7c ile sayısı farklıdır. "
               "Güç kırılımı geçmişe bakılarak seçildi; geçmiş sonucu iyimserdir, asıl hakem Canlı sütunudur. "
               "Güven = kuralın maliyetten sonra gerçekten avantajlı olma olasılığı (geçmişin yarısı + canlı sonuç). Eleme en erken 30, güvenilir hükmü en erken 100 sonuçla verilir."),
         '<h3 style="font-size:14px;color:#0f2b46;margin:14px 0 6px">7h · 🚀 Güç Kırılımı (deneme)</h3>',
         '<p style="margin:6px 0">Kural: 52 haftanın en yüksek kapanışı, 6 aylık getiride ilk %30, 50G &gt; 200G ve son 3 günde %5\'lik sıçrama yok (kovalamama şartı).</p>']
    g = kn.get("genislik50_yuzde")
    if sayi(g):
        o.append(f'<p style="margin:6px 0"><b>Ortam:</b> likit hisselerin %{n(g, 0)}\'i 50 günlük ortalamanın üstünde. '
                 + ("Kural geçmişte en iyi bu ortamda çalıştı." if g >= 60 else "Kuralın avantajı geçmişte %60 ve üstünde toplanmıştı; bu ortamda belirgin avantaj görülmedi.") + "</p>")
    o.append('<p style="margin:6px 0;font-size:12px;color:#555"><b>Zayıf yanları (10 yıllık stres sınaması, 22.12.2026):</b> kazanç az sayıda büyük yükselişten gelir '
             '(en iyi %5 çıkarılınca avantaj eksiye döner); 5 gün geç girişte yarıya iner; en likit 100 hissede zayıftır (+0,8 puan).</p>')
    portfoy = {p.get("tarama_kodu", p["kod"]) for p in (pf or {}).get("pozisyonlar", [])}
    liste = iz["guc_kirilimi"]["liste"]
    satir = [[tr_tarih(s["sinyal"]), tv(s["kod"]) + (" 🔵" if s["kod"] in portfoy else ""),
              "🟢 BUGÜN" if s["sinyal"] == kn["tarih"] else f'{s["gun"]} gün', pct(s["getiri"], 1) if sayi(s["getiri"]) else "—",
              pct(s["fazla"], 1).replace("%", "") if sayi(s["fazla"]) else "—", "⚠️ 50G altına indi" if s["ort50_alti"] else ("trend sürüyor" if s["gun"] < 5 else "trend sürüyor; yeni giriş için geç")] for s in liste[:8]]
    o.append(tablo(["Sinyal", "Kod", "Süre", "Getiri", "Ortalamaya göre puan", "Durum"], satir,
                   "Getiri sinyalin ertesi günü kapanışından. ⚠️ = iki gündür 50 günlük ortalamanın altında: kırılım bozulmuş. 🔵 portföyde. Al/sat sinyali değildir; yatırım tavsiyesi değildir.")
             if satir else '<p style="margin:6px 0">Son 60 iş gününde sinyal yok.</p>')
    return "".join(o)


def kontrol_bildirimi(kn, bugun):
    """Canlı karne bir kontrol noktasını son 7 günde geçtiyse Koç Paneli'nin başına bildirim."""
    import datetime as _dt
    ad_ = {"bozkurt": "Bozkurt kuralı", "guc_kirilimi": "Güç Kırılımı"}
    o = []
    for k, c in ((kn or {}).get("canli") or {}).items():
        for y in (c.get("kontroller") or [])[-1:]:
            if bugun and 0 <= (_dt.date.fromisoformat(bugun) - _dt.date.fromisoformat(y["tarih"])).days <= 7:
                o.append(f'<div style="border:2px solid #b7791f;padding:8px 10px;margin:8px 0"><b>🔔 {ad_.get(k, k)}: {y["esik"]} canlı sinyal sonuçlandı → {y["hukum"]}</b><br>'
                         f'{y["gecen"]}/{y["sonuclanan"]} tanesi ortalamayı geçti, ort. {pct(y["ort_fazla"], 1).replace("%", "")} puan, güven %{y["guven"]}. '
                         + {"güvenilir": "Kural canlıda da avantajını korudu; karar masasında dikkate alınabilir.", "elendi": "Kural canlıda avantaj göstermedi; bırakılması önerilir."}
                         .get(y["hukum"], "Sonuç henüz iki yöne de kesin değil; izleme sürüyor.") + "</div>")
    y = (kn or {}).get("model_izleme")                # Chronos-2 sessiz izlemesi: yalnız 26/52/78. sonuçta görünür
    if y and bugun and 0 <= (_dt.date.fromisoformat(bugun) - _dt.date.fromisoformat(y["tarih"])).days <= 7:
        o.append(f'<div style="border:2px solid #b7791f;padding:8px 10px;margin:8px 0"><b>🔔 Chronos-2 izlemesi: {y["esik"]} haftalık tahmin sonuçlandı → {y["hukum"]}</b><br>'
                 f'Sıra korelasyonu {pct(y["ic"], 3).replace("%", "")}, en zayıf bulduğu %20 ortalamaya göre {pct(y["alt20"], 1).replace("%", "")} puan. '
                 + {"aday": "\"Uzak dur\" uyarısı olarak bültene alınsın mı? Karar Alpay'ın.", "bırak": "Avantaj göstermedi; izlemenin silinmesi önerilir."}
                 .get(y["hukum"], "Karar için erken; izleme sürüyor.") + "</div>")
    return "".join(o)


def bolum(ad, icerik):
    return f"<!--BOLUM:{ad}-->{icerik}<!--/BOLUM:{ad}-->\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Akşam bülteni tabloları (yerel; repoya yazmaz)")
    for a in ("latest", "bulten-girdi", "portfoy", "adil", "faktor", "sepet", "abd", "kap"):
        ap.add_argument("--" + a)
    ap.add_argument("--nvo-kapanis", type=float)
    ap.add_argument("--nvo-onceki", type=float)
    ap.add_argument("--usdtry", type=float)
    ap.add_argument("--tam-k5", action="store_true", help="haftanın ilk iş günü tam gösterim")
    ap.add_argument("--koc-karnesi", help="data/koc_karnesi.json")
    ap.add_argument("--kanit", help="data/kanit.json (kanit_motoru.py)")
    ap.add_argument("--tedbir", help="data/tedbir.json (kap_tarama.py)")
    ap.add_argument("--karar-masasi", action="store_true", help="haftanın son iş günü: karar masası + sağlık ayrıntısı")
    ap.add_argument("--karar-karti", help="virgülle kodlar (Alpay'ın 'KOÇ: karar KOD' yanıtları)")
    ap.add_argument("--aylik", action="store_true", help="aylık karne günü: reel getiri, davranış, termometre")
    ap.add_argument("--bugun", help="YYYY-AA-GG (test)")
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args(argv)
    if a.cikti.startswith("data/") or "/data/" in a.cikti:
        sys.exit("GİZLİLİK: çıktı data/ altına yazılamaz")
    latest, bg, pf = yukle(a.latest) or {}, yukle(a.bulten_girdi) or {}, yukle(a.portfoy)
    if not pf:
        sys.exit("portföy hesabı (--portfoy) okunamadı")
    th = {h["kod"]: h for h in latest.get("tum_hisseler", [])}
    tp = bg.get("teknik_plan") or {}
    abd, kap = yukle(a.abd), yukle(a.kap)
    kn, td = yukle(a.kanit), aktif_tedbir(yukle(a.tedbir))
    parca = [bolum("3", bolum3(pf, th, tp, kap, abd, a.nvo_kapanis, a.nvo_onceki, a.usdtry, td)),
             bolum("4", bolum4(pf, tp, abd, a.nvo_kapanis))]
    parca.append(bolum("7abc", bolum7abc(bg, pf, latest.get("hisse_sayisi", "—"), td) if bg.get("emir_bozkurt") else
                       '<p>Hazır hesap (bulten_girdi.json) yok — 7a/7b/7c görev talimatındaki ESKİ YÖNTEMLE yazılır.</p>'))
    try:
        parca[-1] = parca[-1].replace("<!--/BOLUM:7abc-->", bolum7d_kural(kn, pf) + "<!--/BOLUM:7abc-->")
    except Exception as e:  # noqa: BLE001 — kural karnesi ana tabloları bozmaz
        print("UYARI kural karnesi:", e)
    ad, fs, ms = yukle(a.adil), yukle(a.faktor), yukle(a.sepet)
    parca.append(bolum("7g", bolum7g(ad, pf) if ad else '<p>Adil değer: bugün üretilmedi</p>'))
    parca.append(bolum("K4", bolumK4(ad, kn, fs) if ad else ""))
    parca.append(bolum("K5", bolumK5(fs, ms, pf, a.tam_k5) if fs and ms else ""))
    rejim = latest.get("rejim")
    saglik = None
    try:
        saglik = saglik_puani(pf, th, ad)
    except Exception as e:  # noqa: BLE001 — panel ana tabloları bozmaz
        print("UYARI sağlık puanı:", e)
    bildirim = ""
    try:
        bildirim = kontrol_bildirimi(kn, latest.get("tarih"))
    except Exception as e:  # noqa: BLE001
        print("UYARI kontrol bildirimi:", e)
    parca.append(bolum("KP", bildirim + bolumKP(rejim, saglik, yukle(a.koc_karnesi), a.karar_masasi)))
    if a.karar_masasi:
        parca.append(bolum("KM", bolumKM(pf, th, ad, a.bugun)))
    if a.karar_karti:
        parca.append(bolum("KK", bolumKK([k.strip().upper() for k in a.karar_karti.split(",") if k.strip()], th, ad, fs, pf, rejim, kn)))
    try:
        parca.append(bolum("KN", bolumKN(kn, pf, ad, fs, latest.get("tarih"), a.karar_masasi)))
    except Exception as e:  # noqa: BLE001 — kanıt bölümü ana tabloları bozmaz
        print("UYARI kanıt masası:", e)
    if a.aylik:
        parca.append(bolum("AY", bolumAY(pf, latest, ad)))
    metin = "".join(parca)
    with open(a.cikti, "w", encoding="utf-8") as f:
        f.write(metin)
    print("YAZILDI:", a.cikti, "| bayt:", len(metin.encode("utf-8")),
          "| bölümler:", ", ".join(f'{p[10:p.index("-->")]}={len(p.encode("utf-8"))}' for p in parca))


if __name__ == "__main__":
    main()
