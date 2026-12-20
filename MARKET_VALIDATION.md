# Real-market validation — U.S. Treasury auction data

This supplement benchmarks the existing engine against three authentic public auction results, not secondary-market closing quotes. The selected CUSIPs span 5-, 10- and 30-year maturities. Source figures were manually transcribed from the official TreasuryDirect auction results and loaded from market_data/treasury_auctions.json. Each record links to the original release.

## Reproduce

Run `py -3.12 run.py` (or `python3 run.py` on macOS/Linux). Modify the input JSON using the documented schema to analyze comparable auction records. The engine converts official accrued interest per $1,000 into per $100, discounts regular coupon cash flows using the actual issue/settlement date and reported high yield, then compares model price and accrued interest independently against the official published values. Derived risk metrics and hypothetical shocks are separate from the observed data.

## Results: USD per 100 face

| CUSIP / term | Auction date | High yield | Published clean | Model clean | Model − reported |
|---|---|---:|---:|---:|---:|
| 91282CNX5 / 5-year | 2025-08-27 | 3.724% | 99.552219 | 99.552403 | +0.00018397 |
| 91282CNT4 / 10-year | 2025-08-06 | 4.255% | 99.959620 | 99.959620 | −0.00000004 |
| 912810UM8 / 30-year | 2025-08-07 | 4.813% | 99.005294 | 99.005294 | −0.00000036 |

The two coupon-date settlements match at the released six-decimal price precision. The five-year note settles two days after its dated date; reported accrued is 0.020028 versus modeled 0.020027624 per $100 face. Its small clean-price difference is retained, reflecting the regular-period fractional-discount implementation versus auction calculation conventions and rounding. Maximum absolute clean-price error: 0.000184 USD per $100. Maximum absolute accrued error: 0.000000376. The 5-year recovered yield discrepancy is about +0.00408 bp; the other two round to their published yield.

The measured modified durations are 4.5270, 8.0773 and 15.8319 years. They increase with the maturity of these particular actual securities. The market-yield shock table is a modeled scenario exercise, not evidence that these future prices traded.

## Source releases (primary)
- [5-year note — August 27, 2025](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2025/R_20250827_3.pdf)
- [10-year note — August 6, 2025](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2025/R_20250806_2.pdf)
- [30-year bond — August 7, 2025](https://www.treasurydirect.gov/instit/annceresult/press/preanre/2025/R_20250807_3.pdf)

Limitations: auction price is mechanically related to reported auction yield, so this is a pricing-convention/numerical benchmark rather than an independent market-forecast test. It is not a live or time-series backtest. The illustrative zero curve in the original sample remains synthetic; the actual auction trial does not use it to imply observed z-spreads.


