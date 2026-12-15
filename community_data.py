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
import unicodedata
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable
from urllib.parse import urlsplit

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS_PER_FILE = 20_000
TEXT_PLACEHOLDERS = {"", "nan", "none", "null", "n/a", "na", "-", "--", "undefined"}

# Contributors report audit/restatement labels as stated by the source. FINEX
# verification remains a separate maintainer decision; CI never self-certifies it.
REQUIRED_COLUMNS = [
    "symbol", "company_name", "sector", "report_type", "period_type",
    "year", "report_date", "period_start", "period_basis", "metric_vn",
    "value", "raw_value", "raw_unit",
    "normalized_unit", "currency", "report_scope", "accounting_standard",
    "source_name", "source_url", "source_type", "source_document", "source_table",
    "filing_date", "audit_status", "restatement_status", "raw_metric_label",
]
OPTIONAL_COLUMNS = ["source_page", "raw_display_value", "contributor_note"]
ALLOWED_REPORTS = {
    "Bảng cân đối kế toán",
    "Báo cáo kết quả kinh doanh",
    "Báo cáo lưu chuyển tiền tệ",
}
ALLOWED_PERIODS = {"Năm", "Quý"}
ALLOWED_NORMALIZED_UNITS = {"VND", "USD", "VND/cp", "cổ phiếu", "%", "lần", "khác"}
ALLOWED_SCOPES = {"consolidated", "separate", "not_stated"}
ALLOWED_AUDIT_STATUS = {"audited", "reviewed", "unaudited", "not_stated"}
ALLOWED_RESTATEMENT_STATUS = {"original", "restated", "not_stated"}
ALLOWED_PERIOD_BASIS = {"point_in_time", "quarter", "year_to_date", "full_year"}
URL_RE = re.compile(r"^https://[^\s<>\"']+$", re.IGNORECASE)
TICKER_RE = re.compile(r"^[A-Z0-9]{2,6}$")


def _unit_key(value: str) -> str:
    text = unicodedata.normalize("NFKD", (value or "").strip().casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9%/]", "", text)


def _unit_conversion(raw_unit: str) -> tuple[str, Decimal] | None:
    """Return normalized unit and exact scale; unknown units require manual review."""
    key = _unit_key(raw_unit)
    scales: dict[str, tuple[str, Decimal]] = {}
    for unit, aliases, factors in (
        ("VND", ("vnd", "dong", "d"), (Decimal(1),)),
        ("VND", ("nghinvnd", "nghindong", "thousandvnd", "thousanddong", "nganvnd"), (Decimal(1000),)),
        ("VND", ("trieuvnd", "trieudong", "millionvnd", "milliondong"), (Decimal(1000000),)),
        ("VND", ("tyvnd", "tydong", "billionvnd", "billiondong"), (Decimal(1000000000),)),
        ("VND", ("nghintyvnd", "nghintydong", "trillionvnd", "trilliondong"), (Decimal(1000000000000),)),
        ("USD", ("usd",), (Decimal(1),)),
        ("USD", ("nghinusd", "thousandusd"), (Decimal(1000),)),
        ("USD", ("trieusd", "millionusd"), (Decimal(1000000),)),
        ("USD", ("tyusd", "billionusd"), (Decimal(1000000000),)),
        ("VND/cp", ("vnd/cp", "dong/cp", "d/cp", "vnd/share", "dong/share", "vnd/cophieu", "dong/cophieu"), (Decimal(1),)),
        ("cổ phiếu", ("cp", "cophieu", "share", "shares"), (Decimal(1),)),
        ("cổ phiếu", ("nghincp", "nghincophieu", "thousandshares"), (Decimal(1000),)),
        ("cổ phiếu", ("trieucp", "trieucophieu", "millionshares"), (Decimal(1000000),)),
        ("%", ("%", "phantram", "percent", "percentage"), (Decimal(1),)),
        ("lần", ("lan", "x", "times", "ratio"), (Decimal(1),)),
    ):
        factor = factors[0]
        for alias in aliases:
            scales[alias] = (unit, factor)
    return scales.get(key)


def _period_basis_valid(report: str, period: str, basis: str) -> bool:
    if report == "Bảng cân đối kế toán":
        return basis == "point_in_time"
    if period == "Quý":
        return basis in {"quarter", "year_to_date"}
    return basis == "full_year"


def load_allowed_tickers(main_path: Path) -> set[str]:
    """Read the canonical ticker tuple without importing the crawler."""
    if not main_path.is_file():
        raise ValueError(f"Không tìm thấy danh sách mã tại {main_path}")
    industry_path = main_path.parent / "phan_loai_nganh_hose.py"
    source_path = industry_path if industry_path.is_file() else main_path
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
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
    raise ValueError(
        "Không tìm thấy HOSE_TICKERS_120 dạng danh sách tĩnh trong "
        "phan_loai_nganh_hose.py hoặc file crawler cũ."
    )


def load_crawler_metric_contract(main_path: Path) -> tuple[set[str], dict[str, str]]:
    """Read canonical VAS labels and label aliases without importing the crawler."""
    tree = ast.parse(main_path.read_text(encoding="utf-8"), filename=str(main_path))
    whitelist: set[str] = set()
    aliases: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            names = {target.id for target in node.targets if isinstance(target, ast.Name)}
            if "VAS_WHITELIST" in names:
                value_node = node.value
                if isinstance(value_node, ast.Call) and isinstance(value_node.func, ast.Name) and value_node.func.id == "set" and value_node.args:
                    value_node = value_node.args[0]
                try:
                    value = ast.literal_eval(value_node)
                    if isinstance(value, (list, tuple, set)):
                        whitelist.update(str(item).strip() for item in value if str(item).strip())
                except (ValueError, TypeError):
                    pass
            for map_name in ("ALIAS_TO_VAS", "TRANSLATION_MAP"):
                if map_name in names:
                    try:
                        value = ast.literal_eval(node.value)
                        if isinstance(value, dict):
                            aliases.update({str(k).strip().casefold(): str(v).strip() for k, v in value.items() if str(k).strip() and str(v).strip()})
                    except (ValueError, TypeError):
                        pass
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Attribute) and call.func.attr == "update" and isinstance(call.func.value, ast.Name) and call.args:
                target = call.func.value.id
                try:
                    value = ast.literal_eval(call.args[0])
                except (ValueError, TypeError):
                    continue
                if target == "VAS_WHITELIST" and isinstance(value, (list, tuple, set)):
                    whitelist.update(str(item).strip() for item in value if str(item).strip())
                elif target in {"ALIAS_TO_VAS", "TRANSLATION_MAP"} and isinstance(value, dict):
                    aliases.update({str(k).strip().casefold(): str(v).strip() for k, v in value.items() if str(k).strip() and str(v).strip()})

    # The crawler's canonicalizer can emit listed VAS labels and the declared
    # Vietnamese targets of its translation/alias dictionaries.
    canonical = set(whitelist)
    canonical.update(aliases.values())
    canonical = {label for label in canonical if label and label.casefold() not in TEXT_PLACEHOLDERS}
    if not canonical:
        raise ValueError("Không đọc được VAS_WHITELIST/ALIAS_TO_VAS/TRANSLATION_MAP từ main.py")
    return canonical, aliases


def load_crawler_sector_contract(main_path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """Read sector groups and known names from the canonical industry module.

    Older crawler versions are supported as a fallback while repositories
    migrate from an inline get_company_profile() function.
    """
    industry_path = main_path.parent / "phan_loai_nganh_hose.py"
    source_path = industry_path if industry_path.is_file() else main_path
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    if source_path == industry_path:
        tickers = load_allowed_tickers(main_path)
        groups = {}
        known_names = {}
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            names = {target.id for target in node.targets if isinstance(target, ast.Name)}
            if "SECTOR_GROUPS" in names:
                try:
                    groups = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    groups = {}
            elif "_COMPANY_NAMES" in names:
                try:
                    known_names = ast.literal_eval(node.value)
                except (ValueError, TypeError):
                    known_names = {}
        if not isinstance(groups, dict) or not groups:
            raise ValueError("Không đọc được SECTOR_GROUPS từ phan_loai_nganh_hose.py")
        sectors = {}
        for sector, symbols in groups.items():
            for symbol in symbols:
                symbol = str(symbol).strip().upper()
                if symbol in sectors:
                    raise ValueError(f"Mã {symbol} bị gán nhiều ngành trong SECTOR_GROUPS")
                sectors[symbol] = str(sector).strip()
        # The classifier has an explicit review fallback for codes whose sector
        # is not yet in a verified group; reflect that exact label in intake.
        fallback = "Chưa phân loại ngành · cần xác minh"
        for symbol in tickers:
            sectors.setdefault(symbol, fallback)
        known_names = {
            str(symbol).strip().upper(): str(name).strip()
            for symbol, name in known_names.items()
            if str(symbol).strip().upper() in tickers
        }
        return sectors, known_names

    # Backward-compatible parser for older inline get_company_profile code.
    tree = ast.parse(main_path.read_text(encoding="utf-8"), filename=str(main_path))
    profile = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "get_company_profile"), None)
    if profile is None:
        raise ValueError("Không tìm thấy get_company_profile() trong main.py để đồng bộ ngành.")

    lists: dict[str, set[str]] = {}
    known_names: dict[str, str] = {}
    for node in ast.walk(profile):
        if not isinstance(node, ast.Assign) or not isinstance(node.value, (ast.List, ast.Tuple, ast.Dict)):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if not names:
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError):
            continue
        for name in names:
            if isinstance(value, (list, tuple, set)):
                lists[name] = {str(item).strip().upper() for item in value}
            elif name == "company_names" and isinstance(value, dict):
                known_names.update({str(k).strip().upper(): str(v).strip() for k, v in value.items()})

    sectors: dict[str, str] = {}

    def sector_value(statements: list[ast.stmt]) -> str | None:
        for statement in statements:
            if isinstance(statement, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "sector" for t in statement.targets):
                if isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, str):
                    return statement.value.value
        return None

    def walk_sector_chain(statement: ast.If) -> None:
        sector = sector_value(statement.body)
        test = statement.test
        if sector:
            if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "symbol" and test.comparators:
                if isinstance(test.ops[0], ast.In) and isinstance(test.comparators[0], ast.Name):
                    for ticker in lists.get(test.comparators[0].id, set()):
                        sectors.setdefault(ticker, sector)
                elif isinstance(test.ops[0], ast.Eq) and isinstance(test.comparators[0], ast.Constant):
                    sectors[str(test.comparators[0].value).strip().upper()] = sector
        if isinstance(statement.orelse, list):
            for child in statement.orelse:
                if isinstance(child, ast.If):
                    walk_sector_chain(child)
                elif isinstance(child, ast.Assign):
                    fallback = sector_value([child])
                    if fallback:
                        for ticker in load_allowed_tickers(main_path):
                            sectors.setdefault(ticker, fallback)

    for statement in profile.body:
        if isinstance(statement, ast.If):
            walk_sector_chain(statement)

    tickers = load_allowed_tickers(main_path)
    sectors = {ticker: sectors[ticker] for ticker in tickers if ticker in sectors}
    known_names = {ticker: name for ticker, name in known_names.items() if ticker in tickers}
    if len(sectors) != len(tickers):
        missing = sorted(tickers - set(sectors))
        raise ValueError("Không đọc đủ ngành từ get_company_profile(): " + ", ".join(missing[:10]))
    return sectors, known_names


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


def validate_csv(
    path: Path,
    allowed_tickers: set[str],
    allowed_metrics: set[str] | None = None,
    metric_aliases: dict[str, str] | None = None,
    sector_by_ticker: dict[str, str] | None = None,
    company_names: dict[str, str] | None = None,
) -> tuple[list[dict[str, str]], list[str]]:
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
                for column in OPTIONAL_COLUMNS:
                    optional_value = row.get(column, "").strip()
                    if optional_value.startswith(("=", "+", "@")):
                        errors.append(f"Dòng {line_no}: cột {column} có nội dung bắt đầu bằng ký tự công thức; hãy ghi dưới dạng văn bản an toàn.")
                symbol = row.get("symbol", "").upper()
                row["symbol"] = symbol
                if symbol and not TICKER_RE.fullmatch(symbol):
                    errors.append(f"Dòng {line_no}: mã {symbol!r} sai định dạng.")
                elif symbol and symbol not in allowed_tickers:
                    errors.append(f"Dòng {line_no}: mã {symbol} không có trong danh mục HOSE của main.py.")
                if symbol and sector_by_ticker and symbol in sector_by_ticker:
                    submitted_sector = re.sub(r"\s+", " ", row.get("sector", "")).strip().casefold()
                    expected_sector = sector_by_ticker[symbol]
                    if submitted_sector != expected_sector.casefold():
                        errors.append(f"Dòng {line_no}: sector của {symbol} phải khớp get_company_profile() trong main.py: {expected_sector!r}.")
                if symbol and company_names and symbol in company_names:
                    submitted_name = re.sub(r"\s+", " ", row.get("company_name", "")).strip().casefold()
                    expected_name = company_names[symbol]
                    if submitted_name != expected_name.casefold():
                        errors.append(f"Dòng {line_no}: company_name của {symbol} phải khớp tên đã khai báo trong main.py: {expected_name!r}.")

                report = row.get("report_type", "")
                period = row.get("period_type", "")
                scope = row.get("report_scope", "").casefold()
                audit_status = row.get("audit_status", "").casefold()
                restatement_status = row.get("restatement_status", "").casefold()
                basis = row.get("period_basis", "").casefold()
                metric = re.sub(r"\s+", " ", row.get("metric_vn", "")).strip()
                if allowed_metrics:
                    canonical_metric = metric if metric in allowed_metrics else None
                    if canonical_metric is None:
                        errors.append(f"Dòng {line_no}: metric_vn không thuộc nhãn chuẩn VAS/alias/translation của main.py.")
                    else:
                        row["metric_vn"] = canonical_metric
                    raw_label = re.sub(r"\s+", " ", row.get("raw_metric_label", "")).strip().casefold()
                    alias_target = (metric_aliases or {}).get(raw_label)
                    if alias_target and canonical_metric and alias_target in allowed_metrics and alias_target != canonical_metric:
                        errors.append(f"Dòng {line_no}: raw_metric_label ánh xạ tới {alias_target!r}, không khớp metric_vn={canonical_metric!r}.")
                row["report_scope"] = scope
                row["audit_status"] = audit_status
                row["restatement_status"] = restatement_status
                row["period_basis"] = basis
                if report and report not in ALLOWED_REPORTS:
                    errors.append(f"Dòng {line_no}: report_type không thuộc ba loại BCTC được hỗ trợ.")
                if period and period not in ALLOWED_PERIODS:
                    errors.append(f"Dòng {line_no}: period_type chỉ nhận Năm hoặc Quý.")
                if scope not in ALLOWED_SCOPES:
                    errors.append(f"Dòng {line_no}: report_scope chỉ nhận consolidated, separate hoặc not_stated; không tự suy đoán phạm vi.")
                if audit_status not in ALLOWED_AUDIT_STATUS:
                    errors.append(f"Dòng {line_no}: audit_status phải là audited, reviewed, unaudited hoặc not_stated.")
                if restatement_status not in ALLOWED_RESTATEMENT_STATUS:
                    errors.append(f"Dòng {line_no}: restatement_status phải là original, restated hoặc not_stated.")
                if basis not in ALLOWED_PERIOD_BASIS or (report and period and not _period_basis_valid(report, period, basis)):
                    errors.append(f"Dòng {line_no}: period_basis không phù hợp với loại báo cáo/kỳ; xem hướng dẫn README.")

                year_text = row.get("year", "")
                try:
                    year = int(year_text)
                    if not 1990 <= year <= datetime.now(timezone.utc).year + 1:
                        raise ValueError
                except ValueError:
                    errors.append(f"Dòng {line_no}: year phải là năm hợp lệ dạng YYYY.")
                    year = None

                report_date_text = row.get("report_date", "")
                report_date = None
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

                period_start_text = row.get("period_start", "")
                try:
                    period_start = date.fromisoformat(period_start_text)
                    if period_start.isoformat() != period_start_text:
                        raise ValueError
                    if report_date is not None and period_start > report_date:
                        errors.append(f"Dòng {line_no}: period_start muộn hơn report_date.")
                    if basis == "point_in_time" and report_date is not None and period_start != report_date:
                        errors.append(f"Dòng {line_no}: báo cáo tại một thời điểm phải có period_start bằng report_date.")
                    if basis == "quarter" and period == "Quý":
                        expected_month = {3: 1, 6: 4, 9: 7, 12: 10}.get(report_date.month if report_date else 0)
                        if expected_month and period_start.month != expected_month:
                            errors.append(f"Dòng {line_no}: kỳ quý riêng phải bắt đầu từ tháng đầu quý tương ứng.")
                except ValueError:
                    errors.append(f"Dòng {line_no}: period_start phải theo YYYY-MM-DD.")

                filing_date_text = row.get("filing_date", "")
                if filing_date_text.casefold() != "not_stated":
                    try:
                        filing_date = date.fromisoformat(filing_date_text)
                        if filing_date.isoformat() != filing_date_text:
                            raise ValueError
                    except ValueError:
                        errors.append(f"Dòng {line_no}: filing_date phải là YYYY-MM-DD hoặc not_stated.")

                source_type = row.get("source_type", "").casefold()
                if source_type not in {"pdf", "html"}:
                    errors.append(f"Dòng {line_no}: source_type chỉ nhận pdf hoặc html.")

                normalized_value = _parse_decimal(row.get("value", ""), line_no, errors)
                raw_value = _parse_decimal(row.get("raw_value", ""), line_no, errors)
                if row.get("normalized_unit") and row["normalized_unit"] not in ALLOWED_NORMALIZED_UNITS:
                    errors.append(f"Dòng {line_no}: normalized_unit không được hỗ trợ; chọn một trong {', '.join(sorted(ALLOWED_NORMALIZED_UNITS))}.")
                conversion = _unit_conversion(row.get("raw_unit", ""))
                normalized_unit = row.get("normalized_unit", "")
                currency = row.get("currency", "")
                if currency.casefold() != "không áp dụng" and not re.fullmatch(r"[A-Za-z]{3}", currency):
                    errors.append(f"Dòng {line_no}: currency phải là mã tiền tệ 3 chữ cái (ví dụ VND/USD) hoặc 'Không áp dụng'.")
                if conversion is None:
                    if normalized_unit != "khác":
                        errors.append(f"Dòng {line_no}: chưa có quy tắc đổi raw_unit={row.get('raw_unit')!r}; dùng normalized_unit=khác và để người duyệt xác nhận.")
                    elif raw_value is not None and normalized_value is not None and raw_value != normalized_value:
                        errors.append(f"Dòng {line_no}: đơn vị khác chưa được quy đổi tự động; value phải bằng raw_value cho tới khi được người duyệt chuẩn hóa.")
                else:
                    expected_unit, factor = conversion
                    if normalized_unit != expected_unit:
                        errors.append(f"Dòng {line_no}: raw_unit quy đổi thành {expected_unit}, nhưng normalized_unit đang là {normalized_unit!r}.")
                    expected_currency = "VND" if expected_unit == "VND/cp" else expected_unit
                    if expected_unit in {"VND", "USD", "VND/cp"} and currency != expected_currency:
                        errors.append(f"Dòng {line_no}: currency phải khớp đơn vị tiền {expected_currency}.")
                    if expected_unit in {"cổ phiếu", "%", "lần"} and currency != "Không áp dụng":
                        errors.append(f"Dòng {line_no}: currency phải là 'Không áp dụng' với chỉ tiêu không phải tổng giá trị tiền tệ.")
                    if raw_value is not None and normalized_value is not None and raw_value * factor != normalized_value:
                        errors.append(f"Dòng {line_no}: value không khớp phép đổi raw_value × đơn vị ({raw_value} × {factor} = {raw_value * factor}).")
                source_url = row.get("source_url", "")
                if source_url:
                    parts = urlsplit(source_url)
                    if not URL_RE.fullmatch(source_url) or parts.scheme.lower() != "https" or not parts.netloc:
                        errors.append(f"Dòng {line_no}: source_url phải là liên kết HTTPS hợp lệ.")
                page = row.get("source_page", "")
                if page and (not page.isdigit() or int(page) < 1):
                    errors.append(f"Dòng {line_no}: source_page phải là số trang nguyên dương.")
                if source_type == "pdf" and not page:
                    errors.append(f"Dòng {line_no}: nguồn PDF phải có số trang in trong source_page.")
                if source_type == "html" and page:
                    errors.append(f"Dòng {line_no}: nguồn HTML không dùng source_page; ghi mục/bảng trong source_table.")
                if page and not row.get("source_document", ""):
                    errors.append(f"Dòng {line_no}: có source_page nhưng thiếu source_document.")

                key = (symbol, report, period, report_date_text, row.get("metric_vn", "").casefold(), scope, row.get("accounting_standard", "").casefold(), normalized_unit)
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
    lines = ["## FINEX community data validation", "", "## Kiểm tra dữ liệu cộng đồng FINEX", ""]
    failed = False
    for path, row_count, errors in results:
        status = "❌ Needs correction / Cần sửa" if errors else "✅ Structure passed / Đạt kiểm tra cấu trúc"
        failed |= bool(errors)
        lines.append(f"- **{path}**: {status}; read / đã đọc {row_count:,} rows / dòng.")
        lines.extend(f"  - {error}" for error in errors[:100])
        if len(errors) > 100:
            lines.append(f"  - Còn {len(errors) - 100} lỗi khác; xem log workflow.")
    lines.append("")
    lines.append("A structure check is not factual verification against the original filing. A maintainer must review the source, scope, period, and units.")
    lines.append("Qua kiểm tra cấu trúc không đồng nghĩa đã xác minh số liệu với BCTC gốc; người quản lý cần duyệt nguồn, phạm vi, kỳ và đơn vị.")
    return "\n".join(lines), failed


def load_approved_contributions(
    directory: str | Path,
    allowed_tickers: set[str],
    main_path: str | Path = "main.py",
) -> list[dict[str, object]]:
    """Return approved records in the crawler's Vietnamese schema; reject bad files."""
    root = Path(directory)
    if not root.exists():
        return []
    reference_path = Path(main_path)
    allowed_metrics, metric_aliases = load_crawler_metric_contract(reference_path)
    sector_by_ticker, company_names = load_crawler_sector_contract(reference_path)
    records: list[dict[str, object]] = []
    for path in sorted(root.glob("*.csv")):
        rows, errors = validate_csv(
            path,
            allowed_tickers,
            allowed_metrics=allowed_metrics,
            metric_aliases=metric_aliases,
            sector_by_ticker=sector_by_ticker,
            company_names=company_names,
        )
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
                "Phạm vi báo cáo": {"consolidated": "Hợp nhất", "separate": "Riêng lẻ", "not_stated": "Không nêu"}.get(row["report_scope"], "Không nêu"),
                "Chế độ kế toán": row["accounting_standard"],
                "Đơn vị tiền tệ": row["currency"],
                "Đơn vị gốc": row["raw_unit"],
                "Đơn vị chuẩn": row["normalized_unit"],
                "Giá trị nguồn": row["raw_value"],
                "Cách ghi trong nguồn": row.get("raw_display_value", ""),
                "Ngày bắt đầu kỳ": row["period_start"],
                "Cơ sở kỳ": row["period_basis"],
                "Trạng thái kiểm toán": row["audit_status"],
                "Tình trạng điều chỉnh": row["restatement_status"],
                "Loại tài liệu nguồn": row["source_type"],
                "Tên tài liệu nguồn": row["source_document"],
                "Bảng nguồn": row["source_table"],
                "Trang nguồn": row.get("source_page", "") or "Không áp dụng",
                "Ngày công bố": row["filing_date"] if row["filing_date"] != "not_stated" else "Không nêu",
                "Link báo cáo gốc": row["source_url"],
                "_community_normalized_unit": row["normalized_unit"],
                "_community_raw_value": row["raw_value"],
                "_community_source_page": row.get("source_page", ""),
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
        allowed_metrics, metric_aliases = load_crawler_metric_contract(args.main)
        sector_by_ticker, company_names = load_crawler_sector_contract(args.main)
        files = sorted(Path("community_submissions/inbox").glob("*.csv")) if args.all_inbox else [args.file]
        if not files:
            print("Không có CSV đóng góp trong community_submissions/inbox.", file=sys.stderr)
            return 1
        results = []
        for path in files:
            rows, errors = validate_csv(
                path,
                allowed,
                allowed_metrics=allowed_metrics,
                metric_aliases=metric_aliases,
                sector_by_ticker=sector_by_ticker,
                company_names=company_names,
            )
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
