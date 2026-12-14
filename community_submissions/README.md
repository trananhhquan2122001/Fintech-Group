# FINEX community submissions

## Gửi dữ liệu

1. Sao chép `template.csv` thành file mới trong thư mục `inbox/`, ví dụ `inbox/ACB_2011_bctc.csv`.
2. Mỗi hàng là một chỉ tiêu của một công ty, kỳ và phạm vi báo cáo.
3. Lưu file CSV dạng UTF-8. Cột `value` dùng dấu chấm cho phần thập phân, không dùng dấu phân cách hàng nghìn.
4. `value` là số đã quy đổi theo `normalized_unit`. `raw_value` và `raw_unit` phải ghi số và đơn vị như trong tài liệu nguồn. Ví dụ: nguồn ghi 1.016.447 triệu VND thì điền `raw_value=1016447`, `raw_unit=triệu VND`, `value=1016447000000`, `normalized_unit=VND`.
5. Chỉ nhập `0` nếu báo cáo nguồn ghi số 0. Không tự đổi ô trống hoặc dấu gạch ngang thành 0.
6. Chỉ tiêu không tính bằng tiền thì điền `currency=Không áp dụng`. Nếu nguồn là PDF, điền số trang vào `source_page`; nếu nguồn HTML không có số trang thì để trống.
7. Tạo Pull Request chỉ chứa CSV trong `community_submissions/inbox/`. Không tải PDF có bản quyền hoặc thông tin cá nhân lên repo; hãy cung cấp liên kết tới nguồn công khai.
8. Workflow sẽ tự kiểm tra cấu trúc. Kết quả đạt không đồng nghĩa số liệu đã được xác minh; người quản lý repo vẫn cần kiểm tra nguồn, kỳ, phạm vi và đơn vị.

## Trạng thái dữ liệu

- `inbox/`: dữ liệu cộng đồng gửi lên, crawler chưa sử dụng.
- `approved/`: chỉ chứa file đã được người quản lý kiểm tra và chấp nhận; crawler chỉ nạp dữ liệu ở đây.
- Không sửa trực tiếp hai file dữ liệu chính trong `data/` bằng Pull Request cộng đồng.
