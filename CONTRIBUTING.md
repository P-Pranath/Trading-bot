# Contributing

Use Python 3.10 or newer for the core. For the full checks, install uv and run from the repository root.

```sh
uv sync --locked --all-extras
uv run --no-sync ruff format .
uv run --no-sync ruff check .
uv run --no-sync coverage run -m unittest discover -v
uv run --no-sync coverage report
```

Keep network calls out of replay tests. Use a mock client and fixed exchange clock for broker tests. Never place real orders in tests. For strategy changes explain the signal timing, expected fills and any regression fixture changes. Include dataset sources and permission to redistribute new fixtures.

When changing optional dependencies, update the corresponding requirements file and pyproject.toml, then run `uv lock`. Review the lockfile diff and rerun the checks. Use [the security policy](SECURITY.md) for sensitive reports.
