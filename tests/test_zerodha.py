import os
import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.brokers.zerodha import ZerodhaBroker, connect
from src.market_data.quotes import IST
from src.market_data.validation import DataUnavailable

NOW = datetime(2025, 1, 6, 12, tzinfo=IST)
RECENT = NOW.replace(tzinfo=None) - timedelta(seconds=1)
QUOTE = dict(last_price=42.5, last_trade_time=RECENT, timestamp=RECENT)


@patch("src.market_data.quotes.exchange_now", return_value=NOW)
class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.client.quote.return_value = {"NSE:INFY": QUOTE}
        self.broker = ZerodhaBroker(self.client)

    def submit(self):
        return self.broker.submit_limit("INFY", "BUY", 2, confirm_live=True)

    def test_missing_credentials_stop_before_sdk_import(self, clock):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(DataUnavailable):
            connect()

    def test_default_denies_order_and_quote_is_read_only(self, clock):
        with self.assertRaises(PermissionError):
            self.broker.submit_limit("INFY", "BUY", 1)
        self.client.quote.assert_not_called()
        self.assertEqual(self.broker.quote("INFY"), 42.5)
        self.client.place_order.assert_not_called()

    def test_confirmation_and_quantity(self, clock):
        for flag in (False, "true", 1):
            with self.assertRaises(PermissionError):
                self.broker.submit_limit("INFY", "BUY", 1, confirm_live=flag)
        for qty in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                self.broker.submit_limit("INFY", "BUY", qty, confirm_live=True)
        self.client.quote.assert_not_called()
        self.client.place_order.assert_not_called()

    def test_invalid_quotes_block_every_order(self, clock):
        old = NOW - timedelta(seconds=11)
        future = NOW + timedelta(seconds=1)
        for response in [
            None,
            {},
            {"NSE:OTHER": QUOTE},
            {"NSE:INFY": {}},
            *[
                {"NSE:INFY": dict(QUOTE, **change)}
                for change in [
                    dict(timestamp=None),
                    dict(timestamp=old),
                    dict(timestamp=future),
                    dict(last_trade_time=old),
                    dict(last_trade_time=None),
                    dict(last_trade_time=NOW),
                    *[
                        dict(last_price=p)
                        for p in (
                            0,
                            -1,
                            None,
                            True,
                            "42.5",
                            float("inf"),
                            float("nan"),
                            "NaN",
                            "inf",
                            "bad",
                        )
                    ],
                ]
            ],
        ]:
            with self.subTest(response=response):
                self.client.quote.return_value = response
                with self.assertRaises(DataUnavailable):
                    self.submit()
        self.client.place_order.assert_not_called()

    def test_limit_cap_applies_on_both_sides(self, clock):
        for side in ("BUY", "SELL"):
            with self.assertRaises(ValueError):
                self.broker.submit_limit("INFY", side, 236, confirm_live=True)
        self.client.place_order.assert_not_called()

    def test_exact_limit_allowed(self, clock):
        self.client.quote.return_value = {"NSE:INFY": dict(QUOTE, last_price=5000)}
        self.client.place_order.return_value = "mock-order"
        self.assertEqual(self.submit(), "mock-order")
        self.client.place_order.assert_called_once()

    def test_invalid_symbol_blocks_request(self, clock):
        with self.assertRaises(DataUnavailable):
            self.broker.quote("NSE:INFY")
        self.client.quote.assert_not_called()

    def test_outage_after_success_never_reuses_price(self, clock):
        self.broker.quote("INFY")
        self.client.quote.side_effect = TimeoutError()
        with self.assertRaises(DataUnavailable):
            self.submit()
        self.client.place_order.assert_not_called()

    def test_fresh_quote_used_once_even_if_submission_times_out(self, clock):
        self.client.place_order.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.submit()
        self.client.quote.assert_called_once_with("NSE:INFY")
        self.client.place_order.assert_called_once_with(
            variety="regular",
            exchange="NSE",
            tradingsymbol="INFY",
            transaction_type="BUY",
            quantity=2,
            product="CNC",
            order_type="LIMIT",
            price=42.5,
            validity="DAY",
        )
