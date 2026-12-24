import unittest

import kripto_fiyat as k

B = {"data": [{"numeratorSymbol": "AVAX", "denominatorSymbol": "TRY", "last": 400.0, "dailyPercent": 2.5},
              {"numeratorSymbol": "AVAX", "denominatorSymbol": "USDT", "last": 8.0, "dailyPercent": 1.0},
              {"numeratorSymbol": "USDT", "denominatorSymbol": "TRY", "last": 50.0, "dailyPercent": 0.1}]}
P = {"AVAX_TL": {"last": 420.0, "percentChange": 2.0}, "FLOKI_TL": {"last": 0.00078123, "percentChange": -4.0}, "AVAX_USDT": {"last": 8}}


class KriptoFiyat(unittest.TestCase):
    def birles(self, b=B, p=P, h=None, eski=None):
        return k.birlestir(k.btcturk(b), k.paribu(p), h or {}, eski or {}, "Z")

    def test_birincil_btcturk_dolar_ve_ayrisma(self):
        f, usdt = self.birles(h={"AVAX": 5.0})
        self.assertEqual((usdt, f["AVAX"]["tl"], f["AVAX"]["usd"], f["AVAX"]["hafta_yuzde"]), (50.0, 400.0, 8.0, 5.0))
        self.assertEqual(f["AVAX"]["kaynak"], "BTCTurk")
        self.assertIn("ayrışıyor", f["AVAX"]["uyari"])

    def test_yedek_paribu_kucuk_fiyat_yuvarlanmaz(self):
        f, _ = self.birles()
        self.assertEqual((f["FLOKI"]["kaynak"], f["FLOKI"]["tl"]), ("Paribu", 0.00078123))

    def test_kaynak_yoksa_onceki_bayat(self):
        f, _ = self.birles(eski={"XRP": {"tl": 100.0, "bayat": False}})
        self.assertTrue(f["XRP"]["bayat"])
        self.assertNotIn("BTC", f)

    def test_hafta(self):
        self.assertEqual(k.hafta({"c": [100, 1, 1, 1, 1, 1, 1, 108]}, 110), 10.0)
        self.assertIsNone(k.hafta({"c": [1, 2]}, 3))


if __name__ == "__main__":
    unittest.main()
