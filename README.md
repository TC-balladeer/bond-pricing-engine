# Bond Pricing & Interest Rate Risk Engine
**Taha Chouk | Quantitative Finance Lab — Project 01**

A reproducible standalone fixed-income analytics project. This release extends the earlier annual-coupon demonstration into a date-aware valuation engine with an interactive offline dashboard, batch analysis, machine-readable outputs and quantitative tests.

## Start here (Windows)
- Extract the ZIP. Open **index.html** in a browser. No installation, account, API key, external data, or connection is required. Select an illustrative instrument, change its terms, reprice, solve yield from a clean price, and export the analysis.
- Optional CLI with Node.js 22 (no npm packages): open PowerShell in the extracted folder.
  - `node run.js` regenerates all five scenarios.
  - `node run.js CORP-10Y 6.2` reprices the example corporate bond at 6.2%.
  - `node tests.js` runs the validation suite.
- Run the full batch again to restore the complete example outputs after a single-case run.

## Real-market benchmark (added)

Three actual U.S. Treasury auction results are now included in the separate **[market validation case study](MARKET_VALIDATION.md)**. The engine reproduces the 10- and 30-year published clean prices to six decimals and differs by only 0.000184 USD per 100 face for the off-coupon 5-year note. Run `node market_trial.js` to verify; actual auction presets are available in the dashboard.

## Research question
How do coupon rates, maturity, settlement/accrual and the discount curve drive the value and interest-rate exposure of a plain fixed-rate bond? How accurately do duration and convexity approximate full repricing?

## Data provenance
The baseline controlled experiment uses no external observations. All original sample contracts and the illustrative zero curve were deliberately constructed and are supplied in JSON. The contracts use a common hypothetical settlement of 20 December 2026; no security is identified, and the zero rates are not market observations. Treat results as a controlled numerical experiment, not value estimates for traded instruments.

## Methodology and units
1. Generate regular coupon dates backwards from legal maturity, preserving end-of-month anchoring. Exclude coupons at or before settlement. No issue date is needed because only regular coupons are modeled.
2. Coupon payment equals face × annual coupon rate / frequency. The maturity payment includes principal. Compute the fraction elapsed in the coupon period using Actual/Actual (regular-period fraction) or 30E/360 (both day-of-month capped at 30, fraction scaled by coupon period). Accrued = coupon × fraction elapsed.
3. For annual nominal yield y and frequency m, discount post-settlement cash flows separated by u coupon periods: PV = CF / (1 + y/m)^u. Dirty price is sum of PVs; clean price = dirty − accrued. Inputs use decimal rates in code; dashboard uses percentages.
4. Yield-to-maturity is the root of dirty(y) − (observed/entered clean + accrued) = 0. The bisection solver brackets the root and allows negative yields (> −frequency).
5. Macaulay duration = PV-weighted time in years. Modified duration = Macaulay / (1 + y/m). Convexity = sum(PV × u × (u+1)) / [dirty × m² × (1+y/m)²]. DV01 = [P(y−1bp)−P(y+1bp)]/2. All price metrics are for the provided face amount; multiply by units held for position sensitivity. Derivative estimates use dirty value.
6. Reprice each instrument exactly under ±25, ±50, ±100, ±200 bp and zero yield shock. Compare exact currency P&L with first-order −P × Dmod × Δy and second-order approximation adding ½ × P × Convexity × Δy².
7. For illustrative curve valuation, linearly interpolate zero rates across tenors, use flat endpoints outside the range, continuously compound, and use actual calendar days / 365 for time. Curve PV = sum(CF × exp[−(z(t)+s)t]). Solve constant z-spread s against dirty price. The z-spread is not an observed credit spread or OAS.
8. Key-rate DV01 centrally bumps exactly one zero-rate node by 1 bp, retaining all other nodes and the calibrated constant spread. The sum approximates a parallel curve DV01; the convention differs from nominal-yield DV01.

## Results — controlled experiment (currency units per 100 face)
| Case | Clean | Dirty | Modified duration | Yield DV01 | Implied z-spread (bp) |
|---|---:|---:|---:|---:|---:|
| PAR-5Y | 100.0000 | 100.0000 | 4.4913 | 0.04491 | 87.55 |
| GOV-7Y | 107.6051 | 109.7205 | 5.5649 | 0.06106 | 0.66 |
| CORP-10Y | 87.1348 | 88.0584 | 7.9204 | 0.06975 | 178.42 |
| ZERO-3Y | 89.4145 | 89.4145 | 2.8902 | 0.02584 | 82.59 |
| NEG-2Y | 101.4042 | 101.4042 | 1.9991 | 0.02027 | -299.97 |

- The 5-year fixed-rate par bond has no accrual at a coupon date. It returns 100 when coupon and yield both equal 4%.
- The premium and discount scenarios show that relative coupon vs yield determines price, while accrued interest reconciles dirty and clean. The corporate bond is the longest duration in this sample.
- A +100 bp yield shift on CORP-10Y creates an exact loss of 6.6575 per 100 face. Duration alone estimates −6.9745; duration plus convexity estimates −6.6467. Absolute approximation error falls from 0.3171 to 0.0108. The non-linearity is visible across the shock scenarios.
- Key-rate output separates exposure across the sample curve nodes, useful when a parallel shock alone is insufficient.
- Negative-yield and zero-coupon scenarios exercise edge behavior.

## Validation
17 automated checks passed: par identity, independent annual annuity and pure-discount formulas, premium/discount direction, round-trip yield recovery, clean/dirty and PV reconciliation, coupon-date settlement, both accrued conventions, end-of-month behavior, monotonicity and DV01, numerical convexity, shock approximation, flat curve benchmark, z-spread recovery, aggregate key-rate sensitivity, invalid-input rejection. See results/TEST_RESULTS.txt. Tests cover implementation behavior; external model review and market calibration are still required.

## Files
- index.html: browser dashboard
- bond.js: pure reusable valuation and risk module
- run.js: reproducible batch CLI
- sample_bonds.json, sample_curve.json: transparent input scenarios
- tests.js: unit/analytical regression tests
- results/: valuation summary, dated cash flows, stress P&L, key-rate exposures, complete JSON and test log

## Scope and limitations
Regular fixed-rate bullet bonds only, no callable, floating, inflation-linked, convertible or amortizing instruments, stubs, ex-coupon rules, settlement lags, business-day calendars, taxes, credit-default probability or trading costs. The day-count labels identify the regular-period conventions implemented here; they do not cover every security-specific market convention. There is no live curve bootstrap, vendor benchmark or independent institutional approval. Extreme yields close to the mathematical lower bound can cause numerical overflow or make a down-shock invalid. Negative curve z-spreads can arise from synthetic inputs. Browser chart is an analytical visualization of calculated shocks, not historical data.

## Portfolio-ready description
Built and tested a date-aware fixed-rate bond valuation and interest-rate risk engine; implemented clean/dirty pricing, YTM inversion, duration/convexity, DV01, curve-based z-spread and key-rate risk, and quantified shock approximation errors across five illustrative instruments. Verified 17 numerical and analytical checks. No claim of institutional deployment or live-price calibration.

