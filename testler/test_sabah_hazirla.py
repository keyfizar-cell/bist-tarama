# -*- coding: utf-8 -*-
"""sabah_hazirla.py testleri — tamamen KURGUSAL veri (gerçek portföy yok)."""
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "araclar"))
import sabah_hazirla as sh  # noqa: E402


def yaz(d, ad, veri):
    with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
        json.dump(veri, f)


def metin(yol):
    with open(yol, encoding="utf-8") as f:
        return f.read()


class Testler(unittest.TestCase):
    def test_is_gunu_hesaplari(self):
        self.assertTrue(sh.ilk_is_gunu_mu(dt.date(2026, 12, 7)))       # Pazartesi
        self.assertFalse(sh.ilk_is_gunu_mu(dt.date(2026, 12, 8)))      # Salı
        self.assertTrue(sh.ilk_is_gunu_mu(dt.date(2027, 5, 18)))       # 17.05 tatil → Salı ilk iş günü
        self.assertEqual(sh.onceki_is_gunu(dt.date(2026, 12, 7)), dt.date(2026, 12, 4))  # Pzt → Cuma
        self.assertEqual(sh.trs(1234.5), "1.234,50")
        self.assertEqual(sh.trs(None), "veri yok")

    def test_esikler_kap_ve_tablolar(self):
        with tempfile.TemporaryDirectory() as d:
            yaz(d, "latest.json", {"tarih": "2026-12-07", "uretim_zamani_utc": "2026-12-07T15:30:00", "tum_hisseler": [
                {"kod": "AAA", "kapanis": 10.05, "gunluk_yuzde": -1.0, "rsi": 40, "h52_dip": 10.0, "h52_zirve": 20, "hacim_orani": 1.0},
                {"kod": "BBB", "kapanis": 50, "gunluk_yuzde": 6.2, "rsi": 80, "h52_dip": 30, "h52_zirve": 60, "hacim_orani": 2.5},
                {"kod": "CCC", "kapanis": 30, "gunluk_yuzde": 0.5, "rsi": 50, "h52_dip": 20, "h52_zirve": 40, "hacim_orani": 1.0},
                {"kod": "DDD", "kapanis": 30, "gunluk_yuzde": 0.1, "rsi": 50, "h52_dip": 20, "h52_zirve": 40, "hacim_orani": 1.0}]})
            yaz(d, "kap.json", {"baslangic": "2026-12-04", "kodlar": {
                "CCC": [{"zaman": "2026-12-07T20:00", "konu": "Pay Geri Alınması", "ozet": "geri alım", "url": "u1"}],
                "DDD": [{"zaman": "2026-12-07T10:00", "konu": "Kupon Ödemesi", "ozet": "", "url": "u2"}]}})
            yaz(d, "fon.json", {"fonlar": {"FFF": {"son_fiyat": 2.2, "fiyat_tarih": "2026-12-07", "gunluk_getiri": 0.1, "getiri_1a": 2.0}}})
            ph = os.path.join(d, "ph.json")
            yaz(d, "ph.json", {"pozisyonlar": [
                {"kod": "AAA", "tur": "Hisse", "pay_yuzde": 10, "ortalama": 8},
                {"kod": "BBB", "tur": "Hisse", "pay_yuzde": 20, "ortalama": 40},
                {"kod": "CCC", "tur": "Hisse", "pay_yuzde": 5, "ortalama": 25},
                {"kod": "DDD", "tur": "Hisse", "pay_yuzde": 3, "ortalama": 25},
                {"kod": "FFF", "tur": "Fon", "pay_yuzde": 7, "ortalama": 2.0}]})
            oz, ht = os.path.join(d, "oz.md"), os.path.join(d, "p.html")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(sh.main(["--ph", ph, "--dir", d, "--bugun", "2026-12-08", "--ozet", oz, "--html", ht]), 0)
            o = metin(oz)
            h = metin(ht)
        self.assertIn("haftanın ilk iş günü: hayır", o)
        self.assertIn("GEÇERLİ kapanış", o)
        aday = o.split("## İZLENECEK ADAYLARI")[1]
        self.assertLess(aday.index("BBB"), aday.index("AAA"))             # ağırlığa göre sıralı
        self.assertIn("52H dibe %0.5", aday)
        self.assertIn("RSI 80.0", aday)
        self.assertIn("CCC (ağırlık %5,00): KAP bildirimi", aday)
        self.assertIn("sessiz (eşik yok, KAP yok): DDD", aday)             # rutin kupon katalizör değil
        self.assertIn("YENİ pay geri alım (dün 19:00 TR sonrası): CCC 20:00 u1", o)
        self.assertIn("<!--FONLAR-->", h)
        self.assertIn("fon-detayli-analiz/FFF", h)
        self.assertIn("Eurobond fon verisi: veri yok", h)                  # Salı: tek satır, veri yok

    def test_portfoy_yoksa_uyari(self):
        with tempfile.TemporaryDirectory() as d:
            oz, ht = os.path.join(d, "oz.md"), os.path.join(d, "p.html")
            with redirect_stdout(io.StringIO()):
                sh.main(["--ph", os.path.join(d, "yok.json"), "--dir", d, "--bugun", "2026-12-07", "--ozet", oz, "--html", ht])
            o = metin(oz)
        self.assertIn("PORTFÖY OKUNAMADI", o)
        self.assertIn("haftanın ilk iş günü: EVET", o)

    def test_olagan_bant(self):
        for tarih, var in (("2026-12-07", True), ("2026-12-04", False)):     # bayat kanıt dosyası bant üretmez
            with tempfile.TemporaryDirectory() as d:
                yaz(d, "latest.json", {"tarih": "2026-12-07", "tum_hisseler": [{"kod": "AAA", "kapanis": 100.0}]})
                yaz(d, "kanit.json", {"tarih": tarih, "durumlar": {"x": {"ad": "Kötü durum", "karar": "güçlü ↓"}, "y": {"ad": "Boş", "karar": "kanıt yok"}},
                                      "hisseler": {"AAA": {"aralik1": [-2.0, 3.0], "durum": ["x", "y"]}}})
                yaz(d, "ph.json", {"pozisyonlar": [{"kod": "AAA", "tur": "Hisse", "pay_yuzde": 5, "ortalama": 90}]})
                with redirect_stdout(io.StringIO()):
                    sh.main(["--ph", d + "/ph.json", "--dir", d, "--bugun", "2026-12-08", "--ozet", d + "/o.md", "--html", d + "/h.html"])
                h = metin(d + "/h.html")
                self.assertEqual("98,00 – 103,00" in h, var)
                self.assertEqual("🔴 Kötü durum" in h, var)
                self.assertNotIn("Boş", h)


if __name__ == "__main__":
    unittest.main()
