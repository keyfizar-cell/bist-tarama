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

if __name__ == "__main__":
    unittest.main()
