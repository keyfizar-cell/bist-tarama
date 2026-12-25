# -*- coding: utf-8 -*-
"""degerleme.py birim testleri (ag yok; kurgusal sirketler)."""
import csv
import os
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import degerleme as d  # noqa: E402

AYAR = d.ayar_oku("/yok.json")


def sirket(kod, sektor="Producer Manufacturing", ind="Industrial Machinery", **kw):
    r = {"kod": kod, "name": kod, "description": kod + " AS", "close": 10.0, "sector": sektor, "industry": ind,
         "market_cap_basic": 1000.0, "price_earnings_ttm": 10.0, "price_book_fq": 2.0,
         "enterprise_value_ebitda_ttm": 6.0, "return_on_equity": 20.0, "debt_to_equity": 0.5,
         "free_cash_flow": 80.0, "net_income": 100.0, "ebitda": 180.0, "net_debt": 80.0, "total_debt": 200.0,
         "dividends_yield_current": 3.0, "beta_1_year": 1.0, "earnings_release_next_date": None}
    r.update(kw)
    return r


def evren():
    tum = []
    for i, (fk, pb, ev, roe) in enumerate([(6, 1, 4, 10), (8, 1.5, 5, 15), (10, 2, 6, 20), (12, 2.5, 7, 25),
                                           (14, 3, 8, 30)]):
        tum.append(sirket("SAN%d" % i, price_earnings_ttm=fk, price_book_fq=pb, enterprise_value_ebitda_ttm=ev,
                          return_on_equity=roe))
    for i, (pb, roe) in enumerate([(0.8, 20), (1.0, 25), (1.2, 30), (1.4, 35), (1.6, 40)]):
        tum.append(sirket("BNK%d" % i, "Finance", "Major Banks", price_book_fq=pb, return_on_equity=roe,
                          price_earnings_ttm=4 + i, enterprise_value_ebitda_ttm=None, ebitda=None,
                          free_cash_flow=None))
    return tum


class EsGrup(unittest.TestCase):
    def test_dilimler_alt_sektor(self):
        t = d.es_grup_tablosu(evren())
        g, kaynak = d.es_grup(t, "fk", sirket("X"))
        self.assertEqual(kaynak, "industry")
        self.assertEqual((g["p25"], g["p50"], g["p75"]), (8, 10, 12))

    def test_az_ornekte_piyasaya_duser(self):
        t = d.es_grup_tablosu(evren())
        _, kaynak = d.es_grup(t, "fk", sirket("Y", "Utilities", "Electric Utilities"))
        self.assertEqual(kaynak, "piyasa")

    def test_uc_degerler_disarida(self):
        tum = evren() + [sirket("UC", price_earnings_ttm=500.0), sirket("NEG", price_earnings_ttm=-3.0)]
        g, _ = d.es_grup(d.es_grup_tablosu(tum), "fk", sirket("X"))
        self.assertEqual(g["n"], 5)


class Yontemler(unittest.TestCase):
    def setUp(self):
        self.t = d.es_grup_tablosu(evren())

    def test_goreli_fk_ortanca_esitse_1(self):
        self.assertAlmostEqual(d.goreli_oran(sirket("X"), self.t, "fk", "p50"), 1.0)
        self.assertAlmostEqual(d.goreli_oran(sirket("X", price_earnings_ttm=5.0), self.t, "fk", "p50"), 2.0)

    def test_zarar_eden_fk_yok(self):
        self.assertIsNone(d.goreli_oran(sirket("X", price_earnings_ttm=None), self.t, "fk", "p50"))

    def test_dcf_buyume_arttikca_deger_artar(self):
        r = sirket("X")
        a, b = d.dcf_oran(r, 0.0, 0.12, 0.025), d.dcf_oran(r, 0.08, 0.12, 0.025)
        self.assertTrue(a and b and b > a)

    def test_dcf_negatif_fcf_yok(self):
        self.assertIsNone(d.dcf_oran(sirket("X", free_cash_flow=-5.0), 0.04, 0.12, 0.025))

    def test_ters_dcf_tutarli(self):
        r = sirket("X")
        g = d.ters_dcf(r, 0.12, 0.025)
        self.assertIsNotNone(g)
        self.assertAlmostEqual(d.dcf_oran(r, g, 0.12, 0.025), 1.0, places=3)

    def test_roe_ayarli_pddd(self):
        b = sirket("B", "Finance", "Major Banks", price_book_fq=1.0, return_on_equity=60.0)
        self.assertAlmostEqual(d.roe_pddd_oran(b, self.t, "p50"), 1.2 * 2.0)  # ROE oranı 2'de sınırlanır

    def test_yalniz_ddm_ise_deger_yok(self):
        self.assertIsNone(d.harmanla({"ddm": 1.5}, d.AGIRLIK["holding"]))
        self.assertAlmostEqual(d.harmanla({"pddd": 1.0, "ddm": 2.0}, {"pddd": 0.5, "ddm": 0.5}), 1.5)

    def test_tek_yontem_ust_siniri(self):
        self.assertAlmostEqual(d.harmanla({"pddd": 10.0}, {"pddd": 1.0}, 3.0), 3.0)


class Butun(unittest.TestCase):
    def test_siniflar_ve_sira(self):
        self.assertEqual(d.sinif(sirket("AKBNK", "Finance", "Major Banks")), "banka")
        self.assertEqual(d.sinif(sirket("KCHOL")), "holding")
        self.assertEqual(d.sinif(sirket("SAHOL", "Finance", "Major Banks")), "holding")
        self.assertEqual(d.sinif(sirket("EKGYO")), "gyo")
        self.assertEqual(d.sinif(sirket("EREGL", "Non-Energy Minerals", "Steel")), "dongusel")
        satir = d.degerle([sirket("SAN2"), sirket("BNK1", "Finance", "Major Banks", price_book_fq=1.0,
                                                   return_on_equity=25, free_cash_flow=None)], evren(), AYAR)
        for s in satir:
            self.assertLessEqual(s["adil_kotumser"], s["adil_baz"])
            self.assertLessEqual(s["adil_baz"], s["adil_iyimser"])
            self.assertAlmostEqual(s["inceleme_seviyesi"], round(s["adil_baz"] * 0.85, 2), places=1)

    def test_durum(self):
        self.assertTrue(d.durum(8, 10, 8.5, 12).startswith("🟢"))
        self.assertTrue(d.durum(9, 10, 8.5, 12).startswith("🟡"))
        self.assertTrue(d.durum(13, 10, 8.5, 12).startswith("🔴"))
        self.assertTrue(d.durum(11, 10, 8.5, 12).startswith("⚪"))

    def test_deger_tuzagi(self):
        t = d.es_grup_tablosu(evren())
        r = sirket("TZK", price_earnings_ttm=3.0, return_on_equity=4.0, free_cash_flow=-10.0)
        dd = d.hisse_degerle(r, t, AYAR)
        self.assertTrue(any("Değer tuzağı" in u for u in d.uyarilar(r, dd, t)))

    def test_csv_tamsayi(self):
        satir = d.degerle([sirket("SAN2")], evren(), AYAR)
        with tempfile.TemporaryDirectory() as k:
            yol = os.path.join(k, "a.csv")
            d.csv_yaz(satir, yol)
            with open(yol, encoding="utf-8") as f:
                rows = list(csv.reader(f))
        self.assertEqual(rows[0][0], "kod")
        self.assertEqual(rows[1][rows[0].index("kapanis_x100")], "1000")
        for h, v in zip(rows[0], rows[1]):
            if h.endswith("_x100") and v:
                int(v)


class Gecmis(unittest.TestCase):
    G = {"KCHOL": {"pddd_bant": {"min": 0.5, "ortanca": 0.6, "max": 1.1}, "yillar": {"2024": {"pddd": 0.8}, "2025": {"pddd": 0.5}}}}

    def test_tarihsel_pddd_tv_varsa(self):
        r = sirket("KCHOL", price_book_fq=0.4)
        self.assertAlmostEqual(d.tarihsel_pddd_oran(r, self.G), 1.5)

    def test_tarihsel_pddd_tv_yoksa_son_yil(self):
        r = sirket("KCHOL", price_book_fq=None)
        self.assertAlmostEqual(d.tarihsel_pddd_oran(r, self.G), 1.2)  # 0.6 / 0.5 (2025)

    def test_holding_tv_verisi_eksikken_deger_uretir(self):
        r = sirket("KCHOL", price_book_fq=None, price_earnings_ttm=None, ebitda=None,
                   enterprise_value_ebitda_ttm=None, free_cash_flow=None, dividends_yield_current=0)
        s = d.degerle([r], evren(), AYAR, self.G)[0]
        self.assertEqual(s["sinif"], "holding")
        self.assertAlmostEqual(s["adil_baz"], 12.0, places=1)  # yalnız tarihsel PD/DD → 10 × 1.2
        self.assertEqual(s["pddd_5y_ortanca"], 0.6)

    def test_bant_notu(self):
        b = {"min": 3.0, "ortanca": 6.0, "max": 9.0}
        self.assertIn("altında", d.bant_notu(2.0, b, "F/K"))
        self.assertIn("üstünde", d.bant_notu(12.0, b, "F/K"))
        self.assertIsNone(d.bant_notu(5.0, b, "F/K"))


class OneCikanlar(unittest.TestCase):
    def s(self, kod, **kw):
        x = {"kod": kod, "adil_baz": 12, "kapanis": 10, "potansiyel_yuzde": 20, "aday": True, "durum": "🟢 x",
             "uyarilar": [], "yontemler": "dcf %40, fk %20, pddd %10", "sinif": "sanayi", "fk": 5, "fk_sektor": 10,
             "pddd": 1, "pddd_sektor": 1.1, "roe_yuzde": 30, "roe_sektor": 15, "fcf_kar_donusum": 0.9,
             "temettu_verimi_yuzde": 6, "ters_dcf_buyume_yuzde": -5, "fk_5y_ortanca": 8, "pddd_5y_ortanca": 1.0}
        x.update(kw)
        return x

    def test_en_fazla_uc_ve_once_aday(self):
        ss = [self.s("A", potansiyel_yuzde=30), self.s("B", potansiyel_yuzde=50), self.s("C", aday=False, potansiyel_yuzde=90),
              self.s("D", potansiyel_yuzde=10), self.s("E", potansiyel_yuzde=200)]
        o = [x["kod"] for x in d.one_cikanlar(ss)]
        self.assertEqual(o, ["B", "A", "D"])  # E aşırı uç → dışarıda; C aday değil, adaylar yetince girmez

    def test_aday_yetmezse_uyarisiz_yesil(self):
        ss = [self.s("A"), self.s("B", aday=False), self.s("C", aday=False, uyarilar=["⚠️ x"])]
        self.assertEqual([x["kod"] for x in d.one_cikanlar(ss)], ["A", "B"])

    def test_alanlar(self):
        al = d.one_cikan_alanlar(self.s("A"))
        self.assertEqual(len(al), 3)
        self.assertTrue(any("F/K" in a and "sektör" in a for a in al))


class AdayVeDegisim(unittest.TestCase):
    def test_aday_kurali(self):
        s = {"kapanis": 8, "adil_baz": 10, "inceleme_seviyesi": 8.5, "uyarilar": [], "yontemler": "dcf %40, fk %20, pddd %10"}
        self.assertTrue(d.aday_mi(s))
        self.assertFalse(d.aday_mi(dict(s, uyarilar=["⚠️ Değer tuzağı riski: x"])))
        self.assertFalse(d.aday_mi(dict(s, yontemler="pddd %25")))
        self.assertFalse(d.aday_mi(dict(s, kapanis=9)))
        self.assertTrue(d.aday_mi(dict(s, uyarilar=["Holding: tarihsel PD/DD ağırlıklı"])))  # ⚠ olmayan not engel değil
        self.assertFalse(d.aday_mi(dict(s, uyarilar=["⚠️ Kalite: ROE düşük"])))  # v1.5: kalite notu da engeller

    def test_degisimler(self):
        eski = [{"kod": "A", "durum": "⚪ bant", "aday": False}, {"kod": "B", "durum": "🟢 x", "aday": True},
                {"kod": "C", "durum": "🟡 y", "aday": False}]
        yeni = [{"kod": "A", "durum": "🟢 x", "aday": True}, {"kod": "B", "durum": "🟢 x", "aday": True},
                {"kod": "C", "durum": "🔴 z", "aday": False}, {"kod": "D", "durum": "🟢", "aday": True}]
        dd = {x["kod"]: x for x in d.degisimler(yeni, eski)}
        self.assertEqual(set(dd), {"A", "C"})  # B değişmedi, D'nin öncesi yok
        self.assertTrue(dd["A"]["yeni_aday"])


class DusukLikidite(unittest.TestCase):
    def test_etiket_ve_csv_disinda(self):
        import csv
        import os
        import tempfile
        import degerleme as d
        with unittest.mock.patch.object(d, "gunluk_islem_tl", lambda r: r["tl"]):
            tum = [{"kod": k, "close": 1.0, "tl": t} for k, t in (("AAA", 60e6), ("BBB", 10e6), ("CCC", 1e6))]
            e = d.ek_evren(tum, set(), 50e6, (), 5e6)
            self.assertEqual(e, {"AAA": "BIST100 dışı · likit", "BBB": d.DUSUK_LIKIT})
            self.assertNotIn("BBB", d.ek_evren(tum, set(), 50e6))          # alt eşik verilmezse eski davranış
        with tempfile.TemporaryDirectory() as k:
            y = os.path.join(k, "a.csv")
            d.csv_yaz([{"kod": "AAA", "evren": e["AAA"]}, {"kod": "BBB", "evren": e["BBB"]}], y)
            with open(y, encoding="utf-8") as f:
                self.assertEqual([r[0] for r in csv.reader(f)][1:], ["AAA"])


if __name__ == "__main__":
    unittest.main()


class V15Kurallar(unittest.TestCase):
    def test_uyarili_en_fazla_sari(self):
        self.assertTrue(d.durum(8, 10, 8.5, 12, uyarili=True).startswith("🟡"))
        self.assertTrue(d.durum(8, 10, 8.5, 12, uyarili=False).startswith("🟢"))

    def test_kalite_ve_zarar_uyarisi_isaretli(self):
        t = d.es_grup_tablosu(evren())
        r = sirket("ZRR", net_income=-5.0, price_earnings_ttm=None, return_on_equity=-10.0)
        u = d.uyarilar(r, d.hisse_degerle(r, t, AYAR), t)
        self.assertTrue(any(x.startswith("⚠️ Son 12 ay zarar") for x in u))
        self.assertTrue(any(x.startswith("⚠️") and "Kalite" in x or "Değer tuzağı" in x for x in u))

    def test_zarar_eden_yesil_olamaz(self):
        satir = d.degerle([sirket("ZRR", close=1.0, net_income=-5.0, price_earnings_ttm=None, return_on_equity=-10.0)],
                          evren(), AYAR)[0]
        self.assertFalse(satir["durum"].startswith("🟢"))
        self.assertFalse(satir["aday"])

    def test_tavan_uyarisi(self):
        dd = {"sinif": "sanayi", "ust": 2.0, "yontem_oranlari": {"pddd": 2.5}, "kullanilan": ["pddd", "fk"],
              "baz": 2.0, "kotumser": 2.0, "iyimser": 2.0}
        u = d.uyarilar(sirket("UCK"), dd, d.es_grup_tablosu(evren()))
        self.assertTrue(any("tavana" in x for x in u))
        self.assertTrue(any("Senaryo bandı" in x for x in u))

    def test_tavanli_yontem_haric_baz(self):
        """Öneri 2026-H51-3: tavana dayanan yöntem hariç baz değer ayrıca raporlanır."""
        t = d.es_grup_tablosu(evren())
        r = sirket("UCK", price_book_fq=0.3)          # PD/DD ortancanın çok altında → pddd tavana dayanır
        dd = d.hisse_degerle(r, t, AYAR)
        self.assertIn("pddd", dd["tavanli_yontemler"])
        self.assertIsNotNone(dd["baz_tavan_haric"])
        self.assertLess(dd["baz_tavan_haric"], dd["baz"])
        self.assertTrue(any("hariç adil değer" in x for x in d.uyarilar(r, dd, t)))
        satir = d.degerle([r], evren(), AYAR)[0]
        self.assertAlmostEqual(satir["adil_baz_tavan_haric"], round(10.0 * dd["baz_tavan_haric"], 2), places=2)
        self.assertEqual(satir["tavanli_yontemler"], dd["tavanli_yontemler"])
        # tavan yoksa alanlar boş
        normal = d.degerle([sirket("SAN2")], evren(), AYAR)[0]
        self.assertIsNone(normal["adil_baz_tavan_haric"])

    def test_varsayilan_tavan_iki(self):
        self.assertEqual(d.VARSAYILAN_AYAR["tek_yontem_ust_sinir"], 2.0)

    def test_sektor_etiket_ve_sinif(self):
        self.assertEqual(d.sinif(sirket("ALARK", "Finance", "Real Estate Development")), "holding")
        self.assertEqual(d.sektor_etiket(sirket("KCHOL", "Energy Minerals", "Oil Refining/Marketing"), "holding"), "Holding")
        self.assertEqual(d.sektor_etiket(sirket("RGYAS", "Finance", "Real Estate Development"), "sanayi"), "Gayrimenkul")

    def test_finansalda_sektor_fd_favok_bos(self):
        satir = d.degerle([sirket("BNK1", "Finance", "Major Banks", price_book_fq=1.0, return_on_equity=25,
                                 free_cash_flow=None, enterprise_value_ebitda_ttm=None)], evren(), AYAR)[0]
        self.assertIsNone(satir["fd_favok_sektor"])

    def test_likidite_alt_dilim(self):
        tum = [sirket("K%02d" % i, market_cap_basic=float(i + 1), price_earnings_ttm=float(i + 1)) for i in range(20)]
        t0 = d.es_grup_tablosu(tum)
        t2 = d.es_grup_tablosu(tum, 0.2)
        self.assertEqual(t0["fk"][("piyasa", "")]["n"], 20)
        self.assertEqual(t2["fk"][("piyasa", "")]["n"], 16)



class V20(unittest.TestCase):
    """v2.0: geometrik birleştirme, ileri F/K, zarar edende alt dilim PD/DD, çelişki, güven puanı, analist."""

    def test_geometrik_birlestirme(self):
        self.assertAlmostEqual(d.harmanla({"pddd": 2.0, "fk": 0.5}, {"pddd": 0.5, "fk": 0.5}, 2.0, geo=True), 1.0)
        # aritmetik ortalama aynı girdide 1,25 verir → uç değer sonucu daha az çeker
        self.assertAlmostEqual(d.harmanla({"pddd": 2.0, "fk": 0.5}, {"pddd": 0.5, "fk": 0.5}, 2.0), 1.25)
        # simetrik sınır: 10 kat → 2, 0,01 kat → 0,5
        self.assertAlmostEqual(d.harmanla({"pddd": 10.0, "fk": 0.01}, {"pddd": 0.5, "fk": 0.5}, 2.0, geo=True), 1.0)
        self.assertTrue(d.VARSAYILAN_AYAR["geometrik_birlestirme"])

    def test_ileri_fk_agirligi(self):
        a = d.agirlik_ayarla({"fk": 0.2, "pddd": 0.8}, {"fk": 1.0, "fk_ileri": 1.2})
        self.assertAlmostEqual(a["fk"], 0.1)
        self.assertAlmostEqual(a["fk_ileri"], 0.1)
        self.assertAlmostEqual(sum(a.values()), 1.0)
        a = d.agirlik_ayarla({"fk": 0.2, "pddd": 0.8}, {"fk": None, "fk_ileri": 1.2})
        self.assertEqual(a, {"fk_ileri": 0.2, "pddd": 0.8})
        self.assertEqual(d.agirlik_ayarla({"fk": 0.2}, {"fk": 1.0}), {"fk": 0.2})

    def test_usd_kur_ve_ileri_fk(self):
        tum = [sirket("K%02d" % i, close=50.0, price_book_fq=2.0, book_value_per_share_fq=0.5,
                      earnings_per_share_forecast_next_fy=0.1) for i in range(25)]
        self.assertAlmostEqual(d.usd_kur(tum), 50.0)
        self.assertIsNone(d.usd_kur(tum[:5]))
        r = d.ileri_fk_ekle(tum[:1], 50.0)[0]
        self.assertAlmostEqual(r["fk_ileri"], 10.0)  # 50 TL / 50 = 1 USD; 1 / 0,1 = 10
        self.assertNotIn("fk_ileri", tum[0])  # girdi değişmez

    def test_zarar_edende_pddd_alt_dilim(self):
        t = d.es_grup_tablosu(evren())
        kar = d.goreli_oran(sirket("A", price_book_fq=2.0), t, "pddd", "p50")
        zarar = d.goreli_oran(sirket("B", price_book_fq=2.0, return_on_equity=-5.0), t, "pddd", "p50")
        self.assertAlmostEqual(kar, 1.0)
        self.assertLess(zarar, kar)
        kot = d.goreli_oran(sirket("B", price_book_fq=2.0, return_on_equity=-5.0), t, "pddd", "p25")
        self.assertLess(kot, zarar)

    def test_celiski_uyarisi(self):
        self.assertAlmostEqual(d.celiski_kat({"fk": 2.0, "pddd": 0.5, "ddm": 0.01}, {"fk": .5, "pddd": .4, "ddm": .1}, 2.0), 4.0)
        self.assertIsNone(d.celiski_kat({"fk": 2.0}, {"fk": 1.0}, 2.0))
        t = d.es_grup_tablosu(evren())
        r = sirket("CLS", price_earnings_ttm=3.0, price_book_fq=6.0)
        dd = d.hisse_degerle(r, t, AYAR)
        self.assertGreater(dd["celiski_kat"], d.CELISKI_KAT)
        self.assertTrue(any("çelişiyor" in u and "⚠" in u for u in d.uyarilar(r, dd, t)))

    def test_guven_puani_ve_analist(self):
        tum = evren()
        b = [sirket("SAN2", price_target_average=0.3, recommendation_total=5, book_value_per_share_fq=0.1,
                    price_book_fq=2.0)]
        s = d.degerle(b, tum, AYAR)[0]
        self.assertTrue(0 <= s["guven_puani"] <= 100)
        # BIST100 sorgusu tek hisse → kur tüm piyasadan (TL, ≈1) değil: 20'den az örnek → tüm piyasaya düşer
        self.assertIn("analist_hedef", s)
        self.assertIn("analist_sayisi", s)

    def test_csv_ek_sutunlar_sonda(self):
        satir = d.degerle([sirket("SAN2")], evren(), AYAR)
        with tempfile.TemporaryDirectory() as k:
            yol = os.path.join(k, "a.csv")
            d.csv_yaz(satir, yol)
            with open(yol, encoding="utf-8") as f:
                rows = list(csv.reader(f))
        eski = d.CSV_METIN[:5] + [c + "_x100" for c in d.CSV_SAYI] + d.CSV_METIN[5:]
        self.assertEqual(rows[0][:len(eski)], eski)  # eski sütunların sırası korunur
        self.assertEqual(rows[0][len(eski):], [c + "_x100" for c in d.CSV_EK_SAYI] + d.CSV_SON_METIN)
        self.assertEqual(len(rows[1]), len(rows[0]))

    def test_ters_dcf_alt_sinir(self):
        self.assertEqual(d.TERS_DCF_ALT, -0.50)


class V21(unittest.TestCase):
    """v2.1: Yaşar Erdinç / Graham kalite süzgeci, öne çıkanlarda kalite katkısı, bedelli sermaye artırımı notu."""

    ROE_G = {"p25": 10.0, "p50": 20.0, "p75": 30.0}

    def test_kalite_tam_puan(self):
        r = sirket("Q", total_equity_fq=500.0, total_revenue_yoy_growth_ttm=40.0, return_on_equity=25.0)
        p, m = d.kalite_erdinc(r, self.ROE_G, "sanayi", 30.0)
        self.assertEqual(p, 100)
        self.assertTrue(m.startswith("6/6"))

    def test_kalite_zayif_ve_finansalda_borc_yok(self):
        r = sirket("Z", total_equity_fq=-5.0, net_income=-10.0, price_earnings_ttm=None, return_on_equity=-3.0, debt_to_equity=2.5,
                   dividends_yield_current=0.0, total_revenue_yoy_growth_ttm=5.0)
        p, m = d.kalite_erdinc(r, self.ROE_G, "sanayi", 30.0)
        self.assertEqual(p, 0)
        p, m = d.kalite_erdinc(sirket("B", total_equity_fq=1.0, total_revenue_yoy_growth_ttm=1.0),
                               self.ROE_G, "banka", 30.0)
        self.assertNotIn("borç", m)
        self.assertTrue(m.startswith("4/5"))

    def test_kalite_az_veri_puan_yok(self):
        r = {"kod": "X", "net_income": 1.0, "debt_to_equity": 0.2}
        self.assertEqual(d.kalite_erdinc(r, None, "sanayi", None), (None, None))

    def test_ucuz_ve_kalitesiz_uyari(self):
        tum = [dict(x, total_revenue_yoy_growth_ttm=30.0) for x in evren()] * 5  # büyüme ortancası için ≥ 20 örnek
        r = sirket("SAN2", price_earnings_ttm=3.0, price_book_fq=0.6, enterprise_value_ebitda_ttm=2.0,
                   return_on_equity=12.0, total_equity_fq=100.0, dividends_yield_current=0.0,
                   debt_to_equity=1.0, total_revenue_yoy_growth_ttm=-20.0, free_cash_flow=10.0)
        s = d.degerle([r], tum, AYAR)[0]
        self.assertLess(s["kalite_puani"], d.KALITE_ESIK)
        self.assertTrue(any("Kalite süzgeci" in u and "⚠" in u for u in s["uyarilar"]))
        self.assertFalse(s["aday"])

    def test_kaliteli_hissede_uyari_yok(self):
        s = d.degerle([sirket("SAN2", total_equity_fq=100.0, total_revenue_yoy_growth_ttm=10.0)], evren(), AYAR)[0]
        self.assertGreaterEqual(s["kalite_puani"], d.KALITE_ESIK)
        self.assertFalse(any("Kalite süzgeci" in u for u in s["uyarilar"]))

    def test_one_cikanlarda_kalite_katkisi(self):
        ortak = dict(adil_baz=12.0, potansiyel_yuzde=30.0, aday=True, yontemler="fk %50, pddd %50", durum="🟢")
        a = dict(ortak, kod="A", kalite_puani=100)
        b = dict(ortak, kod="B", kalite_puani=0)
        out = d.one_cikanlar([b, a])
        self.assertEqual([o["kod"] for o in out], ["A", "B"])
        self.assertAlmostEqual(out[0]["puan"] - out[1]["puan"], 20.0)
        self.assertEqual(out[0]["kalite_puani"], 100)

    def test_bedelli_bildirimi(self):
        import json
        veri = {"kodlar": {"AAA": [{"zaman": "2026-12-17T10:00:00", "konu": "Sermaye Artırımı",
                                    "ozet": "Bedelli Sermaye Artırımına İlişkin SPK Başvurusu"}],
                           "BBB": [{"zaman": "2026-12-17T10:00:00", "konu": "Sermaye Artırımı",
                                    "ozet": "Bedelsiz Sermaye Artırımı"}],
                           "CCC": [{"zaman": "2026-12-17T10:00:00", "konu": None, "ozet": None}]}}
        with tempfile.TemporaryDirectory() as k:
            yol = os.path.join(k, "kap.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(veri, f)
            b = d.bedelli_bildirimleri(yol)
        self.assertEqual(b, {"AAA": "2026-12-17"})
        self.assertEqual(d.bedelli_bildirimleri("/yok/kap.json"), {})
        s = d.degerle([sirket("SAN2")], evren(), AYAR, None, {"SAN2": "2026-12-17"})[0]
        self.assertTrue(any(u.startswith("KAP: bedelli") and "⚠" not in u for u in s["uyarilar"]))

    def test_csv_kalite_sonda(self):
        self.assertEqual(d.CSV_EK_SAYI[-1], "kalite_puani")
        self.assertEqual(d.SURUM, "2.3.1")

    def test_kalite_alanlari_sorguda(self):
        # v2.1.1: kalite ölçütlerinin kullandığı her alan TradingView sorgusunda olmalı
        for alan in ("return_on_equity", "net_income", "total_equity_fq", "debt_to_equity",
                     "dividends_yield_current", "total_revenue_yoy_growth_ttm"):
            self.assertIn(alan, d.ALANLAR)


class V22(unittest.TestCase):
    """v2.2: BIST100 dışından likit hisseler ve izleme listesi, "evren" etiketi ve CSV'de en sondaki sütun."""

    def test_ek_evren_likit_izleme_ve_sig(self):
        tum = [sirket("B100", average_volume_30d_calc=1e7), sirket("LIKIT", average_volume_30d_calc=6e6),
               sirket("SIG", average_volume_30d_calc=1e5), sirket("IZL", average_volume_30d_calc=1e3),
               sirket("BOS")]
        ek = d.ek_evren(tum, {"B100"}, 50e6, {"IZL"})
        self.assertEqual(ek, {"LIKIT": "BIST100 dışı · likit", "IZL": "BIST100 dışı · izleme listesi"})

    def test_degerle_ek_satirlar_etiketli_bist100_degismez(self):
        tum = evren()
        once = d.degerle([sirket("SAN2")], tum, AYAR)
        sonra = d.degerle([sirket("SAN2")], tum, AYAR, ek={"SAN4": "BIST100 dışı · likit", "SAN2": "BIST100 dışı · likit"})
        self.assertEqual([s["kod"] for s in sonra], ["SAN2", "SAN4"])
        self.assertEqual(sonra[0]["evren"], "BIST100")  # BIST100 üyesi ek listede olsa da BIST100 kalır
        self.assertEqual(sonra[1]["evren"], "BIST100 dışı · likit")
        self.assertEqual({k: v for k, v in sonra[0].items() if k != "evren"},
                         {k: v for k, v in once[0].items() if k != "evren"})

    def test_ek_satirda_analist_hedefi_kendi_kuruyla(self):
        # BIST100 sorgusu USD (kur ≈ 40), tüm piyasa TL (kur ≈ 1): ek hissenin TL hedefi 40 ile çarpılmamalı
        tum = [dict(x, book_value_per_share_fq=x["close"] / x["price_book_fq"]) for x in evren()] * 3
        tum.append(sirket("EKH", price_target_average=15.0, recommendation_total=5,
                          book_value_per_share_fq=5.0, price_book_fq=2.0))
        b = [dict(sirket("SAN2"), book_value_per_share_fq=10.0 / 2.0 / 40.0)] * 1 + \
            [dict(sirket("U%d" % i), book_value_per_share_fq=10.0 / 2.0 / 40.0) for i in range(25)]
        s = {x["kod"]: x for x in d.degerle(b, tum, AYAR, ek={"EKH": "BIST100 dışı · likit"})}
        self.assertEqual(s["EKH"]["analist_hedef"], 15.0)

    def test_izleme_listesi_dosya_yoksa_bos(self):
        self.assertEqual(d.izleme_listesi("/yok/latest.json"), set())
        with tempfile.TemporaryDirectory() as t:
            yol = os.path.join(t, "latest.json")
            with open(yol, "w", encoding="utf-8") as f:
                f.write('{"watchlist_durum": {"eupwr": {}, "GESAN": {}}}')
            self.assertEqual(d.izleme_listesi(yol), {"EUPWR", "GESAN"})

    def test_csv_evren_en_sonda(self):
        s = d.degerle([sirket("SAN2")], evren(), AYAR, ek={"SAN4": "BIST100 dışı · likit"})
        with tempfile.TemporaryDirectory() as t:
            yol = os.path.join(t, "a.csv")
            d.csv_yaz(s, yol)
            with open(yol, encoding="utf-8") as f:
                satirlar = list(csv.reader(f))
        self.assertEqual(satirlar[0][-1], "evren")
        self.assertEqual(satirlar[0][-2], "kalite_puani_x100")  # eski sütunlar yerinde
        self.assertEqual([r[-1] for r in satirlar[1:]], ["BIST100", "BIST100 dışı · likit"])

    def test_likidite_alani_sorguda(self):
        self.assertIn("average_volume_30d_calc", d.ALANLAR)
        self.assertEqual(d.ayar_oku("/yok")["ek_likidite_esik_mn_tl"], 50.0)

    def test_ek_satirda_adil_deger_yoksa_listeye_girmez(self):
        # v2.2.1: ETF / sertifika gibi hesaplanamayan BIST100 dışı satır düşer; BIST100 satırı her durumda kalır
        etf = sirket("ETF", sektor="Miscellaneous", ind="Investment Trusts/Mutual Funds", price_earnings_ttm=None,
                     price_book_fq=None, enterprise_value_ebitda_ttm=None, net_income=None, free_cash_flow=None,
                     ebitda=None, return_on_equity=None, dividends_yield_current=None)
        s = d.degerle([dict(etf, kod="ETFB", name="ETFB")], evren() + [etf], AYAR, ek={"ETF": "BIST100 dışı · likit"})
        self.assertEqual([x["kod"] for x in s], ["ETFB"])


class V231(unittest.TestCase):
    """v2.3.1: zarar uyarısı ve kalite "kâr" ölçütü son 12 aya (TTM HBK / F/K) bakar; net_income son mali yıldır."""

    def test_ttm_karli_sirasi(self):
        self.assertTrue(d.ttm_karli({"earnings_per_share_diluted_ttm": 0.5, "net_income": -10.0}))
        self.assertFalse(d.ttm_karli({"earnings_per_share_diluted_ttm": -0.1, "net_income": 10.0}))
        self.assertTrue(d.ttm_karli({"price_earnings_ttm": 7.2, "net_income": -10.0}))
        self.assertFalse(d.ttm_karli({"price_earnings_ttm": None, "net_income": -10.0}))
        self.assertIsNone(d.ttm_karli({}))

    def test_mali_yil_zarari_ttm_kar_uyari_yok(self):
        # KRDMD 21.12: mali yıl zararı, son 12 ay kârlı (F/K 7,3) → "Son 12 ay zarar" uyarısı olmamalı
        r = sirket("SAN2", net_income=-50.0, earnings_per_share_diluted_ttm=1.4)
        s = d.degerle([r], evren(), AYAR)[0]
        self.assertFalse(any("Son 12 ay zarar" in u for u in s["uyarilar"]))
        self.assertIn("kâr ✓", s["kalite_olcutleri"])

    def test_mali_yil_kari_ttm_zarar_uyari_var(self):
        # DOAS 18.12: mali yıl kârlı, son 12 ay HBK negatif → uyarı olmalı
        r = sirket("SAN2", price_earnings_ttm=None, earnings_per_share_diluted_ttm=-0.13)
        s = d.degerle([r], evren(), AYAR)[0]
        self.assertTrue(any("Son 12 ay zarar" in u for u in s["uyarilar"]))
        self.assertIn("kâr ✗", s["kalite_olcutleri"])

    def test_ttm_alani_sorguda(self):
        self.assertIn("earnings_per_share_diluted_ttm", d.ALANLAR)
