"""pykap sınaması (geçici deneme dalı; ana dala girmez). KURALLAR SONUÇ GÖRÜLMEDEN YAZILDI, 25.12.2026:
A1 KONTROL : bugün okuyabildiğimiz 40 geri alım belgesi pykap ile de okunur. GEÇME: ≥38'inde lot aynı (±1) ve tutar ±%0,1.
A2 EKSİK   : okuyamadığımız 48 şirket. GEÇME: 'indirilemedi' olan 31'in ≥28'inde metin gelir VE işlem tablosu olanların ≥%90'ında lot çıkar.
A3 HIZ     : pykap adımlarında 429 hatası 0. Karşılaştırma: bugünkü yöntem (PDF/Word) aynı makinede kaç 429 alıyor?
B  BİLANÇO : 12 BIST30 şirketi, son dönem ana ortaklık net kârı. GEÇME: ≥11'inde İş Yatırım ile fark ≤%0,5.
C  METİN   : son iş günlerinden 40 özel durum açıklaması. GEÇME: ≥%80'inde 80 karakterden uzun Türkçe metin.
"""
import collections, datetime as dt, json, random, sys, time, traceback
sys.path.insert(0, ".")
from bs4 import BeautifulSoup
import pykap, kap_tarama as kt, tms29_duzeltme as tm
S = json.load(open("data/geri_alim.json", encoding="utf-8"))["sirketler"]
hata = collections.Counter()
def oku(no):
    time.sleep(.5)
    try: return pykap.get_disclosure(no)
    except Exception as e:
        hata["429" if "429" in str(e) else type(e).__name__] += 1; return None
def satirlar(html):
    s = BeautifulSoup(html, "html.parser")
    return "\n".join(" ".join(td.get_text(" ", strip=True) for td in tr.find_all(["td", "th"])) for tr in s.find_all("tr") if not tr.find("table")), s.get_text(" ", strip=True)
t0 = time.time(); print("== A1")
K = [(k, b["detay"]) for k, v in sorted(S.items()) if v.get("detay_durum") == "ok" for b in v["bildirimler"] if b.get("detay")]
random.seed(1); K = random.sample(K, 40); ayni = 0
for k, d in K:
    x = oku(d["bildirim_no"])
    if not x: print(k, "OKUNAMADI"); continue
    r, tam = satirlar(x["html"]); p = kt._buyback_detay_parse(r)
    ok = p["lot"] is not None and abs(p["lot"] - d["lot"]) <= 1 and abs((p["tutar"] or 0) - (d["tutar"] or 0)) <= .001 * max(d["tutar"] or 0, 1); ayni += ok
    if not ok: print(k, d["bildirim_no"], "bizde", d["lot"], d["tutar"], d["satir"], "pykap", p["lot"], p["tutar"], p["satir"])
print("A1 aynı", ayni, "/", len(K), "hata", dict(hata), round(time.time() - t0)); print("== A2")
say = collections.Counter(); ornek = 0
for k, v in sorted(S.items()):
    if v.get("detay_durum") == "ok": continue
    geldi = tablo = False; lot = None
    for b in v["bildirimler"][:3]:
        x = oku(b["no"])
        if not x or not x["html"]: continue
        geldi = True; r, tam = satirlar(x["html"]); p = kt._buyback_detay_parse(r)
        tablo = tablo or "İşleme Konu Payların Nominal" in tam or "Geri Alım İşlemlerinin Detay" in tam
        if p["lot"] is not None: lot = (b["no"], b["tarih"], p["lot"], p["tutar"], p["sermaye_orani"], p["satir"], p["zincir_tutarli"]); break
    d = v["detay_durum"]; say[d, "toplam"] += 1; say[d, "metin"] += geldi; say[d, "tablo"] += tablo; say[d, "lot"] += lot is not None
    print(k, d, "metin" if geldi else "-", "tablo" if tablo else "-", lot)
    if geldi and tablo and not lot and ornek < 3: ornek += 1; print("   ÖRNEK", r[-700:].replace("\n", " / "))
print("A2", {" ".join(k): n for k, n in say.items()}, "hata", dict(hata), round(time.time() - t0)); print("== A3 (bugünkü yöntem, aynı makine)")
from kap_client._client import KapHttpClient
sonuc = collections.Counter()
with KapHttpClient(timeout=30) as h:
    try: h.get_html(kt.BASE_KAP + "/tr/bildirim-sorgu")
    except Exception: pass
    for k, v in sorted(S.items()):
        if v.get("detay_durum") != "indirilemedi": continue
        kt._SON_HATA[0] = ""; m, kay = kt._detay_getir(v["bildirimler"][0]["no"], h); sonuc["metin" if m else kt._SON_HATA[0]] += 1; time.sleep(.3)
print("A3", dict(sonuc), round(time.time() - t0)); print("== B")
iyi = 0
for k in "THYAO ASELS EREGL BIMAS TUPRS KCHOL SISE TCELL TTKOM ENKAI FROTO TOASO".split():
    try:
        f = pykap.BISTCompany(k).get_financial_statements(fromdate=str(dt.date.today() - dt.timedelta(100)), statement="income_statement")
        g = f[(f.column == "current") & f.concept.str.contains("OwnersOfParent")].iloc[0]; kap = float(g.value) * float(g.scale); y, a = int(g.period_end.year), int(g.period_end.month)
        iy = tm.cek(k, [(y, a), (y - 1, 12), (y - 1, a), (y - 2, 12)])[(y, a)]["net_kar"]; fark = abs(kap / iy - 1) * 100; iyi += fark <= .5; print(k, y, a, round(kap), round(iy), "fark %", round(fark, 3))
    except Exception as e: print(k, "HATA", type(e).__name__, str(e)[:150])
    time.sleep(.5)
print("B", iyi, "/ 12", round(time.time() - t0)); print("== C")
L = [d for d in pykap.get_disclosure_list(str(dt.date(2026, 12, 23)), str(dt.date(2026, 12, 24)), "ODA") if d.get("stockCodes") or d.get("relatedStocks")]; print("bildirim", len(L)); L = random.sample(L, 40); dolu = 0
for d in L:
    x = oku(d["disclosureIndex"]); m = (x or {}).get("text") or ""; dolu += len(m) >= 80
    if len(m) < 80: print("kısa", d["disclosureIndex"], d.get("subject"), len(m), "html", len((x or {}).get("html") or ""))
print("C", dolu, "/ 40", "hata", dict(hata), "süre", round(time.time() - t0)); print("örnek:", m[:400].replace("\n", " "))
