"""TradingView tarayıcı istemcisi — `tradingview-screener` paketinin kullandığımız kısmının yerine.

Paket 02.12.2026'da PyPI'dan ve GitHub'dan kaldırıldı (pip "versions: none"); ana tarama, Adil Değer ve
faktör skoru kurulumda düştü. Aynı uç nokta (scanner.tradingview.com/<pazar>/scan) yalnız stdlib ile çağrılır;
arayüz eskisiyle aynıdır: Query().select(...).set_markets(...).set_tickers(...).set_index(...).limit(n)
.get_scanner_data(cookies=..) -> (toplam, DataFrame['ticker', *alanlar]).
"""
import json
import urllib.request

URL = "https://scanner.tradingview.com/{}/scan"


class Query:
    def __init__(self):
        self.pazar = "global"
        self.govde = {"columns": ["name"], "options": {"lang": "en"}, "range": [0, 1000],
                      "sort": {"sortBy": "Value.Traded", "sortOrder": "desc"}}

    def select(self, *alanlar):
        self.govde["columns"] = list(alanlar)
        return self

    def set_markets(self, *pazarlar):
        self.govde["markets"] = list(pazarlar)
        self.pazar = pazarlar[0] if len(pazarlar) == 1 else "global"
        return self

    def set_tickers(self, *semboller):
        self.govde.setdefault("symbols", {})["tickers"] = list(semboller)
        return self

    def set_index(self, *endeksler):            # ör. "SYML:BIST;XU100"; ön ayar (preset) gerekmez
        self.govde.setdefault("symbols", {})["symbolset"] = list(endeksler)
        self.pazar = "global"
        return self

    def limit(self, n):
        self.govde["range"] = [0, int(n)]
        return self

    def get_scanner_data(self, cookies=None, timeout=30):
        import pandas as pd
        bas = {"Content-Type": "application/json", "User-Agent": "bist-tarama"}
        if cookies:
            bas["Cookie"] = "; ".join(f"{k}={v}" for k, v in cookies.items())
        istek = urllib.request.Request(URL.format(self.pazar), data=json.dumps(self.govde).encode(), headers=bas)
        with urllib.request.urlopen(istek, timeout=timeout) as y:
            d = json.load(y)
        if d.get("error"):
            raise RuntimeError(f"TradingView: {d['error']}")
        alanlar = self.govde["columns"]
        satirlar = [{"ticker": r["s"], **dict(zip(alanlar, r["d"]))} for r in d.get("data") or []]
        return d.get("totalCount", len(satirlar)), pd.DataFrame(satirlar, columns=["ticker", *alanlar])
