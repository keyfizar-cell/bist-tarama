# -*- coding: utf-8 -*-
"""Koç v2 testleri: piyasa_rejimi.py, koc_karnesi.py ve bulten_olustur.py v1.1 bölümleri (KURGUSAL veri)."""
import os
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.join(KOK, "araclar"))
import piyasa_rejimi as pr  # noqa: E402
import koc_karnesi as kk  # noqa: E402
import bulten_olustur as b  # noqa: E402


def hisse(kod, kapanis, ema50, sma200, rsi=50.0, zirve=None, dip=None, gunluk=0.0):
    return {"kod": kod, "kapanis": kapanis, "ema50": ema50, "sma200": sma200, "rsi": rsi,
            "h52_zirve": zirve or kapanis * 2, "h52_dip": dip or kapanis / 2, "gunluk_yuzde": gunluk}


class Rejim(unittest.TestCase):
    def test_genislik_ve_etiket(self):
        tum = [hisse("A%d" % i, 10, 9, 8) for i in range(7)] + [hisse("B%d" % i, 10, 11, 12) for i in range(3)]
        g = pr.genislik(tum)
        self.assertEqual(g["ema50_ustu_yuzde"], 70.0)
        self.assertEqual(pr.etiketle(g)[0], "🟢 güçlü katılım")
        zayif = pr.genislik([hisse("C%d" % i, 10, 11, 12) for i in range(9)] + [hisse("D", 10, 9, 8)])
        self.assertTrue(pr.etiketle(zayif)[0].startswith("🔴"))
        self.assertIn("aşırı satım", pr.etiketle(zayif)[1])

    def test_sermaye_islemi_ve_bozuk_veri_disarida(self):
        tum = [hisse("A", 10, 9, 8), dict(hisse("S", 10, 20, 20), olasi_sermaye_islemi=True), {"kod": "X", "kapanis": None}]
        self.assertEqual(pr.genislik(tum)["hisse_sayisi"], 1)

    def test_hesapla_hata_vermez(self):
        r = pr.hesapla([hisse("A", 10, 9, 8)], "2026-01-05", veri="/olmayan/klasor")
        self.assertEqual(r["gecmis"], [])
        self.assertIsNone(r["ema50_degisim_5g"])


class KocKarnesi(unittest.TestCase):
    def test_girisler_yalniz_ilk_gun(self):
        an = {"2026-01-01": {"one_cikanlar": ["A"]}, "2026-01-02": {"one_cikanlar": ["A", "B"]},
              "2026-01-03": {"one_cikanlar": ["B"]}, "2026-01-04": {"one_cikanlar": ["A"]}}
        self.assertEqual(kk.girisler(an, "one_cikanlar"), [("2026-01-01", "A"), ("2026-01-02", "B"), ("2026-01-04", "A")])

    def test_tekil_ayni_hisseyi_tekrar_saymaz(self):
        g = ["G%02d" % i for i in range(40)]
        self.assertEqual(kk.tekil([("G00", "A"), ("G05", "A"), ("G05", "B"), ("G20", "A")], g), [("G00", "A"), ("G05", "B"), ("G20", "A")])

    def test_golge_ve_siralama(self):
        kod = ["K%02d" % i for i in range(45)]
        an = {"G00": {"adaylar": ["K01", "K02", "K40"], "one_cikanlar": [], "potansiyel": {k: i for i, k in enumerate(kod)}}}
        mom = {"G00": {k: 100 - 2 * i for i, k in enumerate(kod)}}
        kk.golge_ekle(an, mom)
        self.assertEqual(an["G00"]["golge"], ["K02", "K01"])            # K40 momentumu zayıf; sıra potansiyelden
        fy = {"G%02d" % t: {k: (100.0 - (i if t else 0), 0) for i, k in enumerate(kod)} for t in range(21)}
        s = kk.siralama(an, mom, fy)
        self.assertEqual((s["ic"]["potansiyel"], s["ic"]["momentum"]), (-1.0, 1.0))
        self.assertIn("ters çalıştı", s["hukum"])
        self.assertIn("erken", s["hukum"])

    def test_fazla_getiri_ve_sermaye_islemi(self):
        gunler = ["2026-01-%02d" % i for i in range(1, 6)]
        fy = {g: {"A": (10.0 * (1 + 0.1 * i), 1.0), "B": (10.0, 0.0)} for i, g in enumerate(gunler)}
        r = kk.getiri(fy, gunler, "2026-01-01", "A", 2)
        self.assertAlmostEqual(r[0], 20.0)
        self.assertAlmostEqual(r[1], 10.0)                       # evren = (A %20 + B %0) / 2
        self.assertIsNone(kk.getiri(fy, gunler, "2026-01-04", "A", 2))   # süre dolmadı
        fy["2026-01-02"]["A"] = (11.0, 20.0)                      # bölünme şüphesi
        self.assertIsNone(kk.getiri(fy, gunler, "2026-01-01", "A", 2))


PF = {"pozisyonlar": [
    {"kod": "AAA", "tur": "Hisse", "tarama_kodu": "AAA", "sektor": "Enerji", "maliyet_tl": 1000, "guncel_tl_dosya": 1300,
     "bugun": {"maliyete_gore_kz_yuzde": 30.0}},
    {"kod": "BBB", "tur": "Hisse", "tarama_kodu": "BBB", "sektor": "Banka", "maliyet_tl": 1000, "guncel_tl_dosya": 700,
     "bugun": {"maliyete_gore_kz_yuzde": -30.0}},
    {"kod": "KRP", "tur": "Kripto", "maliyet_tl": 100, "guncel_tl_dosya": 100}]}
TH = {"AAA": hisse("AAA", 100, 90, 80, rsi=72, zirve=101), "BBB": hisse("BBB", 50, 55, 60, rsi=28, dip=49)}
AD = {"hisseler": [{"kod": "AAA", "sektor": "Enerji", "durum": "🔴 iyimser senaryonun üstünde", "potansiyel_yuzde": -20,
                    "sonraki_bilanco": "2026-01-10", "fk": 12, "fk_5y_ortanca": 10}]}


class BultenKocV2(unittest.TestCase):
    def test_saglik_puani(self):
        s = b.saglik_puani(PF, TH, AD)
        self.assertEqual(s["bilesen"]["tek_pozisyon"]["puan"], 0)        # AAA %61,9
        self.assertTrue(any("BBB" in x for x in s["bulgular"]))          # −%30 zarar
        self.assertEqual(s["bilesen"]["degerleme"]["puan"], 0)          # tek hisse 🔴, ağırlık > %50
        self.assertTrue(0 <= s["puan"] <= 100)
        self.assertEqual(s["etiket"], "🔴")

    def test_karar_masasi_tetikleri(self):
        h = b.bolumKM(PF, TH, AD, "2026-01-02")
        self.assertIn("52H zirveye yakın", h)
        self.assertIn("RSI 72", h)
        self.assertIn("bilanço 10.01.2026", h)
        self.assertIn("<!--PLAN:BBB-->", h)
        self.assertIn("200G altında", h)

    def test_karar_karti_mekanik(self):
        k = b.karar_karti("AAA", TH, AD, {"tum": {"AAA": {"buyume": 80, "nakit": 60, "borc": 50, "degerleme": 40, "sira": 3}}},
                          PF, {"etiket": "🟡 karışık"})
        self.assertEqual(k["alt"]["temel"], 68)                          # .5×80 + .3×60 + .2×50
        self.assertEqual(k["alt"]["zamanlama"], 40)                      # 60 − 20 (RSI>70)
        self.assertEqual(k["alt"]["uyum"], 30)                           # zaten %62 + aynı sektör
        self.assertTrue(0 <= k["mekanik"] <= 100)
        bos = b.karar_karti("YOK", {}, {}, {}, PF, None)
        self.assertNotIn("teknik", bos["alt"])

    def test_termometre_ve_panel(self):
        latest = {"rejim": {"ema50_ustu_yuzde": 40.0, "rsi70_ustu_yuzde": 5.0, "rsi30_alti_yuzde": 5.0,
                            "zirveye_yakin": 10, "dibe_yakin": 10, "etiket": "🟡 karışık", "aciklama": "x"}}
        t = b.termometre(latest, AD)
        self.assertEqual(t["gosterge"]["genislik"][0], 5.5)
        self.assertEqual(t["gosterge"]["rsi"][0], 5.5)
        self.assertNotIn("degerleme", t["gosterge"])                      # 10'dan az hisse
        p = b.bolumKP(latest["rejim"], b.saglik_puani(PF, TH, AD), {"tarih": "2026-01-01", "one_cikanlar": {"20": {"gozlem": 4, "isabet_yuzde": 50.0, "ort_fazla_puan": -1.0}}})
        self.assertIn("<!--IPUCU-->", p)
        self.assertIn("isabet %50", p)


if __name__ == "__main__":
    unittest.main()


class ReelSutun(unittest.TestCase):
    def test_bolum3_reel_sutunu_ve_toplam(self):
        pf = {"pozisyonlar": [{"kod": "AAA", "tur": "Hisse", "tarama_kodu": "AAA", "ortalama": 10.0}],
              "reel": {"kodlar": {"AAA": {"reel_yuzde": -8.7, "reel_tl": -113.8}}, "tufe_son_ay": "2026-11", "tahmini_ay": 1,
                       "ozet": {"getiri_yuzde": 20.0, "tufe_yuzde": 31.4, "reel_yuzde": -8.7, "reel_tl": -113.8,
                                "tufe_yenen": 0, "pozisyon": 1}, "dislanan": {"COIN": "güncel değer yok"}}}
        h = b.bolum3(pf, {"AAA": {"kapanis": 12.0, "gunluk_yuzde": 1.0}}, {}, None, None, None, None, None)
        self.assertIn("Reel (ilk alımdan)", h)
        self.assertIn("-114 TL", h)                            # −113,8 TL tam sayıya yuvarlanır
        self.assertIn("hesap dışı: COIN", h)
        self.assertIn("1 ay son oranla tahmini", h)
        bos = b.bolum3({"pozisyonlar": pf["pozisyonlar"]}, {}, {}, None, None, None, None, None)
        self.assertNotIn("Reel (ilk alımdan)", bos)            # --tufe verilmezse sütun yok


import tufe_cek  # noqa: E402


class TufeCek(unittest.TestCase):
    HTML = ("<html><table><tr><th>ÜFE</th></tr></table><table><tr><th>Ay-Yıl</th><th>Yıllık (%)</th><th>Aylık (%)</th></tr>"
            "<tr><td>11-2026</td><td>30,08</td><td>1,11</td></tr><tr><td>10-2026</td><td>29,77</td><td>2,58</td></tr>"
            "<tr><td>bozuk</td><td>x</td><td>y</td></tr></table></html>")

    def test_ayristir(self):
        v = tufe_cek.ayristir(self.HTML)
        self.assertEqual(v, {"2026-11": (30.08, 1.11), "2026-10": (29.77, 2.58)})

    def test_bozuk_sayfa_eski_seriyi_korur(self):
        import json
        import subprocess
        import tempfile
        d = tempfile.mkdtemp()
        js, ht = os.path.join(d, "t.json"), os.path.join(d, "s.html")
        json.dump({"aylik": {"2026-01": 4.0}, "yillik": {"2026-01": 30.0}}, open(js, "w"))
        open(ht, "w", encoding="utf-8").write(self.HTML)                 # 2 ay < EN_AZ_AY → hata
        subprocess.run([sys.executable, os.path.join(KOK, "araclar", "tufe_cek.py"), "--json", js, "--html", ht,
                        "--csv", os.path.join(d, "e.csv")],                # repo data/'ya YAZMA
                       capture_output=True, check=True)
        c = json.load(open(js, encoding="utf-8"))
        self.assertIn("yalnız 2 ay", c["hata"])
        self.assertEqual(c["aylik"], {"2026-01": 4.0})


class TufeEndeks(unittest.TestCase):
    def test_endeks_csv_ve_tahmin(self):
        c = tufe_cek.endeks_csv({"2026-01": 2.0, "2026-02": 1.0}, tahmin_ay=2).strip().split("\n")
        self.assertEqual(c[1], "2026,1,1000000,20000,0")
        self.assertEqual(c[2], "2026,2,1020000,10000,0")
        self.assertEqual(c[3], "2026,3,1030200,10000,1")          # son oranla tahmin
        self.assertEqual(len(c), 5)                                 # başlık + 2 gerçek + 2 tahmin
        with self.assertRaises(ValueError):
            tufe_cek.endeks_csv({"2026-01": 2.0, "2026-03": 1.0})  # boşluk
