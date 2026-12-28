# -*- coding: utf-8 -*-
"""kanit_motoru.py testleri — ağ yok, rastgele yürüyüş verisi."""
import datetime as dt
import json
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

    def test_defter_canli_kalir(self):
        gun = [(dt.date(2026, 12, 14) + dt.timedelta(i)).isoformat() for i in range(60)]
        F = np.full((60, 2), .05); F[:, 1] = -.05
        S = np.zeros((60, 2), bool); S[2, 0] = S[10, 0] = True          # biri canlı tarihten önce, biri sonra
        d = k.defter_isle({}, {"guc_kirilimi": S[:12]}, F[:12], F[:12], gun[:12], ["AAA", "BBB"])
        sin = d["kurallar"]["guc_kirilimi"]["sinyaller"]
        self.assertEqual([(s["sinyal"], s["fazla20"]) for s in sin], [(gun[10], None)])
        S[11, 1] = True                                                  # geçmişe sonradan düşen sinyal EKLENMEZ
        k.defter_isle(d, {"guc_kirilimi": S}, F, F, gun, ["AAA", "BBB"])
        self.assertEqual([(s["kod"], s["fazla20"]) for s in sin], [("AAA", 5.0)])
        k.defter_isle(d, {"guc_kirilimi": S}, F * 9, F, gun, ["AAA", "BBB"])
        self.assertEqual(sin[0]["fazla20"], 5.0)                         # sonuç dondurulur

    def test_defter_veri_kaybi_sayilir(self):
        gun = [(dt.date(2026, 12, 22) + dt.timedelta(i)).isoformat() for i in range(40)]
        d = {"son_gun": gun[0], "kurallar": {"bozkurt": {"sinyaller": [{"kod": "YOK", "sinyal": gun[0], "fazla20": None}], "kontroller": []}}}
        k.defter_isle(d, {"bozkurt": np.zeros((40, 1), bool)}, np.zeros((40, 1)), np.zeros((40, 1)), gun, ["AAA"])
        self.assertEqual(d["kurallar"]["bozkurt"]["ozet"]["veri_yok"], 1)

    def test_hukum_ve_kontrol_noktasi(self):
        self.assertEqual(k.hukum(30, 95), "karar için erken")            # 30 sinyal güven hükmüne yetmez
        self.assertEqual(k.hukum(100, 90), "güvenilir")
        self.assertEqual(k.hukum(30, 30), "elendi")
        self.assertEqual(k.hukum(20, 5), "karar için erken")
        g = [k.guven("guc_kirilimi", x) for x in ([-8.0] * 100, [], [5.0] * 100)]
        self.assertTrue(g[0] < 40 < g[1] < 85 < g[2], g)
        gun = [(dt.date(2027, 1, 1) + dt.timedelta(i)).isoformat() for i in range(40)]
        d = {"son_gun": gun[-1], "kurallar": {"bozkurt": {"kontroller": [], "sinyaller": [{"kod": "A", "sinyal": "x", "fazla20": -9.0}] * 31}}}
        for _ in range(2):                                               # aynı nokta iki kez bildirilmez
            k.defter_isle(d, {"bozkurt": np.zeros((40, 1), bool)}, np.zeros((40, 1)), np.zeros((40, 1)), gun, ["A"])
        self.assertEqual([y["esik"] for y in d["kurallar"]["bozkurt"]["kontroller"]], [30])

    def test_yarim_mum(self):
        u = dt.timezone.utc
        self.assertEqual(k.yarim_gun(dt.datetime(2026, 1, 5, 12, 0, tzinfo=u)), "2026-01-05")
        self.assertIsNone(k.yarim_gun(dt.datetime(2026, 1, 5, 15, 30, tzinfo=u)))

    def test_dusuk_nominal_yalniz_ayni_gun_sirasi(self):
        """dusuk_nominal: her gün evrenin en ucuz ~%20'si; gelecek fiyat değişince geçmiş sinyal değişmez; bültene girmez."""
        n, m = 120, 50
        C = np.tile(np.arange(1, m + 1, dtype=float), (n, 1))     # hisse j her gün j+1 TL: en ucuz 10 hisse
        V = np.full_like(C, 1e7); E = np.ones_like(C, bool)
        with np.errstate(all="ignore"):
            D, _ = k.durumlar(C, V, k.getiri(C), E)
            self.assertEqual(int(D["dusuk_nominal"][60].sum()), 10)    # sıra<=0.2: 49*0.2=9.8 -> j=0..9 (10 hisse)
            C2 = C.copy(); C2[100:] *= 5
            D2, _ = k.durumlar(C2, V, k.getiri(C2), E)
        self.assertTrue((D["dusuk_nominal"][:100] == D2["dusuk_nominal"][:100]).all())
        self.assertIn("dusuk_nominal", k.DURUM_DISI)
        self.assertIn("dusuk_nominal", k.DURUMLAR)

    def test_nominal_bolunmeyi_geri_alir(self):
        gun = [f"2026-01-{i + 1:02d}" for i in range(20)]
        ham = np.full((20, 3), 100.0); ham[10:, 0] = 25.0                 # A: 4'e 1; Yahoo geriye düzeltmiş
        C = ham.copy(); C[:10, 0] = 25.0
        C[10:, 1] = 25.0; ham[10:, 1] = 25.0                              # B: 4'e 1; Yahoo fiyatı düzeltmemiş (kopuk duruyor)
        C[9:11, 0] = np.nan                                               # bölünme günü çevresinde eksik veri
        N = k.nominal(C, gun, ["A", "B", "C"], {"A": {gun[10]: 4.0}, "B": {gun[10]: 4.0}})
        self.assertTrue(np.allclose(np.nan_to_num(N, nan=-1), np.where(np.isnan(C), -1, ham)))

    def test_dusuk_nominal_gelecekteki_bedelsizi_bilmez(self):
        """Bugün 50 TL olan pay, ileride 10'a 1 bölünecek diye geçmişte 'ucuz' sayılmaz; seri + bölünme uçtan uca."""
        r, n, m = self.r, 330, 40
        gun = [(dt.date(2025, 1, 1) + dt.timedelta(i)).isoformat() for i in range(n)]
        C = np.linspace(20, 60, m) * np.exp(np.cumsum(r.normal(0, .001, (n, m)), 0)); C[:, 30] /= 10     # düzeltilmiş seri
        E = np.ones_like(C, bool); kod = [f"H{j}" for j in range(m)]
        with np.errstate(all="ignore"):
            yanli, _ = k.durumlar(C, C, k.getiri(C), E)
            dogru, _ = k.durumlar(C, C, k.getiri(C), E, k.nominal(C, gun, kod, {"H30": {gun[320]: 10.0}}))
        self.assertTrue(yanli["dusuk_nominal"][:320, 30].all())
        self.assertFalse(dogru["dusuk_nominal"][:320, 30].any())
        self.assertTrue(dogru["dusuk_nominal"][320:, 30].all())           # bölündükten sonra gerçekten ucuz

    def test_nominal_denetimi_kotu_veride_sonuc_vermez(self):
        gun = [f"2026-01-{i + 1:02d}" for i in range(10)]
        C = np.full((10, 200), 10.0); kod = [f"H{j}" for j in range(200)]
        o_gun = {gun[0]: {k_: 10.0 for k_ in kod}}; o_gun[gun[0]]["H0"] = 40.0          # H0 sonradan 4'e 1 bölündü
        dogru = k.nominal_uyum(k.nominal(C, gun, kod, {"H0": {gun[5]: 4.0}}), C, gun, kod, o_gun)
        self.assertEqual((dogru["gereken"], dogru["duzelen"], dogru["bozulan"], dogru["gecti"]), (1, 1, 0, True))
        eksik = k.nominal_uyum(C, C, gun, kod, o_gun)                                   # Yahoo kaydı yok
        self.assertEqual((eksik["gecti"], eksik["tutmayan"]), (False, ["H0"]))
        yanlis = k.nominal_uyum(k.nominal(C, gun, kod, {x: {gun[5]: 4.0} for x in kod[:9]}), C, gun, kod, o_gun)
        json.dumps([dogru, eksik, yanlis])                                              # kanit.json'a yazılabilir
        self.assertFalse(yanlis["gecti"])                                               # olmayan bölünmeler fiyatı bozdu
        self.assertFalse(k.nominal_uyum(C, C, gun, kod, {})["gecti"])                   # karşılaştırma yoksa sonuç yok


if __name__ == "__main__":
    unittest.main()
