import json
import unittest
from unittest.mock import patch

from src.brokers.kite_http import KiteHTTP
from src.market_data.validation import DataUnavailable


@patch("src.brokers.kite_http.HTTPSConnection")
class TransportTests(unittest.TestCase):
    def setUp(self):
        self.client = KiteHTTP("mock", "session")

    def respond(self, connection, data):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps(
            {"status": "success", "data": data}
        ).encode()
        return response

    def test_quote(self, connection):
        stamp = "2025-01-06 12:00:00"
        self.respond(
            connection, {"NSE:M&M": {"timestamp": stamp, "last_trade_time": stamp}}
        )
        result = self.client.quote("NSE:M&M")
        self.assertEqual(result["NSE:M&M"]["timestamp"].hour, 12)
        connection.assert_called_once_with("api.kite.trade", timeout=5)
        self.assertEqual(
            connection.return_value.request.call_args.args,
            ("GET", "/quote?i=NSE%3AM%26M"),
        )
        connection.return_value.close.assert_called_once()

    def test_redirect_denied(self, connection):
        response = self.respond(connection, {})
        response.status = 302
        with self.assertRaises(DataUnavailable):
            self.client.quote("NSE:INFY")
        response.read.assert_not_called()
        connection.return_value.request.assert_called_once()

    def test_missing_timestamp(self, connection):
        self.respond(connection, {"NSE:INFY": {}})
        with self.assertRaises(DataUnavailable):
            self.client.quote("NSE:INFY")

    def test_form_submission(self, connection):
        self.respond(connection, {"order_id": "mock-id"})
        self.assertEqual(
            self.client.place_order(variety="regular", quantity=2), "mock-id"
        )
        call = connection.return_value.request.call_args
        self.assertEqual(call.args, ("POST", "/orders/regular"))
        self.assertEqual(call.kwargs["body"], "quantity=2")

    def test_timeout_redacted_no_retry(self, connection):
        connection.return_value.request.side_effect = TimeoutError("sensitive detail")
        with self.assertRaisesRegex(RuntimeError, "order book") as err:
            self.client.place_order(variety="regular", quantity=2)
        self.assertNotIn("sensitive", str(err.exception))
        connection.return_value.request.assert_called_once()

    def test_missing_order_id(self, connection):
        self.respond(connection, {})
        with self.assertRaisesRegex(RuntimeError, "order book"):
            self.client.place_order(variety="regular", quantity=2)
