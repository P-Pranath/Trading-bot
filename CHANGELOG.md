# Changelog

## 0.2.0

- Replaced the two draft scripts and live dashboard with a modular daily replay engine and local Streamlit viewer.
- Added validated MSFT and INFY histories, next-open execution, optional fees and slippage, drawdown, Sharpe ratio and a buy-and-hold comparison.
- Isolated Zerodha access, removed random prices and automatic submission retries, and added quote validation and a per-order limit.
- Added offline regression tests, coverage, linting, dependency locking, Gitleaks, pip-audit and Dependabot.
- Retired the credential notebook, news and social scanning, model downloads, automatic live loop, scaling and partial exits. The paper strategy differs from the earlier scripts.
