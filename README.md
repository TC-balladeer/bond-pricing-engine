# Bond Pricing & Interest Rate Risk Engine
**Taha Chouk | Quantitative Finance Lab - Project 01**

A **Python 3.12** fixed-income analytics engine with date-aware cash flows, yield-to-maturity, duration, convexity, DV01, zero-curve valuation, z-spreads and key-rate risk. Includes official auction data, reproducible CSV/JSON outputs and Matplotlib figures.

![Observed US Treasury auction benchmark](results/market_validation_chart.svg)

## Quick start

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 run.py
py -3.12 -m unittest -v
```

On macOS/Linux use `python3` in place of `py -3.12`. Reprice the illustrative corporate bond at 6.2% using `py -3.12 run.py --case CORP-10Y --yield-pct 6.2`. Rerun without arguments to restore all baseline results.

## Real-market validation

The three actual auction records were transcribed from official U.S. Treasury releases. Each source and all original inputs are in [market_data/treasury_auctions.json](market_data/treasury_auctions.json). See [methodology and provenance](MARKET_VALIDATION.md).

| Security | Reported yield | Official clean price | Python clean price | Model error |
|---|---:|---:|---:|---:|
| 5-year note | 3.724% | 99.552219 | 99.552403 | +0.000184 |
| 10-year note | 4.255% | 99.959620 | 99.959620 | -0.00000004 |
| 30-year bond | 4.813% | 99.005294 | 99.005294 | -0.00000036 |

Maximum absolute clean-price error: **$0.000184 per $100 face**. These are pricing-convention/numerical benchmarks, not forecasts; the yield and auction price are mechanically related.

![Modeled stress sensitivity](results/yield_stress_chart.svg)

## Methodology
- Regular bullet bond cash-flow schedule based on settlement and legal maturity, preserving end-of-month anchoring; ACT/ACT regular coupon fraction or 30E/360 accrual.
- Clean price = dirty present value minus accrued interest; yield-to-maturity solved by bisection. Negative nominal yields above the lower compounding bound are supported.
- Macaulay and modified duration, analytic convexity, centered one-basis-point DV01, exact yield stress valuation and duration/convexity approximations.
- Continuously compounded zero-curve discounting with linear interpolation and flat extrapolation; constant z-spread inversion and individual key-rate bumps.
- Illustrative bond and zero-curve scenarios are separate from the observed auction data.

## Use from Python

```python
import json
from bond import analytics, ytm, shock

with open("market_data/treasury_auctions.json", encoding="utf-8-sig") as file:
    instrument = json.load(file)[0]

valuation = analytics(instrument, instrument["yield"])
print(valuation["clean"], valuation["modified"], valuation["dv01"])
print(ytm(instrument, instrument["reportedCleanPrice"]))
print(shock(instrument, instrument["yield"], 100)["actualPnL"])
```

## Interactive desktop calculator

Launch with `py -3.12 dashboard.py` (Windows) or `python3 dashboard.py` (macOS/Linux). The native Tkinter/Matplotlib interface allows selecting example instruments, changing parameters, repricing, and visualizing sensitivities. No browser or JavaScript is needed. The numerical engine and batch figures were tested; the desktop GUI was import-checked but not interactively QA-tested.

## Repository guide

| File | Purpose |
|---|---|
| `bond.py` | Python valuation and risk functions |
| `run.py` | Batch analysis, market validation and Matplotlib chart generation |
| `dashboard.py` | Native Python interactive calculator |
| `test_bond.py` | 17 numerical/analytic checks and 3 real-auction checks |
| `market_data/` | Official auction observations |
| `sample_bonds.json`, `sample_curve.json` | Controlled illustrative assumptions |
| `results/` | Reproduced CSV, JSON, charts and test log |

**Validation:** all 20 tests passed on Python 3.12.10. Dependencies: NumPy and Matplotlib, pinned in requirements.txt.

## Scope
Regular fixed-rate bonds only; no irregular first/last coupons, callable instruments, default or liquidity modeling. The sample zero curve is synthetic. Rate shocks are hypothetical sensitivities, never realized trading outcomes. Earlier browser/JavaScript versions remain in Git history; Python is the canonical implementation.


