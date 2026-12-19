#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
araclar/bulten_olustur.py  v1.0  (2026-12-08) — akşam bülteninin KURALLI tablolarını hazır HTML olarak üretir.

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
K4 (öne çıkan 3 hisse; koç cümlesi için <!--KOC:KOD--> yer tutucusu), K5 (faktör/sepet; --tam-k5 ile tam gösterim).
"""
import argparse
import html
import json
import sys

SURUM = "1.0"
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


def bolum3(pf, th, tp, kap, abd, nvo_kap, nvo_onc, usdtry):
    satir, sirali = [], []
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
        if p.get("yeni_pozisyon"):
            notlar.insert(0, "🆕 yeni pozisyon")
        s = sicaklik(g, konum, bool(bugun_kap))
        sirali.append((("🔥", "🟡", "⚪").index(s), -(abs(g) if sayi(g) else 0),
                       [s, kod_h, kap_s, pct(g), "%" + n(p.get("pay_yuzde")) if sayi(p.get("pay_yuzde")) else "—",
                        n(ort, 3 if sayi(ort) and ort < 10 else 2), pct(kz), " · ".join(notlar) or "—"]))
    satir = [r for _, _, r in sorted(sirali, key=lambda x: (x[0], x[1]))]
    o = tablo(["Sıc.", "Kod", "Kapanış", "Günlük %", "Ağırlık %", "Ort. Maliyet", "Maliyete Göre K/Z %", "Katalizör"], satir,
              "Kapanış: GitHub taraması (BIST) · NVO: ABD kapanışı, K/Z TL bazında USD/TRY ile. Ağırlık %: dosyanın \"DB - VEri\" payı. "
              "K/Z %: bugünkü kapanış ÷ ortalama maliyet. Sıcaklık ve katalizör otomatik ön dolumdur (|günlük| ≥%5 veya bugün KAP → 🔥; "
              "≥%2 veya 52H dibe ≤%2 → 🟡); model gerekirse düzeltir.")
    ap = (pf.get("toplam") or {}).get("aktif_portfoy") or {}
    m, a = (ap.get("maliyet_tl") or {}).get("Toplam"), (ap.get("aktif_tl") or {}).get("Toplam")
    if sayi(m) and sayi(a):
        o += (f'<p style="margin:6px 0"><b>Portföy toplamı</b> ("Aktif Portföy" özeti, dosya değerleri): maliyet <b>{n(m, 0)} TL</b> · '
              f'güncel <b>{n(a, 0)} TL</b> · K/Z {pct(ap.get("kz_yuzde"), 1)} ({n(ap.get("kz_tl"), 0)} TL)</p>')
    return o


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
def bolum7abc(bg, pf, hisse_sayisi):
    eb = bg.get("emir_bozkurt") or {}
    o = []
    toplam = eb.get("toplam_sinyal", 0)
    o.append(f'<p style="margin:6px 0">Tüm BIST tarandı ({hisse_sayisi} hisse). Kural: aşırı satım + dönüş teyidi + hacim patlaması, '
             f'düşen bıçak ve sermaye işlemi hariç, bb_alt&gt;0 ve piyasa değeri ≥1 mlr TL güvenlik filtreleriyle. <b>Bugün {toplam} alım sinyali.</b></p>')

    def sinyal_tablosu(liste, temel):
        satir = []
        for s in liste:
            satir.append([tv(s["kod"]), html.escape(str(s.get("temel") or temel)),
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
        satir.append([tr_tarih(r["ilk_sinyal"]), tv(r["kod"]) + mavi, html.escape(r.get("grup") or "—"), n(r.get("sinyal_gunu_kapanis")),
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
                 f'ortalama getiri {pct(oz.get("ortalama_getiri_yuzde"))}. En iyi: {eniyi.get("kod", "—")} '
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
def bolumK4(ad):
    o = []
    for x in (ad.get("one_cikanlar") or [])[:3]:
        o.append(f'<div style="margin:8px 0"><b>{tv(x["kod"])}</b> · {html.escape(str(x.get("sektor")))} · {"⭐" if x.get("aday") else "🟢"} · '
                 f'{n(x.get("kapanis"))} → baz {n(x.get("adil_baz"))} ({pct(x.get("potansiyel_yuzde"), 1)}) · bant {n(x.get("adil_kotumser"))}–{n(x.get("adil_iyimser"))}'
                 + "<ul>" + "".join(f"<li>{html.escape(a)}</li>" for a in (x.get("one_cikan_alanlar") or [])[:3]) + "</ul>"
                 + (f'<div style="font-size:12px">Dikkat: {html.escape(x["uyarilar"][0])}</div>' if x.get("uyarilar") else "")
                 + f'<div style="font-size:12px">Koç: <!--KOC:{x["kod"]}--></div></div>')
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
    parca = [bolum("3", bolum3(pf, th, tp, kap, abd, a.nvo_kapanis, a.nvo_onceki, a.usdtry)),
             bolum("4", bolum4(pf, tp, abd, a.nvo_kapanis))]
    parca.append(bolum("7abc", bolum7abc(bg, pf, latest.get("hisse_sayisi", "—")) if bg.get("emir_bozkurt") else
                       '<p>Hazır hesap (bulten_girdi.json) yok — 7a/7b/7c görev talimatındaki ESKİ YÖNTEMLE yazılır.</p>'))
    ad = yukle(a.adil)
    parca.append(bolum("7g", bolum7g(ad, pf) if ad else '<p>Adil değer: bugün üretilmedi</p>'))
    parca.append(bolum("K4", bolumK4(ad) if ad else ""))
    fs, ms = yukle(a.faktor), yukle(a.sepet)
    parca.append(bolum("K5", bolumK5(fs, ms, pf, a.tam_k5) if fs and ms else ""))
    metin = "".join(parca)
    with open(a.cikti, "w", encoding="utf-8") as f:
        f.write(metin)
    print("YAZILDI:", a.cikti, "| bayt:", len(metin.encode("utf-8")),
          "| bölümler:", ", ".join(f'{p[10:p.index("-->")]}={len(p.encode("utf-8"))}' for p in parca))


if __name__ == "__main__":
    main()
