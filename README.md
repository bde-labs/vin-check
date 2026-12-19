A saved VIN is easy to mistype, and position 9 is the check character.

[![Checks](https://github.com/bde-labs/vin-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/vin-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/vin-check vin-check samples/clean.txt
pipx install git+https://github.com/bde-labs/vin-check
python3 -B -m vin_check samples/clean.txt
```

The clean sample prints:

```text
vin 1G4AH59H45G118341
```

## What it checks

The allowlist is `0123456789ABCDEFGHJKLMNPRSTUVWXYZ`. The position weights are 8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, and 2. The tool calculates the integer remainder modulo 11; remainder 10 is X.

## Scope and non-goals

The tool does not look up a manufacturer, decode a model year, check position 7, or use the regulation's decimal column.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` from this directory; it needs no network and no extra packages.
