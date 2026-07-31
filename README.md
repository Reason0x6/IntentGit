# IntentGit PoC

IntentGit is an experimental, deterministic layer over Git that records **why a change exists** and checks machine-readable constraints incrementally.

This repository is a runnable proof of concept for the accompanying technical white paper. It does not replace Git. It adds an `intent` command and stores versioned specifications under `.intent/intents/`.

## What works

- A small, documented Intent Description Language (IDL)
- Deterministic `requires`, `forbids`, and `evidence` predicates
- SHA-256 fingerprints over rules and every declared dependency
- SQLite result caching, so unchanged checks perform no predicate work
- Ownership queries with `intent why path`
- Check history with `intent log`
- `intent commit`, which blocks a Git commit when checks fail
- A Linux installer, tests, CI workflow, example repository, and white paper

## Install on Linux

Requires Git and Python 3.10 or newer.

```bash
git clone https://github.com/your-name/intentgit.git
cd intentgit
./install.sh
intent --version
```

For development:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e . pytest
pytest -q
```

## Quick start

```bash
cd your-existing-git-repository
intent init
intent start PAY-142 --summary "Prevent duplicate payment creation"
```

Edit `.intent/intents/PAY-142.intent`:

```text
intent PAY-142 {
  summary "Prevent duplicate payment creation by requiring idempotency";
  owns ["src/payments.py"];
  requires file_exists("src/payments.py");
  requires contains("src/payments.py", "idempotency_key");
  forbids contains("src/payments.py", "TODO");
  evidence test("tests/test_payments.py");
}
```

Run it twice:

```console
$ intent check
Intent check PASS: 1 intent(s), 4 evaluated, 0 cache hit(s)

$ intent check
Intent check PASS: 1 intent(s), 0 evaluated, 4 cache hit(s)
```

Other commands:

```bash
intent status
intent show PAY-142
intent why src/payments.py
intent log
intent commit PAY-142 -m "Add payment idempotency"
```

## Why incremental checking is correct in this PoC

Each predicate implementation declares the complete repository inputs it reads. Its cache key contains:

1. the checker-engine version;
2. intent ID and polarity;
3. predicate name and arguments;
4. a SHA-256 hash for every declared input.

A cached result is reused only when all four components are identical. Therefore, for the built-in predicates, a cache hit is observationally equivalent to reevaluating that predicate against the current declared inputs.

This guarantee depends on **dependency completeness**. A provider that reads undeclared state would make caching unsound. The contributor contract and provider design therefore treat dependency declaration as part of predicate semantics, not optional optimisation metadata.

## Correctness boundaries

The PoC guarantees deterministic evaluation of its explicit predicates. It does **not** prove that:

- an intent accurately captures stakeholder needs;
- a text search establishes a semantic property;
- ownership lists are complete;
- all relevant constraints have been declared;
- user-written future providers are sound.

IntentGit reports what it can establish and should remain conservative when a property cannot be established.

## Repository layout

```text
.intent/
  config.toml
  intents/*.intent
  cache/checks.sqlite3   # ignored
src/intentgit/           # CLI, parser, engine, cache
examples/payment-demo/   # runnable example
docs/                    # grammar and white paper
tests/                   # parser and incremental-cache tests
```

## Demo

```bash
make install
make demo
```

## White paper

See [`docs/IntentGit_Technical_White_Paper.pdf`](docs/IntentGit_Technical_White_Paper.pdf) and the editable DOCX version in the same directory.

## Project status

Research prototype. The next useful milestone is a language-provider protocol that maps changed Git paths to stable symbols and typed API checks while preserving dependency-complete invalidation.

## Licence

Apache License 2.0.
