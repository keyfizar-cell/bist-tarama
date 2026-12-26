# -*- coding: utf-8 -*-
"""kap_tarama v3.6 ayristirici testleri (ag yok; kurgusal belge metinleri)."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kap_tarama as kt  # noqa: E402


class TestSatirDeseni(unittest.TestCase):
    def test_bes_sayili_satir(self):
        p = kt._buyback_detay_parse("03.07.2026 4.120.000 0,12865 48,81 0 -")
        self.assertEqual(p["lot"], 4120000)
        self.assertEqual(p["satir"], 1)

    def test_daha_once_yok_tamsayi_fiyat(self):
        # v3.6: 5. sayi istege bagli, fiyat tamsayi olabilir
        p = kt._buyback_detay_parse("GARAN, TRAGARAN91N1 02.12.2026 187.500 0,00446 139 -")
        self.assertEqual(p["lot"], 187500)
        self.assertAlmostEqual(p["tutar"], 187500 * 139)

    def test_zincir(self):
        m = ("01.10.2026 1.000 0,01 10,5 0 -\n"
             "02.10.2026 2.000 0,02 11,0 1.000 -")
        p = kt._buyback_detay_parse(m)
        self.assertEqual(p["lot"], 3000)
        self.assertTrue(p["zincir_tutarli"])


class TestBeyan(unittest.TestCase):
    def test_toplam_nominal_ve_oran(self):
        m = ("Bugun 0,5 %0,01 oraninda alim yapilmistir. Geri alınan payların toplam nominal değeri "
             "2.500.000 TL olup bu tutarın şirket sermayesine oranı %1,25 seviyesindedir.")
        b = kt._beyan_kumulatif(m)
        self.assertEqual(b["beyan_lot"], 2500000)
        self.assertEqual(b["beyan_oran"], 1.25)

    def test_birincil_kalip(self):
        b = kt._beyan_kumulatif("toplam 160.125.000 adet olmuştur. toplam payların sermayeye oranı %5,00 olmuştur")
        self.assertEqual(b["beyan_lot"], 160125000)
        self.assertEqual(b["beyan_oran"], 5.0)

    def test_bos(self):
        self.assertEqual(kt._beyan_kumulatif(""), {"beyan_lot": None, "beyan_oran": None})


class TestHtmlYedek(unittest.TestCase):
    """v3.7: PDF indirilemezse KAP'ın ekrandaki gövdesinden okuma (kurgusal belge, KAP tablo düzeni)."""
    GOVDE = [None, """<style>.a{x:1} 01.01.2026 9 9,9 9</style><table><tr><td><table>
      <tr><td>İşlem Tarihi</td><td>Nominal Tutar</td><td>Oran (%)</td><td>Fiyat</td><td>Daha Önce</td><td>İmtiyaz</td></tr>
      <tr><td><div>
         23.12.2026</div></td><td>1.000</td><td>0,00100</td><td>10,50</td><td>0</td><td>-</td></tr>
      <tr><td>24.12.2026</td><td>2.000</td><td>0,00200</td><td>11</td><td>1.000</td><td>-</td></tr>
      </table></td></tr></table>""", "<p>Geri alınan payların toplam nominal değeri 3.000 TL olup sermayeye oranı %0,003 olmuştur.</p>"]

    def yanit(self):
        return json.dumps([{"disclosureBody": self.GOVDE}]).encode()

    def test_tablo_ve_beyan(self):
        metin = kt._html_coz(self.yanit())[1]
        p = kt._buyback_detay_parse(metin)
        self.assertEqual((p["satir"], p["lot"], p["tutar"], p["zincir_tutarli"]), (2, 3000.0, 32500.0, True))
        self.assertEqual(p["beyan_lot"], 3000.0)
        self.assertNotIn("x:1", metin)

    def test_sira_pdf_once_429da_html(self):
        istenen = []

        def indir(pdf):
            def f(url, http=None):
                istenen.append(url.split("/api/")[1].split("/")[0])
                return pdf if "BildirimPdf" in url else self.yanit() * (1 if "attachment-detail" in url else 0)
            return f
        with mock.patch.object(kt.time, "sleep"), mock.patch.object(kt, "_pdf_coz", return_value=(None, "pdf metni")):
            with mock.patch.object(kt, "_belge_indir", indir(b"x" * 500)):
                self.assertEqual(kt._detay_getir(1), ("pdf metni", "pdf"))
            self.assertEqual(istenen, ["BildirimPdf"])              # PDF geldiyse yedeğe hiç gidilmez
            with mock.patch.object(kt, "_belge_indir", indir(None)):
                metin, kaynak = kt._detay_getir(1)
        self.assertEqual(kaynak, "html")
        self.assertIn("24.12.2026 2.000 0,00200 11 1.000 -", metin)

    def test_bozuk_yanit_bos_doner(self):
        with mock.patch.object(kt.time, "sleep"), mock.patch.object(kt, "_belge_indir", return_value=b"<html>" * 100), \
                mock.patch.object(kt, "_pdf_coz", side_effect=ValueError), mock.patch.object(kt, "_docx_coz", side_effect=ValueError):
            self.assertEqual(kt._detay_getir(1), ("", None))


class TestSorguSiniri(unittest.TestCase):
    def test_sinira_dayanan_aralik_bolunur(self):
        d = kt.date
        def post(b, s):                                  # gun basina 900 satir; KAP en yeni 2000'i verir
            n = (s - b).days + 1
            return [(b + kt.timedelta(days=k)).isoformat() for k in range(n) for _ in range(900)][-2000:]
        notlar = []
        rows = kt._kap_sorgu(post, d(2026, 1, 1), d(2026, 1, 7), notlar)
        self.assertEqual(len(rows), 6300)
        self.assertEqual(rows.count("2026-01-01"), 900)
        self.assertEqual(notlar, [])
        kt._kap_sorgu(lambda b, s: [0] * 2000, d(2026, 1, 1), d(2026, 1, 1), notlar)
        self.assertEqual(len(notlar), 1)                 # tek gun bolunemez: sessiz kalmaz


class TestKarPayi(unittest.TestCase):
    def test_gercek_belge_duzeni(self):
        # KAP 1716893 düzeni: grup adı satırlara bölünür; A grubu işlem görmez ve stopajsızdır
        m = ("Nakit Kar Payı Ödeme Şekli Peşin\nPay Biçiminde Ödeme Ödenmeyecek\nA Grubu, İşlem\nGörmüyor, Peşin 0,0232721 2,32721 0 0,0232721 2,32721\n"
             "TREARDY00015\nB Grubu, ARDYZ,\nPeşin 0,0232721 2,32721 15 0,0197812 1,97812\nTREARDY00023\n"
             "Peşin 28.12.2026 28.12.2026 30.12.2026 29.12.2026\nA Grubu, İşlem Görmüyor, TREARDY00015 0 0")
        self.assertEqual(kt._kar_payi_coz(m), "brüt 0,0232721 TL/pay (net 0,0197812) · hak kullanım 28.12.2026")

    def test_taksitler(self):
        m = ("B Grubu, İşlem Görüyor, 1. Taksit 1,5000000 150 15 1,2750000 127,5\n2. Taksit 1,5000000 150 15 1,2750000 127,5\n"
             "1. Taksit 06.01.2027 06.01.2027 08.01.2027 07.01.2027\n2. Taksit 22.02.2027 24.02.2027 23.02.2027")
        self.assertEqual(kt._kar_payi_coz(m), "2 taksit, her biri brüt 1,5 TL/pay (net 1,275) · hak kullanım 06.01.2027, 24.02.2027")

    def test_odenmeyecek_ve_okunamayan(self):
        self.assertEqual(kt._kar_payi_coz("Nakit Kar Payı Ödeme Şekli Ödenmeyecek"), "nakit kâr payı ödenmeyecek")
        self.assertIsNone(kt._kar_payi_coz("Pay Biçiminde Ödeme Ödenmeyecek"))      # nakit için kanıt değil


class TestTedbir(unittest.TestCase):
    def test_secim_ve_kod(self):
        r = {"subject": "Duyuru", "summary": "Volatilite Bazlı Tedbir Sistemi", "relatedStocks": "AAAAA.E, BBBBB.E", "stockCodes": "XBORS"}
        self.assertTrue(kt._tedbir_mi(r))
        self.assertFalse(kt._tedbir_mi({"summary": "Şirket aleyhine ihtiyati tedbir kararı"}))
        self.assertFalse(kt._tedbir_mi({"summary": "Pay geri alımı"}))
        self.assertEqual(kt._tedbir_kodlari(r, {"AAAAA", "CCCCC"}), ["AAAAA"])

    def test_bitis_bolunmus_tarih_ve_kod_basina(self):
        m = ("İlgili Şirketler [AAAAA, BBBBB]\nBildirim İçeriği\nAAAAA.E paylarında 28/12/2026 tarihli işlemlerden (seans başından) 27/\n"
             "01/2027 tarihli işlemlere (seans sonuna) kadar emir paketi tedbiri ile işlem görecektir. BBBBB.E paylarında 28/12/2026 tarihli "
             "işlemlerden 12/01/2027 tarihli işlemlere (seans sonuna) kadar brüt takas uygulanacaktır.")
        self.assertEqual(kt._tedbir_coz(m, "2026-12-25", "AAAAA"), ("2027-01-27", "emir paketi"))
        self.assertEqual(kt._tedbir_coz(m, "2026-12-25", "BBBBB"), ("2027-01-12", "brüt takas"))
        self.assertEqual(kt._tedbir_coz("25.12.2026 tarihli duyuru", "2026-12-25", "AAAAA"), (None, None))

    def test_dosya_ve_aktiflik(self):
        import tempfile
        eski = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                rows = [{"disclosureIndex": 2, "publishDate": "24.12.2026 18:00:00", "summary": "tedbir", "relatedStocks": "AAAAA"},
                        {"disclosureIndex": 1, "publishDate": "26.11.2026 18:00:00", "summary": "tedbir", "relatedStocks": "BBBBB"}]
                metin = {2: "27/01/2027 kadar", 1: "10/12/2026 kadar"}
                with mock.patch.object(kt, "_detay_getir", lambda no, http=None: (metin[no], "html")), mock.patch.object(kt.time, "sleep"):
                    kt._tedbir_yaz(rows, {"AAAAA", "BBBBB"}, kt.date(2026, 12, 25))
                with open(kt.TEDBIR_CIKTI, encoding="utf-8") as f:
                    j = json.load(f)
            finally:
                os.chdir(eski)
        self.assertIsNone(j["hata"])
        self.assertTrue(j["kodlar"]["AAAAA"][0]["aktif"])
        self.assertFalse(j["kodlar"]["BBBBB"][0]["aktif"])


if __name__ == "__main__":
    unittest.main()
