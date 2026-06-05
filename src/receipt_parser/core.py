'''Parse transaction receipts from JSON payloads.'''
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ReceiptSummary:
    '''Normalized view of one transaction receipt.'''

    transaction_hash: str
    status: bool
    gas_used: int
    log_count: int

    @property
    def failed(self) -> bool:
        '''Return True when the receipt status is unsuccessful.'''
        return not self.status


def _as_int(value: Any, field: str) -> int:
    '''Convert decimal or 0x-prefixed values to a non-negative integer.'''
    if isinstance(value, bool):
        raise ValueError(f'{field} must be a number, not a boolean')
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError(f'{field} must not be empty')
        try:
            parsed = int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ValueError(f'{field} is not a valid number: {value!r}') from exc
    else:
        raise ValueError(f'{field} must be an integer or numeric string')
    if parsed < 0:
        raise ValueError(f'{field} must be non-negative')
    return parsed


def _as_status(value: Any) -> bool:
    '''Normalize common receipt status representations.'''
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value in (0, 1):
            return value == 1
    elif isinstance(value, str):
        text = value.strip().lower()
        if text in {'1', '0x1', 'true', 'success'}:
            return True
        if text in {'0', '0x0', 'false', 'failed', 'failure'}:
            return False
    raise ValueError(f'status is not recognized: {value!r}')


def _read_json(path: Path) -> Any:
    try:
        text = path.read_text(encoding='utf-8')
    except OSError as exc:
        raise ValueError(f'cannot read {path}: {exc}') from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f'invalid JSON in {path}: {exc.msg}') from exc


def _receipts_from_payload(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        receipts = payload
    elif isinstance(payload, dict):
        candidate = payload.get('receipts', payload.get('result'))
        if isinstance(candidate, list):
            receipts = candidate
        elif candidate is None:
            receipts = [payload]
        else:
            raise ValueError('receipts/result must be an array')
    else:
        raise ValueError('top-level JSON must be an object or array')
    for index, receipt in enumerate(receipts):
        if not isinstance(receipt, dict):
            raise ValueError(f'receipt {index} must be an object')
    return receipts


def summarize_receipt(receipt: dict[str, Any], index: int = 0) -> ReceiptSummary:
    '''Convert a raw receipt mapping into a ReceiptSummary.'''
    tx_hash = receipt.get('transactionHash', receipt.get('hash', f'receipt-{index}'))
    if not isinstance(tx_hash, str) or not tx_hash.strip():
        raise ValueError(f'receipt {index} has an invalid transaction hash')
    status = _as_status(receipt.get('status', True))
    gas_used = _as_int(receipt.get('gasUsed', receipt.get('gas_used', 0)), 'gasUsed')
    logs = receipt.get('logs', [])
    if not isinstance(logs, list):
        raise ValueError(f'receipt {index} logs must be an array')
    return ReceiptSummary(
        transaction_hash=tx_hash.strip(),
        status=status,
        gas_used=gas_used,
        log_count=len(logs),
    )


def parse_receipts(path: str | Path, failed_only: bool = False) -> list[ReceiptSummary]:
    '''Load and normalize receipts from a JSON file.'''
    payload = _read_json(Path(path))
    raw_receipts = _receipts_from_payload(payload)
    summaries = [summarize_receipt(item, index) for index, item in enumerate(raw_receipts)]
    if failed_only:
        summaries = [item for item in summaries if item.failed]
    return summaries
