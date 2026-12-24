import datetime as dt
import json
import pathlib
import unittest

import x_ayna as x

SAYFA = """<div class="tgme_widget_message_wrap js"><div class="tgme_widget_message" data-post="Kanal/10">
<div class="tgme_widget_message_text js-message_text" dir="auto">Eski <b>yazı</b><br/>#ABCDE &amp; ABCDF</div>
<time datetime="2026-12-10T08:00:00+00:00" class="time">11:00</time></div></div>
<div class="tgme_widget_message_wrap js"><div class="tgme_widget_message" data-post="Kanal/11">
<a class="photo"></a><time datetime="2026-12-23T08:00:00+00:00">11:00</time></div></div>
<div class="tgme_widget_message_wrap js"><div class="tgme_widget_message" data-post="kanal/12">
<div class="tgme_widget_message_text js-message_text">$ABCDF bilançosu iyi</div>
<time datetime="2026-12-23T09:00:00+00:00">12:00</time></div></div>"""


class XAyna(unittest.TestCase):
    def test_mesajlar_en_yeni_once_gorselsiz(self):
        m = x.mesajlar(SAYFA, "Kanal")
        self.assertEqual([i["url"] for i in m], ["https://t.me/kanal/12", "https://t.me/Kanal/10"])
        self.assertEqual(m[1]["metin"], "Eski yazı\n#ABCDE & ABCDF")

    def test_baska_kanaldan_iletilen_alinmaz(self):
        self.assertEqual(x.mesajlar(SAYFA, "Baska"), [])

    def test_pencere_ve_kodlar(self):
        m = x.yeni_olanlar(x.mesajlar(SAYFA, "Kanal"), dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc), 3)
        self.assertEqual(len(m), 1)
        self.assertEqual(x.kodlari_bul(m[0]["metin"], {"ABCDE", "ABCDF"}), ["ABCDF"])
        self.assertEqual(x.kodlari_bul("ABCDE düz kelime", {"ABCDE"}), [])

    def test_liste_bicimi(self):
        d = json.loads(pathlib.Path("x_takip.json").read_text(encoding="utf-8"))
        self.assertEqual(len(d["hesaplar"]), len({h["x"].lower() for h in d["hesaplar"]}))
        self.assertTrue(all(h["durum"] for h in d["hesaplar"]))


if __name__ == "__main__":
    unittest.main()
