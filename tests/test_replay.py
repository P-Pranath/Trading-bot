import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from src.execution.replay import replay
from src.indicators.technical import rsi
from src.market_data.history import SAMPLE, read_history
from src.market_data.validation import DataUnavailable
from src.risk.limits import exit_reason
from src.strategies.momentum import signal


class ReplayTests(unittest.TestCase):
    def test_historical_fills_and_equity(self):
        run = replay()
        self.assertEqual(run, replay())
        self.assertEqual(len(run.equity), 65)
        self.assertEqual(
            [
                (str(f.date), f.side, f.quantity, str(f.price), f.reason)
                for f in run.account.fills
            ],
            [
                ("2003-08-15", "BUY", 585, "25.61", "strategy"),
                ("2003-08-26", "SELL", 585, "26.31", "strategy"),
                ("2003-09-03", "BUY", 549, "27.42", "strategy"),
                ("2003-09-11", "SELL", 549, "27.66", "trailing stop"),
            ],
        )
        self.assertEqual(run.equity[-1], Decimal("100541.26"))
        self.assertEqual(run.account.shares, 0)

    def test_warmup_and_next_open(self):
        bars = read_history(SAMPLE)
        self.assertEqual(signal(bars[:33]), "HOLD")
        index = next(i for i, b in enumerate(bars) if str(b.date) == "2003-08-15")
        self.assertEqual(signal(bars[:index]), "BUY")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prefix.csv"
            lines = SAMPLE.read_text().splitlines()
            path.write_text("\n".join(lines[: index + 1]))
            self.assertFalse(replay(path).account.fills)
            path.write_text("\n".join(lines[: index + 2]))
            run = replay(path)
            self.assertEqual(run.account.fills[0].price, bars[index].open)
            self.assertEqual(run.equity, replay().equity[: index + 1])

    def test_invalid_history_aborts_before_any_fills(self):
        data = SAMPLE.read_text()
        row = "2003-09-22,MSFT,30,31,29,30,1000"
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("src.brokers.paper.PaperBroker.fill_open") as fill,
        ):
            path = Path(folder) / "history.csv"
            with self.assertRaises(DataUnavailable):
                replay(path)
            for contents in [
                "",
                "date,close\n",
                "\n".join(data.splitlines()[:20]),
                data + row.replace("MSFT", "INFY"),
                data + row.replace("22", "19"),
                data + row.replace("22", "10"),
                data + row.replace("31", "28"),
                data + row.replace("1000", "0"),
                data + "2003-09-22,MSFT",
                *[
                    data + row.replace(",30,1000", f",{bad},1000")
                    for bad in ("", "-1", "0", "NaN", "inf", "oops")
                ],
            ]:
                with self.subTest(last=contents[-50:]):
                    path.write_text(contents)
                    with self.assertRaises(DataUnavailable):
                        replay(path)
            fill.assert_not_called()

    def test_default_entrypoint_without_site_packages(self):
        result = subprocess.run(
            [sys.executable, "-S", "-m", "src"],
            cwd=SAMPLE.parents[1],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("SIMULATION | MSFT | 65 sessions", result.stdout)
        self.assertIn("Equity 100541.26", result.stdout)

    def test_exit_thresholds_and_flat_rsi(self):
        self.assertEqual(exit_reason(95, 100, 100), "stop loss")
        self.assertEqual(exit_reason(97, 100, 100), "trailing stop")
        self.assertEqual(exit_reason(110, 100, 110), "profit target")
        self.assertIsNone(exit_reason(99, 100, 100))
        self.assertEqual(rsi([10] * 15), 50)
