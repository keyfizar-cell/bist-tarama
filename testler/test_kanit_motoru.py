# -*- coding: utf-8 -*-
"""kanit_motoru.py testleri — ağ yok, rastgele yürüyüş verisi."""
import datetime as dt
import unittest

try:
    import numpy as np
    import kanit_motoru as k
except ImportError:
    np = None


@unittest.skipIf(np is None, "numpy yok")
class Testler(unittest.TestCase):
    def setUp(self):
        self.r = np.random.default_rng(7)

    def test_ileri_ertesi_gunden_baslar(self):
        G = np.zeros((10, 1))
        G[4] = 0.10                         # sinyal günü 3 → ertesi gün (4) sıçraması getiriye GİRMEZ
        F = k.ileri(G, 2)
        self.assertAlmostEqual(F[3, 0], 0.0)
        self.assertAlmostEqual(F[2, 0], 0.10)
        self.assertTrue(np.isnan(F[8, 0]))  # gelecek yoksa ölçüm yok

    def test_bilgi_sizintisi_yok(self):
        """Son günlerin verisi değişince önceki günlerin sinyali değişmemeli."""
        G = self.r.normal(0, .02, (400, 40))
        C = 10 * np.exp(np.cumsum(G, 0)); V = np.full_like(C, 1e7); E = np.ones_like(C, bool)
        with np.errstate(all="ignore"):
            a, _ = k.durumlar(C, V, k.getiri(C), E)
            C2 = C.copy(); C2[350:] *= 1.5
            b, _ = k.durumlar(C2, V, k.getiri(C2), E)
        for ad in a:
            self.assertTrue((a[ad][:350] == b[ad][:350]).all(), ad)

    def _olc(self, etki):
        n, m = 1100, 150
        G = self.r.normal(0, .02, (n, m))
        S = self.r.random((n, m)) < .01
        for i, j in zip(*np.where(S)):
            G[i + 2:i + 22, j] += etki
        F = k.ileri(G, 20)
        ay = np.arange(n) // 21
        return k.karar(k.olc(k.seyrelt(S), F, F - np.nanmean(F, axis=1, keepdims=True), ay))

    def test_gercek_etki_bulunur_rastgele_bulunmaz(self):
        self.assertEqual(self._olc(.002), "güçlü ↑")
        self.assertEqual(self._olc(-.002), "güçlü ↓")
        self.assertLessEqual(sum(self._olc(0).startswith("güçlü") for _ in range(8)), 1)

    def test_karar_az_veri_ve_yon_degisimi(self):
        self.assertEqual(k.karar({"gozlem": 20}), "az veri")
        self.assertEqual(k.karar({"gozlem": 900, "ay": 50, "t": 3.5, "yari1": -1, "yari2": 4, "ort_fazla": 2}), "kanıt yok")

    def test_bolunme_sahte_dip_uretmez(self):
        C = np.full((300, 1), 100.0); C[150:] = 50.0        # 2'ye 1 bölünme, düzeltilmemiş
        A = k.duzelt(C, k.getiri(C))
        self.assertTrue(np.allclose(A, 50.0))

    def test_izleme_ertesi_gunden_ve_karne(self):
        G = np.zeros((12, 2)); G[6, 0] = .10; G[8, 0] = .05      # sinyal 5. gün; 6. gün sıçraması sayılmaz
        M = np.zeros((12, 2), bool); M[5, 0] = M[11, 1] = True
        A = np.ones((12, 2)); s50 = np.full((12, 2), 2.0)
        gun = [f"2026-01-{i + 1:02d}" for i in range(12)]
        x = k.izle(M, G, A, s50, np.ones((12, 2), bool), gun, ["AAA", "BBB"])
        self.assertEqual([s["kod"] for s in x], ["BBB", "AAA"])
        self.assertIsNone(x[0]["getiri"])                        # bugünkü sinyalin sonucu yok
        self.assertEqual((x[1]["getiri"], x[1]["fazla"], x[1]["ort50_alti"]), (5.0, 2.5, True))
        self.assertEqual(k.karne(x), {"sinyal": 1, "ort_fazla": 2.5, "gecen": 1})
        self.assertEqual(k.karne(x, "2026-01-07")["sinyal"], 0)  # canlı karne eski sinyali almaz

    def test_yarim_mum(self):
        u = dt.timezone.utc
        self.assertEqual(k.yarim_gun(dt.datetime(2026, 1, 5, 12, 0, tzinfo=u)), "2026-01-05")
        self.assertIsNone(k.yarim_gun(dt.datetime(2026, 1, 5, 15, 30, tzinfo=u)))


if __name__ == "__main__":
    unittest.main()
