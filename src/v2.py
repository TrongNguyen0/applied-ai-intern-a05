"""Bài 3 (A05) — Phiên bản v2: Tính ưu đãi theo eligible, freeship & tổng theo subtotal."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

MAX_AMOUNT = 1_000_000_000


def is_valid_int(val: Any, low: int = 0, high: int = MAX_AMOUNT) -> bool:
    """Chỉ chấp nhận số nguyên chuẩn trong [low, high], loại trừ bool, float, str, None."""
    return isinstance(val, int) and not isinstance(val, bool) and low <= val <= high


def solve_one(item: Any) -> dict[str, Any]:
    """Validate và tính thanh toán cho một đơn hàng v2 (thêm trường eligible)."""
    if not isinstance(item, dict):
        return {"id": None, "error": "INVALID_INPUT"}

    order_id = item.get("id")
    if not isinstance(order_id, str) or len(order_id) == 0:
        return {"id": order_id, "error": "INVALID_INPUT"}

    subtotal = item.get("subtotal")
    shipping = item.get("shipping")
    eligible = item.get("eligible")
    if not is_valid_int(subtotal) or not is_valid_int(shipping) or not is_valid_int(eligible, 0, subtotal):
        return {"id": order_id, "error": "INVALID_INPUT"}

    automatic_discount = min((eligible * 8) // 100, 90_000) if eligible > 500_000 else 0
    voucher_discount = 0
    final_shipping = 0 if subtotal >= 1_050_000 else shipping
    total = subtotal - automatic_discount - voucher_discount + final_shipping

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": final_shipping,
        "total": total,
    }


def solve_batch(rows: list[Any]) -> list[dict[str, Any]]:
    return [solve_one(item) for item in rows]


if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_text(encoding="utf-8-sig") if len(sys.argv) > 1 else sys.stdin.read().lstrip("\ufeff")
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError("Input JSON must be an array.")
    print(json.dumps(solve_batch(rows), ensure_ascii=False))
