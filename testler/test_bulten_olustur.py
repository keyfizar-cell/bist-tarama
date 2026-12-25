# -*- coding: utf-8 -*-
"""araclar/bulten_olustur.py testleri — KURGUSAL veriyle (gerçek portföy verisi repoya girmez)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "araclar"))
import bulten_olustur as b  # noqa: E402

PF = {"pozisyonlar": [
    {"kod": "AAAAA", "tur": "Hisse", "ortalama": 10.0, "pay_yuzde": 5.0, "tarama_kodu": "AAAAA"},
    {"kod": "BBBBB.S1", "tur": "Hisse", "ortalama": 20.0, "pay_yuzde": 1.0, "tarama_kodu": "BBBBB"},
    {"kod": "NVO", "tur": "Hisse", "ortalama": 2000.0, "pay_yuzde": 20.0, "tarama_kodu": "NVO"},
    {"kod": "KRP", "tur": "Kripto", "ortalama": 1.0}],
    "toplam": {"aktif_portfoy": {"maliyet_tl": {"Toplam": 100.0}, "aktif_tl": {"Toplam": 110.0}, "kz_tl": 10.0, "kz_yuzde": 10.0}},
    "kar_7c": {"SSSSS": {"kapali": {"realize_tl": 50.0, "kar_yuzde": 5.0}, "etiket": "kapalı"}}}
LATEST = {"hisse_sayisi": 3, "tum_hisseler": [
    {"kod": "AAAAA", "kapanis": 9.0, "gunluk_yuzde": -6.0, "hacim_orani": 2.0},
    {"kod": "BBBBB", "kapanis": 21.0, "gunluk_yuzde": 0.5}]}
BG = {"teknik_plan": {"AAAAA": {"giris": 9.0, "stop": 8.37, "tp1": 9.72, "tp2": 10.35, "h52_konum_yuzde": 1.0, "rsi": 25.0,
                                "macd_durum": "satis baskisi (0 alti, sinyal alti)", "tv_sinyal": "GÜÇLÜ SAT"}},
      "emir_bozkurt": {"toplam_sinyal": 0, "7a_watchlist": [], "7b_diger": [],
                       "yakin_adaylar": [{"kod": "CCCCC", "rsi": 28.0, "gunluk_yuzde": -3.0, "eksik": ["donus_teyidi"]}]},
      "sinyal_gecmisi": {"satirlar": [{"kod": "SSSSS", "ilk_sinyal": "2026-01-02", "grup": "watchlist dışı", "sinyal_gunu_kapanis": 1.0,
                                       "bugun_kapanis": 1.1, "sinyalden_bu_yana_yuzde": 10.0, "hacim_ort10_mn_tl": 5.0,
                                       "hacim_ort10_mn_lot": 1.0, "sinyal_sayisi": 1, "bugun_sinyal": False}],
                         "ozet": {"toplam": 1, "pozitif": 1, "negatif": 0, "ortalama_getiri_yuzde": 10.0,
                                  "en_iyi": {"kod": "SSSSS", "ilk_sinyal": "2026-01-02", "getiri_yuzde": 10.0}}}}
ABD = {"veriler": {"NVO": {"son": 40.0, "onceki_kapanis": 41.0, "h52_zirve": 60.0, "h52_dip": 35.0, "rsi14": 50.0,
                           "macd": {"yon": "pozitif", "histogram": 0.1}}}}
KAP = {"tarih": "2026-01-05", "kodlar": {"AAAAA": [{"zaman": "2026-01-05T18:00:00", "tur": "ODA", "konu": "Özel Durum", "ozet": "Yeni sözleşme"}],
                                         "BBBBB": [{"zaman": "2026-01-05T11:00:00", "tur": "CA", "konu": "Kupon Ödemesi", "ozet": "kupon"}]}}


class Testler(unittest.TestCase):
    def test_bolum3_eslesme_ve_sicaklik(self):
        h = b.bolum3(PF, {x["kod"]: x for x in LATEST["tum_hisseler"]}, BG["teknik_plan"], KAP, ABD, 40.0, 41.0, 50.0)
        self.assertIn("BIST%3ABBBBB", h)                 # .S1 kodu tarama koduyla linklenir
        self.assertIn("Yeni sözleşme", h)               # bugünkü KAP katalizöre girer
        self.assertNotIn("kupon", h.split("BBBBB")[-1].split("</tr>")[0])   # rutin KAP girmez
        self.assertIn("🔥", h)
        self.assertIn("+%10,0", h)                       # Aktif Portföy toplamı
        self.assertNotIn("KRP", h)                       # kripto özet tabloya girmez

    def test_bolum4_nvo_kurali(self):
        h = b.bolum4(PF, BG["teknik_plan"], ABD, 40.0)
        self.assertIn("37,20", h)                        # stop = 40 × 0,93
        self.assertIn("43,20", h)                        # tp1 = 40 × 1,08
        self.assertIn("mekanik uygulamasıdır", h)
        self.assertIn("veri yok", h)                     # BBBBB teknik planda yok

    def test_7abc_bos_sinyal_ve_portfoy_kari(self):
        h = b.bolum7abc(BG, PF, 3)
        self.assertIn("Bugün 0 alım sinyali", h)
        self.assertIn("dönüş teyidi", h)                 # kriter adı Türkçeleşir
        self.assertIn("kapalı", h)
        self.assertIn("🔵", h)

    def test_main_gizlilik_ve_cikti(self):
        with self.assertRaises(SystemExit):
            b.main(["--portfoy", "x.json", "--cikti", "data/tablolar.html"])
        with tempfile.TemporaryDirectory() as d:
            yollar = {}
            for ad, v in (("pf", PF), ("lt", LATEST), ("bg", BG), ("abd", ABD), ("kap", KAP)):
                yollar[ad] = os.path.join(d, ad + ".json")
                with open(yollar[ad], "w", encoding="utf-8") as f:
                    json.dump(v, f)
            cikti = os.path.join(d, "t.html")
            b.main(["--portfoy", yollar["pf"], "--latest", yollar["lt"], "--bulten-girdi", yollar["bg"], "--abd", yollar["abd"],
                    "--kap", yollar["kap"], "--usdtry", "50", "--cikti", cikti])
            with open(cikti, encoding="utf-8") as f:
                metin = f.read()
            for bol in ("3", "4", "7abc", "7g"):
                self.assertIn("<!--BOLUM:%s-->" % bol, metin)
            self.assertIn("Adil değer: bugün üretilmedi", metin)


def _kanit():
    def d(ad, karar, f):
        return {"ad": ad, "karar": karar, "20": {"gozlem": 200, "ay": 40, "ort_fazla": f, "gecti_yuzde": 45.0}}
    def h(durum, haf, likit=True):
        return {"kapanis": 1, "likit": likit, "durum": durum, "guc6ay": 95, "aralik20": [-10.0, 0, 12.0], "gurultu20": -5.0, "haftalik": haf}
    a = [(-1) ** i * 10 for i in range(40)]
    c = [10 if i % 4 < 2 else -10 for i in range(40)]
    return {"tarih": "2026-01-05", "taban": {"20": {"gecti_yuzde": 42.0}},
            "durumlar": {"iyi": d("İyi durum", "güçlü ↑", 2.0), "kotu": d("Kötü durum", "güçlü ↓", -3.0), "bos": d("Boş durum", "kanıt yok", .1)},
            "hisseler": {"XAAAA": h(["kotu", "bos"], a), "XBBBB": h([], a), "XCCCC": h([], c), "XDDDD": h(["iyi"], c), "XEEEE": h(["iyi", "kotu"], c),
                         "XFFFF": h(["iyi"], c, likit=False)}}


class KanitTestleri(unittest.TestCase):
    PF = {"pozisyonlar": [{"kod": k, "tur": "Hisse", "guncel_tl_dosya": 100.0} for k in ("XAAAA", "XBBBB", "XCCCC")]}
    AD = {"hisseler": [{"kod": "XAAAA", "durum": "🔴 pahalı"}] + [{"kod": k, "durum": "🟢 ucuz"} for k in ("XDDDD", "XEEEE", "XFFFF")]}
    FS = {"tum": {"XDDDD": {"sira": 1}, "XEEEE": {"sira": 2}, "XFFFF": {"sira": 1}, **{f"Z{i}": {"sira": i + 3} for i in range(6)}}}

    def test_bagimsiz_bahis(self):
        g = b.bagimlilik(self.PF, _kanit())
        # AAAA ve BBBB birebir aynı, CCCC ilişkisiz: DR² = 1 / (4/9 + 1/9) = 1,8
        self.assertAlmostEqual(g["bahis"], 1.8, places=6)
        self.assertEqual(g["cift"][0][1:], ("XAAAA", "XBBBB"))
        self.assertAlmostEqual(sum(g["risk"].values()), 1.0)

    def test_terazi_ve_radar(self):
        h = b.bolumKN(_kanit(), self.PF, self.AD, self.FS, "2026-01-05")
        self.assertIn("🔴 aleyhte ağır", h)
        radar = h.split("inceleme listesi")[1]
        self.assertIn("XDDDD", radar)
        self.assertNotIn("XEEEE", radar)      # aleyhte kanıt varsa girmez
        self.assertNotIn("XFFFF", radar)      # likit değilse girmez
        self.assertNotIn("Boş durum", h)      # günlük görünümde yalnız kanıtlı durumlar
        self.assertIn("Boş durum", b.bolumKN(_kanit(), self.PF, self.AD, self.FS, "2026-01-05", tam=True))
        self.assertIn("yatırım tavsiyesi değildir", h)

    def test_ayni_yondeki_kanit_iki_kez_sayilmaz(self):
        k = _kanit()
        k["durumlar"]["iyi2"] = dict(k["durumlar"]["iyi"], karar="orta ↑")
        k["hisseler"]["XDDDD"]["durum"] = ["iyi", "iyi2"]
        self.assertEqual(b.terazi("XDDDD", k, None, None)[2], 2)

    def test_kural_karnesi(self):
        k = _kanit()
        d = dict(k["durumlar"]["bos"])
        k["durumlar"].update(bozkurt=d, guc_kirilimi=dict(d, karar="orta ↑"))
        z = {"sinyal": 0, "ort_fazla": None, "gecen": 0}
        s = {"kod": "XAAAA", "sinyal": "2026-01-05", "gun": 0, "getiri": None, "fazla": None, "ort50_alti": False}
        k.update(canli_ilk="2026-01-05", genislik50_yuzde=19.0, izleme={"bozkurt": {"liste": [], "son60": z},
                 "guc_kirilimi": {"liste": [s], "son60": z}})
        c = {"toplam": 40, "sonuclanan": 31, "veri_yok": 1, "ort_fazla": -9.0, "gecen": 9, "guven": 30, "hukum": "elendi", "sonraki_kontrol": 60}
        k["canli"] = {"guc_kirilimi": dict(c, kontroller=[dict(c, esik=30, tarih="2026-01-05")])}
        self.assertIn("30 canlı sinyal sonuçlandı → elendi", b.kontrol_bildirimi(k, "2026-01-08"))
        self.assertEqual(b.kontrol_bildirimi(k, "2026-02-08"), "")
        m = {"model_izleme": {"esik": 52, "tarih": "2026-01-07", "hukum": "aday", "ic": 0.051, "alt20": -1.4}}
        self.assertIn("52 haftalık tahmin sonuçlandı → aday", b.kontrol_bildirimi(m, "2026-01-08"))
        self.assertIn("Karar Alpay'ın", b.kontrol_bildirimi(m, "2026-01-08"))
        self.assertEqual(b.kontrol_bildirimi(m, "2026-02-08") + b.kontrol_bildirimi({"model_izleme": None}, "2026-01-08"), "")
        h = b.bolum7d_kural(k, self.PF)
        for x in ("🟢 BUGÜN", "🔵", "belirgin avantaj görülmedi", "henüz sonuç yok", "31 sonuçlandı, 8 bekliyor", "deneme"):
            self.assertIn(x, h)
        self.assertEqual(b.bolum7d_kural(_kanit(), self.PF), "")   # eski sürüm dosyada bölüm yok

    def test_k4_karsi_gorus_veriden(self):
        kn = {"hisseler": {"AAA": {"durum": ["yeni_dip"]}}, "durumlar": {"yeni_dip": {"ad": "52 haftanın dibi", "karar": "güçlü ↓"}}}
        x = {"kod": "AAA", "kapanis": 10.0, "adil_kotumser": 9.0, "adil_baz": 20.0, "adil_iyimser": 25.0, "kalite_olcutleri": "3/5: ROE ✓, temettü ✗, büyüme ✗"}
        ad = {"one_cikanlar": [x], "hisseler": [{"kod": "AAA", "analist_hedef": 12.0, "guven_puani": 40}]}
        v = b.karsi_veri(x, ad, kn, {})
        self.assertEqual(len(v), 3)
        self.assertEqual(v[:2], ["52 haftanın dibi", "kalite süzgecinde kalan: temettü, büyüme"])
        h = b.bolumK4(ad, kn, {})
        self.assertIn("<!--KARSI:AAA-->", h)
        self.assertIn("<!--KOC:AAA-->", h)
        self.assertIn("belirgin zayıflık görünmüyor", b.bolumK4({"one_cikanlar": [dict(x, kalite_olcutleri="", adil_kotumser=11.0)]}))

    def test_bayat_ve_eksik_dosya(self):
        self.assertIn("yansımamış", b.bolumKN(_kanit(), self.PF, self.AD, self.FS, "2026-01-06"))
        self.assertEqual(b.bolumKN(None, self.PF, None, None), "")

    def test_main_uctan_uca(self):
        """Bölüm fonksiyonları tek tek geçse de main() durabilir (25.12.2026: fs yüklenmeden K4'te kullanıldı)."""
        import io
        from contextlib import redirect_stdout
        ad = {"hisseler": [{"kod": "XAAAA", "durum": "🟢 ucuz"}],
              "one_cikanlar": [{"kod": "XAAAA", "sektor": "S", "aday": True, "kapanis": 1.0, "adil_baz": 2.0, "potansiyel_yuzde": 100.0}]}
        with tempfile.TemporaryDirectory() as d:
            arg = []
            for a, v in (("latest", dict(LATEST, tarih="2026-01-05")), ("bulten-girdi", BG), ("portfoy", dict(PF, **self.PF)), ("adil", ad),
                         ("faktor", self.FS), ("abd", ABD), ("kap", KAP), ("kanit", _kanit())):
                with open(os.path.join(d, a), "w", encoding="utf-8") as f:
                    json.dump(v, f)
                arg += ["--" + a, os.path.join(d, a)]
            with redirect_stdout(io.StringIO()) as cikti:
                b.main(arg + ["--karar-masasi", "--karar-karti", "XAAAA", "--bugun", "2026-01-05", "--cikti", os.path.join(d, "c.html")])
            with open(os.path.join(d, "c.html"), encoding="utf-8") as f:
                h = f.read()
        self.assertNotIn("UYARI", cikti.getvalue())
        for x in ("3", "4", "7abc", "7g", "K4", "K5", "KP", "KM", "KK", "KN"):
            self.assertIn("<!--BOLUM:%s-->" % x, h)
        self.assertIn("<!--KOC:XAAAA-->", h)


if __name__ == "__main__":
    unittest.main()
