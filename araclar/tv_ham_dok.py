# GECICI deneme: TradingView alan kapsamini ve ham evreni dokar (birlestirmeden once silinir).
import json, os, sys
sys.path.insert(0, ".")
from tv_tarayici import Query
import degerleme as D
ADAY = ["price_target_average", "price_target_high", "price_target_low", "price_target_1y", "recommendation_mark",
        "recommendation_total", "recommendation_buy", "earnings_per_share_forecast_next_fy",
        "earnings_per_share_forecast_fy", "price_earnings_forward_fy", "earnings_per_share_diluted_ttm",
        "earnings_per_share_fq", "free_cash_flow_fy", "free_cash_flow_ttm", "ebit_ttm", "oper_income_ttm",
        "return_on_invested_capital", "return_on_assets", "return_on_equity_fy", "net_income_fy",
        "total_revenue_ttm", "gross_margin_ttm", "net_margin_ttm", "operating_margin_ttm", "ebitda_margin_ttm",
        "total_equity_fq", "book_value_per_share_fq", "average_volume_30d_calc", "Value.Traded",
        "total_revenue_yoy_growth_ttm", "net_income_yoy_growth_ttm", "earnings_per_share_diluted_yoy_growth_ttm",
        "float_shares_percent_current", "dividends_per_share_fy", "capital_expenditures_ttm",
        "cash_n_short_term_invest_fq", "total_assets_fq", "price_sales_current", "enterprise_value_current",
        "price_free_cash_flow_ttm", "free_cash_flow_fq", "total_revenue_fy", "ebitda_fy"]
os.makedirs("/tmp/tv_ham", exist_ok=True)
gecerli, kapsam = [], {}
for a in ADAY:
    try:
        _, df = Query().select("name", a).set_markets("turkey").limit(3000).get_scanner_data()
        dolu = int(df[a].notna().sum())
        kapsam[a] = {"dolu": dolu, "toplam": len(df), "ornek": df[df[a].notna()].head(3)[["name", a]].values.tolist()}
        gecerli.append(a)
    except Exception as e:
        kapsam[a] = {"hata": str(e)[:200]}
alanlar = list(dict.fromkeys(D.ALANLAR + gecerli))
D.ALANLAR = alanlar
tum = D.tv_cek()
b100 = D.tv_cek("SYML:BIST;XU100")
json.dump({"kapsam": kapsam, "alanlar": alanlar}, open("/tmp/tv_ham/kapsam.json", "w"), ensure_ascii=False, indent=1, default=str)
json.dump({"tum": tum, "bist100": b100}, open("/tmp/tv_ham/ham.json", "w"), ensure_ascii=False, default=str)
ayar = D.ayar_oku(); D.tr_usd_10y_guncelle(ayar); D.abd_10y_guncelle(ayar)
json.dump(ayar, open("/tmp/tv_ham/ayar.json", "w"), ensure_ascii=False, indent=1)
print("tamam", len(tum), len(b100), len(gecerli))
# Fri Dec 18 15:39:58 UTC 2026
