# Historical fixtures

These samples are separate from the Apache-licensed application code. Neither file needs a network connection during tests.

| File | Instrument | Sessions | Source |
| --- | --- | ---: | --- |
| [infy.csv](infy.csv) | Infosys, NSE, INR | 332 | [Rohan Rao, NIFTY-50 Stock Market Data](https://www.kaggle.com/datasets/rohanrao/nifty50-stock-market-data), dataset marked CC0 |
| [msft.csv](msft.csv) | Microsoft, US, USD | 65 | [Matplotlib sample data](https://github.com/matplotlib/matplotlib/blob/v3.11.2/lib/matplotlib/mpl-data/sample_data/msft.csv) from Matplotlib 3.11.2 |

The Infosys sample retains the daily rows from 2020-01-01 through 2021-04-30 in `INFY.csv`. The downloaded source CSV has SHA-256 `86877bd016bcf0b621d98f7b14714f08966bc54608b6f44b2f7598641961d619`. The Microsoft sample covers 2003-06-19 through 2003-09-19. Its rows were reversed into chronological order, dates converted to ISO format and MSFT added.

Both files keep unadjusted open, high, low, close and volume. Corporate actions and dividends are not modeled. Benchmarks are price returns only. Use these fixtures to reproduce calculations, not to infer future returns.
