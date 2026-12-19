"""tarama.degerlendir: tam kurulum kuralı (kurgusal satırlar; ağ ve TradingView gerekmez)."""
import os
import sys
import types
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
for ad in ("pandas",):            # CI'da kurulu değil; degerlendir bunları kullanmaz
    if ad not in sys.modules:
        try:
            __import__(ad)
        except ImportError:
            m = types.ModuleType(ad)
            m.Query = object
            sys.modules[ad] = m
import tarama  # noqa: E402

# Aşırı satım (BB altı) + MACD sinyali yukarı kesmiş + hacim 3x + fiyat 50MA üstü
TAM = {"name": "AAAAA", "close": 10.0, "BB.lower": 10.5, "MACD.macd": -0.1, "MACD.signal": -0.2,
       "SMA50": 9.5, "volume": 3_000_000, "average_volume_10d_calc": 1_000_000, "RSI": 35, "change": -2.0}


def satir(**ek):
    return {**TAM, **ek}


class TamKurulum(unittest.TestCase):
    def test_tum_kosullar_saglaninca_tam_kurulum(self):
        k = tarama.degerlendir(satir(), True)
        self.assertTrue(k["TAM_KURULUM"])
        self.assertEqual(k["hacim_orani"], 3.0)

    def test_hacim_yetersizse_elenir(self):
        self.assertFalse(tarama.degerlendir(satir(volume=1_500_000), True)["TAM_KURULUM"])

    def test_hacim_verisi_yoksa_elenir(self):
        for ek in ({"volume": None}, {"average_volume_10d_calc": 0}):
            k = tarama.degerlendir(satir(**ek), True)
            self.assertTrue(k["hacim_elemesi"])
            self.assertFalse(k["TAM_KURULUM"])

    def test_dusen_bicak_teyit_sayilmaz(self):
        # MACD 0 altı ve sinyalin altında + fiyat 50MA altında
        k = tarama.degerlendir(satir(**{"MACD.macd": -0.3, "MACD.signal": -0.2, "SMA50": 11.0}), True)
        self.assertTrue(k["dusen_bicak"])
        self.assertFalse(k["TAM_KURULUM"])

    def test_sermaye_islemi_elenir(self):
        k = tarama.degerlendir(satir(change=-40.0), True)
        self.assertTrue(k["olasi_sermaye_islemi"])
        self.assertFalse(k["TAM_KURULUM"])

    def test_rsi_30_alti_bb_ustunde_de_asiri_satim(self):
        self.assertTrue(tarama.degerlendir(satir(**{"BB.lower": 9.0, "RSI": 25}), True)["asiri_satim"])
        self.assertFalse(tarama.degerlendir(satir(**{"BB.lower": 9.0, "RSI": 25}), False)["asiri_satim"])


class DundenEksikler(unittest.TestCase):
    def _yaz(self, kodlar):
        import json, tempfile
        f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        json.dump({"tum_hisseler": [{"kod": k} for k in kodlar]}, f)
        f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_dun_olup_bugun_olmayan_denenir(self):
        yol = self._yaz(["AAAAA", "BBBBB", "CCCCC"])
        self.assertEqual(tarama.dunden_eksikler({"AAAAA", "CCCCC"}, yol), ["BBBBB"])

    def test_genel_arizada_ve_dosya_yoksa_bos(self):
        yol = self._yaz([f"K{i:04d}" for i in range(tarama.DUN_SINIR + 5)])
        self.assertEqual(tarama.dunden_eksikler(set(), yol), [])
        self.assertEqual(tarama.dunden_eksikler(set(), "/yok/latest.json"), [])


if __name__ == "__main__":
    unittest.main()


class Endeks(unittest.TestCase):
    """Oneri 2026-H51-1: latest.json'a BIST100 kapanisi (iki kaynak karsilastirmali; ag yok)."""
    TV = staticmethod(lambda: {"kapanis": 11010.4, "gunluk_yuzde": 0.85})
    YA = staticmethod(lambda: {"kapanis": 11012.0, "onceki_kapanis": 10917.2, "gunluk_yuzde": 0.87,
                               "veri_tarihi": "2026-12-18"})

    def test_iki_kaynak_uyumlu_dogrulandi(self):
        x = tarama.endeks_cek("2026-12-18", self.TV, self.YA)["XU100"]
        self.assertEqual((x["kapanis"], x["gunluk_yuzde"], x["kaynak"]), (11010.4, 0.85, "TradingView"))
        self.assertTrue(x["dogrulandi"])
        self.assertTrue(x["guncel"])
        self.assertEqual(x["onceki_kapanis"], 10917.2)

    def test_kaynaklar_celisirse_dogrulanmaz(self):
        x = tarama.endeks_cek("2026-12-18", lambda: {"kapanis": 10800.0, "gunluk_yuzde": None}, self.YA)["XU100"]
        self.assertFalse(x["dogrulandi"])
        self.assertGreater(x["kaynak_farki_yuzde"], 0.5)
        self.assertEqual(x["gunluk_yuzde"], 0.87)   # TV vermediyse Yahoo'nunki

    def test_bayat_veri_guncel_degil(self):
        x = tarama.endeks_cek("2026-12-19", self.TV, self.YA)["XU100"]
        self.assertFalse(x["guncel"])

    def test_hata_taramayi_bozmaz(self):
        def bozuk():
            raise RuntimeError("ag yok")
        x = tarama.endeks_cek("2026-12-18", bozuk, self.YA)["XU100"]
        self.assertEqual(x["kaynak"], "Yahoo")
        self.assertFalse(x["dogrulandi"])
        self.assertTrue(any("TradingView" in n for n in x["notlar"]))
        y = tarama.endeks_cek("2026-12-18", bozuk, lambda: None)["XU100"]
        self.assertIn("hata", y)
