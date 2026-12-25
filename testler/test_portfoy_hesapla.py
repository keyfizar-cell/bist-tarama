# -*- coding: utf-8 -*-
"""araclar/portfoy_hesapla.py testleri — SAHTE çalışma kitabıyla (gerçek portföy verisi repoya girmez)."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "araclar"))
try:
    import openpyxl
except ImportError:  # pragma: no cover
    openpyxl = None
import portfoy_hesapla as p  # noqa: E402

D = dt.datetime


def sahte_kitap():
    wb = openpyxl.Workbook()
    kz = wb.active
    kz.title = "Kar-Zarar"
    kz.append([None, "Sonuçlanan K/Z"])
    kz.append(["İlk Alım", "Geçen Gün", "Hisse Kodu", "Tür", "Yatırılan TL"])
    kz.append([D(2026, 2, 1), "9 ay", "KARMA", "Hisse", 1000])     # açık + kapalı lot
    kz.append([D(2026, 11, 3), "4 gün", "YENI", "Hisse", 500])     # yeni pozisyon
    kz.append([D(2020, 6, 7), "6 yıl", "COIN", "Kripto", 300])     # DB'de yok
    kz.append([None, None, "KAPANDI", "Hisse", 900])               # kapalı pozisyon
    db = wb.create_sheet("DB - VEri")
    db.append(["Hisse Adları", "Tür", "Sektör", "Maliyet TL Toplam", "Güncel TL Toplam", "Kar / Zarar",
               None, None, "Hisse Adları", "Pay", "Ortalama", "GüncelFİy", "Değişim"])
    db.append([])
    db.append(["KARMA", "Hisse", "Banka", 1000, 900, -100, None, None, "KARMA", 0.6, 10.0, 9.0, -0.1])
    db.append(["YENI", "Hisse", "Enerji", 500, 550, 50, None, None, "YENI", 0.4, 5.0, 5.5, 0.1])
    v = wb.create_sheet("Veri")
    v.append(["Tarih", "Sahip", "Aracı Kurum", "Durum", "İşlem", "Hisse Kodu", "Tür", "Adet", "Maliyet",
              "Top. TL MAliyet", "Top. $ Maliyet", "$ Kuru", "Güncel Fiyat", "Toplam Güncel", "TL K/Z",
              "$ Toplam Güncel", "$ K/Z", "Sonuç"])
    def satir(t, islem, kod, tur, adet, birim, j, o, sonuc, sahip="Alpay"):
        v.append([t, sahip, "X", "Giriş" if islem == "Alış" else "Çıkış", islem, kod, tur, adet, birim, j,
                  None, None, None, None, o, None, None, sonuc])
    # Aynı gün al-sat (kurgusal): 100 @ 40 al, 100 @ 45 sat → +500; O sütunu cari fiyatla yanıltıcı zarar gösterir
    satir(D(2026, 10, 9), "Alış", "GUNICI", "Hisse", 100, 40.0, 4000.0, -1500.0, "Kapalı")
    satir(D(2026, 10, 9), "Satış", "GUNICI", "Hisse", 100, 45.0, -4500.0, -2000.0, "Kapalı")
    # KARMA: kapalı lot +100 kâr, açık lot 100 adet @ 10
    satir(D(2026, 1, 5), "Alış", "KARMA", "Hisse", 50, 20.0, 1000.0, -5.0, "Kapalı")
    satir(D(2026, 1, 9), "Satış", "KARMA", "Hisse", 50, 22.0, -1100.0, -5.0, "Kapalı")
    satir(D(2026, 2, 1), "Alış", "KARMA", "Hisse", 100, 10.0, 1000.0, -100.0, "Açık")
    satir(D(2026, 11, 3), "Alış", "YENI", "Hisse", 100, 5.0, 500.0, 50.0, "Açık", sahip="Diger")
    satir(D(2020, 6, 7), "Alış", "COIN", "Kripto", 10, 30.0, 300.0, 4000.0, "Açık")
    # HATALI: satış satırı yanlış işaretle girilmiş (J pozitif) → mantık denetimi düşmeli
    satir(D(2026, 3, 1), "Alış", "HATALI", "Hisse", 10, 50.0, 500.0, 0.0, "Kapalı")
    satir(D(2026, 3, 2), "Satış", "HATALI", "Hisse", 10, 52.0, 520.0, 0.0, "Kapalı")
    return wb


@unittest.skipIf(openpyxl is None, "openpyxl yok")
class PortfoyHesapla(unittest.TestCase):
    def setUp(self):
        self.wb = sahte_kitap()
        self.latest = {"tum_hisseler": [{"kod": "KARMA", "kapanis": 12.0, "gunluk_yuzde": 1.5}]}
        self.s = p.hesapla(self.wb, dt.date(2026, 11, 7), self.latest,
                           ["GUNICI", "KARMA", "HATALI", "YOKKOD"])

    def test_acik_pozisyonlar_ve_sayim(self):
        self.assertEqual(self.s["acik_pozisyon_sayisi"], 3)
        self.assertEqual(self.s["tur_sayilari"], {"Hisse": 2, "Kripto": 1})
        kodlar = {x["kod"] for x in self.s["pozisyonlar"]}
        self.assertNotIn("KAPANDI", kodlar)

    def test_yeni_pozisyon_isareti(self):
        poz = {x["kod"]: x for x in self.s["pozisyonlar"]}
        self.assertTrue(poz["YENI"]["yeni_pozisyon"])
        self.assertFalse(poz["KARMA"]["yeni_pozisyon"])

    def test_bugunku_kz_ortalamadan(self):
        poz = {x["kod"]: x for x in self.s["pozisyonlar"]}
        self.assertEqual(poz["KARMA"]["bugun"]["maliyete_gore_kz_yuzde"], 20.0)
        self.assertEqual(poz["KARMA"]["pay_yuzde_dosya"], 60.0)
        # H46-1: listede olmayan COIN de paydada → 900 / (900 + 550 + 300)
        self.assertEqual(poz["KARMA"]["pay_yuzde"], 51.43)
        self.assertAlmostEqual(sum(x["pay_yuzde"] for x in poz.values()), 100.0, places=1)

    def test_db_de_olmayan_defterden(self):
        poz = {x["kod"]: x for x in self.s["pozisyonlar"]}
        self.assertEqual(poz["COIN"]["ortalama"], 30.0)
        self.assertTrue(any("COIN" in u for u in self.s["uyarilar"]))

    def test_kripto_maliyeti_tl_ve_defterden_kz(self):
        # v1.3: DB - VEri'de olmayan kriptonun K/Z'si defterdeki TL maliyet ve güncel toplamdan
        ws = self.wb["Veri"]
        satir = next(r for r in ws.iter_rows(min_row=2) if r[5].value == "COIN")
        satir[13].value = 4300.0
        coin = next(x for x in p.hesapla(self.wb, dt.date(2026, 11, 7))["pozisyonlar"] if x["kod"] == "COIN")
        self.assertEqual(coin["ortalama_birimi"], "TL")
        self.assertEqual(coin["kz_tl_dosya"], 4000.0)
        self.assertEqual(coin["kz_yuzde_dosya"], 1333.33)
        self.assertNotIn("ortalama_birimi", next(x for x in self.s["pozisyonlar"] if x["kod"] == "KARMA"))

    def test_kripto_fiyat_hatasinda_yedek(self):
        ws = self.wb["Veri"]
        r = next(r for r in ws.iter_rows(min_row=2) if r[5].value == "COIN")
        eski = r[13].value
        adet = r[7].value
        r[13].value = 0
        try:
            for bayat, beklenen in ((False, adet * 50.0), (True, None)):
                kr = {"fiyatlar": {"COIN": {"tl": 50.0, "bayat": bayat}}}
                coin = next(x for x in p.hesapla(self.wb, dt.date(2026, 11, 7), kripto=kr)["pozisyonlar"] if x["kod"] == "COIN")
                self.assertEqual(coin.get("guncel_tl_dosya"), beklenen)
        finally:
            r[13].value = eski

    def test_gunici_realize_kar_O_sutunu_kullanilmaz(self):
        k = self.s["kar_7c"]["GUNICI"]["kapali"]
        self.assertEqual(k["realize_tl"], 500.0)
        self.assertEqual(k["kar_yuzde"], 12.5)
        self.assertTrue(k["mantik_denetimi_gecti"])

    def test_karisik_lotlar_ayri(self):
        k = self.s["kar_7c"]["KARMA"]
        self.assertEqual(k["etiket"], "kapalı+açık")
        self.assertEqual(k["kapali"]["realize_tl"], 100.0)
        self.assertEqual(k["acik"]["maliyet_tl"], 1000.0)

    def test_mantik_denetimi_hatali_kayit(self):
        self.assertFalse(self.s["kar_7c"]["HATALI"]["kapali"]["mantik_denetimi_gecti"])
        self.assertTrue(any("HATALI" in u for u in self.s["uyarilar"]))

    def test_islem_yok(self):
        self.assertEqual(self.s["kar_7c"]["YOKKOD"]["etiket"], "işlem yok")

    def test_gizlilik_korumasi(self):
        with self.assertRaises(SystemExit):
            p.main(["--xlsx", "x.xlsx", "--cikti", "data/portfoy.json"])


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(openpyxl is None, "openpyxl yok")
class KocV2Portfoy(unittest.TestCase):
    """v1.2: davranış karnesi, son işlemler, reel getiri (kurgusal veri)."""
    def setUp(self):
        self.wb = sahte_kitap()
        self.latest = {"tum_hisseler": [{"kod": "KARMA", "kapanis": 12.0, "gunluk_yuzde": 1.5}]}

    def test_davranis_ayni_gun_ve_turlar(self):
        s = p.hesapla(self.wb, dt.date(2026, 11, 7), self.latest)
        d = s["davranis"]
        self.assertEqual(d["ayni_gun_al_sat"], 1)                 # GUNICI 09.10
        self.assertEqual(d["kapali_tur"], 3)                      # GUNICI, KARMA, HATALI
        self.assertEqual(d["kazanan"], 2)
        self.assertTrue(any("aynı gün" in b for b in d["bulgular"]))
        self.assertEqual(d["kagit_kazanan"], 1)                   # KARMA 12 > 10

    def test_son_islemler_7_gun(self):
        s = p.hesapla(self.wb, dt.date(2026, 11, 7), self.latest)
        self.assertEqual([x["kod"] for x in s["son_islemler"]], ["YENI"])

    def test_birikimli_tufe_kismi_ay_ve_tahmin(self):
        t, son, th = p.birikimli_tufe({"2026-01": 3.1, "2026-02": 2.0}, dt.date(2026, 1, 16), dt.date(2026, 3, 10))
        beklenen = 100 * ((1.031 ** (16 / 31)) * 1.02 * (1.02 ** (10 / 31)) - 1)   # Mart: son oranla tahmin
        self.assertAlmostEqual(t, beklenen, places=6)
        self.assertEqual((son, th), ("2026-02", 1))
        t2, _, _ = p.birikimli_tufe({"2026-01": 3.1, "2026-02": 2.0}, dt.date(2026, 1, 16), dt.date(2026, 3, 10), tahmin=False)
        self.assertAlmostEqual(t2, 100 * ((1.031 ** (16 / 31)) * 1.02 - 1), places=6)
        self.assertEqual(p.birikimli_tufe({"2026-02": 2.0}, dt.date(2026, 1, 16), dt.date(2026, 3, 10))[0], None)  # eksik geçmiş ay

    def test_reel_lot_bazli(self):
        tufe = {"2026-%02d" % m: 3.0 for m in range(1, 12)}
        s = p.hesapla(self.wb, dt.date(2026, 11, 7), self.latest, tufe=tufe, mevduat_yillik=40.0)
        r = s["reel"]
        karma = r["kodlar"]["KARMA"]                               # yalnız AÇIK lot (100 @ 10, 01.02), kapalı lot dışarıda
        self.assertEqual(karma["lot"], 1)
        self.assertAlmostEqual(karma["guncel_tl"], 1200.0)         # bugünkü kapanış 12 × 100
        self.assertAlmostEqual(karma["getiri_yuzde"], 20.0)
        enf = 1000 * 1.03 ** (9 + 7 / 30)                          # Şub–Eki tam, Kas 7/30
        self.assertAlmostEqual(karma["reel_tl"], round(1200 - enf, 2), places=1)
        self.assertFalse(karma["tufe_yendi"])                      # nominal kâr, reel kayıp
        self.assertIn("COIN", r["dislanan"])                       # fiyat yok, N boş
        kisa = p.hesapla(self.wb, dt.date(2026, 11, 7), self.latest, tufe={"2026-%02d" % m: 3.0 for m in range(3, 12)})
        self.assertIn("kapsamıyor", kisa["reel"]["dislanan"]["KARMA"])   # 01.02 alımı, seri Mart'tan
        self.assertEqual(r["dislanan"]["YENI"], "güncel değer yok")  # taramada yok, N boş
        self.assertEqual(r["ozet"]["pozisyon"], len(r["pozisyonlar"]))
        self.assertIsNotNone(r["ozet"]["mevduat_yuzde"])


@unittest.skipIf(openpyxl is None, "openpyxl yok")
class DegerGunlugu(unittest.TestCase):
    """v1.4: "Değer Günlüğü" satırı (kurgusal veri)."""
    BUGUN = dt.date(2026, 11, 6)

    def setUp(self):
        self.wb = sahte_kitap()
        ws = self.wb["Veri"]
        for r in ws.iter_rows(min_row=2):
            r[13].value = {"KARMA": 900.0, "YENI": 550.0, "COIN": 9999.0}.get(r[5].value)      # dosyadaki (bayat) değerler
        d = self.wb.create_sheet("DashBoard")
        d.append([None, "Fon", "Hisse", "Kripto", "Toplam"])
        d.append(["Aktif TL", 0, 1450, 9999, 11449])
        d.append(["Aktif $", 0, 29, 199.98, 228.98])
        self.g = self.wb.create_sheet("Değer Günlüğü")
        self.latest = {"tarih": "2026-11-06", "endeks": {"XU100": {"kapanis": 11000.5}},
                       "tum_hisseler": [{"kod": "KARMA", "kapanis": 12.0, "gunluk_yuzde": 1.5}]}
        self.kripto = {"fiyatlar": {"COIN": {"tl": 40.0, "bayat": False}}}

    def satir(self, bugun=None):
        return p.hesapla(self.wb, bugun or self.BUGUN, self.latest, kripto=self.kripto)["deger_gunlugu"]

    def test_taze_fiyat_net_yatirilan_ve_ilk_satir(self):
        s = self.satir()
        self.assertEqual(s["aralik"], "'Değer Günlüğü'!A8:I8")
        tarih, deger, maliyet, net, xu, kur, hisse, kripto, diger = s["degerler"][0]
        self.assertEqual(D(1899, 12, 30) + dt.timedelta(days=tarih), D(2026, 11, 6))
        self.assertEqual((hisse, kripto, diger), (1200.0 + 550.0, 400.0, 0.0))     # KARMA taramadan, YENI dosyadan, COIN canlı
        self.assertEqual(deger, 2150.0)
        self.assertEqual(maliyet, 1800.0)
        self.assertEqual(net, 4000 - 4500 + 1000 - 1100 + 1000 + 500 + 300 + 500 + 520)
        self.assertEqual((xu, kur), (11000.5, 50.0))

    def test_ayni_gun_ustune_yeni_gun_alta_eski_gune_yazilmaz(self):
        self.g["A8"], self.g["A9"] = D(2026, 11, 5), D(2026, 11, 6)
        self.assertEqual(self.satir()["aralik"], "'Değer Günlüğü'!A9:I9")
        self.g["A9"] = None
        self.assertEqual(self.satir()["aralik"], "'Değer Günlüğü'!A9:I9")
        self.g["A9"] = D(2026, 11, 9)
        self.assertIn("daha yeni", self.satir()["neden"])

    def test_taze_veri_yoksa_satir_yok(self):
        self.latest["tarih"] = "2026-11-05"
        self.assertIn("kapanış", self.satir()["neden"])
        self.latest["tarih"] = "2026-11-06"
        self.kripto["fiyatlar"]["COIN"]["bayat"] = True
        self.assertIn("COIN", self.satir()["neden"])
        self.kripto["fiyatlar"] = {}
        self.assertIn("COIN", self.satir()["neden"])
        del self.wb["Değer Günlüğü"]
        self.assertEqual(self.satir()["neden"], "sayfa yok")

    def test_kripto_verilmezse_alan_yok(self):
        self.assertNotIn("deger_gunlugu", p.hesapla(self.wb, self.BUGUN, self.latest))
