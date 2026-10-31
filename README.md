# TailRisk — Portfolio Risk Observatory

A reproducible actuarial investment-risk project comparing historical simulation, Gaussian parametric VaR and Student-t Monte Carlo VaR/Expected Shortfall on real NSE index history. Includes a responsive research dashboard, out-of-sample validation, a March 2020 case study and confidence sensitivity analysis.

## Run locally

Python 3.10+ is required. From the project directory:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python server.py
```

Open http://127.0.0.1:8765. Alternatively, run `launch.ps1` in PowerShell; it prefers the project's virtual environment and checks for installed scientific dependencies. The server listens on localhost only. No frontend build, API key or subscription is required. The frozen dataset works offline; web fonts have system-font fallbacks.

## What is included

- `risk_engine.py`: validated input configuration, fractional-tail empirical ES, normal formulas, seeded Student-t scenarios, rolling forecasts, Kupiec unconditional coverage, Christoffersen independence and conditional coverage, exact binomial coverage, quantile scores and descriptive ES residuals.
- `web/`: dashboard with editable allocation/notional, confidence and window controls, simulation settings, hover inspection, crisis zoom, wealth chart, model comparison, stress explorer and JSON export.
- `data/nifty_prices.csv` and `data/manifest.json`: 1,232 aligned observations from 2 January 2017 through 31 December 2021, source URLs and SHA-256 hashes. Yahoo Finance provides the secondary-source NSE price-index data. No synthetic substitution.
- `scripts/download_data.py`: repeatable public-history download with date alignment, provenance and integrity hash.
- `scripts/research_report.py`: generates a research report, robustness grid and default reproducible results.
- `notebooks/research_walkthrough.ipynb`: an executable, guided analysis for academic presentation.
- `tests/test_engine.py`: 13 quantitative and validation tests using standard-library unittest.
- `docs/METHODOLOGY.md`: equations, conventions, assumptions and limitations.
- `docs/INTERVIEW_GUIDE.md`: presentation narrative and questions to prepare for.
- `outputs/`: generated research report, machine-readable analysis and forecast/robustness CSVs.

## Reproduce the research

```powershell
python -m unittest discover -s tests -v
python risk_engine.py
python scripts/research_report.py
```

Refresh the market sample only when desired:

```powershell
python scripts/download_data.py
```

The downloader retains the study's fixed 2017–2021 range. Vendor revisions can change future downloads; the manifest records the exact input hash. The files are for this research workflow; review provider terms before redistributing market data.

## Default experiment

| Setting | Value |
|---|---|
| Allocation | 60% Nifty 50 / 25% Nifty Bank / 15% Nifty IT |
| Exposure | INR 10,000,000 (1 crore), constant risk notional |
| Horizon | One trading day |
| Confidence | 99% |
| Estimation | Previous 250 daily returns, excluding forecast day |
| Evaluation | 2019–2021; 739 forecasts |
| Monte Carlo | Student-t, ν = 5, variance matched, 20,000 draws, seed 42 |
| Stress comparison | March 2020 versus the 2019 reference period |

The default frozen sample produces 11 historical, 17 normal and 11 Student-t VaR exceptions versus 7.39 expected. Conditional-coverage p-values are approximately 0.1631, 0.0070 and 0.1631 respectively. March 2020 has 6, 7 and 6 exceptions over 21 observations; the portfolio loses approximately 25.08% that month. These are model-specific findings, not a universal ranking. Sparse transitions weaken asymptotic test reliability; non-rejection is not proof of validity.

## Actuarial scope

This project demonstrates asset-side market risk, tail severity, model validation, economic-capital reasoning and communicating uncertainty. It is not an insurer solvency calculation: a liability model, longer capital horizon, other risk modules, aggregation and regulatory requirements are outside scope. The daily rebalanced index portfolio includes overlapping broad-market/sector exposures and excludes dividends, fees and liquidity constraints.

## Research references

- [NSE Indices historical data](https://www.niftyindices.com/reports/historical-data): official reference source; bundled observations are downloaded through Yahoo Finance.
- [Kupiec (1995), Techniques for Verifying the Accuracy of Risk Measurement Models](https://fedinprint.org/item/fedgfe/34596/original).
- [Christoffersen (1998), Evaluating Interval Forecasts](https://users.ssc.wisc.edu/~behansen/718/Christoffersen1998.pdf).

The coverage tests concern VaR. The dashboard's ES residual is a descriptive diagnostic, not a formal ES validation test.
