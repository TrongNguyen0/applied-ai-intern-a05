"""Bài 1 (A05): Làm sạch orders.csv và xuất clean.csv, excluded.csv, summary.json."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

RATES = {"VND": 1, "USD": 24_500}
INT_RE = re.compile(r"^[+-]?\d+$")


def parse_amount(raw: str) -> int | None:
    """Chuyển chuỗi amount thành số nguyên chuẩn; trả None nếu rỗng hoặc không hợp lệ."""
    text = raw.strip()
    return int(text) if text and INT_RE.match(text) else None


def evaluate_row(
    row: dict[str, str],
    row_num: int,
    seen_ids: set[str],
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    """Lọc một dòng CSV theo đúng 5 bậc ưu tiên: DUPLICATE -> STATUS -> MISSING_AMOUNT -> NEGATIVE_AMOUNT -> CURRENCY."""
    order_id = (row.get("order_id") or "").strip()
    customer_id = (row.get("customer_id") or "").strip()
    status = (row.get("status") or "").strip()
    currency = (row.get("currency") or "").strip()

    if order_id in seen_ids:
        return None, {"row": row_num, "order_id": order_id, "reason": "DUPLICATE"}
    seen_ids.add(order_id)

    if status != "COMPLETED":
        return None, {"row": row_num, "order_id": order_id, "reason": "STATUS"}

    amount = parse_amount(row.get("amount") or "")
    if amount is None:
        return None, {"row": row_num, "order_id": order_id, "reason": "MISSING_AMOUNT"}

    if amount < 0:
        return None, {"row": row_num, "order_id": order_id, "reason": "NEGATIVE_AMOUNT"}

    rate = RATES.get(currency)
    if rate is None:
        return None, {"row": row_num, "order_id": order_id, "reason": "CURRENCY"}

    return {"order_id": order_id, "customer_id": customer_id, "revenue_vnd": amount * rate}, None


def process_orders(
    csv_path: str | Path,
) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    """Đọc orders.csv theo thứ tự dòng, tổng hợp doanh thu và kiểm tra bảo toàn dữ liệu."""
    seen_ids: set[str] = set()
    clean_rows: list[dict[str, object]] = []
    excluded_rows: list[dict[str, object]] = []
    by_customer: dict[str, int] = {}
    total_rows = 0

    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as f:
        for row_num, row in enumerate(csv.DictReader(f), start=2):
            total_rows += 1
            clean_row, excluded_row = evaluate_row(row, row_num, seen_ids)
            if clean_row is not None:
                clean_rows.append(clean_row)
                cid = str(clean_row["customer_id"])
                by_customer[cid] = by_customer.get(cid, 0) + int(clean_row["revenue_vnd"])
            elif excluded_row is not None:
                excluded_rows.append(excluded_row)

    total_revenue = sum(int(r["revenue_vnd"]) for r in clean_rows)
    if len(clean_rows) + len(excluded_rows) != total_rows:
        raise ValueError("Row conservation mismatch")
    if sum(by_customer.values()) != total_revenue:
        raise ValueError("Revenue conservation mismatch")

    summary = {
        "valid_orders": len(clean_rows),
        "revenue_vnd": total_revenue,
        "revenue_by_customer": dict(sorted(by_customer.items())),
    }
    return clean_rows, excluded_rows, summary


def run(csv_path: str | Path, out_dir: str | Path) -> dict[str, object]:
    """Chạy làm sạch và ghi clean.csv, excluded.csv, summary.json vào out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    clean_rows, excluded_rows, summary = process_orders(csv_path)

    with (out / "clean.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "revenue_vnd"])
        w.writeheader()
        w.writerows(clean_rows)

    with (out / "excluded.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["row", "order_id", "reason"])
        w.writeheader()
        w.writerows(excluded_rows)

    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary


if __name__ == "__main__":
    bai_lam_dir = Path(__file__).resolve().parent.parent
    default_csv = bai_lam_dir.parent / "de_bai" / "orders.csv"
    input_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else default_csv
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else bai_lam_dir / "output"
    print(json.dumps(run(input_csv, output_dir), indent=2, ensure_ascii=False))
