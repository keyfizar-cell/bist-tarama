# -*- coding: utf-8 -*-
"""araclar/model_izleme.py testleri — kurgusal fiyat, sahte tahminci (ağ ve model yok)."""
import copy
import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "araclar"))
import model_izleme as mi  # noqa: E402


def gunler(n, son=dt.date(2026, 12, 25)):
    out, g = [], son
    while len(out) < n:
        if g.weekday() < 5:
            out.append(g.isoformat())
        g -= dt.timedelta(days=1)
    return out[::-1]


def seriler(n=430, hisse=160, tohum=1, son=dt.date(2026, 12, 25)):
    r = np.random.default_rng(tohum)
    C = 50 * np.exp(np.cumsum(r.normal(0, .02, (n, hisse)), axis=0))
    g = gunler(n, son)
    return {f"H{j:03d}": {g[i]: (C[i, j], C[i, j], C[i, j], 1e7) for i in range(n)} for j in range(hisse)}


def bos():
    return {"kayitlar": [], "kontroller": [], "ozet": {}}


def kahin(m_tam, t):
    """Geleceği bilen sahte tahminci: ölçümün doğru günleri kullandığını sınar."""
    F = mi.km.ileri(m_tam["G"], mi.UFUK)
    return lambda X: F[t][:len(X)]


class Kayit(unittest.TestCase):
    def test_gun_basina_tek_kayit_ve_pencere(self):
        s, d, gor = seriler(), bos(), []
        self.assertTrue(mi.calistir(d, s, lambda X: gor.append(X.shape) or np.zeros(len(X)), dt.date(2026, 12, 26)))
        self.assertEqual(gor, [(160, 400)])
        ilk = copy.deepcopy(d["kayitlar"])
        self.assertFalse(mi.calistir(d, s, lambda X: np.ones(len(X)), dt.date(2026, 12, 27)))
        self.assertEqual(d["kayitlar"], ilk)                       # aynı güne ikinci tahmin yazılmaz, eskisi değişmez
        self.assertEqual(d["ozet"]["hukum"], "izleniyor")

    def test_eski_fiyat_ve_bozuk_model_kayit_eklemez(self):
        for tahminci, bugun in ((lambda X: np.zeros(len(X)), dt.date(2027, 1, 5)),
                                (lambda X: np.full(len(X), np.nan), dt.date(2026, 12, 26)),
                                (lambda X: np.zeros(3), dt.date(2026, 12, 26))):
            d = bos()
            with self.assertRaises(RuntimeError):
                mi.calistir(d, seriler(), tahminci, bugun)
            self.assertEqual(d["kayitlar"], [])

    def test_kopuk_fiyatli_hisse_girmez(self):
        s = seriler()
        g = sorted(s["H000"])[-50]
        s["H000"][g] = (s["H000"][g][0] * 3,) * 3 + (1e7,)          # bölünme/veri hatası
        d = bos()
        mi.calistir(d, s, lambda X: np.zeros(len(X)), dt.date(2026, 12, 26))
        self.assertNotIn("H000", d["kayitlar"][0]["puan"])


class Sonuc(unittest.TestCase):
    def setUp(self):
        self.tam = seriler(460)
        g = sorted(self.tam["H000"])
        self.t = 430
        self.kisa = {k: {x: v[x] for x in g[:self.t + 1]} for k, v in self.tam.items()}
        self.gun = dt.date.fromisoformat(g[self.t])
        self.d = bos()
        mi.calistir(self.d, self.kisa, kahin(mi.hazirla(self.tam), self.t), self.gun)

    def test_vadesi_dolmadan_olculmez_dolunca_dondurulur(self):
        self.assertIsNone(self.d["kayitlar"][0]["sonuc"])
        m = mi.hazirla(self.tam)
        mi.sonuclandir(self.d, m)
        s = self.d["kayitlar"][0]["sonuc"]
        self.assertAlmostEqual(s["ic"], 1.0, places=3)              # kâhin tahminci: tam isabet
        self.assertGreater(s["ust20"], 0)
        self.assertLess(s["alt20"], 0)
        self.d["kayitlar"][0]["puan"] = {k: 0.0 for k in self.d["kayitlar"][0]["puan"]}
        mi.sonuclandir(self.d, m)
        self.assertEqual(self.d["kayitlar"][0]["sonuc"], s)

    def test_yirmi_gun_dolmadan_bir_gun_once_olculmez(self):
        g = sorted(self.tam["H000"])
        for son, beklenen in ((self.t + 20, False), (self.t + 21, True)):
            d = copy.deepcopy(self.d)
            mi.sonuclandir(d, mi.hazirla({k: {x: v[x] for x in g[:son + 1]} for k, v in self.tam.items()}))
            self.assertEqual(d["kayitlar"][0]["sonuc"] is not None, beklenen)


def sonuc(ic, alt=-1.0):
    return {"n": 300, "ic": ic, "ust20": 0.5, "alt20": alt, "momentum_ic": 0.0}


class Hukum(unittest.TestCase):
    def defter(self, icler, alt=-1.0):
        r = np.random.default_rng(3)
        d = bos()
        d["kayitlar"] = [{"tarih": str(i), "n": 300, "puan": {}, "sonuc": sonuc(x + r.normal(0, .02), alt)} for i, x in enumerate(icler)]
        mi.ozetle(d, "2027-07-01")
        return d

    def test_kontrol_noktasindan_once_hukum_yok(self):
        self.assertEqual(self.defter([-.2] * 25)["ozet"]["hukum"], "izleniyor")
        self.assertEqual(self.defter([.2] * 51)["ozet"]["hukum"], "izleniyor")

    def test_eleme_aday_ve_son_sinir(self):
        self.assertEqual(self.defter([-.05] * 26)["ozet"]["hukum"], "bırak")
        self.assertEqual(self.defter([.06] * 52)["ozet"]["hukum"], "aday")
        self.assertEqual(self.defter([.06] * 52, alt=-.2)["ozet"]["hukum"], "izleniyor")     # "uzak dur" gücü yok
        self.assertEqual(self.defter([.01] * 78)["ozet"]["hukum"], "bırak")
        self.assertEqual(self.defter([.12] * 26 + [-.02] * 26)["ozet"]["hukum"], "izleniyor")   # yalnız ilk yarı

    def test_kontrol_noktasi_sonradan_degismez(self):
        d = self.defter([.06] * 26)
        ilk = copy.deepcopy(d["kontroller"])
        d["kayitlar"] += [{"tarih": "x", "n": 1, "puan": {}, "sonuc": sonuc(-.5)}] * 10
        mi.ozetle(d, "2027-10-01")
        self.assertEqual(d["kontroller"], ilk)

    def test_ortusen_haftalar_t_degerini_sisirmez(self):
        x = np.repeat(np.random.default_rng(5).normal(.03, .06, 13), 4)      # her sonuç 4 kez yinelenmiş
        self.assertLess(mi.nw_t(x), x.mean() / (x.std(ddof=1) / len(x) ** .5) * .75)


class Dosya(unittest.TestCase):
    def test_hata_kayitlari_korur_bozuk_dosyanin_ustune_yazmaz(self):
        eski, d = os.getcwd(), tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.addCleanup(os.chdir, eski)
        os.chdir(d.name)
        os.mkdir("data")
        kayit = {"kayitlar": [{"tarih": "2026-12-25", "n": 1, "puan": {"A": 1}, "sonuc": None}], "kontroller": [], "ozet": {}}
        latest, dosya = pathlib.Path("data/latest.json"), pathlib.Path(mi.CIKTI)
        latest.write_text(json.dumps({"tum_hisseler": [{"kod": "A"}, {"kod": "B"}]}))
        dosya.write_text(json.dumps(kayit))
        with mock.patch.object(mi.km, "yahoo", return_value=None), mock.patch("builtins.print"):
            mi.main()
        y = json.loads(dosya.read_text())
        self.assertEqual(y["kayitlar"], kayit["kayitlar"])
        self.assertIn("Yahoo", y["hata"])
        dosya.write_text("{bozuk")
        with self.assertRaises(ValueError):
            mi.main()
        self.assertEqual(dosya.read_text(), "{bozuk")


if __name__ == "__main__":
    unittest.main()
