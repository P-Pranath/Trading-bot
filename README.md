# Trading Bot · Historical backtesting in Python

[![Offline tests](https://github.com/P-Pranath/Trading-bot/actions/workflows/tests.yml/badge.svg)](https://github.com/P-Pranath/Trading-bot/actions/workflows/tests.yml)
[![Security](https://github.com/P-Pranath/Trading-bot/actions/workflows/security.yml/badge.svg)](https://github.com/P-Pranath/Trading-bot/actions/workflows/security.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-35688D)
[![Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-007967)](LICENSE)

An experimental trading system that replays daily prices, simulates next-session fills and compares the resulting portfolio with buy and hold. Change fees and slippage to see how much of a strategy's return survives execution costs.

**Offline by default.** The command line and dashboard cannot submit orders. Replays and tests run without third-party packages, network access or credentials.

![Infosys replay showing equity over 332 trading sessions and a ledger of simulated fills](docs/dashboard.png)

## Run a replay

From the repository root with Python 3.10 or newer, run the Microsoft sample or specify a CSV.

```sh
python -m src
python -m src --csv examples/infy.csv --fee-bps 10 --slippage-bps 5
python -m unittest discover -v
```

### Reproducible results

| History | Sessions | Fee / slippage per fill | Return | Buy and hold | Max drawdown | Sharpe |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MSFT · Jun–Sep 2003 | 65 | 0 / 0 bps | 0.54% | 14.92% | −0.70% | 1.11 |
| INFY · Jan 2020–Apr 2021 | 332 | 0 / 0 bps | 2.66% | 83.80% | −1.84% | 0.78 |
| INFY · same period | 332 | 10 / 5 bps | 2.15% | 83.80% | −2.05% | 0.63 |

The Infosys replay ends with 11 shares still open. Adding costs reduces its return by 0.51 percentage points. The strategy allocates at most 15% of cash on entry, while the benchmark invests 100% at the first close and pays no fees. Their exposures differ substantially. These short samples illustrate execution mechanics and cannot establish future performance.

## Explore the dashboard

```sh
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS or Linux. Then run the following from the project root.

```sh
python -m pip install -r requirements-dashboard.txt
python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit. Choose a dataset, adjust trading costs, inspect equity, returns and drawdown, or export the fill ledger. For the exact dependency versions used in development, see [the locked environment instructions](CONTRIBUTING.md).

## How a signal becomes a fill

```mermaid
flowchart LR
    CSV[Daily CSV] --> V[Validate every row]
    V --> I[Trailing indicators]
    I --> S[Close signal]
    S --> R[Risk rules]
    R --> P[Next open paper fill]
    P --> E[Portfolio and metrics]
    E --> UI[CLI and dashboard]
    V -->|Invalid input| H[Stop replay]
```

1. **Validate history.** Supply at least 34 daily rows in a UTF-8 CSV with the header `date,symbol,open,high,low,close,volume`. Use ISO dates in increasing order, one uppercase symbol, positive prices and positive integer volume. The loader rejects inconsistent bars before any fills. It cannot detect missing sessions or authenticate a source. See [data sources and examples](examples/).
2. **Compute a signal.** Starting at the 34th close, the [strategy](src/strategies/momentum.py) considers up to 100 trailing bars. It checks volatility and trend strength before testing breakouts, reversals and momentum with [technical indicators](src/indicators/technical.py).
3. **Apply risk rules.** Start with 100,000 units of local currency and hold one long position at a time. The [exit rules](src/risk/limits.py) use a 5% loss from entry, a 3% decline from the higher of entry and peak close, a 10% profit target or a sell signal.
4. **Fill at the next available open.** The [paper broker](src/brokers/paper.py) sizes whole shares including fees. One basis point is 0.01%. Slippage raises buy prices and lowers sell prices. Each cost defaults to zero and accepts 0–1,000 whole basis points. Gaps can move fills past exit thresholds. The final close marks any open position to market. A final-day signal remains unfilled.
5. **Measure performance.** [Portfolio statistics](src/execution/performance.py) use closing equity. Drawdown is the worst decline from a prior peak. Sharpe uses daily returns, sample standard deviation, a zero risk-free rate and 252 sessions per year. Zero volatility gives an undefined ratio. Taxes, liquidity, corporate actions and dividends are omitted.

## Optional Zerodha adapter

Set `KITE_API_KEY` and `KITE_ACCESS_TOKEN` in the process environment for an existing Kite session. The optional read-only command uses the [Kite quote API](https://kite.trade/docs/connect/v3/market-quotes/).

```sh
python -m src --quote INFY
```

The [adapter](src/brokers/zerodha.py) rejects missing, malformed or mismatched quotes. Both exchange time and last trade must be within the last ten seconds. It never substitutes cached, random or historical prices.

**Direct Python calls can submit real orders.** The separate [order interface](https://kite.trade/docs/connect/v3/orders/) requires explicit confirmation per call and a fresh quote. It allows one NSE CNC day limit order up to ₹10,000 per call. Tests use mocks only. There is no automated live loop, cumulative exposure limit or position reconciliation. Read [the security policy](SECURITY.md) before using the adapter.

## Development

The [test suite](tests/) checks historical fills, next-open timing, trading costs, invalid inputs, stale quotes and broker failures. GitHub Actions runs offline tests, Ruff, branch coverage, Gitleaks and a dependency audit.

**Roadmap** — add exchange-calendar gap checks, exposure-matched benchmarks and walk-forward evaluation on longer histories.

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Apache 2.0 code license](LICENSE) · [Sample data provenance](examples/README.md)
