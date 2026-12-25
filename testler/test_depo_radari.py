# -*- coding: utf-8 -*-
"""araclar/depo_radari.py testleri — kurgusal arama yanıtları (ağ yok)."""
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "araclar"))
import depo_radari as r  # noqa: E402

BUGUN = dt.date(2026, 12, 28)
ADET = {"yerel": 1, "yukselen": 1, "koklu": 1, "model": 1}


def depo(ad, yildiz, acilis="2020-01-01", aciklama="bir araç", **ek):
    return dict({"full_name": ad, "stargazers_count": yildiz, "created_at": acilis + "T00:00:00Z", "pushed_at": "2026-12-20T00:00:00Z",
                 "description": aciklama, "topics": [], "license": {"spdx_id": "MIT"}, "language": "Python", "forks_count": 50}, **ek)


class Tarama(unittest.TestCase):
    AYAR = {"sorgular": [{"ad": "genel", "q": "topic:quant"}, {"ad": "ikinci", "q": "quant in:name"},
                         {"ad": "bist", "q": "borsa", "yerel": True, "koklu_yildiz": 3}],
            "hf": ["ts"], "disla": "bitcoin", "yerel_sart": "bist|t[uü]rk"}

    def getir(self, url):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if "huggingface" in url:
            return [{"id": "firma/model-3-base", "likes": 9, "trendingScore": 5, "tags": ["license:mit"], "createdAt": "2026-12-01T0"}]
        s = q["q"][0]
        if s.startswith("borsa"):
            self.assertNotIn("created:", s)              # yerel sorguda ayrı "yeni" araması yok
            return {"items": [depo("a/pykap", 9, aciklama="BIST verisi"), depo("a/tatil", 900, aciklama="holidays")]}
        if "in:name" in s and "created:" in s:
            raise OSError("sınır")
        return {"items": [depo("x/kur", 500), depo("x/coin", 900, aciklama="Bitcoin bot"), depo("x/eski", 900, archived=True),
                          depo("x/catal", 900, fork=True), depo("x/awesome-quant", 900),
                          depo("x/sisirme", 2373, forks_count=5), depo("x/kirik", 375, forks_count=0), depo("x/uygunsuz", 800, aciklama="Uncensored AI generator")]}

    def test_eleme_birlestirme_ve_sorgu_hatasi(self):
        a, sorun = r.topla(self.AYAR, BUGUN, self.getir, 0)
        self.assertEqual(sorted(a), ["a/pykap", "x/kur"])
        self.assertEqual(a["x/kur"]["sorgular"], ["genel", "ikinci"])
        self.assertTrue(a["a/pykap"]["yerel"])
        self.assertEqual(len(sorun), 1)
        m, _ = r.modeller(self.AYAR, self.getir)
        self.assertEqual(m["hf:firma/model-3-base"]["lisans"], "mit")

    def test_uctan_uca_tekrar_listelemez_ve_hata_kaydi_korur(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            ayar, cikti = pathlib.Path(d, "ayar.json"), pathlib.Path(d, "radar.json")
            ayar.write_text(json.dumps(dict(self.AYAR, adet=ADET, bilinen=[], bilinen_belgeler=[])))
            def kos(gun, getir=self.getir):
                r.main(["--ayar", str(ayar), "--cikti", str(cikti), "--bugun", gun], getir=getir, bekle=0)
                return json.loads(cikti.read_text(encoding="utf-8"))
            v = kos("2026-12-28")
            self.assertEqual({x["ad"] for x in v["hafta"]}, {"a/pykap", "x/kur", "hf:firma/model-3-base"})
            self.assertIsNone(v["hata"])
            ayni = kos("2026-12-28")                       # aynı gün ikinci çalışma haftanın listesini boşaltmaz
            self.assertEqual(ayni["hafta"], v["hafta"])
            self.assertEqual(kos("2027-01-04")["hafta"], [])
            def bozuk(url):
                raise OSError("kapalı")
            h = kos("2027-01-11", bozuk)
            self.assertIn("yanıt vermedi", h["hata"])
            self.assertIn("x/kur", h["gorulen"])
            cikti.write_text("{bozuk")
            with self.assertRaises(ValueError):
                kos("2027-01-18")
            self.assertEqual(cikti.read_text(), "{bozuk")


class Secim(unittest.TestCase):
    def aday(self, ad, yildiz, acilis="2020-01-01", sorgular=("a",), yerel=False):
        return {"ad": ad, "yildiz": yildiz, "acilis": acilis, "sorgular": list(sorgular), "yerel": yerel}

    def sec(self, adaylar, gorulen, gun=BUGUN, metin="", model=None, adet=None):
        return r.sec({a["ad"]: a for a in adaylar}, model or {}, gorulen, metin, adet or ADET, gun)

    def test_gruplar_ve_kuyruk(self):
        L, kuyruk = self.sec([self.aday("x/yeni", 900, "2026-12-18"), self.aday("x/cok-sorgu", 400, sorgular="abc"),
                              self.aday("x/cok-yildiz", 90000), self.aday("t/bist-araci", 4, yerel=True)], {})
        self.assertEqual([(a["grup"], a["ad"]) for a in L], [("yerel", "t/bist-araci"), ("yukselen", "x/yeni"), ("koklu", "x/cok-sorgu")])
        self.assertEqual(kuyruk, 1)                        # kalan haftaya kalır, kaybolmaz

    def test_eski_depo_patlarsa_bir_kez_daha_gelir(self):
        g = {}
        self.sec([self.aday("x/arac", 1000)], g)
        self.assertEqual(self.sec([self.aday("x/arac", 1070)], g, BUGUN + dt.timedelta(7))[0], [])
        L, _ = self.sec([self.aday("x/arac", 5000)], g, BUGUN + dt.timedelta(14))
        self.assertEqual([(a["ad"], a["gunluk_artis"]) for a in L], [("x/arac", 561.4)])
        self.assertEqual(self.sec([self.aday("x/arac", 90000)], g, BUGUN + dt.timedelta(21))[0], [])

    def test_bilinen_ad(self):
        m = "elendi: kronos, vectorbt (commons clause), ai-hedge-fund, openbq-org/openbb; finance ve skills genel sözcük"
        for ad in ("shiyu-coder/Kronos", "polakowo/vectorbt", "virattt/ai-hedge-fund", "openbq-org/OpenBB"):
            self.assertTrue(r.bilinen_mi(ad, m), ad)
        for ad in ("biri/finance", "biri/skills", "x/kron", "x/ai-hedge", "x/hedge-fund"):
            self.assertFalse(r.bilinen_mi(ad, m), ad)

    def test_modelin_boylari_tek_satir(self):
        def m(ad, ilgi):
            return {"ad": ad, "ilgi": ilgi, "lisans": "apache-2.0"}
        M = {x["ad"]: x for x in (m("hf:amazon/chronos-3-base", 9), m("hf:amazon/chronos-3-large", 8), m("hf:ibm/ttm-r2", 7))}
        g = {}
        self.assertEqual([a["ad"] for a in self.sec([], g, model=M)[0]], ["hf:amazon/chronos-3-base"])
        self.assertEqual([a["ad"] for a in self.sec([], g, BUGUN + dt.timedelta(7), model=M)[0]], ["hf:ibm/ttm-r2"])


class Ayar(unittest.TestCase):
    def test_borsa_ayari_gecerli(self):
        a = json.loads((KOK / "araclar/depo_radari_ayar.json").read_text(encoding="utf-8"))
        self.assertEqual(len({s["ad"] for s in a["sorgular"]}), len(a["sorgular"]))
        self.assertLessEqual(len(a["sorgular"]), 40)       # dakikada 30 arama sınırı: iş 5 dakikayı geçmesin
        for y in a["bilinen_belgeler"]:
            self.assertTrue((KOK / y).exists(), y)


if __name__ == "__main__":
    os.chdir(KOK)
    unittest.main()
