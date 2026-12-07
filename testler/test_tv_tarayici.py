"""tv_tarayici: istek gövdesi, yanıt ayrıştırma, hata alanı (ağ yok, sahte yanıt)."""
import io
import json
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
try:
    import pandas  # noqa: F401
except ImportError:
    pandas = None
import tv_tarayici  # noqa: E402


def yanit(d):
    return mock.MagicMock(__enter__=lambda s: io.BytesIO(json.dumps(d).encode()), __exit__=lambda *a: False)


@unittest.skipIf(not hasattr(pandas, "DataFrame"), "pandas yok (ya da baska testin sahte modulu)")
class Sorgu(unittest.TestCase):
    def test_govde_ve_ayristirma(self):
        with mock.patch("urllib.request.urlopen", return_value=yanit(
                {"totalCount": 2, "data": [{"s": "BIST:AAA", "d": ["AAA", 1.5]}, {"s": "BIST:BBB", "d": ["BBB", 2]}]})) as u:
            n, df = (tv_tarayici.Query().select("name", "close").set_markets("turkey")
                     .set_tickers("BIST:AAA").limit(5).get_scanner_data(cookies={"sessionid": "x"}))
        istek = u.call_args[0][0]
        self.assertTrue(istek.full_url.endswith("/turkey/scan"))
        g = json.loads(istek.data)
        self.assertEqual((g["markets"], g["symbols"]["tickers"], g["range"]), (["turkey"], ["BIST:AAA"], [0, 5]))
        self.assertEqual(istek.get_header("Cookie"), "sessionid=x")
        self.assertEqual((n, list(df.columns), df["name"].tolist()), (2, ["ticker", "name", "close"], ["AAA", "BBB"]))

    def test_hata_alani_istisna(self):
        with mock.patch("urllib.request.urlopen", return_value=yanit({"totalCount": 0, "error": "kötü", "data": None})):
            with self.assertRaises(RuntimeError):
                tv_tarayici.Query().get_scanner_data()


if __name__ == "__main__":
    unittest.main()
