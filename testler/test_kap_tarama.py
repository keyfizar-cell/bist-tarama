# -*- coding: utf-8 -*-
"""kap_tarama v3.6 ayristirici testleri (ag yok; kurgusal belge metinleri)."""
import os
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
