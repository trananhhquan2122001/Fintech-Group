"""FINEX Penman — chuẩn hóa, phân loại và lưu dữ liệu BCTC theo 5 tầng.

Đây là mô-đun tiền xử lý, không định giá và không sửa dữ liệu nguồn tại chỗ.
Ánh xạ tài khoản là đề xuất cho tới khi mapping_status được duyệt; các dòng
chưa có đối chiếu độc lập luôn được gắn nhãn rõ. Số 0 có bằng chứng từ nguồn
được giữ; số 0 đánh dấu là ô trống/placeholder bị loại theo chính sách FINEX.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_MAPPING = MODULE_DIR / "config" / "account_mapping.csv"
DEFAULT_SQLITE = MODULE_DIR / "data" / "finex_penman_clean.sqlite3"
VERSION = "1.1.0"

COLUMN_ALIASES = {
    "Mã chứng khoán": ("Mã chứng khoán", "ticker", "symbol", "Mã"),
    "Tên doanh nghiệp": ("Tên doanh nghiệp", "company_name", "Tên công ty"),
    "Tên ngành": ("Tên ngành", "sector", "Ngành"),
    "Loại báo cáo": ("Loại báo cáo", "report_type"),
    "Loại kỳ": ("Loại kỳ", "period_type"),
    "Năm": ("Năm", "year"),
    "Ngày kỳ": ("Ngày kỳ", "report_date", "period_end"),
    "Chỉ tiêu tiếng Việt": ("Chỉ tiêu tiếng Việt", "item_vn", "metric_vn", "Chỉ tiêu"),
    "Giá trị": ("Giá trị", "value", "normalized_value"),
    "Nguồn dữ liệu": ("Nguồn dữ liệu", "source_name", "Nguồn"),
    "Nguồn đối chiếu": ("Nguồn đối chiếu", "source_crosscheck"),
    "Trạng thái kiểm tra": ("Trạng thái kiểm tra", "quality_status", "audit_status"),
    "Số nguồn đối chiếu": ("Số nguồn đối chiếu", "source_count", "Số nguồn"),
}
REQUIRED = ("Mã chứng khoán", "Loại báo cáo", "Loại kỳ", "Năm", "Ngày kỳ", "Chỉ tiêu tiếng Việt", "Giá trị")
SOURCE_RECONCILED_RE = re.compile(r"đã đối chiếu bctc gốc|đã đối chiếu độc lập|independently reconciled|verified against filing", re.I)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _text(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _parse_number(value: Any) -> float | None:
    """Parse common CSV number formats without treating grouping marks as decimals."""
    if value is None or pd.isna(value):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    text = _text(value).replace("\u00a0", "").replace(" ", "")
    if not text:
        return None
    # If both separators occur, the rightmost is treated as the decimal mark.
    if "," in text and "." in text:
        decimal_mark = "," if text.rfind(",") > text.rfind(".") else "."
        grouping_mark = "." if decimal_mark == "," else ","
        text = text.replace(grouping_mark, "")
        if decimal_mark == ",":
            text = text.replace(",", ".")
    elif "," in text:
        parts = text.split(",")
        # A single trailing group of three digits is a thousands separator.
        if len(parts) > 1 and len(parts[-1]) == 3 and all(part.isdigit() for part in parts):
            text = "".join(parts)
        elif len(parts) == 2:
            text = ".".join(parts)
        else:
            return None
    elif text.count(".") > 1:
        parts = text.split(".")
        if len(parts[-1]) == 3 and all(part.isdigit() for part in parts):
            text = "".join(parts)
        else:
            decimal = parts[-1]
            text = "".join(parts[:-1]) + "." + decimal
    try:
        number = float(text)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Map known English/Vietnamese headers; reject conflicting duplicate headers."""
    out = frame.copy()
    if out.columns.duplicated().any():
        # Preserve first nonblank cell only where repeated headers agree.
        merged: dict[str, pd.Series] = {}
        names = list(out.columns)
        for name in dict.fromkeys(names):
            block = out.iloc[:, [i for i, item in enumerate(names) if item == name]]
            strings = block.astype("string").apply(lambda s: s.str.strip()).replace("", pd.NA)
            if strings.nunique(axis=1, dropna=True).gt(1).any():
                raise ValueError(f"Tên cột lặp '{name}' có giá trị mâu thuẫn; cần sửa CSV nguồn.")
            merged[str(name)] = block.replace(r"^\s*$", pd.NA, regex=True).bfill(axis=1).iloc[:, 0]
        out = pd.DataFrame(merged, index=frame.index)
    rename: dict[str, str] = {}
    existing = set(str(x) for x in out.columns)
    for canonical, aliases in COLUMN_ALIASES.items():
        found = next((alias for alias in aliases if alias in existing), None)
        if found is not None and found != canonical and canonical not in existing:
            rename[found] = canonical
    out = out.rename(columns=rename)
    return out


def _mapping(path: str | Path | None) -> dict[str, dict[str, str]]:
    file_path = Path(path) if path else DEFAULT_MAPPING
    if not file_path.exists():
        return {}
    table = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    required = {"item_vn", "analytical_class", "mapping_status"}
    if not required.issubset(table.columns):
        raise ValueError(f"Bảng ánh xạ thiếu cột: {sorted(required - set(table.columns))}")
    result: dict[str, dict[str, str]] = {}
    for row in table.to_dict("records"):
        label = _text(row.get("item_vn")).casefold()
        if label:
            result[label] = {k: _text(v) for k, v in row.items()}
    return result


def clean_and_classify(
    source: pd.DataFrame,
    *,
    mapping_path: str | Path | None = None,
    expected_tickers: set[str] | tuple[str, ...] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run five deterministic cleaning/classification tiers.

    Returns (clean_rows, audit_log). Invalid/missing rows and exact repeated
    observations are logged and omitted; conflicting values remain visible and
    are flagged for review rather than silently treated as equal.
    """
    if not isinstance(source, pd.DataFrame):
        raise TypeError("source phải là pandas.DataFrame")
    frame = _normalize_columns(source)
    audit: list[dict[str, Any]] = []

    def record(tier: int, action: str, count: int, detail: str) -> None:
        audit.append({"tier": tier, "action": action, "row_count": int(count), "detail": detail,
                      "created_at_utc": _utc_now()})

    # Tier 1 — schema, column names, fully empty records and ticker/date keys.
    missing = [col for col in REQUIRED if col not in frame.columns]
    if missing:
        raise ValueError(f"Thiếu cột BCTC bắt buộc: {missing}")
    start_count = len(frame)
    frame = frame.dropna(how="all").copy()
    record(1, "DROP_FULLY_EMPTY", start_count - len(frame), "Bỏ hàng hoàn toàn trống; không xóa chỉ vì giá trị bằng 0.")
    statement_pattern = r"bảng cân đối|kết quả kinh doanh|kết quả hoạt động|lưu chuyển tiền|balance sheet|income statement|cash flow"
    statement_rows = frame["Loại báo cáo"].map(_text).str.contains(statement_pattern, case=False, regex=True)
    record(1, "KEEP_FINANCIAL_STATEMENTS", int((~statement_rows).sum()),
           "Mô-đun này chỉ xử lý Bảng cân đối, Kết quả kinh doanh và Lưu chuyển tiền tệ.")
    frame = frame.loc[statement_rows].copy()
    for col in frame.columns:
        if frame[col].dtype == object or pd.api.types.is_string_dtype(frame[col]):
            frame[col] = frame[col].map(lambda v: _text(v) if not pd.isna(v) else pd.NA)
    frame["Mã chứng khoán"] = frame["Mã chứng khoán"].map(lambda v: _text(v).upper())
    frame["Chỉ tiêu tiếng Việt"] = frame["Chỉ tiêu tiếng Việt"].map(_text)
    bad_key = frame["Mã chứng khoán"].eq("") | frame["Loại báo cáo"].map(_text).eq("") | frame["Loại kỳ"].map(_text).eq("") | frame["Chỉ tiêu tiếng Việt"].eq("")
    period_text = frame["Ngày kỳ"].map(_text)
    quarter_parts = period_text.str.extract(r"^(\d{4})-Q([1-4])$", flags=re.I)
    is_quarter_label = quarter_parts[0].notna()
    dates = pd.to_datetime(period_text.where(~is_quarter_label), errors="coerce")
    years = pd.to_numeric(frame["Năm"], errors="coerce")
    period_year = dates.dt.year.astype("Float64")
    period_year.loc[is_quarter_label] = pd.to_numeric(quarter_parts.loc[is_quarter_label, 0], errors="coerce")
    bad_key |= (dates.isna() & ~is_quarter_label) | years.isna() | period_year.ne(years)
    if expected_tickers is not None:
        allowed = {str(t).strip().upper() for t in expected_tickers} | {"VN-INDEX"}
        bad_key |= ~frame["Mã chứng khoán"].isin(allowed)
    record(1, "DROP_INVALID_KEYS", int(bad_key.sum()), "Bỏ mã/kỳ/ngày/năm sai hoặc ngoài universe được cung cấp.")
    frame = frame.loc[~bad_key].copy()
    frame["Năm"] = years.loc[frame.index].astype("int64")
    frame["Ngày kỳ"] = period_text.loc[frame.index]

    # Tier 2 — numeric validity, empty placeholders and zero provenance policy.
    numeric = frame["Giá trị"].map(_parse_number)
    finite = numeric.notna() & numeric.map(lambda x: math.isfinite(float(x)) if pd.notna(x) else False)
    bad_numeric = ~finite
    status = frame.get("Trạng thái kiểm tra", pd.Series("", index=frame.index)).map(_text)
    raw_value_col = next((c for c in ("Giá trị gốc", "raw_value", "Giá trị nguồn") if c in frame.columns), None)
    source_evidence = status.str.contains(r"(?:nguồn|báo cáo).{0,40}(?:ghi|bằng|reported).{0,20}\b0(?:[.,]0+)?\b|số 0 từ nguồn|source[- ]reported zero|reported as zero", case=False, regex=True)
    if raw_value_col:
        raw_numeric = frame[raw_value_col].map(_parse_number)
        source_evidence |= raw_numeric.eq(0)
    # A provider/source name alone is not evidence that a zero was printed in the
    # filing. If no raw value or explicit source-zero note exists, treat zero as
    # a no-data placeholder under the requested FINEX export policy.
    placeholder_zero = numeric.eq(0) & ~source_evidence
    remove = bad_numeric | placeholder_zero
    record(2, "DROP_NONNUMERIC_OR_EMPTY_ZERO_PLACEHOLDER", int(remove.sum()),
           "Bỏ giá trị không số và số 0 không có bằng chứng số 0 ở nguồn; giữ số 0 có raw_value=0 hoặc ghi chú nguồn rõ ràng.")
    frame = frame.loc[~remove].copy()
    frame["Giá trị"] = numeric.loc[frame.index].astype(float)
    if raw_value_col and raw_value_col in frame:
        frame[raw_value_col] = frame[raw_value_col].map(_parse_number)

    # Tier 3 — provenance and independent cross-check labels; never invent source.
    if "Nguồn dữ liệu" not in frame:
        frame["Nguồn dữ liệu"] = ""
    if "Nguồn đối chiếu" not in frame:
        frame["Nguồn đối chiếu"] = ""
    if "Số nguồn đối chiếu" not in frame:
        frame["Số nguồn đối chiếu"] = 0
    source_name = frame["Nguồn dữ liệu"].map(_text)
    count = pd.to_numeric(frame["Số nguồn đối chiếu"], errors="coerce").fillna(0).astype(int)
    explicit_match = frame["Nguồn đối chiếu"].map(_text).ne("") & ~frame["Nguồn đối chiếu"].map(_text).str.contains(r"chưa|không|none|pending", case=False, regex=True)
    already_reconciled = frame.get("Trạng thái kiểm tra", pd.Series("", index=frame.index)).map(_text).str.contains(SOURCE_RECONCILED_RE)
    independently_crosschecked = (count > 1) & explicit_match & already_reconciled
    labels = pd.Series("Chưa ghi nhận số nguồn đối chiếu", index=frame.index, dtype="object")
    labels.loc[count.eq(1)] = "Một nguồn · chưa đối chiếu độc lập"
    labels.loc[count.gt(1)] = "Nhiều nguồn được khai báo · chưa xác minh độc lập"
    labels.loc[independently_crosschecked] = "Có đối chiếu được ghi nhận · cần kiểm tra tính độc lập"
    labels.loc[source_name.eq("")] = "Thiếu tên nguồn · cần bổ sung trước khi công bố"
    frame["Trạng thái đối chiếu Penman"] = labels
    frame["Dấu vết nguồn đầy đủ"] = source_name.ne("")
    record(3, "LABEL_SOURCE_AND_RECONCILIATION", int((~independently_crosschecked).sum()),
           "Giữ nguyên nguồn; mặc định một nguồn/chưa đối chiếu độc lập, không xem mirror là nguồn độc lập.")

    # Tier 4 — Penman accounting taxonomy, proposed unless an authorized mapping is approved.
    mapping = _mapping(mapping_path)
    mapped = frame["Chỉ tiêu tiếng Việt"].map(lambda x: mapping.get(_text(x).casefold(), {}))
    frame["Phân loại hoạt động/tài chính"] = [m.get("analytical_class", "UNCLASSIFIED") or "UNCLASSIFIED" for m in mapped]
    approved = [m.get("mapping_status", "").upper() in {"APPROVED", "VERIFIED", "REVIEWED_APPROVED"} for m in mapped]
    frame["Trạng thái ánh xạ Penman"] = ["Đã duyệt" if ok else ("Chờ rà soát" if m else "Chưa có ánh xạ") for ok, m in zip(approved, mapped)]
    frame["Bằng chứng cần có"] = [m.get("evidence_required", "") for m in mapped]
    frame["Ghi chú phân loại Penman"] = [m.get("notes", "") for m in mapped]
    sector = frame.get("Tên ngành", pd.Series("", index=frame.index)).map(_text).str.casefold()
    financial_sector = sector.str.contains(r"ngân hàng|chứng khoán|bảo hiểm|dịch vụ tài chính|tổ chức tín dụng|bank|insurance|securities", regex=True)
    sector_missing = sector.eq("")
    frame["Cổng ngành Penman"] = "Ngành thông thường · cần xác minh taxonomy trước khi tính"
    frame.loc[financial_sector, "Cổng ngành Penman"] = "Tổ chức tài chính · chuyển mô hình ngành riêng; không dùng công thức công nghiệp"
    frame.loc[sector_missing, "Cổng ngành Penman"] = "Thiếu ngành · chặn tính chỉ số Penman"
    record(4, "CLASSIFY_PENMAN_PENDING_REVIEW", int(sum(not x for x in approved)),
           "Tách hoạt động và tài chính theo taxonomy cấu hình; không suy diễn cash/debt/financial institution cases.")
    record(4, "INDUSTRY_SPECIFIC_GATE", int(financial_sector.sum()),
           "Ngân hàng/chứng khoán/bảo hiểm được chặn khỏi mô hình công nghiệp tổng quát.")

    # Tier 5 — keys, duplicates and comparability warnings; never discard source conflicts.
    key_cols = ["Mã chứng khoán", "Loại báo cáo", "Loại kỳ", "Năm", "Ngày kỳ", "Chỉ tiêu tiếng Việt"]
    key_cols.extend(col for col in (
        "Phạm vi báo cáo", "Chế độ kế toán", "Đơn vị tiền tệ", "Đơn vị chuẩn",
        "Cơ sở kỳ", "Ngày bắt đầu kỳ", "Tình trạng điều chỉnh",
    ) if col in frame.columns)
    exact_key_cols = key_cols + [c for c in ("Nguồn dữ liệu", "Giá trị") if c in frame.columns]
    exact_duplicate_mask = frame.duplicated(subset=exact_key_cols, keep="first")
    exact_duplicates_removed = int(exact_duplicate_mask.sum())
    if exact_duplicates_removed:
        frame = frame.loc[~exact_duplicate_mask].copy()
    record(5, "DROP_EXACT_DUPLICATE_OBSERVATIONS", exact_duplicates_removed,
           "Bỏ các bản ghi trùng cùng mã/kỳ/phạm vi/đơn vị/nguồn/giá trị; khác nguồn hoặc khác giá trị không bị coi là trùng chính xác.")
    identity_cols = key_cols + ["Nguồn dữ liệu", "Giá trị"]
    if "source_document" in frame.columns:
        identity_cols.append("source_document")
    frame["Khóa dòng FINEX"] = frame[identity_cols].astype(str).agg("|".join, axis=1).map(lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest())
    frame["Cờ chất lượng Penman"] = "Đạt kiểm tra cấu trúc; chưa đồng nghĩa đã xác minh BCTC gốc"
    dup = frame.duplicated(subset=key_cols, keep=False)
    frame.loc[dup, "Cờ chất lượng Penman"] = "Trùng khóa nghiệp vụ · giữ để rà soát nguồn/kỳ/phạm vi"
    # If core metadata exists, absent fields block cross-period reformulation rather than delete facts.
    metadata_cols = ["Phạm vi báo cáo", "Chế độ kế toán", "Đơn vị tiền tệ", "Đơn vị gốc"]
    missing_meta = [c for c in metadata_cols if c not in frame.columns]
    if missing_meta:
        frame["Đủ metadata để phân tích Penman"] = False
        frame["Lý do chặn Penman"] = "Thiếu metadata: " + ", ".join(missing_meta)
    else:
        present = frame[metadata_cols].apply(lambda s: s.map(_text).ne("")).all(axis=1)
        frame["Đủ metadata để phân tích Penman"] = present
        frame["Lý do chặn Penman"] = ""
        frame.loc[~present, "Lý do chặn Penman"] = "Thiếu phạm vi/chế độ kế toán/tiền tệ/đơn vị gốc"
    frame["Phiên bản mô-đun làm sạch"] = VERSION
    record(5, "FLAG_CONFLICTS_AND_PENMAN_READINESS", int(dup.sum()),
           "Gắn cờ nhiều giá trị/nguồn trên cùng khóa nghiệp vụ; không xóa xung đột và không xem thiếu metadata là đã đối chiếu.")
    record(5, "OUTPUT_ROWS", len(frame), "Số dòng sạch sau 5 tầng; giá trị nguồn không bị thay bằng ước tính.")
    return frame.reset_index(drop=True), pd.DataFrame(audit)


def save_clean_data(
    clean: pd.DataFrame,
    audit: pd.DataFrame,
    *,
    output_dir: str | Path | None = None,
    sqlite_path: str | Path | None = None,
    supabase_client: Any | None = None,
    supabase_table: str = "finex_stock_master",
    supabase_on_conflict: str = "ticker,report_type,period_type,report_date,item_vn",
    supabase_store_provenance: bool = False,
    batch_size: int = 200,
    write_exports: bool = True,
    reset_database: bool = False,
) -> dict[str, Any]:
    """Write CSV/Parquet/SQLite and optionally upsert core rows to existing Supabase.

    Supabase credentials are intentionally not read here. Pass the application's
    configured client explicitly. Optional provenance columns require the matching
    database migration and SUPABASE_STORE_PROVENANCE=true.
    """
    destination = Path(output_dir) if output_dir else MODULE_DIR / "clean_output"
    destination.mkdir(parents=True, exist_ok=True)
    csv_path = destination / "bctc_penman_sach.csv"
    parquet_path = destination / "bctc_penman_sach.parquet"
    audit_path = destination / "bctc_penman_audit.csv"
    if write_exports:
        clean.to_csv(csv_path, index=False, encoding="utf-8-sig")
        clean.to_parquet(parquet_path, index=False)
    audit.to_csv(audit_path, index=False, encoding="utf-8-sig")

    db_path = Path(sqlite_path) if sqlite_path else DEFAULT_SQLITE
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        if reset_database:
            connection.execute("DROP TABLE IF EXISTS bctc_penman_sach")
            connection.execute("DROP TABLE IF EXISTS bctc_penman_audit")
        # Store rows as JSON so the database preserves the full enriched schema across versions.
        payload = clean.astype(object).where(clean.notna(), None).to_dict("records")
        connection.execute("CREATE TABLE IF NOT EXISTS bctc_penman_sach (record_hash TEXT PRIMARY KEY, payload_json TEXT NOT NULL, updated_at_utc TEXT NOT NULL)")
        connection.executemany(
            "INSERT INTO bctc_penman_sach(record_hash,payload_json,updated_at_utc) VALUES(?,?,?) "
            "ON CONFLICT(record_hash) DO UPDATE SET payload_json=excluded.payload_json, updated_at_utc=excluded.updated_at_utc",
            [(str(row["Khóa dòng FINEX"]), json.dumps(row, ensure_ascii=False, default=str, allow_nan=False), _utc_now()) for row in payload],
        )
        connection.execute("CREATE TABLE IF NOT EXISTS bctc_penman_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, payload_json TEXT NOT NULL)")
        connection.executemany("INSERT INTO bctc_penman_audit(payload_json) VALUES(?)",
                               [(json.dumps(r, ensure_ascii=False, default=str),) for r in audit.to_dict("records")])

    pushed = 0
    if supabase_client is not None and not clean.empty:
        db_map = {"Mã chứng khoán": "ticker", "Tên doanh nghiệp": "company_name", "Tên ngành": "sector",
                  "Loại báo cáo": "report_type", "Loại kỳ": "period_type", "Năm": "year",
                  "Ngày kỳ": "report_date", "Chỉ tiêu tiếng Việt": "item_vn", "Giá trị": "value"}
        provenance = {"Nguồn dữ liệu": "source_name", "Nguồn đối chiếu": "source_crosscheck",
                      "Số nguồn đối chiếu": "source_count", "Trạng thái đối chiếu Penman": "quality_status"}
        cols = list(db_map) + (list(provenance) if supabase_store_provenance else [])
        payload_source = clean.copy()
        for source_column in db_map:
            if source_column not in payload_source:
                payload_source[source_column] = None
        for source_column in provenance:
            if supabase_store_provenance and source_column not in payload_source:
                payload_source[source_column] = None
        payload = payload_source[cols].rename(columns={**db_map, **provenance})
        payload = payload.astype(object).where(payload.notna(), None).to_dict("records")
        for offset in range(0, len(payload), max(1, int(batch_size))):
            response = supabase_client.table(supabase_table).upsert(
                payload[offset:offset + batch_size], on_conflict=supabase_on_conflict
            ).execute()
            # Supabase clients generally raise on errors; response is retained only for completion count.
            if getattr(response, "data", None) is not None:
                pushed += len(response.data)
            else:
                pushed += len(payload[offset:offset + batch_size])
    return {"csv": str(csv_path) if write_exports else None,
            "parquet": str(parquet_path) if write_exports else None,
            "audit_csv": str(audit_path),
            "sqlite": str(db_path), "rows_saved": len(clean), "supabase_rows_upserted": pushed}


def process_file(input_path: str | Path, **kwargs: Any) -> dict[str, Any]:
    """Convenience entry point for crawler use: parquet/csv -> clean -> save."""
    input_file = Path(input_path)
    source = pd.read_parquet(input_file) if input_file.suffix.lower() in {".parquet", ".pq"} else pd.read_csv(input_file)
    clean, audit = clean_and_classify(source, **{k: v for k, v in kwargs.items() if k in {"mapping_path", "expected_tickers"}})
    save_kwargs = {k: v for k, v in kwargs.items() if k not in {"mapping_path", "expected_tickers"}}
    result = save_clean_data(clean, audit, **save_kwargs)
    result["audit"] = audit.to_dict("records")
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Làm sạch và phân loại dữ liệu BCTC FINEX theo 5 tầng")
    parser.add_argument("input", help="Đường dẫn CSV hoặc Parquet đầu vào")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--mapping", default=None)
    args = parser.parse_args()
    result = process_file(args.input, output_dir=args.output_dir, mapping_path=args.mapping)
    print(json.dumps(result, ensure_ascii=False, indent=2))
