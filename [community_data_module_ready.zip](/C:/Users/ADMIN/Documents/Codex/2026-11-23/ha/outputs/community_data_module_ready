#!/usr/bin/env python3
"""Community financial-data intake validator for FINEX.

This module is deliberately stdlib-only and never fetches submitted URLs,
executes contributor files, writes the canonical dataset, or uses secrets.
Inbox files are reviewed first; only files manually promoted to
community_submissions/approved are read by the crawler.
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
import sys
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable
from urllib.parse import urlsplit

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS_PER_FILE = 20_000
TEXT_PLACEHOLDERS = {"", "nan", "none", "null", "n/a", "na", "-", "--", "undefined"}

# Contributors submit source facts and evidence. Audit/status fields are assigned
# by FINEX after review; contributors cannot self-certify verification.
REQUIRED_COLUMNS = [
    "symbol", "company_name", "sector", "report_type", "period_type",
    "year", "report_date", "metric_vn", "value", "raw_value", "raw_unit",
    "normalized_unit", "currency", "report_scope", "accounting_standard",
    "source_name", "source_url", "raw_metric_label",
]
OPTIONAL_COLUMNS = ["source_page", "contributor_note"]
ALLOWED_REPORTS = {
    "Bảng cân đối kế toán",
    "Báo cáo kết quả kinh doanh",
    "Báo cáo lưu chuyển tiền tệ",
}
ALLOWED_PERIODS = {"Năm", "Quý"}
ALLOWED_NORMALIZED_UNITS = {"VND", "VND/cp", "cổ phiếu", "%", "lần", "khác"}
URL_RE = re.compile(r"^https://[^\s<>\"']+$", re.IGNORECASE)
TICKER_RE = re.compile(r"^[A-Z0-9]{2,6}$")


def load_allowed_tickers(main_path: Path) -> set[str]:
    """Read a literal raw_tickers / HOSE_TICKERS_120 list without importing main.py."""
    if not main_path.is_file():
        raise ValueError(f"Không tìm thấy danh sách mã tại {main_path}")
    tree = ast.parse(main_path.read_text(encoding="utf-8"), filename=str(main_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            names = {target.id for target in node.targets if isinstance(target, ast.Name)}
            if names.intersection({"raw_tickers", "HOSE_TICKERS_120"}):
                try:
                    value = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    continue
                if isinstance(value, (list, tuple, set)):
                    tickers = {str(item).strip().upper() for item in value}
                    tickers = {item for item in tickers if TICKER_RE.fullmatch(item)}
                    if tickers:
                        return tickers
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id in {"raw_tickers", "HOSE_TICKERS_120"} and node.value is not None:
                try:
                    value = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    continue
                if isinstance(value, (list, tuple, set)):
                    tickers = {str(item).strip().upper() for item in value}
                    tickers = {item for item in tickers if TICKER_RE.fullmatch(item)}
                    if tickers:
                        return tickers
    raise ValueError("Không tìm thấy raw_tickers/HOSE_TICKERS_120 dạng danh sách tĩnh trong main.py")


def _valid_text(value: str) -> bool:
    text = (value or "").strip()
    return text.casefold() not in TEXT_PLACEHOLDERS and not text.startswith(("=", "+", "@"))


def _parse_decimal(value: str, line_no: int, errors: list[str]) -> Decimal | None:
    text = (value or "").strip()
    if not text or text.casefold() in TEXT_PLACEHOLDERS:
        errors.append(f"Dòng {line_no}: value bị trống; nếu nguồn ghi số 0 thì nhập 0 rõ ràng.")
        return None
    # Require plain decimal notation to avoid locale ambiguity (1.234 may mean 1.234 or 1234).
    if "," in text or not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", text):
        errors.append(f"Dòng {line_no}: value='{text}' không theo định dạng số chuẩn; dùng dấu chấm thập phân, không dùng dấu phân tách hàng nghìn.")
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        errors.append(f"Dòng {line_no}: value không chuyển được thành số.")
        return None
    if not number.is_finite():
        errors.append(f"Dòng {line_no}: value không hữu hạn.")
        return None
    return number


def validate_csv(path: Path, allowed_tickers: set[str]) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    if path.is_symlink():
        return [], [f"Không nhận symbolic link: {path}"]
    if not path.is_file():
        return [], [f"Không tìm thấy file: {path}"]
    if path.stat().st_size > MAX_FILE_BYTES:
        return [], [f"File vượt giới hạn {MAX_FILE_BYTES // (1024 * 1024)} MiB: {path}"]
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames or []
            missing = [col for col in REQUIRED_COLUMNS if col not in headers]
            extra_empty = any(not (header or "").strip() for header in headers)
            if missing:
                errors.append("Thiếu cột bắt buộc: " + ", ".join(missing))
            if extra_empty:
                errors.append("Có tiêu đề cột rỗng; kiểm tra dấu phẩy thừa ở cuối dòng tiêu đề.")
            if len(headers) != len(set(headers)):
                errors.append("Tên cột bị trùng.")
            if missing or extra_empty or len(headers) != len(set(headers)):
                return [], errors

            rows: list[dict[str, str]] = []
            seen: dict[tuple[str, ...], tuple[str, int]] = {}
            for line_no, raw in enumerate(reader, start=2):
                if line_no - 1 > MAX_ROWS_PER_FILE:
                    errors.append(f"File vượt giới hạn {MAX_ROWS_PER_FILE:,} dòng dữ liệu.")
                    break
                if raw is None or all(not (value or "").strip() for value in raw.values() if value is not None):
                    errors.append(f"Dòng {line_no}: dòng trắng hoàn toàn.")
                    continue
                if None in raw:
                    errors.append(f"Dòng {line_no}: có nhiều giá trị hơn số cột tiêu đề; kiểm tra dấu phẩy thừa.")
                row = {key: (value or "").strip() for key, value in raw.items() if key is not None}
                for column in REQUIRED_COLUMNS:
                    if not _valid_text(row.get(column, "")):
                        errors.append(f"Dòng {line_no}: thiếu hoặc không hợp lệ ở cột {column}.")
                symbol = row.get("symbol", "").upper()
                row["symbol"] = symbol
                if symbol and not TICKER_RE.fullmatch(symbol):
                    errors.append(f"Dòng {line_no}: mã {symbol!r} sai định dạng.")
                elif symbol and symbol not in allowed_tickers:
                    errors.append(f"Dòng {line_no}: mã {symbol} không có trong danh mục HOSE của main.py.")

                report = row.get("report_type", "")
                period = row.get("period_type", "")
                if report and report not in ALLOWED_REPORTS:
                    errors.append(f"Dòng {line_no}: report_type không thuộc ba loại BCTC được hỗ trợ.")
                if period and period not in ALLOWED_PERIODS:
                    errors.append(f"Dòng {line_no}: period_type chỉ nhận Năm hoặc Quý.")

                year_text = row.get("year", "")
                try:
                    year = int(year_text)
                    if not 1990 <= year <= datetime.now(timezone.utc).year + 1:
                        raise ValueError
                except ValueError:
                    errors.append(f"Dòng {line_no}: year phải là năm hợp lệ dạng YYYY.")
                    year = None

                report_date_text = row.get("report_date", "")
                try:
                    report_date = date.fromisoformat(report_date_text)
                    if report_date.isoformat() != report_date_text:
                        raise ValueError
                    if year is not None and report_date.year != year:
                        errors.append(f"Dòng {line_no}: year không khớp năm trong report_date.")
                    if period == "Năm" and (report_date.month, report_date.day) != (12, 31):
                        errors.append(f"Dòng {line_no}: kỳ Năm phải có report_date ngày 12-31.")
                    if period == "Quý" and (report_date.month, report_date.day) not in {(3, 31), (6, 30), (9, 30), (12, 31)}:
                        errors.append(f"Dòng {line_no}: kỳ Quý phải dùng ngày kết thúc quý chuẩn.")
                except ValueError:
                    errors.append(f"Dòng {line_no}: report_date phải theo YYYY-MM-DD.")

                _parse_decimal(row.get("value", ""), line_no, errors)
                if row.get("normalized_unit") and row["normalized_unit"] not in ALLOWED_NORMALIZED_UNITS:
                    errors.append(f"Dòng {line_no}: normalized_unit không được hỗ trợ; chọn một trong {', '.join(sorted(ALLOWED_NORMALIZED_UNITS))}.")
                source_url = row.get("source_url", "")
                if source_url:
                    parts = urlsplit(source_url)
                    if not URL_RE.fullmatch(source_url) or parts.scheme.lower() != "https" or not parts.netloc:
                        errors.append(f"Dòng {line_no}: source_url phải là liên kết HTTPS hợp lệ.")
                page = row.get("source_page", "")
                if page and (not page.isdigit() or int(page) < 1):
                    errors.append(f"Dòng {line_no}: source_page phải là số trang nguyên dương.")

                key = (symbol, report, period, report_date_text, row.get("metric_vn", "").casefold(), row.get("report_scope", "").casefold())
                value = row.get("value", "")
                if key in seen:
                    prior_value, prior_line = seen[key]
                    if prior_value == value:
                        errors.append(f"Dòng {line_no}: trùng bản ghi với dòng {prior_line}.")
                    else:
                        errors.append(f"Dòng {line_no}: xung đột giá trị với dòng {prior_line}; không tự chọn một số.")
                else:
                    seen[key] = (value, line_no)
                rows.append(row)
            return rows, errors
    except UnicodeDecodeError:
        return [], ["CSV không phải UTF-8/UTF-8 BOM; hãy lưu CSV UTF-8."]
    except csv.Error as exc:
        return [], [f"Lỗi cấu trúc CSV: {exc}"]


def _format_report(results: Iterable[tuple[Path, int, list[str]]]) -> tuple[str, bool]:
    lines = ["## Kiểm tra dữ liệu cộng đồng FINEX", ""]
    failed = False
    for path, row_count, errors in results:
        status = "❌ Cần sửa" if errors else "✅ Qua kiểm tra cấu trúc"
        failed |= bool(errors)
        lines.append(f"- **{path}**: {status}; đã đọc {row_count:,} dòng.")
        lines.extend(f"  - {error}" for error in errors[:100])
        if len(errors) > 100:
            lines.append(f"  - Còn {len(errors) - 100} lỗi khác; xem log workflow.")
    lines.append("")
    lines.append("Qua kiểm tra cấu trúc không đồng nghĩa đã xác minh số liệu với BCTC gốc; cần người duyệt nguồn và phạm vi báo cáo.")
    return "\n".join(lines), failed


def load_approved_contributions(directory: str | Path, allowed_tickers: set[str]) -> list[dict[str, object]]:
    """Return approved records in the crawler's Vietnamese schema; reject bad files."""
    root = Path(directory)
    if not root.exists():
        return []
    records: list[dict[str, object]] = []
    for path in sorted(root.glob("*.csv")):
        rows, errors = validate_csv(path, allowed_tickers)
        if errors:
            sample = "; ".join(errors[:8])
            raise RuntimeError(f"Dừng nạp dữ liệu cộng đồng tại {path}: {sample}")
        for row in rows:
            records.append({
                "Mã chứng khoán": row["symbol"],
                "Tên doanh nghiệp": row["company_name"],
                "Tên ngành": row["sector"],
                "Loại báo cáo": row["report_type"],
                "Loại kỳ": row["period_type"],
                "Năm": row["year"],
                "Ngày kỳ": row["report_date"],
                "Chỉ tiêu tiếng Việt": row["metric_vn"],
                "Giá trị": row["value"],
                "_source": "COMMUNITY",
                "_provider": "FINEX Community contribution · pending independent verification",
                "_source_label": row["raw_metric_label"],
                "_raw_metric_label": row["raw_metric_label"],
                "_source_url": row["source_url"],
                "_source_period": row["report_date"],
                "_raw_period_date": row["report_date"],
                "Phạm vi báo cáo": row["report_scope"],
                "Chế độ kế toán": row["accounting_standard"],
                "Đơn vị tiền tệ": row["currency"],
                "Đơn vị gốc": row["raw_unit"],
                "_community_normalized_unit": row["normalized_unit"],
                "_community_raw_value": row["raw_value"],
                "_community_source_page": row["source_page"],
                "_community_note": row.get("contributor_note", ""),
            })
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate FINEX community BCTC submissions")
    parser.add_argument("--all-inbox", action="store_true", help="Kiểm tra mọi CSV trong community_submissions/inbox")
    parser.add_argument("--file", type=Path, help="Kiểm tra một CSV cụ thể")
    parser.add_argument("--main", type=Path, default=Path("main.py"), help="Crawler chứa raw_tickers/HOSE_TICKERS_120")
    args = parser.parse_args()
    if bool(args.all_inbox) == bool(args.file):
        parser.error("Dùng chính xác một trong --all-inbox hoặc --file")
    try:
        allowed = load_allowed_tickers(args.main)
        files = sorted(Path("community_submissions/inbox").glob("*.csv")) if args.all_inbox else [args.file]
        if not files:
            print("Không có CSV đóng góp trong community_submissions/inbox.", file=sys.stderr)
            return 1
        results = []
        for path in files:
            rows, errors = validate_csv(path, allowed)
            results.append((path, len(rows), errors))
        report, failed = _format_report(results)
        print(report)
        import os
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
        if summary_path:
            try:
                with Path(summary_path).open("a", encoding="utf-8") as handle:
                    handle.write(report + "\n")
            except (OSError, ValueError):
                pass
        return 1 if failed else 0
    except (OSError, SyntaxError, ValueError) as exc:
        print(f"Không thể kiểm tra dữ liệu cộng đồng: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
