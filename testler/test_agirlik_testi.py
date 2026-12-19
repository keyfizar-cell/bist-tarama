# -*- coding: utf-8 -*-
"""araclar/agirlik_testi.py birim testleri (git ve ag yok; kurgusal veri)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "araclar"))
import agirlik_testi as at  # noqa: E402


def veri(gun_sayisi=8, n=30, momentum_isabetli=True):
    """Momentum puanı yüksek olan hisse sonraki günlerde daha çok yükselir (isabetliyse)."""
    gunler = ["2026-11-%02d" % (i + 1) for i in range(gun_sayisi)]
    anlik, fiyat = {}, {}
    for gi, g in enumerate(gunler):
        tum, f = {}, {}
        for i in range(n):
            kod = "H%02d" % i
            m = float(i * 100 / (n - 1))
            tum[kod] = {"buyume": 50.0, "nakit": 50.0, "degerleme": float((i * 37) % 100), "borc": 50.0,
                        "momentum": m, "ana_liste": True}
            egim = (i if momentum_isabetli else (n - i)) * 0.001
            f[kod] = 10.0 * (1 + egim) ** gi
        anlik[g] = {"tarih": g, "tum": tum}
        fiyat[g] = f
    return anlik, fiyat


class Temel(unittest.TestCase):
    def test_spearman(self):
        x = list(range(12))
        self.assertAlmostEqual(at.spearman(x, [v * 2 for v in x]), 1.0)
        self.assertAlmostEqual(at.spearman(x, [-v for v in x]), -1.0)
        self.assertIsNone(at.spearman([1, 2], [1, 2]))

    def test_sektor_siniri(self):
        tum = {k: {"buyume": s, "nakit": s, "degerleme": s, "borc": s, "momentum": s}
               for k, s in (("A", 90), ("B", 80), ("C", 70), ("D", 60), ("E", 50), ("F", 40), ("G", 30))}
        sek = {"A": "X", "B": "X", "C": "X", "D": "Y"}
        s = at.sepet(tum, at.SETLER[at.MEVCUT], sek, list(tum))
        self.assertEqual(s, ["A", "B", "D", "E", "F"])   # C üçüncü X olduğu için atlanır

    def test_momentum_isabetliyse_ic_pozitif_ve_veri_yetersiz(self):
        an, fy = veri()
        s = at.test_et(an, fy, ufuk=2, sektor={})
        self.assertEqual(s["test_gunu"], 6)
        self.assertGreater(s["faktor_ic"]["momentum"]["ort_ic"], 0.9)
        self.assertIn("veri yetersiz", s["karar"])
        self.assertIsNone(s["setler"][at.MEVCUT]["mevcudu_yenme_orani_ortusmeyen"])

    def test_isabetsizse_ic_negatif(self):
        an, fy = veri(momentum_isabetli=False)
        s = at.test_et(an, fy, ufuk=2, sektor={})
        self.assertLess(s["faktor_ic"]["momentum"]["ort_ic"], -0.9)


if __name__ == "__main__":
    unittest.main()
