"""Phần 2: Functional tests — kiểm thử đầu cuối (CLI) và đối chiếu đúng chức năng cả bài toán."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BAI_LAM_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = BAI_LAM_DIR / "src"
OUT_DIR = BAI_LAM_DIR / "output"
DE_BAI_DIR = BAI_LAM_DIR.parent / "de_bai"

SAMPLE_V1_DATA = [
    {"subtotal": 0, "shipping": 30000, "id": "S1"},
    {"subtotal": 1, "shipping": 30000, "id": "S2"},
    {"subtotal": 499999, "shipping": 30000, "id": "S3"},
]
SAMPLE_V2_DATA = [
    {"subtotal": 0, "shipping": 30000, "eligible": 0, "id": "S1"},
    {"subtotal": 1, "shipping": 30000, "eligible": 1, "id": "S2"},
    {"subtotal": 499999, "shipping": 30000, "eligible": 499999, "id": "S3"},
]


class TestTask1Functional(unittest.TestCase):
    def test_committed_outputs_reconciliation_and_traps(self):
        with (OUT_DIR / "clean.csv").open(encoding="utf-8", newline="") as f:
            clean_reader = csv.DictReader(f)
            self.assertEqual(clean_reader.fieldnames, ["order_id", "customer_id", "revenue_vnd"])
            clean_rows = list(clean_reader)

        with (OUT_DIR / "excluded.csv").open(encoding="utf-8", newline="") as f:
            excl_reader = csv.DictReader(f)
            self.assertEqual(excl_reader.fieldnames, ["row", "order_id", "reason"])
            excl_rows = list(excl_reader)

        summary = json.loads((OUT_DIR / "summary.json").read_text(encoding="utf-8"))

        # Bảo toàn tổng số dòng và tổng doanh thu 3 chiều
        self.assertEqual(len(clean_rows), 20)
        self.assertEqual(len(excl_rows), 30)
        self.assertEqual(len(clean_rows) + len(excl_rows), 50)
        self.assertEqual(summary["valid_orders"], 20)
        self.assertEqual(summary["revenue_vnd"], 9_582_500)
        self.assertEqual(sum(int(r["revenue_vnd"]) for r in clean_rows), 9_582_500)
        self.assertEqual(sum(summary["revenue_by_customer"].values()), 9_582_500)
        self.assertEqual(max(summary["revenue_by_customer"].items(), key=lambda kv: kv[1]), ("C02", 2_290_000))

        # Kiểm tra các dòng bẫy trong đề
        excl_map = {int(r["row"]): (r["order_id"], r["reason"]) for r in excl_rows}
        self.assertEqual(excl_map[12], ("O012", "MISSING_AMOUNT"))
        self.assertEqual(excl_map[21], ("O018", "NEGATIVE_AMOUNT"))
        self.assertEqual(excl_map[23], ("O024", "CURRENCY"))
        self.assertEqual(excl_map[30], ("O012", "DUPLICATE"))
        self.assertEqual(excl_map[33], ("O030", "DUPLICATE"))
        self.assertEqual(excl_map[50], ("O006", "DUPLICATE"))

        clean_map = {r["order_id"]: int(r["revenue_vnd"]) for r in clean_rows}
        self.assertEqual(clean_map["O030"], 0)
        self.assertEqual(clean_map["O006"], 612_500)

    def test_clean_orders_cli_matches_committed_outputs(self):
        orders_csv = DE_BAI_DIR / "orders.csv"
        if not orders_csv.exists():
            self.skipTest("de_bai/orders.csv not present outside submission folder")

        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                [sys.executable, str(SRC_DIR / "clean_orders.py"), str(orders_csv), tmp],
                check=True,
                capture_output=True,
                text=True,
            )
            for name in ("clean.csv", "excluded.csv", "summary.json"):
                self.assertEqual(
                    (OUT_DIR / name).read_text(encoding="utf-8"),
                    (Path(tmp) / name).read_text(encoding="utf-8"),
                )


class TestV1AndV2Functional(unittest.TestCase):
    def test_v1_cli_file_and_stdin(self):
        expected = [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 529999},
        ]
        sample_path = DE_BAI_DIR / "sample_v1.json"
        sample_text = sample_path.read_text(encoding="utf-8") if sample_path.exists() else json.dumps(SAMPLE_V1_DATA)

        with tempfile.TemporaryDirectory() as tmp:
            input_file = Path(tmp) / "in_v1.json"
            input_file.write_text(sample_text, encoding="utf-8")
            p_file = subprocess.run(
                [sys.executable, str(SRC_DIR / "v1.py"), str(input_file)],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            p_stdin = subprocess.run(
                [sys.executable, str(SRC_DIR / "v1.py")],
                cwd=tmp,
                input=sample_text,
                capture_output=True,
                text=True,
                check=True,
            )
        self.assertEqual(json.loads(p_file.stdout), expected)
        self.assertEqual(json.loads(p_stdin.stdout), expected)

    def test_v2_cli_file_stdin_and_mixed_batch(self):
        expected_sample = [
            {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
            {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
            {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 529999},
        ]
        sample_path = DE_BAI_DIR / "sample_v2.json"
        sample_text = sample_path.read_text(encoding="utf-8") if sample_path.exists() else json.dumps(SAMPLE_V2_DATA)

        with tempfile.TemporaryDirectory() as tmp:
            input_file = Path(tmp) / "in_v2.json"
            input_file.write_text(sample_text, encoding="utf-8")
            p_file = subprocess.run(
                [sys.executable, str(SRC_DIR / "v2.py"), str(input_file)],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            p_stdin = subprocess.run(
                [sys.executable, str(SRC_DIR / "v2.py")],
                cwd=tmp,
                input=sample_text,
                capture_output=True,
                text=True,
                check=True,
            )
        self.assertEqual(json.loads(p_file.stdout), expected_sample)
        self.assertEqual(json.loads(p_stdin.stdout), expected_sample)

        # Kiểm tra lô hỗn hợp v2 qua CLI
        mixed = [
            {"id": "M1", "subtotal": 1_200_000, "eligible": 500_000, "shipping": 30_000},
            {"id": "M2", "subtotal": 1_200_000, "eligible": 500_001, "shipping": 30_000},
            {"id": "M3", "subtotal": 600_000, "eligible": 600_001, "shipping": 30_000},
        ]
        p_mixed = subprocess.run(
            [sys.executable, str(SRC_DIR / "v2.py")],
            input=json.dumps(mixed),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(
            json.loads(p_mixed.stdout),
            [
                {"id": "M1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 0, "total": 1_200_000},
                {"id": "M2", "automatic_discount": 40_000, "voucher_discount": 0, "shipping": 0, "total": 1_160_000},
                {"id": "M3", "error": "INVALID_INPUT"},
            ],
        )

    def test_cli_parity_v1_vs_v2_when_eligible_equals_subtotal(self):
        batch_v1 = [
            {"id": "C1", "subtotal": 0, "shipping": 30_000},
            {"id": "C2", "subtotal": 500_000, "shipping": 30_000},
            {"id": "C3", "subtotal": 500_001, "shipping": 30_000},
            {"id": "C4", "subtotal": 1_050_000, "shipping": 30_000},
            {"id": "C5", "subtotal": 1_125_001, "shipping": 30_000},
            {"id": "C6", "subtotal": True, "shipping": 30_000},
            {"id": "C7", "subtotal": 500_000, "shipping": "30000"},
        ]
        batch_v2 = [{**r, "eligible": r["subtotal"]} for r in batch_v1]
        p1 = subprocess.run([sys.executable, str(SRC_DIR / "v1.py")], input=json.dumps(batch_v1), capture_output=True, text=True, check=True)
        p2 = subprocess.run([sys.executable, str(SRC_DIR / "v2.py")], input=json.dumps(batch_v2), capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(p1.stdout), json.loads(p2.stdout))


if __name__ == "__main__":
    unittest.main()
