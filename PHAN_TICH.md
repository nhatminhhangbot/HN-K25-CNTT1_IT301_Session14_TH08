# Phân tích và thiết kế: tồn kho Coolmate

## 1. Input / Output

| Chức năng          | Dữ liệu nhập (kiểu)                                 | Kết quả in ra khi hợp lệ                         | Thông báo trong các bẫy                                                                                                |
| ------------------ | --------------------------------------------------- | ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 1. Tra tồn theo mã | Mã SKU (`str`, chuẩn hóa in hoa sau `strip()`)      | `<SKU>: tồn <số lượng>`                          | Bẫy 2 (chưa nhập): `Lỗi: Không có mã <SKU>`; Bẫy 1 (tồn 0): vẫn in `<SKU>: tồn 0`                                      |
| 2. Nhập kho        | Dòng hàng `SKU xSỐ` (`str`)                         | `Đã nhập <qty> <SKU>. Tồn: <tồn_mới>`            | Bẫy 5 (sai định dạng / số lượng ngoài 1..10000): `Lỗi: Dòng hàng sai dạng: <dòng>`; Bẫy 2: tạo mã mới                  |
| 3. Xuất kho        | Dòng hàng `SKU xSỐ` (`str`)                         | `Đã xuất <qty> <SKU>. Tồn: <tồn_còn>`            | Bẫy 5: `Lỗi: Dòng hàng sai dạng: <dòng>`; Bẫy 2: `Lỗi: Không có mã <SKU>`; Bẫy 1: `Lỗi: Không đủ hàng <SKU> (còn <k>)` |
| 4. Chọn giải pháp  | Lựa chọn menu phụ `1` hoặc `2` (`str`)              | `Đang dùng giải pháp <1                          | 2>, giữ <m> mã.`                                                                                                       | Bẫy 3 & 5 (menu phụ sai): giữ nguyên sổ tồn, in `Lựa chọn không hợp lệ.` |
| 5. Đo so sánh      | Không nhập thêm (dùng `SIZES = (2000, 4000, 8000)`) | Bảng `n \| giải pháp 1 (ms) \| giải pháp 2 (ms)` | Không dừng vì lỗi; Bẫy 4 kiểm tra `workload(StockV2, 100000)` <= 3s                                                    |
| 6. Thoát           | `6` (`str`)                                         | `Sổ tồn có <m> mã. Tạm biệt!`                    | Bẫy 5 (menu chính sai): `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.`                                          |

## 2. Luồng chương trình

1. Khởi tạo `store = make_store(StockV1)` với 6 mã mẫu.
2. Vào vòng lặp `while True`:
   - Gọi `show_menu()`, đọc `choice = input("Chọn chức năng (1-6): ").strip()`.
   - Nhánh `1`: đọc SKU, chuẩn hóa `.upper()`, gọi `store.stock.qty(sku)`; bắt `ValueError` để in `Lỗi: <err>`.
   - Nhánh `2`: đọc dòng hàng, gọi `parse(line)` -> `(sku, qty)`, gọi `store.stock.add(sku, qty)`; bắt `ValueError` để in `Lỗi: <err>`.
   - Nhánh `3`: đọc dòng hàng, gọi `parse(line)` -> `(sku, qty)`, gọi `store.stock.take(sku, qty)`; bắt `ValueError` để in `Lỗi: <err>`.
   - Nhánh `4`: in menu phụ, đọc `sub`; nếu `1` -> `switch(store, StockV1)`, nếu `2` -> `switch(store, StockV2)`, ngược lại in `Lựa chọn không hợp lệ.`.
   - Nhánh `5`: in header bảng, gọi `benchmark(SIZES)` và in từng dòng làm tròn 1 chữ số thập phân.
   - Nhánh `6`: in `Sổ tồn có <size> mã. Tạm biệt!` và `break`.
   - Nhánh khác: in `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.`.

## 3. Số đo trên máy của bạn

| n    | giải pháp 1 (ms) | giải pháp 2 (ms) |
| ---- | ---------------- | ---------------- |
| 2000 | 261.7            | 26.5             |
| 4000 | 1014.0           | 59.8             |
| 8000 | 4022.5           | 103.6            |

## 4. Giải pháp 1

- **Ý tưởng**: Lưu toàn bộ tồn kho trong `self._rows` là danh sách các cặp `[sku, so_luong]`. Mọi thao tác `add`, `take`, `qty` đều duyệt tuyến tính từ đầu danh sách.

- **Hình dữ liệu sau `make_store()`**:

```text
[["AT-BASIC-M", 120], ["AT-BASIC-L", 80], ["QJ-SHORT-M", 45], ["TAT-COTTON", 300], ["AK-GIO-XL", 12], ["QL-JOG-L", 0]]
```

- **Số cặp bị duyệt mỗi thao tác**:
  - Trường hợp tốt nhất: 1 cặp.
  - Trung bình / xấu nhất: k/2 đến k cặp (với k là số mã hiện có; khi `add` mã mới luôn duyệt hết k cặp).

## 5. Giải pháp 2 (các ô của bảng băm)

- **Ý tưởng**: Tự cài đặt bảng băm chaining với `_capacity` khởi tạo bằng 8, mỗi ô `_buckets[i]` là một list chứa các cặp `[sku, so_luong]`. Không dùng `dict` hay `set`. Trước khi thêm mã mới, nếu `(_size + 1) / _capacity > 0.75` thì gọi `_resize()` gấp đôi `_capacity` và băm lại toàn bộ.

- **Hình dữ liệu sau `make_store()` (bảng 8 ô, ví dụ minh họa theo chỉ số băm)**:

```text
0: []
1: [["AT-BASIC-M", 120]]
2: [["TAT-COTTON", 300]]
3: []
4: [["AT-BASIC-L", 80], ["AK-GIO-XL", 12]]
5: [["QJ-SHORT-M", 45]]
6: []
7: [["QL-JOG-L", 0]]
```

- **Số cặp bị duyệt mỗi thao tác**:
  - Trung bình: O(1) (độ dài chuỗi trung bình <= 0.75 cặp/ô).
  - Xấu nhất (khi nhiều mã trùng bucket hoặc lúc `_resize()`): tối đa k cặp trong một lần dồn bảng.

## 6. So sánh 5 tiêu chí và lựa chọn

| Tiêu chí                       | StockV1 (list cặp)                 | StockV2 (bảng băm chaining)               |
| ------------------------------ | ---------------------------------- | ----------------------------------------- |
| Tốc độ tra/nhập/xuất           | Chậm, tăng bậc hai theo n          | Nhanh, gần O(1)                           |
| Bộ nhớ                         | Thấp, gọn                          | Cao hơn do mảng bucket trống (<= 0.75)    |
| Độ phức tạp cài đặt            | Rất đơn giản                       | Trung bình (hàm băm, resize, load factor) |
| Khả năng mở rộng (100.000 mã)  | Không đạt mục tiêu 3 giây          | Đạt tốt, ổn định                          |
| Tính an toàn khi đổi giải pháp | Giữ nguyên qua `pairs()` + `add()` | Giữ nguyên qua `pairs()` + `add()`        |

- **Lựa chọn cho bài toán**: Chọn **StockV2** vì đáp ứng tốt yêu cầu tra cứu/nhập/xuất tần suất cao và mở rộng tới 100.000 mã.
- **Nếu được dùng `dict` của Python**: Sẽ chọn `dict` cho sản phẩm thực tế vì được cài đặt bằng CPython, tối ưu cả bộ nhớ lẫn tốc độ, ít lỗi hơn tự cài đặt bảng băm chaining; chỉ giữ `StockV2` cho mục đích học tập/thiết kế thuật toán.
