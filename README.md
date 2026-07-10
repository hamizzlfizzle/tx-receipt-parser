# tx-receipt-parser

Parse Ethereum-style transaction receipts from a JSON file and report gas used and log counts. The CLI accepts a receipt list, a `{"receipts": [...]}` object, or a single receipt, and can show only failed transactions.

## Quick start

```sh
git clone https://github.com/hamizzlfizzle/tx-receipt-parser.git
cd tx-receipt-parser
PYTHONPATH=src python -m receipt_parser.cli receipts.json --failed-only
```

Given `receipts.json`:

```json
{
  "receipts": [
    {"transactionHash": "0xabc", "status": "0x1", "gasUsed": "0x5208", "logs": []},
    {"transactionHash": "0xdef", "status": "0x0", "gasUsed": 21000, "logs": [{}, {}]}
  ]
}
```

The failed-only view prints:

```text
transaction                                                         status      gas used  logs
0xdef                                                               failed         21000     2

1 receipt(s), 21000 gas used
```

## How it works

The parser accepts `transactionHash` or `hash` as the transaction identifier. `gasUsed` and `gas_used` are both recognised, and values may be decimal integers or `0x`-prefixed hex strings. `status` accepts booleans, `0`/`1`, `0x0`/`0x1`, and the strings `true`, `false`, `success`, `failed`, and `failure`.

A receipt without a `status` field is treated as successful. The `logs` field must be an array; its length becomes the log count. A top-level `result` array is also accepted for RPC-style exports.

## Options

| Flag | Purpose |
| --- | --- |
| `--failed-only` | Show only receipts whose status is failed. |
| `--json` | Emit structured JSON instead of the table. |

Exit code `0` means parsing and printing succeeded, even when no receipts match. Exit code `2` means the file could not be read or validated.

## Output format

The table has one row per matching receipt. The final line reports the number of matching receipts and their combined gas used. With `--json`, each object contains `transaction_hash`, `status`, `failed`, `gas_used`, and `log_count`.

## Development and tests

```text
src/receipt_parser/core.py   parsing and validation
src/receipt_parser/cli.py    argument handling and rendering
examples/receipts.json       sample input
tests/                       unittest coverage
```

```sh
python -m unittest discover -s tests -v
python -m py_compile src/receipt_parser/*.py
```

## Limitations and license

The tool works offline and does not contact a node or validate hashes. It expects receipt-shaped JSON rather than raw RPC envelopes with nested `result` fields, except for a top-level `result` array. Distributed under the MIT license.
