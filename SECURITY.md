# Security

Report a vulnerability privately using the repository's Security tab if private reporting is available. Otherwise contact the maintainer through their GitHub profile to arrange a private channel. Keep credentials, brokerage statements and raw logs out of public issues.

If a credential leaks, revoke it with the provider immediately, review usage and replace dependent sessions. Deleting a file does not remove earlier commits. See [GitHub's remediation guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).

## Operating boundaries

- Run the dashboard from the repository root so Streamlit loads the loopback-only configuration. Keep private histories outside the repository. Every CSV in the examples directory is available to dashboard visitors.
- The replay and dashboard need no credentials. Supply Kite credentials only to the process using the adapter. Do not store them in source files or notebooks.
- The Python adapter can place a real order. Each call requires explicit confirmation and a fresh matching quote. The INR 10,000 limit applies per order at the limit price. It does not bound cumulative exposure. The adapter does not reconcile balances, positions or open orders.
- After an ambiguous broker response, verify the order book independently before doing anything else. An outage blocks new submissions and cannot withdraw existing orders.

CI checks the current tree and incoming commits with Gitleaks. It audits the locked Python environment on Linux with pip-audit. These checks cannot establish that a credential has been revoked or that all vulnerabilities have been found.
