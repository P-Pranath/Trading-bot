import unittest
from decimal import Decimal

from src.brokers.paper import STARTING_CASH, Costs, PaperBroker
from src.execution.performance import summarize
from src.execution.replay import replay
from src.market_data.history import SAMPLE, read_history


class PerformanceTests(unittest.TestCase):
    def test_infosys_fixture(self):
        run = replay(SAMPLE.with_name("infy.csv"))
        self.assertEqual(len(run.bars), 332)
        self.assertEqual(len(run.account.fills), 23)
        self.assertEqual(run.equity[-1], Decimal("102662.65"))
        stats = summarize(run)
        self.assertAlmostEqual(stats.max_drawdown, -0.01837350)
        self.assertAlmostEqual(stats.sharpe, 0.77776277)
        self.assertAlmostEqual(stats.buy_hold, 0.83802674)

    def test_zero_volatility(self):
        run = replay()
        run.equity = [STARTING_CASH] * len(run.bars)
        stats = summarize(run)
        self.assertIsNone(stats.sharpe)
        self.assertEqual(stats.max_drawdown, 0)

    def test_round_trip_costs(self):
        bar = read_history(SAMPLE)[0]
        broker = PaperBroker(costs=Costs(10, 20))
        broker.fill_open(bar, "BUY", "entry")
        broker.fill_open(bar, "SELL", "exit")
        buy, sell = broker.fills
        self.assertEqual(buy.price, bar.open * Decimal("1.002"))
        self.assertEqual(sell.price, bar.open * Decimal("0.998"))
        self.assertEqual(buy.fee, buy.price * buy.quantity / 1000)
        self.assertLessEqual(buy.price * buy.quantity + buy.fee, 15000)
        self.assertEqual(
            broker.cash,
            STARTING_CASH
            - (buy.price - sell.price) * buy.quantity
            - buy.fee
            - sell.fee,
        )

    def test_costs_reduce_sample_return(self):
        gross = summarize(replay())
        net = summarize(replay(costs=Costs(10, 5)))
        self.assertGreater(net.fees, 0)
        self.assertLess(net.total_return, gross.total_return)

    def test_invalid_costs(self):
        for amount in (-1, True, 0.1, 1001):
            with self.assertRaises(ValueError):
                Costs(amount, 0)
            with self.assertRaises(ValueError):
                Costs(0, amount)
