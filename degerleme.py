#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
degerleme.py  v2.2  (2026-12-19)  — BIST100 + likit BIST100 dışı adil değer (otomatik, manuel dokunuş yok)

Her akşam ana taramadan sonra GitHub Actions'ta çalışır:
  - TradingView tarama API'sinden (tv_tarayici.py) BIST100 üyeleri + tüm BIST (~620 hisse, eş grup
    ortancaları için) temel verileri çekilir. Tutarlar TradingView'da USD'dir → DCF dolar bazında yapılır
    (TL enflasyonu / TMS 29 bozulmasından arındırılmış); oran yöntemleri para biriminden bağımsızdır.
    Sonuç her zaman TL fiyatına oranla çevrilir: adil_TL = kapanis_TL × (adil_özkaynak / piyasa_değeri).
  - Yöntemler (sektöre göre otomatik ağırlık):
      göreli : F/K, PD/DD, FD/FAVÖK — eş grup = alt sektör (≥5 pozitif örnek) → sektör → piyasa ortancası;
               kötümser/baz/iyimser = eş grubun %25 / %50 / %75 dilimi.
      DCF    : 5 yıl + uç büyüme, USD; özkaynak maliyeti (Damodaran) = ABD 10Y + beta × (olgun piyasa
               primi + ülke hisse primi), ülke primi = (TR USD eurotahvil 10Y − ABD 10Y) × 1,5;
               büyüme senaryoları sektör sınıfına göre otomatik; döngüsellerde zirve FCF %40 kırpılır.
      DDM    : temettü verimi > 0 ise Gordon.
      ROE ayarlı PD/DD : banka/sigorta/aracı için eş grup PD/DD × (ROE / eş grup ROE) — para biriminden
               bağımsız (bankalar TMS 29 uygulamadığı için TL ROE ile USD iskontosu karıştırılmaz).
      Ters DCF : mevcut fiyatın ima ettiği 5 yıllık büyüme.
  - Güven marjı betaya göre otomatik (%15 + 5 puan × max(0, beta − 1), en fazla %30).
  - Uyarılar: değer tuzağı (ucuz + zayıf kalite), döngüsel zirve kârı, negatif FCF, veri eksik.
v1.1: her hisseye "aday" (⭐ inceleme adayı = kapanış ≤ inceleme seviyesi + uyarılarda ⚠ yok + ≥3 yöntem;
  tablodaki Apps Script ile AYNI kural) ve önceki çalışmaya göre "degisimler" listesi (durum/aday değişen
  hisseler) — akşam bülteni ve Koç bunu kullanır.
v1.2: data/degerleme_gecmis.json (haftalık, İş Yatırım) varsa 5 yıllık F/K ve PD/DD bandı eklenir; holdinglerde
  "tarihsel PD/DD" yöntemi (fiyat × 5 yıllık ortanca PD/DD / güncel PD/DD; holding iskontosunun kendi geçmişine
  dönüşü) — TradingView'da PD/DD yoksa İş Yatırım son yıl PD/DD'si kullanılır. Temettü tarihleri (TradingView).
v1.3: "one_cikanlar" — Koç için her akşam en fazla 3 hisse (önce ⭐ adaylar, yetmezse uyarısız 🟢) ve her biri için
  en belirgin 3 "öne çıkan alan" (sektöre/5 yıllık banda göre ucuzluk, kalite, ters DCF, temettü). Sıralama puanı:
  potansiyel (en fazla %100 sayılır) + kalite artıları − döngüsel/düşük güven eksileri; potansiyeli %150'yi aşan
  (aşırı uç, veri hatası şüphesi) seçilmez.
v1.5 (Alpay onayı 18.12.2026): kalite notu, son 12 ay zarar ve "veri az" uyarıları artık ⚠️ taşır → bu hisseler
  ⭐ aday olamaz ve en fazla 🟡 alır ("⚠ uyarılı"); yeni ⚠️ uyarılar: bir yöntem tavana dayandı, senaryo bandı
  oluşmadı. Tek yöntem tavanı 3,0 → 2,0. Eş grup evreninden piyasa değeri en küçük %20 çıkarılır (sığ hisseler
  ortancayı bozmasın). ALARK ve BRYAT holding sınıfında; sektör etiketi holdinglerde "Holding", GYO ve
  gayrimenkul geliştirmede "Gayrimenkul". Banka/sigorta/aracıda sektör FD/FAVÖK boş. Ters DCF alt sınır notu.
v2.0 (kaynak araştırması, 18.12.2026): (1) birleştirme ağırlıklı GEOMETRİK ortalama (tek yöntemin uç değeri
  sonucu çekmesin; Yee 2004 "birden çok tahmini birleştir"); (2) yeni yöntem "fk_ileri": analist ileri yıl HBK
  tahmini × ileri F/K eş grup dilimi (Liu-Nissim-Thomas 2002: en isabetli çarpan ileri kazanç) — varsa F/K
  ağırlığını yarı yarıya paylaşır; (3) zarar eden şirkette (ROE < 0) PD/DD hedefi eş grubun bir alt dilimi
  (gerekçeli PD/DD = (ROE − g)/(Ke − g): ROE < Ke ise PD/DD eş grubun altında olmalı; Damodaran); (4) yöntemler
  birbirinden çok ayrışırsa (en yüksek / en düşük > 3) "⚠️ Yöntemler çelişiyor"; (5) "guven_puani" (0–100) ve
  analist ortalama hedefi yalnız çapraz kontrol (analist_hedef, analist_sayisi, analist_fark_yuzde; modele
  girmez); (6) olgun piyasa primi Damodaran Temmuz 2026'ya göre ayardan; ters DCF alt sınırı −%50. Yeni CSV
  sütunları EN SONA eklenir (eski sütunların sırası aynı; tablo betiği sütunları başlık adıyla bulur).
v2.1 (Yaşar Erdinç + Türk akademik literatürü, 18.12.2026): (1) "kalite_puani" (0–100) ve "kalite_olcutleri":
  Yaşar Erdinç'in videolarındaki ve Graham'ın hisse seçme ölçütlerinden 6'sı — ROE eş grup ortancasının üstünde,
  son 12 ay kâr, özkaynak pozitif, borç/özkaynak < 1 (finansallar hariç), temettü dağıtıyor, satış büyümesi piyasa
  ortancasının üstünde; (2) ucuz görünen ama kalite puanı 50'nin altında kalan hissede "⚠️ Kalite süzgeci zayıf"
  (değer tuzağı; Gülcan & Sakınç 2025 ve Piotroski F-skor çalışmaları: kalite getiriyle pozitif ilişkili);
  (3) öne çıkanlar puanına kalite katkısı (±10); (4) data/kap.json'da bedelli sermaye artırımı bildirimi
  varsa bilgi notu (Küdük & Kandır 2025: duyuru sonrası ortalama anormal getiri negatif; Erdinç: sürekli
  bedelli yapanlardan uzak dur). Değerleme yöntemleri ve ağırlıklar DEĞİŞMEDİ.
v2.2 (19.12.2026, Alpay'ın seçimi): BIST100'e ek olarak BIST100 dışından (a) son 30 günlük ortalama günlük
  işlem tutarı (ortalama hacim × kapanış) en az "ek_likidite_esik_mn_tl" (varsayılan 50 milyon TL) olan hisseler ve
  (b) akşam taramasının izleme listesindeki (data/latest.json → watchlist_durum) BIST100 dışı hisseler değerlenir.
  Her satıra "evren" yazılır: "BIST100", "BIST100 dışı · likit" veya "BIST100 dışı · izleme listesi"; CSV'de en
  sona "evren" sütunu eklendi. Ek hisseler tüm piyasa sorgusundan gelir (tutarlar TL, kur ≈ 1), bu yüzden analist
  hedefi ve ileri F/K kendi kuruyla çevrilir. Sığ hisseler (eşik altı) bilerek dışarıda: güven puanı düşük, ucuz
  görünmeleri sığ piyasadan olabilir. BIST100 satırlarının hesabı değişmedi.
v2.2.1: BIST100 dışında adil değeri hesaplanamayan satırlar (altın/endeks fonları, sertifikalar, verisi olmayan yeni
  şirketler; 19.12 canlıda 13 satır "⚪ veri yok") listeden çıkarıldı; "evren.bist100_disi" gerçek satır sayısını yazar.
v2.1.1: TradingView sorgusuna total_equity_fq ve total_revenue_yoy_growth_ttm eklendi (v2.1 canlı çalışmada
  bu iki alan sorgulanmadığı için kalite puanı 6 değil 4 ölçütle hesaplanıyordu).
v2.3.1 (22.12.2026, KRDMD incelemesi): TradingView'ın "net_income" alanı son MALİ YIL kârıdır, F/K ise son 12 ay
  (TTM). "Son 12 ay zarar" uyarısı ve kalite süzgecinin "kâr" ölçütü artık TTM hisse başı kârına
  (earnings_per_share_diluted_ttm; yoksa F/K > 0; o da yoksa mali yıl kârı) bakar. 18.12 verisiyle 284 hissede
  TTM zarar vardı; ALARK, KORDS, KRDMD gibi TTM'de kârlı hisseler yanlışlıkla "zarar" uyarısı alıyor, DOAS, EKGYO
  gibi TTM'de zararda olanlar uyarı almıyordu. Değerleme yöntemleri ve ağırlıklar değişmedi.
v2.3 (öneri 2026-H51-3, Alpay onayı 19.12.2026): "yöntem tavana dayandı" uyarısı olan hissede baz değer tavanlı
  yöntem(ler) hariç de hesaplanır: "adil_baz_tavan_haric", "potansiyel_tavan_haric_yuzde", "tavanli_yontemler"
  (JSON; uyarı metninde ve bültenin 7g tablosunda da görünür). Durum/aday kuralı değişmedi; CSV sütunları değişmedi.
Çıktılar: data/adil_deger.json (bülten) ve data/adil_deger.csv (Google Sheets IMPORTDATA; sayılar ×100
TAMSAYI → yerel ayar ondalık ayıracından etkilenmez).
Ayarlar: degerleme_ayar.json (yalnız piyasa varsayımları; kişisel veri yok).
GÜVENLİK: ana taramayı etkilemez; her durumda JSON yazar ve exit(0). Yatırım tavsiyesi değildir.
"""
import csv
import datetime as dt
import json
import math
import os
import re
import statistics
import sys
import traceback
import urllib.request

SURUM = "2.4"
VERI = "data"
JSON_YOL = os.path.join(VERI, "adil_deger.json")
CSV_YOL = os.path.join(VERI, "adil_deger.csv")
AYAR_YOL = "degerleme_ayar.json"
GECMIS_YOL = os.path.join(VERI, "degerleme_gecmis.json")
KAP_YOL = os.path.join(VERI, "kap.json")
LATEST_YOL = os.path.join(VERI, "latest.json")
KALITE_ESIK = 50  # v2.1: bu puanın altında + ucuz görünüyor → ⚠ kalite süzgeci

ALANLAR = ["name", "description", "close", "sector", "industry", "market_cap_basic", "price_earnings_ttm",
           "price_book_fq", "enterprise_value_ebitda_ttm", "return_on_equity", "debt_to_equity",
           "free_cash_flow", "net_income", "ebitda", "net_debt", "total_debt", "dividends_yield_current",
           "dividend_payout_ratio_ttm", "beta_1_year", "earnings_release_next_date",
           "ex_dividend_date_upcoming", "dividend_payment_date_upcoming",
           # v2.0: kur çıkarımı, ileri F/K ve analist çapraz kontrolü (TradingView tutarları USD)
           "book_value_per_share_fq", "earnings_per_share_forecast_next_fy", "price_target_average",
           "recommendation_total",
           # v2.1.1: Erdinç/Graham kalite süzgecinin özkaynak ve büyüme ölçütleri
           "total_equity_fq", "total_revenue_yoy_growth_ttm",
           # v2.3.1: son 12 ay (TTM) kâr/zarar ayrımı — "net_income" son mali yıldır
           "earnings_per_share_diluted_ttm",
           # v2.2: BIST100 dışı likidite süzgeci (30 günlük ortalama hacim, adet)
           "average_volume_30d_calc"]

SEKTOR_TR = {
    "Communications": "İletişim", "Consumer Durables": "Dayanıklı Tüketim",
    "Consumer Non-Durables": "Dayanıksız Tüketim", "Consumer Services": "Tüketici Hizmetleri",
    "Electronic Technology": "Elektronik Teknoloji", "Energy Minerals": "Enerji / Rafineri",
    "Finance": "Finans", "Health Services": "Sağlık Hizmetleri", "Health Technology": "Sağlık Teknolojisi",
    "Industrial Services": "Endüstriyel Hizmetler", "Miscellaneous": "Diğer",
    "Non-Energy Minerals": "Metal / Maden / Çimento", "Process Industries": "Proses Sanayi",
    "Producer Manufacturing": "İmalat", "Retail Trade": "Perakende", "Technology Services": "Teknoloji Hizmetleri",
    "Transportation": "Ulaştırma", "Utilities": "Enerji Dağıtım / Üretim",
    "Commercial Services": "Ticari Hizmetler", "Distribution Services": "Dağıtım",
}
BANKA = {"Major Banks", "Regional Banks"}
SIGORTA = {"Life/Health Insurance", "Multi-Line Insurance", "Property/Casualty Insurance"}
ARACI = {"Investment Banks/Brokers", "Finance/Rental/Leasing"}
HOLDING = {"Financial Conglomerates", "Industrial Conglomerates"}
GYO = {"Real Estate Investment Trusts"}
HOLDING_KOD = {"ALARK", "BRYAT"}  # TradingView'da holding olarak sınıflanmayan yatırım holdingleri
FINANSAL = ("banka", "sigorta", "araci")
DONGUSEL_SEKTOR = {"Non-Energy Minerals", "Energy Minerals", "Process Industries", "Transportation"}
BUYUME_SEKTOR = {"Electronic Technology", "Technology Services", "Health Technology", "Health Services"}
SAVUNMACI_SEKTOR = {"Utilities", "Consumer Non-Durables", "Communications", "Retail Trade"}

# Yöntem ağırlıkları (eksik yöntem çıkarılır, kalanlar yeniden ölçeklenir)
AGIRLIK = {
    "banka":    {"roe_pddd": 0.4, "pddd": 0.3, "fk": 0.2, "ddm": 0.1},
    "sigorta":  {"roe_pddd": 0.3, "pddd": 0.3, "fk": 0.3, "ddm": 0.1},
    "araci":    {"roe_pddd": 0.3, "pddd": 0.3, "fk": 0.3, "ddm": 0.1},
    "holding":  {"tarihsel_pddd": 0.35, "pddd": 0.3, "fk": 0.2, "ddm": 0.15},
    "gyo":      {"pddd": 0.8, "ddm": 0.2},
    "dongusel": {"dcf": 0.3, "fd_favok": 0.3, "pddd": 0.25, "fk": 0.15},
    "sanayi":   {"dcf": 0.4, "fd_favok": 0.2, "fk": 0.2, "pddd": 0.1, "ddm": 0.1},
}
SINIR = {"fk": (0.5, 100.0), "fk_ileri": (0.5, 100.0), "pddd": (0.05, 30.0), "fd_favok": (0.5, 60.0)}
CELISKI_KAT = 3.0  # yöntem oranlarının en yüksek / en düşük katı bunu aşarsa ⚠️ çelişki

VARSAYILAN_AYAR = {
    "tr_usd_10y_yuzde": 7.64, "tr_usd_10y_kaynak": "Bondscovery TR USD eurotahvil 10Y (26.10.2026)",
    "abd_10y_yuzde": 4.5, "abd_10y_kaynak": "varsayılan",
    "olgun_piyasa_primi_yuzde": 4.17, "ulke_primi_carpani": 1.5, "uc_buyume_yuzde": 2.5,
    "dongusel_fcf_kirpma": 0.6, "tek_yontem_ust_sinir": 2.0, "geometrik_birlestirme": True, "es_grup_alt_pd_dilim": 0.2, "borc_maliyeti_ek_yuzde": 2.0,
    "vergi_orani_yuzde": 25.0, "ek_likidite_esik_mn_tl": 50.0,
    "senaryo_buyume_yuzde": {"buyume": [2.0, 7.0, 12.0], "savunmaci": [0.0, 3.0, 6.0],
                              "dongusel": [-3.0, 2.0, 6.0], "normal": [0.0, 4.0, 8.0]},
}


def simdi():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sayi(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if x != x or x in (float("inf"), float("-inf")) else x


def ayar_oku(yol=AYAR_YOL):
    a = json.loads(json.dumps(VARSAYILAN_AYAR))
    try:
        with open(yol, encoding="utf-8") as f:
            a.update({k: v for k, v in json.load(f).items() if not k.startswith("_")})
    except Exception:
        pass
    return a


def tr_usd_10y_guncelle(ayar):
    """Bondscovery'den TR USD eurotahvil 10Y getirisini dener; olmazsa ayar dosyasındaki değer kalır."""
    try:
        req = urllib.request.Request("https://bondscovery.com/tr/yield-curve/turkey-usd-bonds",
                                     headers={"User-Agent": "bist-tarama/degerleme"})
        with urllib.request.urlopen(req, timeout=30) as r:
            t = r.read().decode("utf-8", "replace")
        m = re.search(r"10Y[^0-9%]{0,80}?(\d{1,2}[.,]\d{1,2})\s*%", t)
        if m:
            v = float(m.group(1).replace(",", "."))
            if 3.0 < v < 20.0:
                ayar["tr_usd_10y_yuzde"] = v
                ayar["tr_usd_10y_kaynak"] = "Bondscovery TR USD eurotahvil 10Y (%s, otomatik)" % dt.date.today()
                return True
    except Exception as e:
        print("Bondscovery okunamadi:", type(e).__name__, str(e)[:120])
    return False


def abd_10y_guncelle(ayar):
    try:
        req = urllib.request.Request("https://query1.finance.yahoo.com/v8/finance/chart/%5ETNX?range=5d&interval=1d",
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            v = json.loads(r.read().decode())["chart"]["result"][0]["meta"]["regularMarketPrice"]
        if 1.0 < float(v) < 10.0:
            ayar["abd_10y_yuzde"] = round(float(v), 3)
            ayar["abd_10y_kaynak"] = "Yahoo ^TNX (%s, otomatik)" % dt.date.today()
            return True
    except Exception as e:
        print("ABD 10Y okunamadi:", type(e).__name__, str(e)[:120])
    return False


# ── VERİ ──
def tv_cek(endeks=None):
    from tv_tarayici import Query
    q = Query().select(*ALANLAR).set_markets("turkey").limit(3000)
    if endeks:
        q = q.set_index(endeks)
    _, df = q.get_scanner_data()
    kayitlar = []
    for r in df.to_dict("records"):
        r = {k: (sayi(v) if k not in ("ticker", "name", "description", "sector", "industry") else v)
             for k, v in r.items()}
        r["kod"] = str(r.get("name") or "").upper()
        kayitlar.append(r)
    return kayitlar


# ── EŞ GRUP ──
def dilimler(degerler):
    d = sorted(degerler)
    if len(d) < 3:
        return None
    q = statistics.quantiles(d, n=4, method="inclusive")
    return {"p25": q[0], "p50": q[1], "p75": q[2], "n": len(d)}


def es_grup_tablosu(tum, alt_dilim=0.0):
    """{alan: {('industry', ad)|('sector', ad)|('piyasa',''): dilimler}}
    alt_dilim > 0 ise piyasa değeri en küçük o orandaki hisseler (sığ, seyrek işlem) eş gruba alınmaz."""
    pdler = sorted(r["market_cap_basic"] for r in tum if (r.get("market_cap_basic") or 0) > 0)
    esik = pdler[int(len(pdler) * alt_dilim)] if alt_dilim > 0 and len(pdler) >= 20 else 0.0
    tum = [r for r in tum if not esik or (r.get("market_cap_basic") or 0) >= esik]
    tablo = {}
    kaynak = {"fk": "price_earnings_ttm", "fk_ileri": "fk_ileri", "pddd": "price_book_fq",
              "fd_favok": "enterprise_value_ebitda_ttm",
              "roe": "return_on_equity", "borc_ozk": "debt_to_equity"}
    for alan, tv in kaynak.items():
        alt, sek, hepsi = {}, {}, []
        lo, hi = SINIR.get(alan, (-1e9, 1e9))
        for r in tum:
            v = r.get(tv)
            if v is None or not (lo < v < hi):
                continue
            alt.setdefault(r.get("industry"), []).append(v)
            sek.setdefault(r.get("sector"), []).append(v)
            hepsi.append(v)
        t = {}
        for k, vs in alt.items():
            if len(vs) >= 5:
                t[("industry", k)] = dilimler(vs)
        for k, vs in sek.items():
            if len(vs) >= 5:
                t[("sector", k)] = dilimler(vs)
        t[("piyasa", "")] = dilimler(hepsi)
        tablo[alan] = t
    return tablo


def es_grup(tablo, alan, r):
    t = tablo.get(alan) or {}
    for anahtar in (("industry", r.get("industry")), ("sector", r.get("sector")), ("piyasa", "")):
        if t.get(anahtar):
            return t[anahtar], anahtar[0]
    return None, None


# ── SINIF ──
def sinif(r):
    ind, sek, kod = r.get("industry"), r.get("sector"), r.get("kod", "")
    if kod.endswith("HOL") or kod in HOLDING_KOD:  # SAHOL gibi bankayı konsolide eden holdingler de holding sayılır
        return "holding"
    if ind in BANKA:
        return "banka"
    if ind in SIGORTA:
        return "sigorta"
    if ind in ARACI:
        return "araci"
    if ind in GYO or kod.endswith("GYO"):
        return "gyo"
    if ind in HOLDING or kod.endswith("HOL"):
        return "holding"
    if sek in DONGUSEL_SEKTOR:
        return "dongusel"
    return "sanayi"


def sektor_etiket(r, s):
    """Tabloda gösterilen sektör: holding ve gayrimenkulde TradingView sektörü yanıltıcı (ör. KCHOL → Rafineri)."""
    if s == "holding":
        return "Holding"
    if s == "gyo" or r.get("industry") == "Real Estate Development":
        return "Gayrimenkul"
    return SEKTOR_TR.get(r.get("sector"), r.get("sector"))


def senaryo_sinifi(r):
    s = r.get("sector")
    if s in BUYUME_SEKTOR:
        return "buyume"
    if s in SAVUNMACI_SEKTOR:
        return "savunmaci"
    if s in DONGUSEL_SEKTOR:
        return "dongusel"
    return "normal"


# ── YÖNTEMLER (hepsi "adil özkaynak / piyasa değeri" oranı döndürür) ──
def ke_hesapla(r, ayar, kayma=0.0):
    beta = r.get("beta_1_year")
    # BIST'te seyrek işlem betayı düşük gösterir → alt sınır 0,7 (risk eksik fiyatlanmasın)
    beta = 1.0 if beta is None else max(0.7, min(2.0, beta))
    beta = 0.67 * beta + 0.33  # Blume düzeltmesi
    spread = max(0.0, ayar["tr_usd_10y_yuzde"] - ayar["abd_10y_yuzde"])
    crp = spread * ayar["ulke_primi_carpani"]
    return (ayar["abd_10y_yuzde"] + beta * (ayar["olgun_piyasa_primi_yuzde"] + crp) + kayma) / 100.0, beta


def wacc_hesapla(r, ke, ayar):
    mc, borc = r.get("market_cap_basic"), r.get("total_debt") or 0.0
    if not mc or mc <= 0:
        return ke
    kd = (ayar["tr_usd_10y_yuzde"] + ayar["borc_maliyeti_ek_yuzde"]) / 100.0 * (1 - ayar["vergi_orani_yuzde"] / 100.0)
    return (mc * ke + borc * kd) / (mc + borc)


def dcf_oran(r, g1, wacc, g_uc, fcf_carpan=1.0):
    """FCF (firma) 5 yıl g1, sonra g_uc büyür; özkaynak = EV − net borç; oran = özkaynak / piyasa değeri."""
    fcf, mc = r.get("free_cash_flow"), r.get("market_cap_basic")
    fcf = fcf * fcf_carpan if fcf else fcf
    if not fcf or fcf <= 0 or not mc or mc <= 0 or wacc <= g_uc + 0.005:
        return None
    pv, f = 0.0, fcf
    for t in range(1, 6):
        f *= 1 + g1
        pv += f / (1 + wacc) ** t
    pv += f * (1 + g_uc) / (wacc - g_uc) / (1 + wacc) ** 5
    ozk = pv - (r.get("net_debt") or 0.0)
    return ozk / mc if ozk > 0 else None


TERS_DCF_ALT = -0.50


def ters_dcf(r, wacc, g_uc):
    """Mevcut piyasa değerini veren 5 yıllık büyüme (−50%…+60%); bulunamazsa None."""
    if dcf_oran(r, 0.6, wacc, g_uc) is None:
        return None
    lo, hi = TERS_DCF_ALT, 0.60
    f = lambda g: (dcf_oran(r, g, wacc, g_uc) or 0.0) - 1.0
    if f(hi) < 0:
        return hi  # %60'tan bile fazla büyüme fiyatlanıyor
    if f(lo) > 0:
        return lo
    for _ in range(60):
        m = (lo + hi) / 2
        if f(m) > 0:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2


def goreli_oran(r, tablo, alan, dilim):
    tv = {"fk": "price_earnings_ttm", "fk_ileri": "fk_ileri", "pddd": "price_book_fq"}.get(alan)
    grup, _ = es_grup(tablo, alan, r)
    if not grup:
        return None
    if alan == "fd_favok":
        eb, mc, ev_m = r.get("ebitda"), r.get("market_cap_basic"), r.get("enterprise_value_ebitda_ttm")
        if not eb or eb <= 0 or not mc or mc <= 0 or ev_m is None or ev_m <= 0:
            return None
        ozk = grup[dilim] * eb - (r.get("net_debt") or 0.0)
        return ozk / mc if ozk > 0 else None
    v = r.get(tv)
    lo, hi = SINIR[alan]
    if v is None or not (lo < v < hi):
        return None
    if alan == "pddd" and (r.get("return_on_equity") is not None and r["return_on_equity"] < 0):
        # v2.0 gerekçeli PD/DD = (ROE − g)/(Ke − g): zarar eden şirket eş grup ortancasını hak etmez → bir alt dilim
        hedef = {"p75": grup["p50"], "p50": grup["p25"], "p25": grup["p25"] * 0.75}[dilim]
        return hedef / v
    return grup[dilim] / v


def ddm_oran(r, ke, g):
    d = r.get("dividends_yield_current")
    if not d or d <= 0 or ke <= g + 0.005:
        return None
    return (d / 100.0) * (1 + g) / (ke - g)


def roe_pddd_oran(r, tablo, dilim):
    roe, pb = r.get("return_on_equity"), r.get("price_book_fq")
    pb_g, _ = es_grup(tablo, "pddd", r)
    roe_g, _ = es_grup(tablo, "roe", r)
    if roe is None or roe <= 0 or not pb or pb <= 0 or not pb_g or not roe_g or roe_g["p50"] <= 0:
        return None
    hedef = pb_g[dilim] * max(0.5, min(2.0, roe / roe_g["p50"]))
    return hedef / pb


def tarihsel_pddd_oran(r, gecmis):
    """Güncel PD/DD'nin 5 yıllık ortancaya dönüşü: hedef / güncel."""
    g = (gecmis or {}).get(r.get("kod")) or {}
    bant = g.get("pddd_bant")
    if not bant or not bant.get("ortanca"):
        return None
    pb = r.get("price_book_fq")
    if not pb or pb <= 0:
        yillar = g.get("yillar") or {}
        son = yillar.get(max(yillar)) if yillar else None
        pb = (son or {}).get("pddd")
    if not pb or pb <= 0:
        return None
    return bant["ortanca"] / pb


def harmanla(oranlar, agirlik, ust=3.0, geo=False):
    """geo=True (v2.0): ağırlıklı geometrik ortalama — oranlar çarpımsal (fiyatın katı) olduğundan uç bir yöntem
    (ör. 2,0 kat) aritmetik ortalamadaki kadar sonucu çekmez; tavan yine uygulanır."""
    # Yalnız temettü modeli kalan hisse (ör. TradingView'da bilanço verisi eksik) için değer üretme
    if not any(oranlar.get(k) for k in agirlik if k != "ddm"):
        return None
    toplam, w = 0.0, 0.0
    for k, a in agirlik.items():
        v = oranlar.get(k)
        if v is not None and v > 0:
            v = max(min(v, ust), 1.0 / ust) if geo else min(v, ust)  # tek yöntemin uçması sonucu bozmasın
            toplam += a * (math.log(v) if geo else v)
            w += a
    if w <= 0:
        return None
    return math.exp(toplam / w) if geo else toplam / w


def agirlik_ayarla(agirlik, oranlar):
    """v2.0: ileri F/K varsa F/K ağırlığını yarı yarıya paylaşır (yöntem sayısı artar, toplam ağırlık aynı)."""
    a = dict(agirlik)
    if oranlar.get("fk_ileri") and "fk" in a:
        if oranlar.get("fk"):
            a["fk"] = a["fk"] / 2
            a["fk_ileri"] = a["fk"]
        else:  # son 12 ay zarar, ileri yıl kâr beklentisi var → F/K ağırlığını ileri F/K alır
            a["fk_ileri"] = a.pop("fk")
    return a


def celiski_kat(oranlar, agirlik, ust):
    vs = [max(min(oranlar[k], ust), 1.0 / ust) for k in agirlik if k != "ddm" and oranlar.get(k)]
    return max(vs) / min(vs) if len(vs) >= 2 else None


def hisse_degerle(r, tablo, ayar, gecmis=None):
    s = sinif(r)
    g_uc = ayar["uc_buyume_yuzde"] / 100.0
    ke, beta = ke_hesapla(r, ayar)
    wacc = wacc_hesapla(r, ke, ayar)
    sen = [x / 100.0 for x in ayar["senaryo_buyume_yuzde"][senaryo_sinifi(r)]]
    agirlik = AGIRLIK[s]
    ust = ayar["tek_yontem_ust_sinir"]
    geo = bool(ayar.get("geometrik_birlestirme", True))
    agirlik_baz = agirlik
    roe_g, _ = es_grup(tablo, "roe", r)
    zirve = (s == "dongusel" and r.get("return_on_equity") is not None and roe_g
             and r["return_on_equity"] > roe_g["p75"])
    fcf_c = ayar["dongusel_fcf_kirpma"] if zirve else 1.0
    sonuc = {}
    kullanilan = set()
    for i, (ad, dilim) in enumerate((("kotumser", "p25"), ("baz", "p50"), ("iyimser", "p75"))):
        o = {"fk": goreli_oran(r, tablo, "fk", dilim), "fk_ileri": goreli_oran(r, tablo, "fk_ileri", dilim),
             "pddd": goreli_oran(r, tablo, "pddd", dilim),
             "fd_favok": goreli_oran(r, tablo, "fd_favok", dilim),
             "dcf": dcf_oran(r, sen[i], wacc, g_uc, fcf_c), "ddm": ddm_oran(r, ke, min(sen[i], g_uc)),
             "roe_pddd": roe_pddd_oran(r, tablo, dilim), "tarihsel_pddd": tarihsel_pddd_oran(r, gecmis)}
        ag = agirlik_ayarla(agirlik, o)
        sonuc[ad] = harmanla(o, ag, ust, geo)
        if ad == "baz":
            kullanilan = {k for k in ag if o.get(k)}
            agirlik_baz = ag
            sonuc["yontem_oranlari"] = {k: round(v, 3) for k, v in o.items() if v}
            sonuc["celiski_kat"] = celiski_kat(o, ag, ust)
            # v2.3 (öneri 2026-H51-3): tavana dayanan yöntem(ler) hariç baz değer de raporlanır
            tavanli = sorted(k for k in ag if o.get(k) and o[k] >= ust)
            if tavanli:
                sonuc["tavanli_yontemler"] = tavanli
                sonuc["baz_tavan_haric"] = harmanla(o, {k: v for k, v in ag.items() if k not in tavanli}, ust, geo)
    # sıralı olsun (kötümser ≤ baz ≤ iyimser)
    seri = sorted(x for x in (sonuc["kotumser"], sonuc["baz"], sonuc["iyimser"]) if x)
    if len(seri) == 3:
        sonuc["kotumser"], sonuc["baz"], sonuc["iyimser"] = seri
    # duyarlılık: özkaynak maliyeti ±2 puan (yalnız DCF/DDM/gerekçeli PD/DD etkilenir)
    duy = {}
    for etiket, kayma in (("ke_eksi2", -2.0), ("ke_arti2", 2.0)):
        ke2, _ = ke_hesapla(r, ayar, kayma)
        w2 = wacc_hesapla(r, ke2, ayar)
        o2 = {"fk": goreli_oran(r, tablo, "fk", "p50"), "fk_ileri": goreli_oran(r, tablo, "fk_ileri", "p50"),
              "pddd": goreli_oran(r, tablo, "pddd", "p50"),
              "fd_favok": goreli_oran(r, tablo, "fd_favok", "p50"), "dcf": dcf_oran(r, sen[1], w2, g_uc, fcf_c),
              "ddm": ddm_oran(r, ke2, min(sen[1], g_uc)), "roe_pddd": roe_pddd_oran(r, tablo, "p50"),
              "tarihsel_pddd": tarihsel_pddd_oran(r, gecmis)}
        duy[etiket] = harmanla(o2, agirlik_ayarla(agirlik, o2), ust, geo)
    gm = min(0.30, 0.15 + 0.05 * max(0.0, (r.get("beta_1_year") or 1.0) - 1.0))
    ters = ters_dcf(r, wacc, g_uc) if s in ("sanayi", "dongusel") else None
    return {"sinif": s, "ust": ust, "zirve_fcf_kirpildi": bool(zirve), "ke": ke, "beta_duz": beta, "wacc": wacc, "senaryo": sen, "agirlik": agirlik_baz,
            "kullanilan": sorted(kullanilan), "guven_marji": gm, "ters_dcf": ters, "duyarlilik": duy, **sonuc}


def ucuz_mu(d):
    """Harman %15+ yukarıda VEYA tek bir yaygın çarpan (F/K, ileri F/K, PD/DD, FD/FAVÖK) fiyatın 1,5 katını gösteriyor."""
    carpan = [v for k, v in (d.get("yontem_oranlari") or {}).items() if k in ("fk", "fk_ileri", "pddd", "fd_favok")]
    return bool((d.get("baz") and d["baz"] > 1.15) or any(v >= 1.5 for v in carpan))


def ttm_karli(r):
    """v2.3.1: son 12 ay kârlı mı? Sıra: TTM hisse başı kâr → TTM F/K > 0 → son mali yıl net kârı; veri yoksa None.
    (TradingView "net_income" son mali yıldır; F/K ve TTM HBK son 12 aydır.)"""
    eps = r.get("earnings_per_share_diluted_ttm")
    if eps is not None:
        return eps > 0
    pe = r.get("price_earnings_ttm")
    if pe is not None and pe > 0:
        return True
    ni = r.get("net_income")
    return None if ni is None else ni > 0


def kalite_erdinc(r, roe_g, sinif, buyume_ortanca):
    """v2.1 Yaşar Erdinç / Graham kalite ölçütleri → (puan 0–100, metin) ya da (None, None).
    Veri olmayan ölçüt sayılmaz; en az 4 ölçüt yoksa puan üretilmez."""
    olc = []
    roe = r.get("return_on_equity")
    if roe is not None and roe_g:
        olc.append(("ROE", roe >= roe_g["p50"]))
    kar = ttm_karli(r)
    if kar is not None:
        olc.append(("kâr", kar))
    oz = r.get("total_equity_fq")
    if oz is not None:
        olc.append(("özkaynak", oz > 0))
    borc = r.get("debt_to_equity")
    if borc is not None and sinif not in FINANSAL:
        olc.append(("borç<1", 0 <= borc < 1))
    tv = r.get("dividends_yield_current")
    if tv is not None:
        olc.append(("temettü", tv > 0))
    g = r.get("total_revenue_yoy_growth_ttm")
    if g is not None and buyume_ortanca is not None:
        olc.append(("büyüme", g >= buyume_ortanca))
    if len(olc) < 4:
        return None, None
    n = sum(1 for _, v in olc if v)
    return round(100.0 * n / len(olc)), "%d/%d: %s" % (n, len(olc), ", ".join(a + (" ✓" if v else " ✗") for a, v in olc))


def bedelli_bildirimleri(yol=KAP_YOL):
    """data/kap.json (son birkaç gün) → {kod: 'YYYY-MM-DD'} bedelli sermaye artırımı bildirimi olanlar."""
    try:
        with open(yol, encoding="utf-8") as f:
            kodlar = json.load(f).get("kodlar") or {}
    except Exception:
        return {}
    out = {}
    for kod, liste in kodlar.items():
        for b in liste or []:
            metin = ((b.get("konu") or "") + " " + (b.get("ozet") or "")).lower()
            if "bedelli" in metin:
                z = (b.get("zaman") or "")[:10]
                out[kod] = max(out.get(kod, ""), z)
    return out


def uyarilar(r, d, tablo):
    u = []
    roe_g, _ = es_grup(tablo, "roe", r)
    borc_g, _ = es_grup(tablo, "borc_ozk", r)
    roe, fcf, ni, borc = r.get("return_on_equity"), r.get("free_cash_flow"), r.get("net_income"), r.get("debt_to_equity")
    # ucuz görünüyor: harman %15+ yukarıda VEYA tek bir yaygın çarpan (F/K, PD/DD, FD/FAVÖK) fiyatın 1,5 katını gösteriyor
    # (v2.0: geometrik birleştirmede tek çarpanın "ucuz" sinyali harmanda sönümlenir; tuzak tanımı çarpana bakar)
    ucuz = ucuz_mu(d)
    zayif = []
    if roe is not None and roe_g and roe < roe_g["p50"] / 2:
        zayif.append("ROE sektörün yarısından düşük")
    if fcf is not None and fcf < 0 and d["sinif"] not in ("banka", "sigorta", "araci"):
        zayif.append("serbest nakit akışı negatif")
    if borc is not None and borc_g and borc > 2 * borc_g["p50"] and d["sinif"] not in ("banka", "sigorta", "araci"):
        zayif.append("borç/özkaynak sektörün 2 katından fazla")
    if ucuz and zayif:
        u.append("⚠️ Değer tuzağı riski: ucuz görünüyor ama " + ", ".join(zayif))
    elif zayif:
        u.append("⚠️ Kalite: " + ", ".join(zayif))
    if d["sinif"] == "dongusel" and roe is not None and roe_g and roe > 1.5 * roe_g["p75"]:
        u.append("⚠️ Döngüsel sektörde zirve kârı olabilir: düşük F/K yanıltıcı")
    if d.get("zirve_fcf_kirpildi"):
        u.append("DCF'de zirve nakit akışı %40 kırpıldı")
    if d.get("ters_dcf") is not None and d["ters_dcf"] >= 0.6:
        u.append("Fiyat yıllık %60'tan fazla büyüme varsayıyor (ters DCF)")
    if ttm_karli(r) is False:
        u.append("⚠️ Son 12 ay zarar: F/K kullanılamadı")
    if len(d.get("kullanilan") or []) <= 1:
        u.append("⚠️ Veri az: tek yöntemle hesaplandı, güven düşük")
    ust = d.get("ust")
    if ust and any(v >= ust for v in (d.get("yontem_oranlari") or {}).values()):
        ek = ""
        if d.get("tavanli_yontemler"):
            th, kap = d.get("baz_tavan_haric"), r.get("close")
            ek = " · tavanlı (%s) hariç adil değer: %s" % (
                ", ".join(d["tavanli_yontemler"]),
                ("%.2f TL (%+.0f%%)" % (kap * th, (th - 1) * 100)) if th and kap else "hesaplanamadı (kalan yöntem yok)")
        u.append("⚠️ En az bir yöntem tavana (fiyatın %.0f katı) dayandı: verileri kontrol et%s" % (ust, ek))
    if d.get("baz") and d.get("kotumser") and d.get("iyimser") and d["iyimser"] - d["kotumser"] < 0.02 * d["baz"]:
        u.append("⚠️ Senaryo bandı oluşmadı (kötümser = iyimser): tahmin güvenilmez")
    if d.get("ters_dcf") is not None and d["ters_dcf"] <= TERS_DCF_ALT:
        u.append("Ters DCF alt sınırda (−%50): fiyat daha da sert küçülme varsayıyor olabilir")
    if d.get("celiski_kat") and d["celiski_kat"] > CELISKI_KAT:
        u.append("⚠️ Yöntemler çelişiyor: en iyimser yöntem en kötümserin %.1f katı, sonuç belirsiz" % d["celiski_kat"])
    if d["sinif"] == "holding":
        u.append("Holding: tarihsel PD/DD (kendi holding iskontosu) ağırlıklı; iştirak bazlı net varlık değeri yok")
    return u


def durum(kapanis, baz, inceleme, iyimser, uyarili=False):
    """uyarili: uyarılarda ⚠ var → en fazla 🟡 (Apps Script'teki "Durum (canlı)" formülüyle AYNI kural)."""
    if not baz:
        return "⚪ veri yok"
    if kapanis <= inceleme:
        return "🟡 adil değerin altında · ⚠ uyarılı" if uyarili else "🟢 güven marjının altında"
    if kapanis <= baz:
        return "🟡 adil değerin altında"
    if iyimser and kapanis > iyimser:
        return "🔴 iyimser senaryonun üstünde"
    return "⚪ adil değer bandında"


def aday_mi(s):
    return bool(s.get("adil_baz") and s.get("inceleme_seviyesi") and s["kapanis"] <= s["inceleme_seviyesi"]
                and not any("⚠" in u for u in s.get("uyarilar") or [])
                and (s.get("yontemler") or "").count("%") >= 3)


def _oran(a, b):
    return a / b if a is not None and b not in (None, 0) and a > 0 and b > 0 else None


def one_cikan_alanlar(s):
    """(önem, metin) listesi → en belirgin 3 metin."""
    a = []
    for alan, sek, ad in (("fk", "fk_sektor", "F/K"), ("pddd", "pddd_sektor", "PD/DD"),
                          ("fd_favok", "fd_favok_sektor", "FD/FAVÖK")):
        o = _oran(s.get(alan), s.get(sek))
        if o and o < 0.75:
            a.append((1 - o, "%s %.1f, sektör ortancası %.1f (%%%d daha düşük)" % (ad, s[alan], s[sek], round((1 - o) * 100))))
    for alan, ort, ad in (("fk", "fk_5y_ortanca", "F/K"), ("pddd", "pddd_5y_ortanca", "PD/DD")):
        o = _oran(s.get(alan), s.get(ort))
        if o and o < 0.8:
            a.append((0.8 * (1 - o), "%s kendi 5 yıllık ortancasının altında (%.1f / %.1f)" % (ad, s[alan], s[ort])))
    o = _oran(s.get("roe_yuzde"), s.get("roe_sektor"))
    if o and o > 1.3:
        a.append((min(o - 1, 1.0) * 0.9, "ROE %%%.1f, sektörün %.1f katı" % (s["roe_yuzde"], o)))
    t = s.get("ters_dcf_buyume_yuzde")
    if t is not None and t <= 2:
        a.append((0.6 + max(0, -t) / 50, ("fiyat yıllık %%%.0f küçülme varsayıyor (ters DCF)" % -t) if t < 0
                  else ("fiyat yalnız yıllık %%%.1f büyüme varsayıyor (ters DCF)" % t)))
    tv = s.get("temettu_verimi_yuzde")
    if tv and tv >= 5:
        a.append((tv / 20, "temettü verimi %%%.1f" % tv))
    fc = s.get("fcf_kar_donusum")
    if fc and fc >= 0.8 and s.get("sinif") not in ("banka", "sigorta", "araci"):
        a.append((0.4, "kârın nakde dönüşümü güçlü (FCF/kâr %.2f)" % fc))
    a.sort(key=lambda x: -x[0])
    return [m for _, m in a[:3]]


def one_cikanlar(satirlar, n=3):
    def puan(s):
        p = min(s.get("potansiyel_yuzde") or 0, 100)
        if (s.get("roe_yuzde") or 0) > (s.get("roe_sektor") or 1e9):
            p += 10
        if (s.get("fcf_kar_donusum") or 0) >= 0.7:
            p += 5
        if s.get("sinif") == "dongusel":
            p -= 10
        p += 3 * (s.get("yontemler") or "").count("%")
        if s.get("kalite_puani") is not None:  # v2.1: Erdinç/Graham kalite katkısı ±10
            p += (s["kalite_puani"] - 50) / 5.0
        return p
    uygun = [s for s in satirlar if s.get("adil_baz") and (s.get("potansiyel_yuzde") or 0) <= 150]
    adaylar = sorted([s for s in uygun if s.get("aday")], key=lambda s: -puan(s))
    yedek = sorted([s for s in uygun if not s.get("aday") and (s.get("durum") or "").startswith("🟢")
                    and not any("⚠" in u for u in s.get("uyarilar") or [])], key=lambda s: -puan(s))
    out = []
    for s in (adaylar + yedek)[:n]:
        out.append({"kod": s["kod"], "evren": s.get("evren"), "ad": s.get("ad"), "sektor": s.get("sektor"), "sinif": s.get("sinif"),
                    "aday": bool(s.get("aday")), "kapanis": s.get("kapanis"), "adil_kotumser": s.get("adil_kotumser"),
                    "adil_baz": s.get("adil_baz"), "adil_iyimser": s.get("adil_iyimser"),
                    "potansiyel_yuzde": s.get("potansiyel_yuzde"), "inceleme_seviyesi": s.get("inceleme_seviyesi"),
                    "one_cikan_alanlar": one_cikan_alanlar(s), "uyarilar": s.get("uyarilar") or [],
                    "kalite_puani": s.get("kalite_puani"), "kalite_olcutleri": s.get("kalite_olcutleri"),
                    "sonraki_bilanco": s.get("sonraki_bilanco"), "sonraki_temettu": s.get("sonraki_temettu"),
                    "puan": round(puan(s), 1)})
    return out


def degisimler(yeni, eski):
    """Önceki çalışmaya göre durum veya aday bilgisi değişen hisseler."""
    once = {h.get("kod"): h for h in eski or [] if h.get("kod")}
    out = []
    for h in yeni:
        o = once.get(h.get("kod"))
        if not o or h.get("hata"):
            continue
        e_d, y_d = (o.get("durum") or "")[:1], (h.get("durum") or "")[:1]
        if bool(o.get("aday")) != bool(h.get("aday")) or e_d != y_d:
            out.append({"kod": h["kod"], "eski_durum": o.get("durum"), "yeni_durum": h.get("durum"),
                        "eski_aday": bool(o.get("aday")), "yeni_aday": bool(h.get("aday")),
                        "kapanis": h.get("kapanis"), "adil_baz": h.get("adil_baz")})
    return out


def tarih(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d") if ts else None


def bant_notu(guncel, bant, ad):
    if guncel is None or not bant or guncel <= 0:
        return None
    if guncel < bant["min"]:
        return "%s 5 yıllık bandının altında (%.3f < en düşük %.3f)" % (ad, guncel, bant["min"])
    if guncel > bant["max"]:
        return "%s 5 yıllık bandının üstünde (%.3f > en yüksek %.3f)" % (ad, guncel, bant["max"])
    return None


def usd_kur(tum):
    """Tutarların TL kapanışa göre katı: kapanış / (PD/DD × hisse başı defter değeri). TradingView endeks
    sorgusunda (BIST100) tutarları USD verir → ≈ USD/TL kuru; tüm piyasa sorgusunda TL verir → ≈ 1."""
    vs = [r["close"] / (r["price_book_fq"] * r["book_value_per_share_fq"]) for r in tum
          if (r.get("close") or 0) > 0 and (r.get("price_book_fq") or 0) > 0 and (r.get("book_value_per_share_fq") or 0) > 0]
    return statistics.median(vs) if len(vs) >= 20 else None


def ileri_fk_ekle(satirlar, kur):
    """Analist ileri yıl HBK tahmini (USD) varsa 'fk_ileri' alanını kopya kayıtlara ekler."""
    out = []
    for r in satirlar:
        r = dict(r)
        e = r.get("earnings_per_share_forecast_next_fy")
        r["fk_ileri"] = (r["close"] / kur / e) if kur and e and e > 0 and r.get("close") else None
        out.append(r)
    return out


def guven_puani(d, gruplar, uyari_listesi):
    """0–100: yöntem sayısı (40) + eş grubun darlığı (20) + yöntemlerin uyumu (20) + ⚠ uyarısızlık (20)."""
    n = len([k for k in d.get("kullanilan") or [] if k != "ddm"])
    p = {0: 0, 1: 10, 2: 25, 3: 35}.get(n, 40)
    p += {"industry": 20, "sector": 12, "piyasa": 5}.get(gruplar, 0)
    k = d.get("celiski_kat")
    p += 10 if k is None else (20 if k <= 1.5 else 15 if k <= 2 else 8 if k <= CELISKI_KAT else 0)
    p += max(0, 20 - 10 * sum("⚠" in u for u in uyari_listesi))
    return p


def izleme_listesi(yol=LATEST_YOL):
    """v2.2: akşam taramasının izleme listesi kodları (data/latest.json → watchlist_durum); hata olursa boş küme."""
    try:
        with open(yol, encoding="utf-8") as f:
            w = json.load(f).get("watchlist_durum") or {}
        return {str(k).upper() for k in w}
    except Exception:
        return set()


def gunluk_islem_tl(r):
    """30 günlük ortalama hacim (adet) × kapanış (TL) ≈ ortalama günlük işlem tutarı, TL."""
    v, c = r.get("average_volume_30d_calc"), r.get("close")
    return v * c if v and c and v > 0 and c > 0 else None


DUSUK_LIKIT = "BIST100 dışı · düşük likidite"


def ek_evren(tum, bist100_kodlar, esik_tl, izleme=(), alt_esik_tl=None):
    """v2.2: BIST100 dışında değerlenecek hisseler → {kod: evren etiketi}. İzleme listesi likiditeden bağımsız girer."""
    out = {}
    for r in tum:
        k = r.get("kod")
        if not k or k in bist100_kodlar or not r.get("close"):
            continue
        if k in izleme:
            out[k] = "BIST100 dışı · izleme listesi"
        elif (gunluk_islem_tl(r) or 0) >= esik_tl:
            out[k] = "BIST100 dışı · likit"
        elif alt_esik_tl and (gunluk_islem_tl(r) or 0) >= alt_esik_tl:
            out[k] = DUSUK_LIKIT
    return out


def degerle(bist100, tum, ayar, gecmis=None, bedelli=None, ek=None):
    kur = usd_kur(bist100) or usd_kur(tum)
    buy = [x["total_revenue_yoy_growth_ttm"] for x in tum if x.get("total_revenue_yoy_growth_ttm") is not None]
    buyume_ortanca = statistics.median(buy) if len(buy) >= 20 else None
    kur_tum = usd_kur(tum) or 1.0
    tum, bist100 = ileri_fk_ekle(tum, kur_tum), ileri_fk_ekle(bist100, kur)
    tablo = es_grup_tablosu(tum, ayar.get("es_grup_alt_pd_dilim", 0.0))
    # v2.2: BIST100 satırları kendi (USD) sorgusundan; ek hisseler tüm piyasa sorgusundan (TL, kur ≈ 1)
    b_kodlar = {r["kod"] for r in bist100}
    liste = [(r, kur, "BIST100") for r in bist100] + \
            [(r, kur_tum, (ek or {})[r["kod"]]) for r in tum if r.get("kod") in (ek or {}) and r["kod"] not in b_kodlar]
    satirlar = []
    for r, kur_r, evren in sorted(liste, key=lambda x: x[0]["kod"]):
        kap = r.get("close")
        if not kap:
            continue
        try:
            d = hisse_degerle(r, tablo, ayar, gecmis)
        except Exception as e:
            satirlar.append({"kod": r["kod"], "hata": str(e)[:120]})
            continue
        tl = lambda o: round(kap * o, 2) if o else None
        baz = tl(d["baz"])
        inceleme = round(baz * (1 - d["guven_marji"]), 2) if baz else None
        gruplar = {a: es_grup(tablo, a, r) for a in ("fk", "pddd", "fd_favok", "roe")}
        nxt = r.get("earnings_release_next_date")
        satirlar.append({
            "kod": r["kod"], "evren": evren, "ad": r.get("description"), "sektor": sektor_etiket(r, d["sinif"]),
            "alt_sektor": r.get("industry"), "sinif": d["sinif"], "kapanis": kap,
            "adil_kotumser": tl(d["kotumser"]), "adil_baz": baz, "adil_iyimser": tl(d["iyimser"]),
            "inceleme_seviyesi": inceleme, "guven_marji_yuzde": round(d["guven_marji"] * 100, 1),
            "potansiyel_yuzde": round((baz / kap - 1) * 100, 1) if baz else None,
            "tavanli_yontemler": d.get("tavanli_yontemler"),
            "adil_baz_tavan_haric": tl(d.get("baz_tavan_haric")),
            "potansiyel_tavan_haric_yuzde": round((d["baz_tavan_haric"] - 1) * 100, 1) if d.get("baz_tavan_haric") else None,
            "duyarlilik_ke_eksi2": tl(d["duyarlilik"]["ke_eksi2"]), "duyarlilik_ke_arti2": tl(d["duyarlilik"]["ke_arti2"]),
            "ters_dcf_buyume_yuzde": round(d["ters_dcf"] * 100, 1) if d["ters_dcf"] is not None else None,
            "fk": r.get("price_earnings_ttm"), "fk_sektor": (gruplar["fk"][0] or {}).get("p50"),
            "pddd": r.get("price_book_fq"), "pddd_sektor": (gruplar["pddd"][0] or {}).get("p50"),
            "fd_favok": r.get("enterprise_value_ebitda_ttm"), "fd_favok_sektor": None if d["sinif"] in FINANSAL else (gruplar["fd_favok"][0] or {}).get("p50"),
            "roe_yuzde": r.get("return_on_equity"), "roe_sektor": (gruplar["roe"][0] or {}).get("p50"),
            "borc_ozk": r.get("debt_to_equity"),
            "fcf_kar_donusum": (r["free_cash_flow"] / r["net_income"]) if r.get("free_cash_flow") is not None
            and r.get("net_income") and r["net_income"] > 0 else None,
            "temettu_verimi_yuzde": r.get("dividends_yield_current"), "beta": r.get("beta_1_year"),
            "ozkaynak_maliyeti_usd_yuzde": round(d["ke"] * 100, 2),
            "es_grup": gruplar["fk"][1] or gruplar["pddd"][1],
            "yontemler": ", ".join("%s %%%d" % (k, round(d["agirlik"][k] * 100)) for k in d["kullanilan"]),
            "sonraki_bilanco": dt.datetime.fromtimestamp(nxt, dt.timezone.utc).strftime("%Y-%m-%d") if nxt else None,
            "uyarilar": uyarilar(r, d, tablo),
            "sonraki_temettu": tarih(r.get("ex_dividend_date_upcoming")),
            "temettu_odeme": tarih(r.get("dividend_payment_date_upcoming")),
        })
        g = (gecmis or {}).get(r["kod"]) or {}
        fb, pb = g.get("fk_bant"), g.get("pddd_bant")
        satirlar[-1].update({"fk_5y_ortanca": (fb or {}).get("ortanca"), "pddd_5y_ortanca": (pb or {}).get("ortanca"),
                             "fk_5y_bant": fb, "pddd_5y_bant": pb})
        for n_ in (bant_notu(r.get("price_earnings_ttm"), fb, "F/K"), bant_notu(r.get("price_book_fq"), pb, "PD/DD")):
            if n_:
                satirlar[-1]["uyarilar"].append(n_)
        # v2.0 analist çapraz kontrolü (modele girmez): TradingView hedef fiyatı USD → TL
        pta, n_an = r.get("price_target_average"), r.get("recommendation_total")
        hedef = round(pta * kur_r, 2) if pta and kur_r else None
        satirlar[-1].update({"analist_hedef": hedef, "analist_sayisi": int(n_an) if n_an else None,
                             "analist_fark_yuzde": round((hedef / kap - 1) * 100, 1) if hedef else None,
                             "fk_ileri": round(r["fk_ileri"], 2) if r.get("fk_ileri") else None,
                             "yontem_celiski_kat": round(d["celiski_kat"], 2) if d.get("celiski_kat") else None})
        if hedef and baz and (n_an or 0) >= 3 and abs(baz / hedef - 1) > 0.4:
            satirlar[-1]["uyarilar"].append("Analist ortalama hedefi %.2f TL (%d kurum): modelin baz değerinden belirgin farklı"
                                            % (hedef, n_an))
        # v2.1 Yaşar Erdinç / Graham kalite süzgeci ve bedelli sermaye artırımı notu
        kp, km = kalite_erdinc(r, gruplar["roe"][0], d["sinif"], buyume_ortanca)
        satirlar[-1].update({"kalite_puani": kp, "kalite_olcutleri": km})
        uy = satirlar[-1]["uyarilar"]
        if kp is not None and kp < KALITE_ESIK and ucuz_mu(d) and not any("Değer tuzağı" in x for x in uy):
            uy.append("⚠️ Kalite süzgeci zayıf (Erdinç/Graham ölçütleri %s): ucuz görünmesi değer tuzağı olabilir"
                      % km.split(":")[0])
        if (bedelli or {}).get(r["kod"]):
            uy.append("KAP: bedelli sermaye artırımı bildirimi (%s); bu duyurulardan sonra getiri ortalamada negatif"
                      % bedelli[r["kod"]])
        if evren == DUSUK_LIKIT:      # öneri 2026-H46-2: bilgi için değerlenir; ⚠️ olduğu için ⭐ aday / öne çıkan olamaz
            uy.append("⚠️ Düşük likidite (günlük işlem < %d mn TL): fiyat az işlemle oynar, model güveni düşük"
                      % (ayar.get("ek_likidite_esik_mn_tl") or 50))
        satirlar[-1]["guven_puani"] = guven_puani(d, satirlar[-1]["es_grup"], satirlar[-1]["uyarilar"])
        satirlar[-1]["durum"] = durum(kap, baz, inceleme, tl(d["iyimser"]),
                                      any("⚠" in u for u in satirlar[-1]["uyarilar"]))
        satirlar[-1]["aday"] = aday_mi(satirlar[-1])
    # v2.2.1: BIST100 dışında adil değeri hesaplanamayan satırlar (ETF, sertifika, verisi olmayan yeni şirket) listeye girmez
    return [x for x in satirlar if x.get("evren", "BIST100") == "BIST100" or x.get("adil_baz")]


CSV_SAYI = ["kapanis", "adil_kotumser", "adil_baz", "adil_iyimser", "inceleme_seviyesi", "guven_marji_yuzde",
            "potansiyel_yuzde", "duyarlilik_ke_eksi2", "duyarlilik_ke_arti2", "ters_dcf_buyume_yuzde", "fk",
            "fk_sektor", "pddd", "pddd_sektor", "fd_favok", "fd_favok_sektor", "roe_yuzde", "roe_sektor",
            "borc_ozk", "fcf_kar_donusum", "temettu_verimi_yuzde", "beta", "ozkaynak_maliyeti_usd_yuzde",
            "fk_5y_ortanca", "pddd_5y_ortanca"]
CSV_METIN = ["kod", "ad", "sektor", "alt_sektor", "sinif", "durum", "yontemler", "sonraki_bilanco", "uyari",
             "sonraki_temettu"]
CSV_EK_SAYI = ["guven_puani", "analist_hedef", "analist_fark_yuzde", "analist_sayisi", "fk_ileri",
               "kalite_puani"]  # v2.0/v2.1: EN SONA
CSV_SON_METIN = ["evren"]  # v2.2: metin sütunu, sayıların da ARKASINDA (eski sütunlar kaymaz)


def csv_yaz(satirlar, yol=CSV_YOL):
    """Sayılar ×100 tamsayı (boş = veri yok). Sütun sırası DEĞİŞTİRİLMEZ: tablo formülleri buna bağlı."""
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(CSV_METIN[:5] + [c + "_x100" for c in CSV_SAYI] + CSV_METIN[5:] + [c + "_x100" for c in CSV_EK_SAYI] + CSV_SON_METIN)
        for s in satirlar:
            if s.get("hata") or s.get("evren") == DUSUK_LIKIT:   # tablo sayfası büyümesin; bu satırlar yalnız JSON'da
                continue
            sayilar = ["" if s.get(c) is None else str(int(round(s[c] * 100))) for c in CSV_SAYI]
            metin2 = [s.get("durum") or "", s.get("yontemler") or "", s.get("sonraki_bilanco") or "",
                      " | ".join(s.get("uyarilar") or []), s.get("sonraki_temettu") or ""]
            ek = ["" if s.get(c) is None else str(int(round(s[c] * 100))) for c in CSV_EK_SAYI]
            w.writerow([s.get(c) or "" for c in CSV_METIN[:5]] + sayilar + metin2 + ek + [s.get(c) or "" for c in CSV_SON_METIN])


def yaz_json(d, yol=JSON_YOL):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)


def main():
    cikti = {"surum": SURUM, "uretim_zamani_utc": simdi(), "hata": None,
             "not": "Otomatik model çıktısıdır; yatırım tavsiyesi değildir. Tutarlar TL; DCF USD bazlı yapılıp TL fiyata oranlanır."}
    try:
        with open(JSON_YOL, encoding="utf-8") as f:
            eski_hisseler = json.load(f).get("hisseler") or []
    except Exception:
        eski_hisseler = []
    try:
        ayar = ayar_oku()
        tr_usd_10y_guncelle(ayar)
        abd_10y_guncelle(ayar)
        tum = tv_cek()
        bist100 = tv_cek("SYML:BIST;XU100")
        try:
            with open(GECMIS_YOL, encoding="utf-8") as f:
                gecmis = json.load(f).get("hisseler") or {}
        except Exception:
            gecmis = {}
        esik = float(ayar.get("ek_likidite_esik_mn_tl") or 50.0) * 1e6
        ek = ek_evren(tum, {r["kod"] for r in bist100}, esik, izleme_listesi(),
                      float(ayar.get("dusuk_likidite_esik_mn_tl") or 0) * 1e6)
        satirlar = degerle(bist100, tum, ayar, gecmis, bedelli_bildirimleri(), ek)
        cikti.update({"ayar": ayar, "evren": {"bist100": len(bist100), "es_grup_evreni": len(tum),
                                              "bist100_disi": sum(1 for x in satirlar if x.get("evren") != "BIST100"),
                                              "bist100_disi_izleme": sorted(k for k, v in ek.items() if "izleme" in v),
                                              "likidite_esigi_mn_tl": esik / 1e6},
                      "hisseler": satirlar, "adaylar": [x["kod"] for x in satirlar if x.get("aday")],
                      "one_cikanlar": one_cikanlar(satirlar),
                      "degisimler": degisimler([x for x in satirlar if x.get("evren") != DUSUK_LIKIT], eski_hisseler)})
        csv_yaz(satirlar)
        print("YAZILDI:", JSON_YOL, CSV_YOL, len(satirlar), "hisse")
    except Exception:
        traceback.print_exc()
        cikti["hata"] = traceback.format_exc().strip().splitlines()[-1][:300]
        try:
            with open(JSON_YOL, encoding="utf-8") as f:
                eski = json.load(f)
            cikti["hisseler"] = eski.get("hisseler", [])
            cikti["ayar"] = eski.get("ayar")
            cikti["onceki_uretim_utc"] = eski.get("uretim_zamani_utc")
        except Exception:
            pass
    yaz_json(cikti)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
    sys.exit(0)
