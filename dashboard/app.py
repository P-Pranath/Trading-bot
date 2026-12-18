"""Local, read-only view of historical simulations."""

from dataclasses import asdict

import pandas as pd
import streamlit as st

from src.brokers.paper import STARTING_CASH, Costs
from src.execution.performance import summarize
from src.execution.replay import replay
from src.market_data.history import SAMPLE
from src.market_data.validation import DataUnavailable

st.set_page_config(page_title="Trading Bot | Replay", layout="wide")
st.sidebar.header("Simulation settings")
examples = sorted(
    p for p in SAMPLE.parent.glob("*.csv") if p.is_file() and not p.is_symlink()
)
path = st.sidebar.selectbox("History", examples, format_func=lambda p: p.name)
if path is None:
    st.error("No CSV files found in examples/")
    st.stop()
fee = st.sidebar.number_input("Fee per fill (bps)", 0, 1000, 0)
slippage = st.sidebar.number_input("Slippage per fill (bps)", 0, 1000, 0)
st.sidebar.caption("1 basis point = 0.01% of trade value.")
st.sidebar.divider()
st.sidebar.markdown("**Account rules**")
st.sidebar.write(
    "100,000 starting cash  \n15% maximum entry allocation  \nLong only · Next-open fills"
)
st.sidebar.info("Offline simulation. No broker connection.")
try:
    run = replay(path, costs=Costs(fee, slippage))
except DataUnavailable as exc:
    st.error(f"Stopped — {exc}")
    st.stop()

first, last = run.bars[0], run.bars[-1]
stats = summarize(run)
st.title(f"{first.symbol} historical replay")
st.caption(
    f"{first.date:%d %b %Y}  —  {last.date:%d %b %Y}   ·   {len(run.bars)} sessions   ·   {len(run.account.fills)} fills"
)
a, b, c, d = st.columns(4)
a.metric("Portfolio return", f"{stats.total_return:+.2%}", border=True)
b.metric("Buy and hold", f"{stats.buy_hold:+.2%}", border=True)
c.metric("Max drawdown", f"{stats.max_drawdown:.2%}", border=True)
d.metric(
    "Annualized Sharpe",
    "N/A" if stats.sharpe is None else f"{stats.sharpe:.2f}",
    border=True,
)
index = pd.to_datetime([bar.date for bar in run.bars])
equity = pd.Series([float(v) for v in run.equity], index=index)
prices = pd.Series([float(bar.close) for bar in run.bars], index=index)
balance, compare, risk = st.tabs(["Account equity", "Cumulative return", "Drawdown"])
with balance:
    st.vega_lite_chart(
        equity.rename("Equity").rename_axis("Date").reset_index(),
        {
            "height": 265,
            "mark": {"type": "line", "color": "#007967", "strokeWidth": 2.5},
            "encoding": {
                "x": {"field": "Date", "type": "temporal", "title": None},
                "y": {
                    "field": "Equity",
                    "type": "quantitative",
                    "scale": {"zero": False},
                    "title": None,
                },
                "tooltip": [
                    {"field": "Date", "type": "temporal"},
                    {"field": "Equity", "type": "quantitative", "format": ",.2f"},
                ],
            },
        },
        width="stretch",
    )
with compare:
    st.line_chart(
        pd.DataFrame(
            {
                "Strategy (%)": 100 * (equity / float(STARTING_CASH) - 1),
                "Buy and hold (%)": 100 * (prices / prices.iloc[0] - 1),
            }
        ),
        height=280,
    )
    st.caption(
        "Buy and hold invests 100% at the first close with zero costs. The strategy allocates up to 15% per entry."
    )
with risk:
    st.area_chart(
        ((equity / equity.cummax() - 1) * 100).rename("Drawdown (%)"),
        color="#B24336",
        height=280,
    )
st.write(
    f"**Final equity**  {run.equity[-1]:,.2f}　 · 　**Cash**  {run.account.cash:,.2f}　 · 　**Shares**  {run.account.shares}　 · 　**Fees**  {stats.fees:,.2f}"
)
st.subheader("Simulated fills")
if run.account.fills:
    fills = pd.DataFrame([asdict(fill) for fill in run.account.fills])
    for field in ("price", "fee"):
        fills[field] = fills[field].astype(float)
    fills.columns = fills.columns.str.title()
    st.dataframe(fills, hide_index=True, width="stretch")
    st.download_button(
        "Download fills",
        fills.to_csv(index=False),
        file_name=f"{first.symbol}-fills.csv",
        mime="text/csv",
    )
else:
    st.info("No fills in this period.")
