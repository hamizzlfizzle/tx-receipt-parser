'''Command line interface for the receipt parser.'''
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import ReceiptSummary, parse_receipts


def build_parser() -> argparse.ArgumentParser:
    '''Build the argument parser for the receipt command.'''
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Parse transaction receipts and report gas used and log counts.',
    )
    parser.add_argument('path', type=Path, help='JSON file containing receipts')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='print only receipts with a failed status',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='emit JSON instead of a table',
    )
    return parser


def format_table(receipts: list[ReceiptSummary]) -> str:
    '''Render receipts as a compact fixed-width table.'''
    if not receipts:
        return 'No receipts matched.'
    header = 'transaction'.ljust(66) + '  ' + 'status'.ljust(7) + '  ' + 'gas used'.rjust(10) + '  ' + 'logs'.rjust(4)
    lines = [header]
    for item in receipts:
        status = 'ok' if item.status else 'failed'
        lines.append(
            f'{item.transaction_hash:<66}  {status:<7}  {item.gas_used:>10}  {item.log_count:>4}'
        )
    total_gas = sum(item.gas_used for item in receipts)
    lines.extend(['', f'{len(receipts)} receipt(s), {total_gas} gas used'])
    return '\n'.join(lines)


def format_json(receipts: list[ReceiptSummary]) -> str:
    '''Render receipts as a JSON array.'''
    payload = [
        {
            'transaction_hash': item.transaction_hash,
            'status': item.status,
            'failed': item.failed,
            'gas_used': item.gas_used,
            'log_count': item.log_count,
        }
        for item in receipts
    ]
    return json.dumps(payload, indent=2)


def main(argv: list[str] | None = None) -> int:
    '''Run the receipt CLI and return a process exit code.'''
    args = build_parser().parse_args(argv)
    try:
        receipts = parse_receipts(args.path, failed_only=args.failed_only)
    except ValueError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2
    output = format_json(receipts) if args.json else format_table(receipts)
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
