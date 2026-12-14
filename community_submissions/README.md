# FINEX Community Financial Data Contributions

## Purpose and review standard

Submit facts transcribed from public financial statements. Do not submit forecasts, valuation outputs, or investment opinions. Preserve the original label, value, unit, reporting period, scope, accounting standard, and source evidence for every row.

The contribution rules take inspiration from Graham and Dodd's emphasis on evidence and conservative analysis, and Penman's analysis of profitability, cash flows, and reporting periods. They do not reproduce text from either book. FINEX keeps source facts separate from calculations and valuations.

A passing automated check confirms file structure and internal consistency only. It does not prove that a reported figure is accurate. A maintainer must check the source document before approving a contribution.

## How to submit

1. Copy `template.csv` to a new CSV directly inside `inbox/`, for example `inbox/ACB_2011_annual.csv`.
2. Use one row for one reported metric, company, period, and reporting scope. Do not combine consolidated and separate statements.
3. Save the file as UTF-8 CSV. Keep the template's English column names unchanged.
4. Enter decimal numbers with a period and no thousands separator. For example, enter `1016447`, not `1.016.447`.
5. Preserve the source amount in `raw_value` and `raw_unit`. Enter the exactly converted amount in `value` and `normalized_unit`.
   - Example: the source reports `1.016.447 million VND`.
   - `raw_value=1016447`
   - `raw_unit=triệu VND`
   - `value=1016447000000`
   - `normalized_unit=VND`
   - `currency=VND`
6. Enter zero only when the source explicitly reports zero. A blank, dash, unavailable figure, or not-applicable mark is not zero.
7. Set `period_basis` according to the actual source:
   - `point_in_time`: balance-sheet amount at a date.
   - `quarter`: income or cash-flow amount for one quarter only.
   - `year_to_date`: cumulative interim income or cash-flow amount.
   - `full_year`: annual income or cash-flow amount.
8. Enter the source's actual `period_start` and `report_date`. Do not calculate quarterly values by subtraction or annualize figures in the submission.
9. Set `report_scope` to `consolidated`, `separate`, or `not_stated`. Use `not_stated` only when the source does not identify the scope.
10. Copy the source's stated `audit_status` (`audited`, `reviewed`, `unaudited`, or `not_stated`) and `restatement_status` (`original`, `restated`, or `not_stated`). Do not infer either status.
11. Provide a public HTTPS `source_url`, `source_document`, and `source_table` or section. Set `source_type` to `pdf` or `html`. PDFs require the printed page number in `source_page`; leave `source_page` blank for HTML and identify its table or section instead.
12. Submit a Pull Request that adds CSV files only under `community_submissions/inbox/`. Do not upload copyrighted PDFs, personal information, credentials, or edits to the canonical files in `data/`.

## Field definitions

- `symbol`, `company_name`, `sector`: ticker, company name, and sector.
- `report_type`, `period_type`, `year`, `period_start`, `report_date`, `period_basis`: statement type and exact reporting period.
- `metric_vn`: clear Vietnamese name for the metric.
- `raw_metric_label`: exact label used in the source statement.
- `raw_value`, `raw_unit`: source amount and source unit, without thousands separators.
- `raw_display_value`: optional transcription of how the number appears in the source.
- `value`, `normalized_unit`: converted amount and its normalized unit.
- `currency`: currency code such as `VND` or `USD`; use `Không áp dụng` for shares, percentages, and ratios. Per-share values such as `VND/cp` use `VND`.
- `report_scope`: consolidation scope stated in the filing.
- `accounting_standard`: stated accounting standard, such as `VAS` or `IFRS`; use `not_stated` if the source does not say.
- `source_name`, `source_url`, `source_type`, `source_document`, `source_table`, `source_page`, `filing_date`: information needed to trace the evidence. Use `not_stated` for an undisclosed filing date.
- `audit_status`, `restatement_status`: status stated in the source, not a FINEX verification result.
- `contributor_note`: optional note about the source or its units. Do not include personal or sensitive information.

## Review and data status

- `inbox/`: submitted and unapproved; the crawler does not read this folder.
- `approved/`: contains only files a maintainer has reviewed and accepted; the crawler revalidates these files before loading them.
- The validation workflow checks required columns, dates, ticker membership, duplicate or conflicting rows, supported unit conversions, and file limits. It does not fetch source links or verify facts.
- Community submissions remain labeled as community-sourced. Passing CI does not make a submission an independent confirming source.
- Keep conflicting observations visible for review. Do not silently overwrite an existing value.
- Community Pull Requests must not change the canonical CSV or Parquet files in `data/`.

## Supported normalized units

The validator currently supports `VND`, `USD`, `VND/cp`, `cổ phiếu`, `%`, `lần`, and `khác`. It checks known scale conversions exactly. It does not convert foreign currencies. Unknown units require manual review before approval.

---

# Đóng góp dữ liệu tài chính cho FINEX

## Mục đích và nguyên tắc duyệt

Chỉ gửi số liệu được chép từ báo cáo tài chính công khai. Không gửi dự báo, kết quả định giá hoặc ý kiến đầu tư. Mỗi dòng cần giữ nhãn, giá trị, đơn vị, kỳ báo cáo, phạm vi, chuẩn kế toán và bằng chứng nguồn.

Quy tắc đóng góp lấy cảm hứng từ tinh thần phân tích thận trọng, dựa trên bằng chứng của Graham và Dodd, cùng cách Penman phân tích khả năng sinh lời, dòng tiền và kỳ báo cáo. FINEX giữ riêng số liệu nguồn với các phép tính và kết quả định giá, không sao chép nội dung sách.

Workflow đạt yêu cầu chỉ xác nhận cấu trúc file và tính nhất quán nội bộ. Kết quả đó không chứng minh số liệu chính xác. Người quản lý phải kiểm tra tài liệu nguồn trước khi duyệt.

## Cách gửi dữ liệu

1. Sao chép `template.csv` thành file CSV mới ngay trong `inbox/`, ví dụ `inbox/ACB_2011_annual.csv`.
2. Mỗi hàng là một chỉ tiêu của một doanh nghiệp, kỳ và phạm vi báo cáo. Không gộp báo cáo hợp nhất với báo cáo riêng lẻ.
3. Lưu CSV dạng UTF-8. Giữ nguyên tên cột tiếng Anh trong mẫu.
4. Viết số thập phân bằng dấu chấm và không dùng dấu phân cách hàng nghìn. Ví dụ ghi `1016447`, không ghi `1.016.447`.
5. Giữ số và đơn vị nguồn trong `raw_value`, `raw_unit`; nhập số đã quy đổi chính xác trong `value`, `normalized_unit`.
   - Ví dụ: nguồn ghi `1.016.447 triệu VND`.
   - `raw_value=1016447`
   - `raw_unit=triệu VND`
   - `value=1016447000000`
   - `normalized_unit=VND`
   - `currency=VND`
6. Chỉ nhập 0 khi nguồn ghi rõ số 0. Ô trống, dấu gạch, số liệu không có hoặc “không áp dụng” không phải là 0.
7. Chọn `period_basis` đúng với báo cáo nguồn:
   - `point_in_time`: số dư bảng cân đối tại một ngày.
   - `quarter`: số liệu kết quả kinh doanh hoặc lưu chuyển tiền tệ của riêng một quý.
   - `year_to_date`: số liệu lũy kế trong báo cáo giữa niên độ.
   - `full_year`: số liệu của cả năm.
8. Ghi đúng `period_start` và `report_date` trong tài liệu. Không tự lấy số lũy kế trừ kỳ trước để tạo số quý, không tự thường niên hóa.
9. `report_scope` nhận `consolidated`, `separate` hoặc `not_stated`. Chỉ chọn `not_stated` khi nguồn không cho biết phạm vi.
10. Ghi tình trạng kiểm toán theo nguồn vào `audit_status` (`audited`, `reviewed`, `unaudited`, hoặc `not_stated`) và tình trạng điều chỉnh vào `restatement_status` (`original`, `restated`, hoặc `not_stated`). Không tự suy luận.
11. Cung cấp `source_url` HTTPS công khai, `source_document` và `source_table` hoặc tên mục. Chọn `source_type` là `pdf` hoặc `html`. PDF bắt buộc có số trang in trong `source_page`; nguồn HTML để trống `source_page` và ghi bảng/mục tương ứng.
12. Pull Request chỉ thêm CSV trong `community_submissions/inbox/`. Không tải PDF có bản quyền, thông tin cá nhân, mật khẩu/khóa truy cập hoặc sửa các file dữ liệu chuẩn trong `data/`.

## Giải thích các cột

- `symbol`, `company_name`, `sector`: mã chứng khoán, tên doanh nghiệp và ngành.
- `report_type`, `period_type`, `year`, `period_start`, `report_date`, `period_basis`: loại báo cáo và kỳ chính xác.
- `metric_vn`: tên chỉ tiêu tiếng Việt rõ ràng.
- `raw_metric_label`: nhãn nguyên văn trong báo cáo nguồn.
- `raw_value`, `raw_unit`: số liệu và đơn vị nguồn, không có dấu phân cách hàng nghìn.
- `raw_display_value`: tùy chọn, ghi lại cách con số xuất hiện trong tài liệu.
- `value`, `normalized_unit`: số sau khi quy đổi và đơn vị chuẩn.
- `currency`: mã tiền tệ như `VND`, `USD`; dùng `Không áp dụng` cho số cổ phiếu, phần trăm và tỷ lệ. Giá trị trên mỗi cổ phiếu như `VND/cp` dùng `VND`.
- `report_scope`: phạm vi hợp nhất/riêng lẻ được nêu trong báo cáo.
- `accounting_standard`: chuẩn kế toán được nêu, ví dụ `VAS`, `IFRS`; dùng `not_stated` nếu nguồn không đề cập.
- `source_name`, `source_url`, `source_type`, `source_document`, `source_table`, `source_page`, `filing_date`: thông tin giúp người khác truy lại tài liệu. Ngày công bố không được nêu thì ghi `not_stated`.
- `audit_status`, `restatement_status`: trạng thái trong tài liệu, không phải kết quả xác minh của FINEX.
- `contributor_note`: ghi chú nguồn hoặc đơn vị nếu cần; không ghi dữ liệu cá nhân/nhạy cảm.

## Trạng thái tiếp nhận và duyệt

- `inbox/`: dữ liệu mới gửi, chưa duyệt; crawler không đọc thư mục này.
- `approved/`: chỉ chứa file người quản lý đã kiểm tra và chấp nhận; crawler vẫn kiểm tra lại trước khi nạp.
- Workflow kiểm tra cột bắt buộc, ngày, danh mục mã, dòng trùng/xung đột, phép quy đổi đơn vị được hỗ trợ và giới hạn file. Workflow không mở liên kết nguồn để xác minh sự thật.
- Dữ liệu cộng đồng tiếp tục mang nhãn nguồn cộng đồng. Qua CI không biến dữ liệu đó thành nguồn đối chiếu độc lập.
- Giữ các số liệu đang xung đột để người quản lý xem xét. Không âm thầm ghi đè giá trị cũ.
- Pull Request cộng đồng không được sửa CSV hoặc Parquet chuẩn trong `data/`.

## Đơn vị chuẩn được hỗ trợ

Validator hiện hỗ trợ `VND`, `USD`, `VND/cp`, `cổ phiếu`, `%`, `lần` và `khác`. Các phép đổi bậc đơn vị đã biết được kiểm tra chính xác. Validator không đổi ngoại tệ; đơn vị chưa biết phải được người quản lý rà soát trước khi duyệt.
