# Bài thực hành trực tuyến — A05

Giải pháp sử dụng Python 3 (chỉ dùng thư viện chuẩn), tổ chức gọn thành 3 thư mục chuẩn:

```text
bai_lam/
├── output/                   # Đầu ra Bài 1
│   ├── clean.csv             # 20 đơn hợp lệ (order_id, customer_id, revenue_vnd)
│   ├── excluded.csv          # 30 dòng bị loại (row, order_id, reason)
│   └── summary.json          # valid_orders, revenue_vnd, revenue_by_customer
├── src/                      # Mã nguồn
│   ├── clean_orders.py       # Bài 1: lọc, khử trùng, quy đổi USD -> VND
│   ├── v1.py                 # Bài 2: tính thanh toán dựa trên subtotal và shipping
│   └── v2.py                 # Bài 3: tách cơ sở ưu đãi sang eligible
├── tests/                    # Kiểm thử tự động
│   ├── test_unit.py          # Phần 1: Unit tests (từng hàm, mốc biên, ca lỗi)
│   └── test_functional.py    # Phần 2: Functional tests (chạy CLI đầu cuối & đối chiếu)
├── BAO_CAO_A05.docx          # Báo cáo tổng hợp vấn đề, giải pháp và kết quả
└── README.md
```

## 1. Hướng dẫn chạy

Chạy từ thư mục `bai_lam/` (yêu cầu Python 3.10+):

```bash
# Bài 1: Sinh lại các tệp trong output/
python src/clean_orders.py ../de_bai/orders.csv output

# Bài 2 (v1): Đọc từ tệp JSON hoặc stdin
python src/v1.py ../de_bai/sample_v1.json
Get-Content ../de_bai/sample_v1.json -Raw | python src/v1.py

# Bài 3 (v2): Đọc từ tệp JSON hoặc stdin
python src/v2.py ../de_bai/sample_v2.json
Get-Content ../de_bai/sample_v2.json -Raw | python src/v2.py

# Kiểm thử tự động
python -m unittest tests/test_unit.py -v
python -m unittest tests/test_functional.py -v
python -m unittest discover -s tests -v
```

## 2. Kết quả chạy thực tế

### Bài 1 (`output/summary.json`)
```json
{
  "valid_orders": 20,
  "revenue_vnd": 9582500,
  "revenue_by_customer": {
    "C01": 1070000,
    "C02": 2290000,
    "C03": 1620000,
    "C04": 1130000,
    "C05": 710000,
    "C06": 970000,
    "C07": 1792500
  }
}
```

### Bài 2 (`python src/v1.py ../de_bai/sample_v1.json`)
```json
[
  {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
  {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
  {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 529999}
]
```

### Bài 3 (`python src/v2.py ../de_bai/sample_v2.json`)
```json
[
  {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
  {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
  {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 529999}
]
```

### Kiểm thử tự động
- `tests/test_unit.py`: 7/7 ca đạt (`OK`).
- `tests/test_functional.py`: 5/5 ca đạt (`OK`).
- Tổng hợp `discover -s tests`: 12/12 ca đạt (`OK`).

## 3. Phân tích Bài 1 và thay đổi sang v2

- **Sai sót trong `report.txt`:** Cộng thẳng cột `amount` của cả 50 dòng ra `24,470,150 VND`, gồm 22 đơn không ở trạng thái `COMPLETED` (`-13,950,000`), 5 dòng trùng lặp (`-1,550,025`), 1 đơn `EUR` không hỗ trợ (`-200`), 1 đơn số âm `-100` (`+100`), 1 đơn thiếu tiền (`O012` dòng 12) và 1 đơn `25 USD` chưa nhân tỷ giá `24,500` (`+612,475`). Doanh thu hợp lệ sau làm sạch là `9,582,500 VND` trên 20 đơn.
- **Khách hàng có doanh thu cao nhất:** `C02` (`2,290,000 VND`), tiếp theo là `C07` (`1,792,500 VND`) và `C03` (`1,620,000 VND`).
- **Lợi nhuận và phân bổ ngân sách:** Dữ liệu hiện có chưa đủ để xác định lợi nhuận vì thiếu giá vốn (COGS), chi phí vận chuyển/hoàn hàng, chiết khấu đã cấp và chi phí thu hút khách hàng. Không nên dồn toàn bộ ngân sách ưu đãi cho riêng `C02` vì khách hàng này vẫn có đơn hủy/hoàn tiền và cách phân bổ này tạo rủi ro tập trung. Cần bổ sung chi phí theo đơn/sản phẩm, thời gian đặt hàng (để tính tần suất, độ gần, vòng đời) và dữ liệu đo độ nhạy khuyến mãi.
- **Đối chiếu kết quả Bài 1:** Tổng dòng bảo toàn (`20 + 30 = 50`), tổng doanh thu khớp giữa `output/clean.csv` và `output/summary.json` (`9,582,500 VND`), đối chiếu cầu chênh lệch với `24,470,150 VND` và kiểm tra các dòng biên (`O012`, `O018`, `O024`, `O030 = 0 VND`, `O006 = 25 USD`).
- **Thay đổi từ `v1.py` sang `v2.py`:** Bổ sung trường `eligible` (số nguyên trong `[0, subtotal]`) và chuyển điều kiện giảm giá (`eligible > 500,000`), mức giảm `(eligible * 8) // 100` và trần `90,000` sang dùng `eligible`. Miễn phí giao hàng (`subtotal >= 1,050,000`) và tổng thanh toán vẫn giữ theo `subtotal` đầy đủ. Khi `eligible = subtotal`, `v2.py` cho kết quả đồng nhất với `v1.py`.

## 4. Giả định, giới hạn và cách dùng AI

- Các bản sao trùng `order_id` trong `orders.csv` có nội dung giống nhau và giữ dòng đầu tiên; dòng 30 (`O012`) vừa trùng vừa thiếu tiền nên được ghi lý do `DUPLICATE` theo thứ tự ưu tiên.
- Đầu vào JSON của `v1.py` và `v2.py` là một mảng đối tượng; `id` là chuỗi không rỗng; trường dư được bỏ qua; lỗi ở một đơn chỉ trả `{"id": ..., "error": "INVALID_INPUT"}` và không làm dừng các đơn còn lại.
- Công cụ AI được sử dụng để rà soát yêu cầu, phát hiện các điểm biên dữ liệu và xây dựng bộ kiểm thử; toàn bộ kết quả được chạy thực tế bằng Python và đối chiếu độc lập.
