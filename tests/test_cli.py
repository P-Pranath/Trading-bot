import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from src.__main__ import main


class CommandTests(unittest.TestCase):
    def test_net_metrics(self):
        output = io.StringIO()
        with patch("sys.argv", ["src", "--fee-bps", "10"]), redirect_stdout(output):
            main()
        self.assertIn("Max drawdown", output.getvalue())
        self.assertNotIn("Fees 0.00", output.getvalue())

    def test_reject_bad_options_and_missing_history(self):
        for args, status in [
            (["--fee-bps", "-1"], 2),
            (["--csv", "missing.csv"], 1),
            (["--quote", "INFY", "--csv", "file.csv"], 2),
        ]:
            with (
                patch("sys.argv", ["src", *args]),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as err,
            ):
                main()
            self.assertEqual(err.exception.code, status)

    def test_quote_command_only_reads(self):
        with (
            patch("src.brokers.zerodha.connect") as connect,
            patch("sys.argv", ["src", "--quote", "INFY"]),
            redirect_stdout(io.StringIO()),
        ):
            main()
        connect.return_value.quote.assert_called_once_with("INFY")
        connect.return_value.submit_limit.assert_not_called()
