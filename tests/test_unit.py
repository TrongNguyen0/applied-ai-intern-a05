"""Phần 1: Unit tests — kiểm thử từng hàm, từng nhánh rẽ, từng mốc biên và ca lỗi."""

from decimal import Decimal, ROUND_FLOOR
from pathlib import Path
import sys
import unittest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import clean_orders  # noqa: E402
import v1  # noqa: E402
import v2  # noqa: E402


class TestTask1Unit(unittest.TestCase):
    def test_parse_amount(self):
        self.assertEqual(clean_orders.parse_amount("0"), 0)
        self.assertEqual(clean_orders.parse_amount(" 250 "), 250)
        self.assertEqual(clean_orders.parse_amount("-100"), -100)
        for bad in ("", "   ", "10.5", "10.0", "abc", "1,000"):
            with self.subTest(raw=bad):
                self.assertIsNone(clean_orders.parse_amount(bad))

    def test_evaluate_row_reasons_and_priority(self):
        seen: set[str] = set()

        # Giữ đơn 0 VND và quy đổi USD
        c0, e0 = clean_orders.evaluate_row(
            {"order_id": "O0", "customer_id": "C1", "status": "COMPLETED", "amount": "0", "currency": "VND"},
            2,
            seen,
        )
        self.assertEqual(c0, {"order_id": "O0", "customer_id": "C1", "revenue_vnd": 0})
        self.assertIsNone(e0)

        c1, _ = clean_orders.evaluate_row(
            {"order_id": "O1", "customer_id": "C2", "status": "COMPLETED", "amount": "25", "currency": "USD"},
            3,
            seen,
        )
        self.assertEqual(c1, {"order_id": "O1", "customer_id": "C2", "revenue_vnd": 612_500})

        # Lần đầu O012 thiếu tiền -> MISSING_AMOUNT; lần 2 vẫn thiếu tiền -> DUPLICATE thắng
        _, e_miss = clean_orders.evaluate_row(
            {"order_id": "O012", "customer_id": "C6", "status": "COMPLETED", "amount": "", "currency": "VND"},
            12,
            seen,
        )
        self.assertEqual(e_miss, {"row": 12, "order_id": "O012", "reason": "MISSING_AMOUNT"})

        _, e_dup = clean_orders.evaluate_row(
            {"order_id": "O012", "customer_id": "C6", "status": "COMPLETED", "amount": "", "currency": "VND"},
            30,
            seen,
        )
        self.assertEqual(e_dup, {"row": 30, "order_id": "O012", "reason": "DUPLICATE"})

        # Thứ tự ưu tiên: STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY
        _, e_st = clean_orders.evaluate_row(
            {"order_id": "S1", "customer_id": "C1", "status": "CANCELLED", "amount": "", "currency": "EUR"},
            4,
            seen,
        )
        self.assertEqual(e_st["reason"], "STATUS")

        _, e_neg = clean_orders.evaluate_row(
            {"order_id": "N1", "customer_id": "C1", "status": "COMPLETED", "amount": "-100", "currency": "EUR"},
            5,
            seen,
        )
        self.assertEqual(e_neg["reason"], "NEGATIVE_AMOUNT")

        _, e_cur = clean_orders.evaluate_row(
            {"order_id": "E1", "customer_id": "C1", "status": "COMPLETED", "amount": "200", "currency": "EUR"},
            6,
            seen,
        )
        self.assertEqual(e_cur["reason"], "CURRENCY")


class TestV1Unit(unittest.TestCase):
    def test_boundaries_and_integer_floor_math(self):
        cases = [
            # subtotal, shipping -> automatic_discount, final_shipping, total
            (0, 0, 0, 0, 0),
            (499_999, 30_000, 0, 30_000, 529_999),
            (500_000, 30_000, 0, 30_000, 530_000),
            (500_001, 30_000, 40_000, 30_000, 490_001),
            (500_012, 30_000, 40_000, 30_000, 490_012),
            (500_013, 30_000, 40_001, 30_000, 490_012),
            (1_049_999, 30_000, 83_999, 30_000, 996_000),
            (1_050_000, 30_000, 84_000, 0, 966_000),        # freeship xét trước giảm
            (1_124_999, 30_000, 89_999, 0, 1_035_000),
            (1_125_000, 30_000, 90_000, 0, 1_035_000),      # chạm trần 90k
            (1_125_001, 30_000, 90_000, 0, 1_035_001),
            (1_000_000_000, 1_000_000_000, 90_000, 0, 999_910_000),
        ]
        for idx, (subtotal, shipping, exp_disc, exp_ship, exp_total) in enumerate(cases, 1):
            with self.subTest(subtotal=subtotal):
                out = v1.solve_one({"id": f"B{idx}", "subtotal": subtotal, "shipping": shipping})
                self.assertEqual(
                    out,
                    {
                        "id": f"B{idx}",
                        "automatic_discount": exp_disc,
                        "voucher_discount": 0,
                        "shipping": exp_ship,
                        "total": exp_total,
                    },
                )

    def test_discount_matches_decimal_around_thresholds(self):
        sweep = list(range(499_990, 500_030)) + list(range(1_124_990, 1_125_020))
        for val in sweep:
            out = v1.solve_one({"id": "D", "subtotal": val, "shipping": 0})
            exp = min(int((Decimal(val) * Decimal("0.08")).to_integral_value(rounding=ROUND_FLOOR)), 90_000) if val > 500_000 else 0
            self.assertEqual(out["automatic_discount"], exp)

    def test_invalid_types_ranges_and_fault_isolation(self):
        invalid_items = [
            {"id": "I1", "subtotal": True, "shipping": 0},
            {"id": "I2", "subtotal": False, "shipping": 0},
            {"id": "I3", "subtotal": 100_000, "shipping": True},
            {"id": "I4", "subtotal": "500000", "shipping": 0},
            {"id": "I5", "subtotal": 500_000, "shipping": "30000"},
            {"id": "I6", "subtotal": None, "shipping": 0},
            {"id": "I7", "subtotal": 500_000.0, "shipping": 0},
            {"id": "I8", "subtotal": 500_000, "shipping": 10.5},
            {"id": "I9", "subtotal": -1, "shipping": 0},
            {"id": "I10", "subtotal": 0, "shipping": -1},
            {"id": "I11", "subtotal": 1_000_000_001, "shipping": 0},
            {"id": "I12", "subtotal": 0, "shipping": 1_000_000_001},
            {"id": "I13", "subtotal": 100_000},
            {"id": "I14", "shipping": 10_000},
            {"id": "", "subtotal": 100_000, "shipping": 10_000},
        ]
        for item in invalid_items:
            with self.subTest(item=item):
                res = v1.solve_one(item)
                self.assertEqual(set(res.keys()), {"id", "error"})
                self.assertEqual(res, {"id": item["id"], "error": "INVALID_INPUT"})

        # Bỏ qua trường dư và không dừng batch khi có 1 đơn lỗi
        batch = [
            {"id": "OK1", "subtotal": 600_000, "shipping": 20_000, "extra": "ignored"},
            {"id": "BAD", "subtotal": True, "shipping": 20_000},
            {"id": "OK2", "subtotal": 1_050_000, "shipping": 30_000},
        ]
        self.assertEqual(
            v1.solve_batch(batch),
            [
                {"id": "OK1", "automatic_discount": 48_000, "voucher_discount": 0, "shipping": 20_000, "total": 572_000},
                {"id": "BAD", "error": "INVALID_INPUT"},
                {"id": "OK2", "automatic_discount": 84_000, "voucher_discount": 0, "shipping": 0, "total": 966_000},
            ],
        )


class TestV2Unit(unittest.TestCase):
    def test_eligible_rules_and_validation(self):
        self.assertEqual(
            v2.solve_one({"id": "E1", "subtotal": 1_200_000, "eligible": 500_000, "shipping": 30_000}),
            {"id": "E1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1_200_000},
        )
        self.assertEqual(
            v2.solve_one({"id": "E2", "subtotal": 1_200_000, "eligible": 500_001, "shipping": 30_000}),
            {"id": "E2", "automatic_discount": 40_000, "voucher_discount": 0, "shipping": 0, "total": 1_160_000},
        )
        self.assertEqual(
            v2.solve_one({"id": "E3", "subtotal": 1_000_000, "eligible": 600_000, "shipping": 30_000}),
            {"id": "E3", "automatic_discount": 48_000, "voucher_discount": 0, "shipping": 30_000, "total": 982_000},
        )
        self.assertEqual(
            v2.solve_one({"id": "E4", "subtotal": 2_000_000, "eligible": 1_125_000, "shipping": 40_000}),
            {"id": "E4", "automatic_discount": 90_000, "voucher_discount": 0, "shipping": 0, "total": 1_910_000},
        )

        invalid_eligible = [
            {"id": "V1", "subtotal": 600_000, "shipping": 30_000},
            {"id": "V2", "subtotal": 600_000, "shipping": 30_000, "eligible": -1},
            {"id": "V3", "subtotal": 600_000, "shipping": 30_000, "eligible": 600_001},
            {"id": "V4", "subtotal": 600_000, "shipping": 30_000, "eligible": True},
            {"id": "V5", "subtotal": 600_000, "shipping": 30_000, "eligible": 500_000.0},
            {"id": "V6", "subtotal": 600_000, "shipping": 30_000, "eligible": "500000"},
            {"id": "V7", "subtotal": 600_000, "shipping": 30_000, "eligible": None},
        ]
        for item in invalid_eligible:
            with self.subTest(item=item):
                self.assertEqual(v2.solve_one(item), {"id": item["id"], "error": "INVALID_INPUT"})

    def test_v1_v2_parity_when_eligible_equals_subtotal(self):
        vectors = [
            {"id": "P1", "subtotal": 0, "shipping": 0},
            {"id": "P2", "subtotal": 1, "shipping": 30_000},
            {"id": "P3", "subtotal": 500_000, "shipping": 30_000},
            {"id": "P4", "subtotal": 500_001, "shipping": 30_000},
            {"id": "P5", "subtotal": 1_049_999, "shipping": 30_000},
            {"id": "P6", "subtotal": 1_050_000, "shipping": 30_000},
            {"id": "P7", "subtotal": 1_125_000, "shipping": 30_000},
            {"id": "P8", "subtotal": 1_000_000_000, "shipping": 1_000_000_000},
            {"id": "P9", "subtotal": True, "shipping": 30_000},
            {"id": "P10", "subtotal": -1, "shipping": 30_000},
            {"id": "P11", "subtotal": 500_000.0, "shipping": 30_000},
            {"id": "P12", "subtotal": "500000", "shipping": 30_000},
            {"id": "P13", "subtotal": 500_000, "shipping": None},
        ]
        for row in vectors:
            with self.subTest(id=row["id"]):
                self.assertEqual(v2.solve_one({**row, "eligible": row["subtotal"]}), v1.solve_one(row))


if __name__ == "__main__":
    unittest.main()
