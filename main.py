"""
FINEX VN STOCK DATABASE CRAWLER - v26.0 (DIVIDEND HISTORY + PERIOD-ALIGNED ROE)
================================================================================
Changelog v25.9:
  ✅ Khử trùng theo mã/chỉ tiêu/kỳ kèm phạm vi, chuẩn kế toán và đơn vị; không xóa nhầm số liệu khác cơ sở.
  ✅ Đối chiếu giá trị giữa nguồn độc lập trước khi chọn bản ưu tiên; xung đột thiếu metadata được gắn cờ.
  ✅ Loại bản ghi trùng chính xác và ghi số lượng đã gộp; cổng cuối chặn trùng nghiệp vụ còn sót.
Changelog v26.0:
  ✅ Giữ từng sự kiện cổ tức theo ngày; lưu tiền/cổ phiếu, tỷ lệ trên mệnh giá,
     URL nguồn và trạng thái chưa đối chiếu; không gộp nhiều đợt trong cùng năm.
  ✅ ROE năm dùng LNST và vốn chủ bình quân cùng phạm vi, chuẩn kế toán, tiền tệ,
     đơn vị và cơ sở kỳ; thiếu số dư đầu kỳ thì không tự tạo tỷ lệ.
Changelog v25.7:
  ✅ Bỏ dòng BCTC giá trị 0 theo yêu cầu hiển thị; lọc ngay lúc cào và ở cổng làm sạch cuối.
  ✅ Loại ô trống/dấu gạch/giá trị không phải số; không tự biến giá trị thiếu thành 0.
Changelog v25.5:
  ✅ Bỏ bản ghi thiếu mã/kỳ/ngày/chỉ tiêu/giá trị trước khi xuất; không biến ô trống hoặc dấu gạch thành 0.
  ✅ Cột Nguồn đối chiếu không còn để rỗng: ghi rõ chưa có nguồn độc lập nếu chưa đối chiếu.
Changelog v24.4 (120 mã HOSE; đa nguồn, đối chiếu chéo và lưu provenance):
  ✅ v25.4: Loại dòng thiếu khóa/nhãn rỗng trước khi lưu; không đổi số 0 tài chính hợp lệ;
     chuẩn hóa quý trước khử trùng; xung đột cùng kỳ được giữ bản ưu tiên và gắn cờ.
  ✅ v25.3: Ghi nhãn nguyên bản, mã chỉ tiêu, kỳ nguồn, nhà cung cấp, URL và mức tin cậy;
     chỉ so sánh hai nguồn khi đơn vị/tiền tệ/phạm vi/chế độ kế toán tương thích;
     sửa nhầm nhãn VPS thành VNDirect; giữ số 0 BCTC; ROE/ROA năm dùng số dư bình quân,
     bỏ ROE/ROA và P/E quý để tránh trộn kỳ.
  ✅ v25.1: Giữ số 0 hợp lệ; gắn cờ EPS lệch trên 10 lần so với LNST/số cổ phiếu cùng kỳ;
     không ghi đè giá trị nguồn; chỉ phát cảnh báo để rà kỳ/đơn vị/phạm vi hợp nhất.
  ✅ v25.0: Không để chỉ số dẫn xuất ghi đè số nguồn; gắn cờ EPS ngoại lệ;
     bổ sung đối chiếu BCTC hợp nhất kiểm toán HAG 2016.
  ✅ v24.9: Chuẩn hóa kỳ quý trước đối chiếu/khử trùng; lưu nguyên provenance khi nạp mirror;
     gắn nguồn/trạng thái tường minh; tách nhãn Cash, Cash Financial và Cash Equivalents.
  ✅ v24.8: Đối chiếu thêm BCTC gốc online theo config/official_filings_manifest.csv;
     ghi rõ khớp/lệch/chưa xác minh và URL/trang. Không thay giá trị khi phát hiện lệch.
     Mirror Hugging Face và Supabase cũ không còn được tính là nguồn độc lập.
  ✅ v24.7: Giữ chuỗi số gốc chính xác đến CSV; bỏ làm tròn 4 chữ số thập phân.
     Số 0 cuối của số nguyên là giá trị thật theo đơn vị đồng, không bị cắt bỏ.
  ✅ v24.6: Bổ sung từ điển Yahoo quarterly và cổng dịch bắt buộc trước khi xuất CSV/Parquet/Supabase.
  ✅ v24.5: Chuẩn hóa schema trước khi lưu; cột Giá trị là số float nhất quán trong Parquet,
     cột năm/count là số nguyên, cột văn bản luôn là chuỗi; CSV vẫn hiển thị gọn.
     Ghi hai file vào tệp tạm, chỉ thay file chính sau khi cả CSV và Parquet đều ghi thành công.
  ✅ 6 NGUỒN: Hugging Face mirror, vnfinancialdata, Yahoo Finance, TCBS, VNDirect, VPS.
  ✅ 5 TẦNG: kiểm cấu trúc → chuẩn nhãn/đơn vị → kiểm giá trị/độ mới → đối chiếu nguồn → chốt lưu.
  ✅ UNIVERSE: danh mục HOSE lấy từ mô-đun dùng chung; mã ngoài danh sách bị loại trước khi lưu.
  ✅ Không chứa API key trong mã; Supabase ghi dữ liệu đã qua cổng chất lượng.
  ✅ VN-INDEX: Yahoo → TCBS legacy public + TCBS OpenAPI (nếu có TCBS_API_KEY) → VNDirect finfo (2 host) → VNDirect dchart; chỉ nhận tối thiểu 20 phiên OHLC hợp lệ.
  ✅ GIỮ NGUYÊN v19.0: cổng dịch duy nhất force_vietnamese_label() 5 chốt
     (_accumulate, nguồn cào, Tầng 2, trước ghi file, trước upsert); fix_yfinance_typos
     an toàn; blacklist nhãn rác; purge Supabase; bóc [2]/(2); hết đuôi .0; lru_cache.
  ✅ 🆕 CHUẨN ĐƠN VỊ NGAY KHI CÀO (chặn giá 14 chữ số kiểu 36.166.511.658.185):
     norm_price (100 -> 5.000.000 VNĐ/cp), norm_shares (nguồn trả "triệu cp" -> x1e6,
     thang 1e6..5e11), norm_market_cap (nguồn trả "tỷ đồng" -> x1e9, lệch giá x SLCP
     >50% -> lấy giá x SLCP). Ngoài thang -> BỎ. Áp tại: fetch_market_and_valuation_metrics,
     fetch_vndirect_fallback, fetch_vps_fallback VÀ Tầng 1 cleaning (chặn cả dữ liệu cũ).
  ✅ 🆕 BƯỚC 6.5: compute_derived_valuation_metrics() dùng pandas pivot + numpy tính
     EPS, BVPS, ROE, ROA, biên ròng/gộp, P/E, P/B, vốn hoá cho từng (mã, kỳ, ngày kỳ);
     np.errstate chống chia 0; CHỈ sinh dòng khi mẫu số khác 0 -> hết cảnh P/E=0, ROE=0;
     chỉ số dẫn xuất chỉ bổ sung khi chưa có giá trị nguồn cùng khóa.
  ✅ 🆕 SUPABASE BỀN VỮNG (chặn ConnectionTerminated error_code:0 / GOAWAY):
     batch khởi đầu 200 (tự chia nửa khi lỗi, min 25), payload <=600KB/request,
     retry 6 lần backoff+jitter, TỰ TẠO CLIENT MỚI khi lỗi mạng, đổi client mỗi 40
     batch thành công, nghỉ 0.35s/batch, ClientOptions(postgrest_client_timeout=90).
     Batch chết KHÔNG giết job (lần chạy sau upsert lại toàn bộ nên tự bù).
  ✅ 🆕 Cổng kiểm định chất lượng chặn dữ liệu thiếu; lỗi nghiêm trọng trả exit khác 0,
     lưu bản emergency riêng và không cho GitHub Actions công bố dữ liệu lỗi.
  ✅ CHỈ LƯU ĐÚNG 2 FILE: data/vietnam_stock_database_tong_hop.csv + .parquet
     (coverage report chỉ chạy khi env COVERAGE_REPORT=true).
  ✅ GIỮ NGUYÊN: SKIP_VNDIRECT=true, quý yfinance 8 luồng, chỉ lấy BCTC HSX, không lấy chỉ số ^UPCOM,
     BƯỚC 0->8, emergency save, dọn file tạm; giữ số 0 hợp lệ, loại null/rác/nhãn Anh.
================================================================================
"""
import os
import socket
socket.setdefaulttimeout(15)

import glob
import signal
import sys
import time
import threading
import random
import math
import re
import json
import hashlib
from pathlib import Path
import unicodedata
import traceback
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import numpy as np
import requests
from requests.adapters import HTTPAdapter
from urllib.parse import urlparse
from community_data import load_approved_contributions
from phan_loai_nganh_hose import (
    HOSE_TICKERS_120, HOSE_TICKER_SET, ALLOWED_INDEX_TICKERS,
    load_120_hose_tickers, get_company_profile, classify_dataframe,
)
from kiem_tra_du_lieu_dau_vao import validate_input_dataframe
from phan_loai_lam_sach_penman import clean_and_classify

# --- Bộ đối chiếu BCTC gốc gộp trong main.py để chạy độc lập ---
MANIFEST_DEFAULT = os.environ.get(
    "FINEX_OFFICIAL_FILINGS_MANIFEST", "config/official_filings_manifest.csv"
)
RAW_DOCUMENT_ROOT = Path(os.environ.get("FINEX_RAW_DOCUMENT_DIR", "data/raw"))
_RAW_DOCUMENT_HASHES: dict[str, str] = {}
MAX_PDF_BYTES = 32 * 1024 * 1024
REQUEST_TIMEOUT = (10, 45)
RELATIVE_TOLERANCE = Decimal("0.005")
ABSOLUTE_TOLERANCE_VND = Decimal("1")
_BCTC_RE = re.compile(r"bảng cân đối|báo cáo kết quả|báo cáo lưu chuyển", re.I)
_NUMBER_RE = re.compile(r"(?<![\w])\(?-?\d[\d., ]*\)?(?![\w])")

_LABEL_ALIASES = {
    "tổng cộng tài sản": ("tổng cộng tài sản", "tổng tài sản", "total assets"),
    "tổng tài sản": ("tổng cộng tài sản", "tổng tài sản", "total assets"),
    "tổng nợ phải trả": ("tổng nợ phải trả", "nợ phải trả", "total liabilities"),
    "nợ phải trả": ("tổng nợ phải trả", "nợ phải trả", "total liabilities"),
    "vốn chủ sở hữu": ("vốn chủ sở hữu", "tổng vốn chủ sở hữu", "total equity"),
    "tổng vốn chủ sở hữu": ("vốn chủ sở hữu", "tổng vốn chủ sở hữu", "total equity"),
    "tổng cộng nguồn vốn": ("tổng cộng nguồn vốn", "tổng nợ phải trả và vốn chủ sở hữu", "total liabilities and equity"),
    "cho vay khách hàng": ("cho vay khách hàng", "dư nợ cho vay khách hàng", "loans and advances to customers"),
    "tiền gửi của khách hàng": ("tiền gửi của khách hàng", "tiền gửi khách hàng", "customer deposits"),
    "doanh thu thuần": ("doanh thu thuần", "doanh thu bán hàng và cung cấp dịch vụ", "net revenue"),
    "lợi nhuận sau thuế": ("lợi nhuận sau thuế", "lợi nhuận thuần sau thuế", "profit after tax"),
    "lưu chuyển tiền thuần từ hoạt động kinh doanh": (
        "lưu chuyển tiền thuần từ hoạt động kinh doanh",
        "lưu chuyển tiền tệ thuần từ hoạt động kinh doanh",
        "net cash flows from operating activities",
    ),
}


def _norm(text: object) -> str:
    raw = unicodedata.normalize("NFD", str(text or ""))
    raw = "".join(ch for ch in raw if unicodedata.category(ch) != "Mn")
    raw = raw.replace("đ", "d").replace("Đ", "D").lower()
    return re.sub(r"[^a-z0-9]+", " ", raw).strip()


def _canonical_period(value: object) -> str:
    text = str(value or "").strip()
    q = re.fullmatch(r"(\d{4})-Q([1-4])", text, re.I)
    if q:
        return f"{q.group(1)}-{('03-31', '06-30', '09-30', '12-31')[int(q.group(2))-1]}"
    d = re.match(r"(\d{4}-\d{2}-\d{2})", text)
    return d.group(1) if d else text


def _parse_number(raw: str) -> Decimal | None:
    text = raw.strip().replace(" ", "")
    negative = text.startswith("(") and text.endswith(")")
    text = text.strip("()")
    if text.startswith("-"):
        negative = not negative
        text = text[1:]
    if not text or not re.search(r"\d", text):
        return None
    if "." in text and "," in text:
        decimal_sep = "." if text.rfind(".") > text.rfind(",") else ","
        group_sep = "," if decimal_sep == "." else "."
        text = text.replace(group_sep, "").replace(decimal_sep, ".")
    else:
        sep = "." if "." in text else "," if "," in text else None
        if sep:
            parts = text.split(sep)
            # Vietnamese financial statements use dot grouping. A single
            # 1-2 digit suffix is treated as a real decimal; 3-digit groups
            # are thousands separators.
            if len(parts) > 2 or all(len(part) == 3 for part in parts[1:]):
                text = "".join(parts)
            else:
                text = ".".join(parts)
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    return -value if negative else value


def _unit_multiplier(unit: object, text: str) -> Decimal | None:
    key = _norm(unit)
    explicit = {
        "vnd": Decimal(1), "dong": Decimal(1), "dong viet nam": Decimal(1),
        "thousand vnd": Decimal(1000), "nghin vnd": Decimal(1000), "nghin dong": Decimal(1000),
        "million vnd": Decimal(1000000), "trieu vnd": Decimal(1000000), "trieu dong": Decimal(1000000),
        "billion vnd": Decimal(1000000000), "ty vnd": Decimal(1000000000), "ty dong": Decimal(1000000000),
    }
    if key in explicit:
        return explicit[key]
    page_key = _norm(text)
    found = set()
    if "trieu dong" in page_key or "trieu vnd" in page_key:
        found.add(Decimal(1000000))
    if "nghin dong" in page_key or "nghin vnd" in page_key:
        found.add(Decimal(1000))
    if "ty dong" in page_key or "ty vnd" in page_key:
        found.add(Decimal(1000000000))
    # Never guess the unit from the size of the number.
    return next(iter(found)) if len(found) == 1 else None


def _archive_official_pdf(pdf_bytes: bytes, url: str, manifest_rows: list[dict[str, object]] | None = None) -> str:
    """Store the exact downloaded bytes by SHA-256; never rewrite an archived version."""
    digest = hashlib.sha256(pdf_bytes).hexdigest()
    _RAW_DOCUMENT_HASHES[url] = digest
    records = manifest_rows or [{}]
    for record in records:
        ticker = str(record.get("ticker", "UNKNOWN") or "UNKNOWN").strip().upper()
        if ticker not in HOSE_TICKER_SET:
            continue
        period = str(record.get("period", "") or "")
        year = period[:4] if re.match(r"^\d{4}", period) else "unknown_year"
        report_type = re.sub(r"[^A-Za-z0-9_-]+", "_", str(record.get("statement_type", "statement")))[:60]
        folder = RAW_DOCUMENT_ROOT / ticker / year / report_type
        folder.mkdir(parents=True, exist_ok=True)
        pdf_path = folder / f"{digest}.pdf"
        if not pdf_path.exists():
            tmp = pdf_path.with_suffix(".pdf.tmp")
            with open(tmp, "wb") as handle:
                handle.write(pdf_bytes)
                handle.flush()
                os.fsync(handle.fileno())
            if not pdf_path.exists():
                os.replace(tmp, pdf_path)
            elif tmp.exists():
                tmp.unlink()
        metadata = {
            "document_id": digest, "ticker": ticker, "company_name": str(record.get("company_name", "") or ""),
            "reporting_period": period, "fiscal_year": year,
            "report_type": str(record.get("statement_type", "") or ""),
            "statement_scope": str(record.get("scope", "") or ""),
            "accounting_regime": str(record.get("accounting_regime", "") or ""),
            "currency": str(record.get("currency", "") or ""),
            "source_unit": str(record.get("unit", "") or ""),
            "publication_date": str(record.get("publication_date", "") or ""),
            "audit_date": str(record.get("audit_date", "") or ""),
            "auditor_name": str(record.get("auditor_name", "") or ""),
            "audit_opinion": str(record.get("audit_opinion", "") or ""),
            "document_url": url, "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "file_hash": digest, "document_version": str(record.get("document_version", "AS_RECEIVED") or "AS_RECEIVED"),
            "supersedes_document_id": str(record.get("supersedes_document_id", "") or ""),
            "archive_status": "ARCHIVED_IMMUTABLE_BY_SHA256",
        }
        link_id = hashlib.sha256(f"{ticker}|{period}|{metadata['report_type']}|{digest}".encode()).hexdigest()[:20]
        meta_path = folder / f"{digest}.{link_id}.json"
        if not meta_path.exists():
            tmp_meta = meta_path.with_suffix(".json.tmp")
            tmp_meta.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            if not meta_path.exists():
                os.replace(tmp_meta, meta_path)
            elif tmp_meta.exists():
                tmp_meta.unlink()
    return digest


def _extract_pdf_pages(url: str, requested_page: object = "", archive_metadata: list[dict[str, object]] | None = None) -> list[tuple[int, str]]:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("URL báo cáo gốc phải dùng HTTPS")
    with requests.get(url, timeout=REQUEST_TIMEOUT, stream=True, headers={"User-Agent": "FINEX-Official-Filing-Audit/1.0"}) as response:
        response.raise_for_status()
        chunks, size = [], 0
        for chunk in response.iter_content(1024 * 128):
            if not chunk:
                continue
            size += len(chunk)
            if size > MAX_PDF_BYTES:
                raise ValueError(f"PDF vượt giới hạn {MAX_PDF_BYTES // (1024*1024)} MB")
            chunks.append(chunk)
    pdf_bytes = b"".join(chunks)
    if not pdf_bytes.startswith(b"%PDF"):
        raise ValueError("Nguồn HTTPS không trả về tệp PDF hợp lệ")
    _archive_official_pdf(pdf_bytes, url, archive_metadata)
    import fitz
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_filter = None
    if str(requested_page or "").strip():
        page_filter = {int(part.strip()) - 1 for part in str(requested_page).split(";") if part.strip().isdigit()}
    pages = []
    for page_no, page in enumerate(document):
        if page_filter is not None and page_no not in page_filter:
            continue
        pages.append((page_no + 1, page.get_text("text", sort=True)))
    document.close()
    return pages


def _manifest_rows(path: str) -> pd.DataFrame:
    columns = ["ticker", "period", "statement_type", "scope", "unit", "url", "page", "enabled",
               "company_name", "accounting_regime", "currency", "publication_date", "audit_date",
               "auditor_name", "audit_opinion", "document_version", "supersedes_document_id"]
    if not os.path.isfile(path):
        return pd.DataFrame(columns=columns + ["statement_type_norm"])
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame.columns = [str(col).replace("\ufeff", "").strip().lower() for col in frame.columns]
    frame = frame.loc[:, ~frame.columns.duplicated()].copy()
    for col in columns:
        if col not in frame:
            frame[col] = ""
    frame["ticker"] = frame["ticker"].str.strip().str.upper()
    frame = frame[frame["ticker"].isin(HOSE_TICKER_SET)]
    frame["period"] = frame["period"].map(_canonical_period)
    frame["statement_type_norm"] = frame["statement_type"].map(_norm)
    frame = frame[frame["enabled"].str.strip().str.lower().isin({"1", "true", "yes", "y"})]
    frame = frame[frame["url"].str.strip().ne("")]
    return frame


def _line_values_for_label(pages: list[tuple[int, str]], label: str) -> list[tuple[int, str, list[Decimal]]]:
    target = _norm(label)
    aliases = _LABEL_ALIASES.get(target, (str(label),))
    aliases_norm = tuple(_norm(alias) for alias in aliases if _norm(alias))
    matches = []
    for page_no, page_text in pages:
        for line in page_text.splitlines():
            line_norm = _norm(line)
            if not line_norm or not any(alias in line_norm for alias in aliases_norm):
                continue
            numbers = []
            for token in _NUMBER_RE.findall(line):
                parsed = _parse_number(token)
                if parsed is not None:
                    numbers.append(parsed)
            if numbers:
                matches.append((page_no, line.strip(), numbers))
    return matches


def _append_note(old: object, note: str) -> str:
    current = str(old or "").strip()
    if note in current:
        return current
    return f"{current}; {note}" if current else note


def flag_eps_unit_mismatches(df: pd.DataFrame) -> pd.DataFrame:
    """Flag extreme same-period EPS mismatches without changing source numbers."""
    if df is None or df.empty:
        return df
    required = {"Mã chứng khoán", "Loại kỳ", "Ngày kỳ", "Chỉ tiêu tiếng Việt", "Giá trị"}
    if not required.issubset(df.columns):
        return df
    out = df.copy()
    if "Trạng thái kiểm tra" not in out.columns:
        out["Trạng thái kiểm tra"] = ""
    labels = out["Chỉ tiêu tiếng Việt"].fillna("").astype(str).str.strip().str.lower()
    eps_labels = {"lãi cơ bản trên cổ phiếu", "lãi suy giảm trên cổ phiếu"}
    profit_labels = {
        "lợi nhuận sau thuế", "lợi nhuận sau thuế tndn",
        "lợi nhuận sau thuế của cổ đông công ty mẹ",
        "lợi nhuận sau thuế thuộc về cổ đông công ty mẹ",
        "lnst của công ty mẹ", "lợi nhuận ròng",
    }
    shares_labels = {
        "tổng số lượng cổ phiếu lưu hành", "số lượng cổ phiếu phổ thông",
        "cổ phiếu đã phát hành", "số lượng cổ phiếu lưu hành",
    }
    period_keys = ["Mã chứng khoán", "Loại kỳ", "Ngày kỳ"]
    for meta_col in ("Phạm vi báo cáo", "Chế độ kế toán", "Đơn vị tiền tệ", "Đơn vị gốc"):
        if meta_col in out.columns:
            period_keys.append(meta_col)
    out["_eps_check_label"] = labels
    out["_eps_check_value"] = pd.to_numeric(out["Giá trị"], errors="coerce")
    flagged = 0
    for _, group in out.groupby(period_keys, dropna=False, sort=False):
        group_labels = group["_eps_check_label"]
        eps_rows = group[group_labels.isin(eps_labels)]
        profit_rows = group[group_labels.isin(profit_labels)]
        shares_rows = group[group_labels.isin(shares_labels)]
        if eps_rows.empty or profit_rows.empty or shares_rows.empty:
            continue
        profit_values = pd.to_numeric(profit_rows["_eps_check_value"], errors="coerce").dropna()
        shares_values = pd.to_numeric(shares_rows["_eps_check_value"], errors="coerce").dropna()
        if profit_values.empty or shares_values.empty:
            continue
        profit, shares = float(profit_values.iloc[0]), float(shares_values.iloc[0])
        if shares <= 0 or profit == 0:
            continue
        implied_eps = profit / shares
        if not math.isfinite(implied_eps) or implied_eps == 0:
            continue
        for idx, row in eps_rows.iterrows():
            reported_eps = pd.to_numeric(pd.Series([row.get("_eps_check_value")]), errors="coerce").iloc[0]
            if pd.isna(reported_eps) or reported_eps == 0:
                continue
            mismatch = abs(float(reported_eps) / implied_eps)
            if mismatch > 10 or mismatch < 0.1:
                note = (
                    "EPS lệch trên 10 lần so với LNST/số cổ phiếu cùng kỳ; "
                    "cần kiểm tra kỳ báo cáo, phạm vi hợp nhất và đơn vị gốc"
                )
                out.at[idx, "Trạng thái kiểm tra"] = _append_note(row.get("Trạng thái kiểm tra"), note)
                flagged += 1
    out.drop(columns=["_eps_check_label", "_eps_check_value"], inplace=True, errors="ignore")
    if flagged:
        print(f"  ⚠️ EPS cần rà soát so với LNST/cổ phiếu cùng kỳ: {flagged:,} dòng (giữ nguyên số nguồn).")
    return out


def reconcile_with_official_filings(df: pd.DataFrame, manifest_path: str | None = None) -> pd.DataFrame:
    """Compare BCTC rows to configured official PDFs and attach an audit status.

    Rows without an official filing mapping are explicitly left unverified.
    The routine does not replace source values or silently rescale them.
    """
    if df is None or df.empty:
        return df
    out = df.copy()
    for col in DOCUMENT_METADATA_COLUMNS:
        if col not in out.columns:
            out[col] = ""
    for col in ("Nguồn đối chiếu", "Trạng thái kiểm tra", "Số nguồn đối chiếu", "Mức độ tin cậy"):
        if col not in out:
            out[col] = "" if col != "Số nguồn đối chiếu" else 0
    path = manifest_path or MANIFEST_DEFAULT
    manifest = _manifest_rows(path)
    bctc_mask = out["Loại báo cáo"].astype(str).str.contains(_BCTC_RE, na=False)
    if not bctc_mask.any():
        return out
    # Be defensive against malformed/old CSV schemas. A bad manifest must never
    # stop the full market-data crawl; in that case all BCTC rows remain unverified.
    if "statement_type_norm" not in manifest.columns and "statement_type" in manifest.columns:
        manifest["statement_type_norm"] = manifest["statement_type"].map(_norm)
    manifest_required = {"ticker", "period", "statement_type_norm", "url", "unit", "page", "scope"}
    if not manifest_required.issubset(manifest.columns):
        missing = sorted(manifest_required.difference(manifest.columns))
        print(f"  ⚠️ [BCTC gốc] Manifest thiếu cột {missing}; bỏ qua đối chiếu, tiếp tục lưu dữ liệu.")
        out.loc[bctc_mask, "Trạng thái kiểm tra"] = out.loc[bctc_mask, "Trạng thái kiểm tra"].map(
            lambda value: _append_note(value, "Chưa đối chiếu báo cáo gốc: manifest không hợp lệ")
        )
        return out
    manifest = manifest.loc[:, ~manifest.columns.duplicated()].copy()
    # Build the index row-by-row instead of DataFrame.groupby: malformed or
    # duplicated CSV headers in a deployed manifest must not raise KeyError.
    manifest_lookup: dict[tuple[str, str, str], list[pd.Series]] = {}
    for _, manifest_row in manifest.iterrows():
        key = (
            str(manifest_row.get("ticker", "")).strip().upper(),
            _canonical_period(manifest_row.get("period", "")),
            _norm(manifest_row.get("statement_type_norm", manifest_row.get("statement_type", ""))),
        )
        if all(key):
            manifest_lookup.setdefault(key, []).append(manifest_row)
    bctc_indexes = list(out.index[bctc_mask])
    row_keys = {}
    for idx in bctc_indexes:
        row = out.loc[idx]
        key = (
            str(row.get("Mã chứng khoán", "")).strip().upper(),
            _canonical_period(row.get("Ngày kỳ", "")),
            _norm(row.get("Loại báo cáo", "")),
        )
        row_keys[idx] = key
    configured_indexes = [idx for idx, key in row_keys.items() if key in manifest_lookup]
    no_config_indexes = [idx for idx, key in row_keys.items() if key not in manifest_lookup]
    for idx in no_config_indexes:
        row = out.loc[idx]
        out.at[idx, "Trạng thái kiểm tra"] = _append_note(row.get("Trạng thái kiểm tra"), "Chưa đối chiếu báo cáo gốc")
    no_config = len(no_config_indexes)
    print(f"  🧾 [BCTC gốc] {len(manifest):,} tài liệu trong manifest; {no_config:,} dòng chưa có tài liệu gốc cấu hình.")
    if manifest.empty:
        return out

    # Download each distinct official document once per run.
    docs: dict[str, list[tuple[int, str]] | Exception] = {}
    for url in manifest["url"].drop_duplicates():
        try:
            doc_rows = manifest[manifest["url"].eq(url)]
            pages = _extract_pdf_pages(
                url,
                ";".join(doc_rows["page"].dropna().unique().tolist()),
                archive_metadata=doc_rows.to_dict("records"),
            )
            docs[url] = pages
        except Exception as exc:
            docs[url] = exc
            print(f"  ⚠️ [BCTC gốc] Không tải/đọc được tài liệu {url}: {type(exc).__name__}: {str(exc)[:180]}")

    totals = {"match": 0, "mismatch": 0, "ambiguous": 0, "unreadable": 0}
    for idx in configured_indexes:
        row = out.loc[idx]
        candidates = manifest_lookup[row_keys[idx]]
        doc_meta = candidates[0]
        metadata_map = {
            "Phạm vi báo cáo": "scope", "Chế độ kế toán": "accounting_regime",
            "Đơn vị tiền tệ": "currency", "Đơn vị gốc": "unit",
            "Phiên bản BCTC": "document_version", "Ngày công bố": "publication_date",
            "Ngày kiểm toán": "audit_date", "Kiểm toán viên": "auditor_name",
            "Ý kiến kiểm toán": "audit_opinion", "Link báo cáo gốc": "url",
        }
        for output_col, manifest_col in metadata_map.items():
            out.at[idx, output_col] = str(doc_meta.get(manifest_col, "") or "")
        doc_hash = _RAW_DOCUMENT_HASHES.get(str(doc_meta.get("url", "")), "")
        out.at[idx, "Mã tài liệu"] = doc_hash
        out.at[idx, "SHA256 tài liệu"] = doc_hash
        try:
            reported = Decimal(str(row.get("Giá trị", "")).replace(",", ""))
        except InvalidOperation:
            totals["unreadable"] += 1
            continue
        best_status = None
        best_note = None
        for doc in candidates:
            pages_or_error = docs.get(doc["url"])
            if isinstance(pages_or_error, Exception) or not pages_or_error:
                best_status, best_note = "unreadable", "Không đọc được PDF gốc"
                continue
            unit = str(doc.get("unit", "")).strip()
            for page_no, page_text in pages_or_error:
                multiplier = _unit_multiplier(unit, page_text)
                if multiplier is None:
                    continue
                hits = _line_values_for_label([(page_no, page_text)], str(row.get("Chỉ tiêu tiếng Việt", "")))
                if not hits:
                    continue
                official_values = [n * multiplier for _, _, numbers in hits for n in numbers]
                matched_values = [v for v in official_values if abs(v - reported) <= max(ABSOLUTE_TOLERANCE_VND, abs(reported) * RELATIVE_TOLERANCE)]
                source_tag = f"BCTC gốc {doc['url']} (trang {page_no}; đơn vị {unit or 'tự nhận diện'}; phạm vi {doc.get('scope') or 'chưa rõ'})"
                if len(set(matched_values)) == 1:
                    best_status = "match"
                    best_note = source_tag
                    break
                if len(set(matched_values)) > 1:
                    best_status = "ambiguous"
                    best_note = "Nhiều số trong PDF cùng khớp; cần kiểm tra bảng/kỳ"
                else:
                    best_status = "mismatch"
                    best_note = f"Lệch số với BCTC gốc {doc['url']} (trang {page_no}; kiểm tra kỳ/phạm vi/đơn vị)"
            if best_status == "match":
                break
        if best_status is None:
            best_status, best_note = "unreadable", "Có tài liệu nhưng chưa trích được dòng chỉ tiêu/đơn vị"
        totals[best_status] = totals.get(best_status, 0) + 1
        out.at[idx, "Nguồn đối chiếu"] = _append_note(row.get("Nguồn đối chiếu"), best_note or "")
        out.at[idx, "Trạng thái kiểm tra"] = _append_note(row.get("Trạng thái kiểm tra"), {
            "match": "Khớp số với BCTC gốc; phạm vi cần xác nhận",
            "mismatch": "Lệch so với BCTC gốc; cần rà kỳ/phạm vi/đơn vị",
            "ambiguous": "BCTC gốc có nhiều số khớp; cần rà tay",
            "unreadable": "Chưa trích xuất xác nhận được từ BCTC gốc",
        }[best_status])
        if best_status == "match":
            out.at[idx, "Mức độ tin cậy"] = "A · khớp chỉ tiêu với BCTC gốc"
            try:
                out.at[idx, "Số nguồn đối chiếu"] = int(float(row.get("Số nguồn đối chiếu", 0) or 0)) + 1
            except (TypeError, ValueError):
                out.at[idx, "Số nguồn đối chiếu"] = 2
        elif best_status in {"mismatch", "ambiguous"}:
            out.at[idx, "Mức độ tin cậy"] = "D · BCTC gốc chưa khớp rõ"
    print("  🧾 [BCTC gốc] Đối chiếu: " + ", ".join(f"{key}={value:,}" for key, value in totals.items()))
    return out
# --- Kết thúc bộ đối chiếu BCTC gốc ---


# ==============================================================================
# 🛡️ BẮT SIGTERM (CHỐNG TREO) — GIỮ NGUYÊN
# ==============================================================================
_ALL_RECORDS_GLOBAL = []

def _emergency_save(signum, frame):
    print(f"\n⚠️ SIGTERM ({signum})! Lưu khẩn cấp...")
    try:
        if _ALL_RECORDS_GLOBAL:
            df = pd.DataFrame(_ALL_RECORDS_GLOBAL)
            os.makedirs('data', exist_ok=True)
            # Raw provider records can mix int years with year strings. CSV is
            # the safest/fastest emergency format and preserves the partial run.
            if 'Năm' in df.columns:
                df['Năm'] = df['Năm'].map(
                    lambda value: '' if value is None or pd.isna(value) else str(value).strip()
                )
            df.to_csv('data/_emergency_backup.csv', index=False, encoding='utf-8-sig')
            q = len(df[df.get('Loại kỳ') == 'Quý']) if 'Loại kỳ' in df.columns else 0
            print(f"  ✅ Đã lưu CSV khẩn cấp {len(df):,} dòng (Quý: {q:,}); bỏ Parquet để tránh lỗi schema khi đang bị dừng.")
    except Exception as e:
        print(f"  ❌ Lưu khẩn cấp lỗi: {e}")
    # A partial run must remain a failed workflow; do not report success.
    sys.exit(128 + int(signum))

signal.signal(signal.SIGTERM, _emergency_save)
signal.signal(signal.SIGINT, _emergency_save)

# ==============================================================================
# 1. TỪ ĐIỂN KHUNG BÁO CÁO TÀI CHÍNH 4 NGÀNH (GIỮ NGUYÊN 100% + BỔ SUNG)
# ==============================================================================
VAS_WHITELIST = set([
    # --- 1. DOANH NGHIỆP SẢN XUẤT, THƯƠNG MẠI, DỊCH VỤ, BĐS, XÂY DỰNG ---
    "Tài sản ngắn hạn", "Tiền và các khoản tương đương tiền", "Tiền", "Các khoản tương đương tiền",
    "Đầu tư tài chính ngắn hạn", "Chứng khoán kinh doanh", "Dự phòng giảm giá chứng khoán kinh doanh", "Đầu tư nắm giữ đến ngày đáo hạn",
    "Các khoản phải thu ngắn hạn", "Phải thu ngắn hạn của khách hàng", "Trả trước cho người bán ngắn hạn", "Phải thu nội bộ ngắn hạn",
    "Phải thu theo tiến độ kế hoạch hợp đồng xây dựng", "Phải thu về cho vay ngắn hạn", "Phải thu ngắn hạn khác", "Dự phòng phải thu ngắn hạn khó đòi", "Tài sản thiếu chờ xử lý",
    "Hàng tồn kho", "Dự phòng giảm giá hàng tồn kho",
    "Tài sản ngắn hạn khác", "Chi phí trả trước ngắn hạn", "Thuế GTGT được khấu trừ", "Thuế và các khoản khác phải thu Nhà nước", "Giao dịch mua bán lại trái phiếu Chính phủ", "Tài sản ngắn hạn khác",
    "Tài sản dài hạn", "Các khoản phải thu dài hạn", "Phải thu dài hạn của khách hàng", "Trả trước cho người bán dài hạn",
    "Vốn kinh doanh ở đơn vị trực thuộc", "Phải thu nội bộ dài hạn", "Phải thu về cho vay dài hạn", "Phải thu dài hạn khác", "Dự phòng phải thu dài hạn khó đòi",
    "Tài sản cố định", "Tài sản cố định hữu hình", "Nguyên giá", "Hao mòn lũy kế", "Tài sản cố định thuê tài chính", "Tài sản cố định vô hình",
    "Bất động sản đầu tư", "Tài sản dở dang dài hạn", "Chi phí sản xuất, kinh doanh dở dang dài hạn", "Chi phí xây dựng cơ bản dở dang",
    "Đầu tư tài chính dài hạn", "Đầu tư vào công ty con", "Đầu tư vào công ty liên doanh, liên kết", "Đầu tư góp vốn vào đơn vị khác", "Dự phòng đầu tư tài chính dài hạn", "Đầu tư nắm giữ đến ngày đáo hạn",
    "Tài sản dài hạn khác", "Chi phí trả trước dài hạn", "Tài sản thuế thu nhập hoãn lại", "Thiết bị, vật tư, phụ tùng thay thế dài hạn", "Tài sản dài hạn khác", "Lợi thế thương mại",
    "Tổng cộng tài sản", "Báo cáo tình hình tài chính",
    "Nợ phải trả", "Nợ ngắn hạn", "Phải trả người bán ngắn hạn", "Người mua trả tiền trước ngắn hạn", "Thuế và các khoản phải nộp Nhà nước",
    "Phải trả người lao động", "Chi phí phải trả ngắn hạn", "Phải trả nội bộ ngắn hạn", "Phải trả theo tiến độ kế hoạch hợp đồng xây dựng",
    "Doanh thu chưa thực hiện ngắn hạn", "Phải trả ngắn hạn khác", "Vay và nợ thuê tài chính ngắn hạn", "Dự phòng phải trả ngắn hạn",
    "Quỹ khen thưởng, phúc lợi", "Quỹ bình ổn giá", "Giao dịch mua bán lại trái phiếu Chính phủ",
    "Nợ dài hạn", "Phải trả người bán dài hạn", "Người mua trả tiền trước dài hạn", "Chi phí phải trả dài hạn", "Phải trả nội bộ về vốn kinh doanh",
    "Phải trả nội bộ dài hạn", "Doanh thu chưa thực hiện dài hạn", "Phải trả dài hạn khác", "Vay và nợ thuê tài chính dài hạn",
    "Trái phiếu chuyển đổi", "Cổ phiếu ưu đãi", "Thuế thu nhập hoãn lại phải trả", "Dự phòng phải trả dài hạn", "Quỹ phát triển khoa học và công nghệ",
    "Vốn chủ sở hữu", "Vốn góp của chủ sở hữu", "Cổ phiếu phổ thông có quyền biểu quyết", "Cổ phiếu ưu đãi", "Thặng dư vốn cổ phần",
    "Quyền chọn chuyển đổi trái phiếu", "Vốn khác của chủ sở hữu", "Cổ phiếu quỹ", "Chênh lệch đánh giá lại tài sản", "Chênh lệch tỷ giá hối đoái",
    "Quỹ đầu tư phát triển", "Quỹ hỗ trợ sắp xếp doanh nghiệp", "Quỹ khác thuộc vốn chủ sở hữu", "Lợi nhuận sau thuế chưa phân phối",
    "LNST chưa phân phối lũy kế đến cuối kỳ trước", "LNST chưa phân phối kỳ này", "Nguồn vốn đầu tư XDCB", "Lợi ích cổ đông không kiểm soát",
    "Nguồn kinh phí và quỹ khác", "Nguồn kinh phí", "Nguồn kinh phí đã hình thành TSCĐ", "Tổng cộng nguồn vốn",

    "Doanh thu bán hàng và cung cấp dịch vụ", "Các khoản giảm trừ doanh thu",
    "Doanh thu thuần về bán hàng và cung cấp dịch vụ", "Doanh thu thuần",
    "Giá vốn hàng bán", "Lợi nhuận gộp về bán hàng và cung cấp dịch vụ", "Lợi nhuận gộp",
    "Doanh thu hoạt động tài chính", "Chi phí tài chính", "Trong đó: chi phí lãi vay", "Chi phí lãi vay",
    "Phần lãi/lỗ trong công ty liên doanh, liên kết",
    "Chi phí bán hàng", "Chi phí quản lý doanh nghiệp",
    "Lợi nhuận thuần từ hoạt động kinh doanh",
    "Thu nhập khác", "Chi phí khác", "Lợi nhuận khác",
    "Tổng lợi nhuận kế toán trước thuế",
    "Chi phí thuế TNDN hiện hành", "Chi phí thuế TNDN hoãn lại",
    "Lợi nhuận sau thuế TNDN", "Lợi nhuận sau thuế thu nhập doanh nghiệp",
    "LNST của công ty mẹ", "LNST của cổ đông không kiểm soát",
    "Lãi cơ bản trên cổ phiếu", "Lãi suy giảm trên cổ phiếu",

    "Lợi nhuận trước thuế", "Khấu hao TSCĐ và BĐSĐT", "Các khoản dự phòng",
    "Lãi/lỗ chênh lệch tỷ giá do đánh giá lại các khoản mục tiền tệ gốc ngoại tệ", "Lãi/lỗ chênh lệch tỷ giá",
    "Lãi/lỗ từ hoạt động đầu tư", "Các khoản điều chỉnh khác", "Lợi nhuận từ HĐKD trước thay đổi vốn lưu động",
    "Tăng/giảm các khoản phải thu", "Tăng/giảm hàng tồn kho", "Tăng/giảm các khoản phải trả", "Tăng/giảm chi phí trả trước", "Tăng/giảm chứng khoán kinh doanh",
    "Tiền lãi vay đã trả", "Chi phí đi vay đã trả", "Thuế TNDN đã nộp", "Tiền thu khác từ HĐKD", "Tiền chi khác cho HĐKD", "Lưu chuyển tiền thuần từ HĐKD",
    "Tiền thu từ bán hàng, cung cấp dịch vụ và doanh thu khác", "Tiền chi trả người cung cấp hàng hóa, dịch vụ", "Tiền chi trả người lao động",
    "Tiền chi mua sắm, xây dựng TSCĐ và tài sản dài hạn khác", "Tiền thu thanh lý, nhượng bán TSCĐ và tài sản dài hạn khác",
    "Tiền chi cho vay, mua công cụ nợ của đơn vị khác", "Tiền thu hồi cho vay, bán lại công cụ nợ của đơn vị khác",
    "Tiền chi đầu tư góp vốn vào đơn vị khác", "Tiền thu hồi đầu tư góp vốn vào đơn vị khác", "Tiền thu lãi cho vay, cổ tức và lợi nhuận được chia", "Lưu chuyển tiền thuần từ HĐĐT",
    "Tiền thu từ phát hành cổ phiếu, nhận vốn góp của chủ sở hữu", "Tiền trả lại vốn góp, mua lại cổ phiếu đã phát hành", "Tiền thu từ đi vay", "Tiền trả nợ gốc vay", "Tiền trả nợ gốc thuê tài chính",
    "Cổ tức, lợi nhuận đã trả cho chủ sở hữu", "Lưu chuyển tiền thuần từ HĐTC",
    "Lưu chuyển tiền thuần trong kỳ", "Tiền và tương đương tiền đầu kỳ", "Ảnh hưởng của thay đổi tỷ giá quy đổi ngoại tệ", "Tiền và tương đương tiền cuối kỳ",

    # --- 2. NGÂN HÀNG ---
    "Tiền mặt, vàng bạc, đá quý", "Tiền gửi tại Ngân hàng Nhà nước", "Tiền gửi tại và cho vay các tổ chức tín dụng khác",
    "Chứng khoán kinh doanh", "Các công cụ tài chính phái sinh và tài sản tài chính khác", "Cho vay khách hàng",
    "Hoạt động mua nợ", "Chứng khoán đầu tư", "Góp vốn, đầu tư dài hạn", "Tài sản Có khác",
    "Nợ Chính phủ và Ngân hàng Nhà nước", "Tiền gửi và vay các tổ chức tín dụng khác", "Tiền gửi của khách hàng",
    "Công cụ tài chính phái sinh và nợ tài chính khác", "Vốn tài trợ, ủy thác đầu tư", "Phát hành giấy tờ có giá",
    "Vốn điều lệ", "Thu nhập lãi thuần", "Thu nhập từ dịch vụ", "Lãi thuần từ dịch vụ", "Lãi thuần từ ngoại hối và vàng",
    "Lãi thuần từ chứng khoán kinh doanh", "Lãi thuần từ chứng khoán đầu tư", "Thu nhập hoạt động khác", "Chi phí hoạt động (CIR)",
    "Lợi nhuận trước dự phòng rủi ro tín dụng", "Chi phí dự phòng rủi ro tín dụng", "Thu nhập lãi nhận được",
    "Chi phí lãi đã trả", "Thu từ dịch vụ", "Thu nợ đã xóa", "Chi cho nhân viên và quản lý",

    # --- 3. CÔNG TY CHỨNG KHOÁN ---
    "Tài sản tài chính", "Các tài sản tài chính ghi nhận thông qua lãi lỗ (FVTPL)", "Các khoản đầu tư nắm giữ đến ngày đáo hạn (HTM)",
    "Các khoản cho vay (Margin)", "Tài sản tài chính sẵn sàng để bán (AFS)", "Dự phòng suy giảm giá trị",
    "Các khoản phải thu (bán tài sản tài chính, cổ tức và lãi dự thu)", "Phải thu dịch vụ CTCK", "Phải thu lỗi giao dịch",
    "Vay và nợ thuê tài chính", "Vay tài sản tài chính", "Trái phiếu chuyển đổi (cấu phần nợ)", "Trái phiếu phát hành", "Vay Quỹ hỗ trợ thanh toán",
    "Phải trả hoạt động giao dịch chứng khoán", "Nhận ký quỹ, ký cược", "Quỹ dự trữ bổ sung vốn điều lệ", "Quỹ dự phòng tài chính và rủi ro nghiệp vụ",
    "Doanh thu hoạt động", "Lãi từ FVTPL (lãi bán, chênh lệch đánh giá lại, cổ tức và lãi)", "Lãi HTM", "Lãi cho vay và phải thu",
    "Lãi AFS", "Lãi phái sinh phòng ngừa", "Doanh thu môi giới", "Bảo lãnh và đại lý phát hành", "Tư vấn đầu tư", "Lưu ký", "Tư vấn tài chính",
    "Chi phí hoạt động", "Lỗ FVTPL", "Lỗ HTM", "Lỗ AFS khi phân loại lại", "Chi phí dự phòng, xử lý tổn thất và chi phí đi vay của khoản cho vay",
    "Chi phí tự doanh, môi giới, bảo lãnh, tư vấn đầu tư, lưu ký, tư vấn tài chính và dịch vụ khác", "Doanh thu hoạt động tài chính",
    "Lãi tỷ giá", "Cổ tức và lãi tiền gửi", "Lãi bán, thanh lý công ty con, liên kết", "Chi phí tài chính", "Lỗ tỷ giá", "Chi phí lãi vay",
    "Lỗ thanh lý đầu tư", "Dự phòng đầu tư dài hạn", "Chi phí bán hàng", "Chi phí quản lý CTCK", "Kết quả hoạt động",

    # --- 4. BẢO HIỂM ---
    "Tài sản tái bảo hiểm", "Dự phòng phí và dự phòng bồi thường nhượng tái bảo hiểm", "Ký quỹ bảo hiểm",
    "Dự phòng nghiệp vụ", "Dự phòng phí chưa được hưởng", "Dự phòng toán học", "Dự phòng bồi thường", "Dự phòng chia lãi", "Dự phòng đảm bảo cân đối",
    "Phải thu và phải trả hoạt động nhận và nhượng tái bảo hiểm", "Phí bảo hiểm gốc", "Phí nhận tái bảo hiểm", "Phí nhượng tái bảo hiểm",
    "Thay đổi dự phòng phí", "Doanh thu phí bảo hiểm thuần", "Hoa hồng nhượng tái và doanh thu khác", "Doanh thu thuần hoạt động bảo hiểm",
    "Chi bồi thường gốc và nhận tái", "Thu bồi thường nhượng tái", "Thay đổi dự phòng bồi thường", "Chi hoa hồng", "Lợi nhuận gộp bảo hiểm"
])

VAS_WHITELIST.update([
    "Chứng khoán đầu tư giữ đến ngày đáo hạn", "Chứng khoán đầu tư sẵn sàng để bán",
    "Thu nhập lãi và các khoản thu nhập tương tự", "Chi phí lãi và các chi phí tương tự",
    "Thu nhập từ hoạt động dịch vụ", "Chi phí hoạt động dịch vụ", "Lãi thuần từ hoạt động dịch vụ",
    "Lãi thuần từ hoạt động kinh doanh ngoại hối", "Lãi thuần từ mua bán chứng khoán kinh doanh",
    "Lãi thuần từ mua bán chứng khoán đầu tư", "Thu nhập từ hoạt động khác", "Chi phí hoạt động khác",
    "Lãi thuần từ hoạt động khác", "Tổng thu nhập hoạt động", "Dự phòng rủi ro tín dụng",
    "Chi phí bán hàng và quản lý doanh nghiệp", "Tổng chi phí", "Thu nhập lãi",
    "Lợi nhuận trước lãi vay và thuế", "Lợi nhuận trước lãi vay, thuế và khấu hao",
    "Dòng tiền tự do", "Số lượng cổ phiếu bình quân cơ bản", "Số lượng cổ phiếu bình quân pha loãng",
    "Số lượng cổ phiếu phổ thông", "Cổ phiếu đã phát hành", "Số lượng cổ phiếu ròng", "Tổng nợ vay",
    "Tổng lợi nhuận HĐKD như báo cáo", "Khấu hao được điều chỉnh", "Biến động vốn lưu động",
    "Lợi nhuận thuần chuẩn hóa", "Lợi nhuận sau thuế từ hoạt động tiếp tục",
    "Tiền thu từ đi vay dài hạn", "Tiền trả nợ gốc vay dài hạn", "Cho vay khách hàng thuần",
    "Thu nhập phí và hoa hồng", "Tài sản cố định hữu hình thuần", "Nguyên giá tài sản cố định hữu hình",
    "Hao mòn lũy kế tài sản cố định", "Lợi thế thương mại và tài sản vô hình", "Tài sản cố định vô hình khác",
    "Bất động sản khác", "Nhà cửa và vật kiến trúc", "Đất đai và cải tạo đất",
    "Máy móc, thiết bị và phương tiện vận tải", "Xây dựng cơ bản dở dang", "Tài sản quyền sử dụng đất và thuê tài chính",
    "Nguyên liệu, vật liệu tồn kho", "Chi phí sản xuất kinh doanh dở dang", "Thành phẩm tồn kho",
    "Tiền bị hạn chế", "Thuế phải thu", "Thuế phải thu ngắn hạn", "Thuế phải trả", "Thuế phải trả ngắn hạn",
    "Tổng thuế phải trả", "Cổ tức phải trả", "Phải trả khác", "Phải thu ngắn hạn khác", "Phải thu dài hạn khác",
    "Phải trả ngắn hạn khác", "Phải trả dài hạn khác", "Đầu tư ngắn hạn", "Đầu tư dài hạn",
    "Đầu tư vào liên doanh", "Đầu tư vào công ty liên kết", "Đầu tư vào liên doanh theo giá gốc",
    "Đầu tư vào công ty liên kết theo giá gốc", "Thuế thu nhập hoãn lại phải trả ngắn hạn",
    "Thuế thu nhập hoãn lại phải trả dài hạn", "Quỹ phúc lợi nhân viên ngắn hạn", "Quỹ phúc lợi nhân viên và hưu trí",
    "Tiền mặt, tương đương tiền và đầu tư ngắn hạn", "Các khoản thanh toán tiền mặt",
    "Các khoản thanh toán tiền mặt khác từ HĐKD", "Thanh toán cho người lao động",
    "Các khoản thu tiền mặt từ HĐKD", "Các khoản thu tiền mặt khác từ HĐKD",
    "Các khoản thanh toán tiền mặt khác từ HĐ đầu tư", "Các khoản thu tiền mặt khác từ HĐ đầu tư",
    "Các khoản thanh toán tiền mặt khác từ HĐ tài chính", "Các khoản thu tiền mặt khác từ HĐ tài chính",
    "Cổ tức đã nhận", "Thu từ thanh lý tài sản cố định", "Chi mua sắm tài sản cố định",
    "Tổng các khoản mục bất thường (Không gồm lợi thế thương mại)",
    "Lợi nhuận ròng pha loãng phân bổ cho CĐ phổ thông", "Lợi nhuận ròng phân bổ cho cổ đông phổ thông",
    "Tổng chi phí tài chính khác", "Thu nhập/chi phí lãi thuần ngoài HĐKD", "Thu nhập/chi phí khác",
    "Lợi nhuận ròng bất thường", "Lợi nhuận ròng từ hoạt động không liên tục", "Lợi nhuận ròng từ hoạt động liên tục",
    "Chi phí thu nhập đặc biệt", "Chi phí đặc biệt khác", "Xóa sổ", "Tổn thất tài sản và dự phòng",
    "Thuế thu nhập hoãn lại", "Biến động các khoản phải thu", "Biến động hàng tồn kho",
    "Biến động các khoản phải trả", "Biến động phải trả người bán", "Biến động vốn lưu động khác",
    "Chi phí đầu tư tài sản cố định (CapEx)", "Tiền mua hoặc thanh lý tài sản cố định",
    "Tiền mua hoặc bán tài sản vô hình", "Tiền đầu tư góp vốn thuần", "Tiền mua bán công ty con hoặc sáp nhập",
    "Tiền thu từ phát hành nợ vay", "Tiền chi trả nợ gốc vay", "Tiền thu từ phát hành cổ phiếu hoặc bán cổ phiếu quỹ",
    "Cổ tức đã chi trả cho chủ sở hữu", "Ảnh hưởng thay đổi tỷ giá và tiền thuần thay đổi",
    "Lãi / Lỗ từ bán chứng khoán", "Cổ tức cổ phiếu ưu đãi và điều chỉnh khác",
    "Ảnh hưởng thuế từ các khoản mục bất thường", "Thuế suất dùng để tính toán",
    "Lãi / Lỗ từ đánh giá hoặc thanh lý tài sản", "Ảnh hưởng thay đổi tỷ giá hối đoái",
    "Lợi nhuận ròng từ HĐKD liên tục trừ lợi ích CĐ không kiểm soát",
    "Lợi nhuận thuần từ hoạt động tiếp tục và không tiếp tục", "Lợi nhuận sau thuế bao gồm lợi ích cổ đông không kiểm soát",
    "Tổng vốn chủ sở hữu gồm cổ đông không kiểm soát", "Vốn lưu động ròng", "Nợ vay ròng",
    "Chênh lệch đánh giá lại tài sản và chênh lệch tỷ giá", "Các khoản phải trả", "Các khoản phải thu",
    "Phải thu các bên liên quan ngắn hạn", "Tổng tài sản dài hạn", "Tổng nợ phải trả",
    "Lãi / Lỗ chênh lệch tỷ giá hối đoái thuần", "Lãi/lỗ từ chứng khoán đầu tư",
    "Tiền thu từ đi vay dài hạn (thuần)", "Tiền trả nợ gốc vay dài hạn (thuần)",
    "Tiền thu từ đi vay ngắn hạn", "Tiền trả nợ gốc vay ngắn hạn", "Tiền lãi vay đã trả (HĐTC)",
    "Tiền lãi nhận được (HĐĐT)", "Tiền lãi nhận được (HĐKD)", "Thuế TNDN đã nộp (thực nộp)",
    "Thuế được hoàn lại", "Biến động chi phí trả trước", "Các khoản mục phi tiền mặt khác",
    "Tài sản khác", "Nợ phải trả khác",
])

ALIAS_TO_VAS = {
    "Total Assets": "Tổng cộng tài sản", "Current Assets": "Tài sản ngắn hạn", "Total Non Current Assets": "Tài sản dài hạn",
    # Keep cash subcomponents distinct; merging these aliases produced false duplicate labels.
    "Cash And Cash Equivalents": "Tiền và các khoản tương đương tiền", "Cash": "Tiền mặt", "Cash Financial": "Tiền và đầu tư tài chính ngắn hạn",
    "Short Term Investments": "Đầu tư tài chính ngắn hạn", "Other Short Term Investments": "Đầu tư tài chính ngắn hạn",
    "Accounts Receivable": "Phải thu ngắn hạn của khách hàng", "Receivables": "Các khoản phải thu ngắn hạn",
    "Inventory": "Hàng tồn kho", "Net PPE": "Tài sản cố định hữu hình", "Gross PPE": "Nguyên giá", "Accumulated Depreciation": "Hao mòn lũy kế",
    "Investments And Advances": "Đầu tư tài chính dài hạn", "Other Non Current Assets": "Tài sản dài hạn khác",
    "Total Liabilities Net Minority Interest": "Nợ phải trả", "Current Liabilities": "Nợ ngắn hạn", "Accounts Payable": "Phải trả người bán ngắn hạn",
    "Long Term Debt": "Vay và nợ thuê tài chính dài hạn", "Total Equity Gross Minority Interest": "Vốn chủ sở hữu", "Stockholders Equity": "Vốn chủ sở hữu",
    "Retained Earnings": "Lợi nhuận sau thuế chưa phân phối", "Minority Interest": "Lợi ích cổ đông không kiểm soát", "Share Capital": "Vốn góp của chủ sở hữu",
    "Total Revenue": "Doanh thu bán hàng và cung cấp dịch vụ", "Operating Revenue": "Doanh thu thuần", "Cost Of Revenue": "Giá vốn hàng bán", "Cost of Goods Sold": "Giá vốn hàng bán",
    "Gross Profit": "Lợi nhuận gộp", "Operating Income": "Lợi nhuận thuần từ hoạt động kinh doanh", "Net Income": "Lợi nhuận sau thuế TNDN", "Net Income Common Stockholders": "LNST của công ty mẹ",
    "Pretax Income": "Tổng lợi nhuận kế toán trước thuế", "Tax Provision": "Chi phí thuế TNDN hiện hành", "Interest Expense": "Chi phí lãi vay",
    "Basic EPS": "Lãi cơ bản trên cổ phiếu", "Diluted EPS": "Lãi suy giảm trên cổ phiếu", "Operating Cash Flow": "Lưu chuyển tiền thuần từ HĐKD",
    "Cash Flow From Continuing Operating Activities": "Lưu chuyển tiền thuần từ HĐKD", "Investing Cash Flow": "Lưu chuyển tiền thuần từ HĐĐT",
    "Financing Cash Flow": "Lưu chuyển tiền thuần từ HĐTC", "Capital Expenditure": "Tiền chi mua sắm, xây dựng TSCĐ và tài sản dài hạn khác",
    "Depreciation And Amortization": "Khấu hao TSCĐ và BĐSĐT", "Depreciation Amortization Depletion": "Khấu hao TSCĐ và BĐSĐT",
    "Doanh thu thuần HĐKD": "Doanh thu thuần", "Lợi nhuận sau thuế thu nhập doanh nghiệp": "Lợi nhuận sau thuế TNDN", "LNST": "Lợi nhuận sau thuế TNDN",
    "Vốn CSH": "Vốn chủ sở hữu", "Nợ phải trả ngắn hạn": "Nợ ngắn hạn", "Nợ phải trả dài hạn": "Nợ dài hạn", "Lợi nhuận gộp về bán hàng và cung cấp dịch vụ": "Lợi nhuận gộp",
    "Net Interest Income": "Thu nhập lãi thuần", "Gross Loan": "Cho vay khách hàng", "Customer Deposits": "Tiền gửi của khách hàng",
    "Trading Securities": "Chứng khoán kinh doanh", "Held To Maturity Securities": "Chứng khoán đầu tư giữ đến ngày đáo hạn"
}

ALIAS_TO_VAS.update({
    "Depreciation": "Khấu hao TSCĐ và BĐSĐT",
    "Reconciled Depreciation": "Khấu hao TSCĐ và BĐSĐT",
    "Reconciled Cost Of Revenue": "Giá vốn hàng bán",
    "Cost Of Goods Sold": "Giá vốn hàng bán",
    "Total Operating Income As Reported": "Lợi nhuận thuần từ hoạt động kinh doanh",
    "Operating Profit": "Lợi nhuận thuần từ hoạt động kinh doanh",
    "Net Income Including Noncontrolling Interests": "Lợi nhuận sau thuế TNDN",
    "Net Income From Continuing And Discontinued Operation": "Lợi nhuận sau thuế TNDN",
    "Net Income Continuous Operations": "Lợi nhuận sau thuế TNDN",
    "Net Income From Continuing Operation Net Minority Interest": "LNST của công ty mẹ",
    "Net Income From Continuing Operation": "Lợi nhuận sau thuế từ hoạt động tiếp tục",
    "Common Stock Equity": "Vốn chủ sở hữu",
    "Total Equity": "Vốn chủ sở hữu",
    "Capital Stock": "Vốn góp của chủ sở hữu",
    "Common Stock": "Vốn góp của chủ sở hữu",
    "Additional Paid In Capital": "Thặng dư vốn cổ phần",
    "Share Premium": "Thặng dư vốn cổ phần",
    "Treasury Stock": "Cổ phiếu quỹ",
    "Current Debt": "Vay và nợ thuê tài chính ngắn hạn",
    "Current Debt And Capital Lease Obligation": "Vay và nợ thuê tài chính ngắn hạn",
    "Long Term Debt And Capital Lease Obligation": "Vay và nợ thuê tài chính dài hạn",
    "Total Debt": "Tổng nợ vay",
    "Net Debt": "Nợ vay ròng",
    "Available For Sale Securities": "Chứng khoán đầu tư sẵn sàng để bán",
    "Total Deposits": "Tiền gửi của khách hàng",
    "Allowance For Loans And Lease Losses": "Dự phòng rủi ro tín dụng",
    "Provision For Loan Lease And Other Losses": "Chi phí dự phòng rủi ro tín dụng",
    "Purchase Of PPE": "Tiền chi mua sắm, xây dựng TSCĐ và tài sản dài hạn khác",
    "Sale Of PPE": "Tiền thu thanh lý, nhượng bán TSCĐ và tài sản dài hạn khác",
    "Repayment Of Debt": "Tiền trả nợ gốc vay",
    "Issuance Of Debt": "Tiền thu từ đi vay",
    "Long Term Debt Issuance": "Tiền thu từ đi vay dài hạn",
    "Long Term Debt Payments": "Tiền trả nợ gốc vay dài hạn",
    "Cash Dividends Paid": "Cổ tức, lợi nhuận đã trả cho chủ sở hữu",
    "Common Stock Dividend Paid": "Cổ tức, lợi nhuận đã trả cho chủ sở hữu",
    "Beginning Cash Position": "Tiền và tương đương tiền đầu kỳ",
    "End Cash Position": "Tiền và tương đương tiền cuối kỳ",
    "Changes In Cash": "Lưu chuyển tiền thuần trong kỳ",
    "Effect Of Exchange Rate Changes": "Ảnh hưởng của thay đổi tỷ giá quy đổi ngoại tệ",
    "Cash Flow From Continuing Investing Activities": "Lưu chuyển tiền thuần từ HĐĐT",
    "Cash Flow From Continuing Financing Activities": "Lưu chuyển tiền thuần từ HĐTC",
    "Change In Receivables": "Tăng/giảm các khoản phải thu",
    "Change In Inventory": "Tăng/giảm hàng tồn kho",
    "Change In Payables": "Tăng/giảm các khoản phải trả",
    "Change In Payable": "Tăng/giảm các khoản phải trả",
    "Change In Account Payable": "Tăng/giảm các khoản phải trả",
    "Change In Prepaid Assets": "Tăng/giảm chi phí trả trước",
    "Taxes Refund Paid": "Thuế được hoàn lại",
    "Interest Paid Cfo": "Tiền lãi vay đã trả",
    "Interest Received Cfi": "Tiền lãi nhận được (HĐĐT)",
    "Interest Received Cfo": "Tiền lãi nhận được (HĐKD)",
    "Gain Loss On Investment Securities": "Lãi/lỗ từ chứng khoán đầu tư",
    "Net Foreign Currency Exchange Gain": "Lãi / Lỗ chênh lệch tỷ giá hối đoái thuần",
    "Other Assets": "Tài sản khác",
    "Other Liabilities": "Nợ phải trả khác",
    "tổng tài sản": "Tổng cộng tài sản",
    "tổng cộng tài sản": "Tổng cộng tài sản",
    "tổng nợ phải trả": "Nợ phải trả",
    "nợ phải trả và vốn chủ sở hữu": "Tổng cộng nguồn vốn",
    "tổng cộng nợ phải trả và vốn chủ sở hữu": "Tổng cộng nguồn vốn",
    "tổng vốn chủ sở hữu": "Vốn chủ sở hữu",
    "tổng vốn chủ sở hữu gồm cổ đông không kiểm soát": "Vốn chủ sở hữu",
    "vốn góp chủ sở hữu": "Vốn góp của chủ sở hữu",
    "phải thu ngắn hạn khách hàng": "Phải thu ngắn hạn của khách hàng",
    "thuế và các khoản phải nộp nhà nước": "Thuế và các khoản phải nộp Nhà nước",
    "lợi nhuận sau thuế (lợi nhuận ròng)": "Lợi nhuận sau thuế TNDN",
    "lãi cơ bản trên cổ phiếu (basic eps)": "Lãi cơ bản trên cổ phiếu",
    "lãi suy giảm trên cổ phiếu (diluted eps)": "Lãi suy giảm trên cổ phiếu",
    "lưu chuyển tiền thuần từ hoạt động kinh doanh": "Lưu chuyển tiền thuần từ HĐKD",
    "lưu chuyển tiền thuần từ hoạt động kinh doanh tiếp tục": "Lưu chuyển tiền thuần từ HĐKD",
    "lưu chuyển tiền thuần từ hoạt động đầu tư": "Lưu chuyển tiền thuần từ HĐĐT",
    "lưu chuyển tiền thuần từ hoạt động đầu tư tiếp tục": "Lưu chuyển tiền thuần từ HĐĐT",
    "lưu chuyển tiền thuần từ hoạt động tài chính": "Lưu chuyển tiền thuần từ HĐTC",
    "lưu chuyển tiền thuần từ hoạt động tài chính tiếp tục": "Lưu chuyển tiền thuần từ HĐTC",
    "các khoản nợ chính phủ và nhnn việt nam": "Nợ Chính phủ và Ngân hàng Nhà nước",
    "các khoản nợ chính phủ và nhnn": "Nợ Chính phủ và Ngân hàng Nhà nước",
    "nợ chính phủ và nhnn việt nam": "Nợ Chính phủ và Ngân hàng Nhà nước",
    "chi phí quản lý ctck": "Chi phí quản lý CTCK",
    "lãi thuần từ dịch vụ": "Lãi thuần từ hoạt động dịch vụ",
    "thu nhập từ dịch vụ": "Thu nhập từ hoạt động dịch vụ",
    "lãi thuần từ ngoại hối và vàng": "Lãi thuần từ hoạt động kinh doanh ngoại hối",
    "lãi thuần từ chứng khoán kinh doanh": "Lãi thuần từ mua bán chứng khoán kinh doanh",
    "lãi thuần từ chứng khoán đầu tư": "Lãi thuần từ mua bán chứng khoán đầu tư",
    "chi phí hoạt động (cir)": "Chi phí hoạt động",
    "other assets": "Tài sản khác",
    "other liabilities": "Nợ phải trả khác",
})

JUNK_WORDS = {
    'của', 'và', 'hoặc', 'từ', 'cho', 'các', 'tại', 'trong', 'trên', 'dưới', 'là', 'với',
    'theo', 'không', 'có', 'được', 'bị', 'sự', 'cái', 'này', 'kia', 'đó', 'một', 'những',
    'ở', 'về', 'để', 'khi', 'nếu', 'thì', 'mà', 'hay', 'nhưng', 'rất', 'đã', 'sẽ', 'đang',
    'vẫn', 'cũng', 'chỉ', 'tiêu', 'chưa', 'xác', 'định', 'khác', 'tổng', 'ròng',
    'net', 'of', 'the', 'and', 'or', 'total', 'other', 'unknown', 'undefined',
}
JUNK_EXACT = {
    'của', 'và', 'hoặc', 'từ', 'cho', 'các', 'khác', 'tổng', 'ròng', 'net', 'total', 'other',
    'chỉ tiêu chưa xác định', 'nan', 'none', 'null', 'n/a', '-', '', 'undefined', 'unknown',
}

def is_junk_label(s):
    if s is None:
        return True
    t = clean_text(s).lower()
    if len(t) < 2:
        return True
    if t in JUNK_EXACT:
        return True
    if not re.search(r'[a-zà-ỹđ]', t):
        return True
    toks = re.findall(r'[a-zà-ỹđ]+', t)
    if toks and all(w in JUNK_WORDS for w in toks):
        return True
    return False

def _norm_key(s):
    s = unicodedata.normalize('NFC', str(s))
    s = re.sub(r'[\n\r\t]+', ' ', s)
    s = re.sub(r'\s{2,}', ' ', s).strip()
    s = re.sub(r'\s*[\[(]\d+[a-zA-Z]?[\])]\s*$', '', s)
    s = re.sub(r'\s*\(\d+[a-z]?\)\s*$', '', s)
    s = s.rstrip(' :.')
    return s.strip()

def _looks_english(s):
    low = s.lower()
    if re.search(r'[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]', low):
        return False
    return bool(re.search(r'[a-z]', low))

@lru_cache(maxsize=300000)
def _std_cached(metric, rtype):
    s = _norm_key(metric)
    if not s or s.lower() in ('nan', 'none', 'null'):
        return None
    if "Chỉ số thị trường" in rtype or "Chỉ số vĩ mô" in rtype:
        return None if is_junk_label(s) else s
    if s in VAS_WHITELIST:
        return s
    low = s.lower()
    if low in _WHITELIST_LOWER:
        return _WHITELIST_LOWER[low]
    if s in ALIAS_TO_VAS:
        return ALIAS_TO_VAS[s]
    if low in _ALIAS_LOWER:
        return _ALIAS_LOWER[low]
    if s in TRANSLATION_MAP:
        return TRANSLATION_MAP[s]
    if low in _TRANS_LOWER:
        return _TRANS_LOWER[low]
    fixed = fix_truncated_text(s)
    if fixed != s:
        for cand in (fixed, fixed.lower()):
            if cand in VAS_WHITELIST: return fixed
            if cand in _WHITELIST_LOWER: return _WHITELIST_LOWER[cand]
            if cand in ALIAS_TO_VAS: return ALIAS_TO_VAS[cand]
            if cand in _ALIAS_LOWER: return _ALIAS_LOWER[cand]
            if cand in TRANSLATION_MAP: return TRANSLATION_MAP[cand]
            if cand in _TRANS_LOWER: return _TRANS_LOWER[cand]
        s = fixed
        low = s.lower()
    if _looks_english(s):
        t = translate_metric(s)
        if t is None or is_junk_label(t):
            return None
        for cand in (t, t.lower()):
            if cand in VAS_WHITELIST: return t
            if cand in _WHITELIST_LOWER: return _WHITELIST_LOWER[cand]
            if cand in ALIAS_TO_VAS: return ALIAS_TO_VAS[cand]
            if cand in _ALIAS_LOWER: return _ALIAS_LOWER[cand]
        return t
    if is_junk_label(s):
        return None
    return s

def standardize_metric(raw_metric, report_type):
    if raw_metric is None:
        return None
    try:
        if pd.isna(raw_metric):
            return None
    except (TypeError, ValueError):
        pass
    return _std_cached(str(raw_metric), str(report_type))

def force_vietnamese_label(metric, report_type):
    """🆕 v19/v22: CỔNG DỊCH DUY NHẤT — mọi nhãn đi qua đây đều phải là tiếng Việt."""
    std = standardize_metric(metric, report_type)
    if std is None or is_junk_label(std):
        return None
    if _looks_english(std):
        t = translate_metric(std)
        if t is None or is_junk_label(t) or _looks_english(t):
            return None
        std = t
    return std

def sweep_labels(df, label_col='Chỉ tiêu tiếng Việt', type_col='Loại báo cáo'):
    if df is None or df.empty:
        return df, 0
    before = len(df)
    df = df.copy()
    df[label_col] = [force_vietnamese_label(m, rt) for m, rt in zip(df[label_col], df[type_col])]
    df = df.dropna(subset=[label_col])
    df = df[df[label_col].astype(str).str.strip().ne('')]
    return df, before - len(df)

# ==========================================
# 2. API KEY & CÀI ĐẶT THƯ VIỆN (GIỮ NGUYÊN)
# ==========================================
# Không lưu khóa trong mã nguồn; khóa tùy chọn chỉ đọc từ GitHub Secrets / môi trường.
VNSTOCK_API_KEY = os.environ.get("VNSTOCK_API_KEY", "").strip()

try:
    import vnfinancialdata as vnf
except ImportError:
    print("⚙️ Đang cài đặt thư viện vnfinancialdata...")
    os.system("pip install vnfinancialdata --quiet")
    try:
        import vnfinancialdata as vnf
    except ImportError:
        vnf = None

try:
    import yfinance as yf
except ImportError:
    os.system("pip install yfinance --quiet")
    import yfinance as yf

# ==========================================
# 1.5 SUPABASE INTEGRATION (GIỮ KHUNG + 🆕 v22 ENGINE BỀN VỮNG)
# ==========================================
try:
    from supabase import create_client
    HAS_SUPABASE_LIB = True
except ImportError:
    print("⚙️ Đang cài đặt thư viện supabase...")
    os.system("pip install supabase --quiet")
    try:
        from supabase import create_client
        HAS_SUPABASE_LIB = True
    except Exception as e:
        print(f"⚠️ Không thể cài đặt Supabase: {e}")
        HAS_SUPABASE_LIB = False

try:
    import streamlit as st
    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False

def cached(ttl=600):
    if HAS_STREAMLIT:
        try:
            return st.cache_data(ttl=ttl)
        except Exception:
            pass
    def _noop(func):
        return func
    return _noop

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
SUPABASE_TABLE = os.environ.get("SUPABASE_TABLE", "finex_stock_master")
SUPABASE_PRIORITY = os.environ.get("SUPABASE_PRIORITY", "low").lower()
PUSH_TO_SUPABASE = os.environ.get("PUSH_TO_SUPABASE", "true").lower() == "true"
SUPABASE_STORE_PROVENANCE = os.environ.get("SUPABASE_STORE_PROVENANCE", "false").strip().lower() in ("1", "true", "yes", "y")
SUPABASE_ON_CONFLICT = os.environ.get("SUPABASE_ON_CONFLICT", "ticker,report_type,period_type,report_date,item_vn")
PURGE_SUPABASE_BAD = os.environ.get("PURGE_SUPABASE_BAD", "false").strip().lower() in ("1", "true", "yes", "y")
SKIP_VNDIRECT = os.environ.get("SKIP_VNDIRECT", "false").strip().lower() in ("1", "true", "yes", "y")
COVERAGE_REPORT = os.environ.get("COVERAGE_REPORT", "false").strip().lower() in ("1", "true", "yes", "y")

# 🆕 v22: tham số engine upsert chống ConnectionTerminated / GOAWAY HTTP2
UPSERT_BATCH_START = int(os.environ.get("UPSERT_BATCH_START", "200"))
UPSERT_BATCH_MIN = 25
UPSERT_MAX_ATTEMPTS = 6
UPSERT_BATCH_PAUSE = 0.35
UPSERT_MAX_PAYLOAD_BYTES = 600_000
UPSERT_CLIENT_REFRESH_EVERY = 40

STANDARD_COLUMNS = [
    'Mã chứng khoán', 'Tên doanh nghiệp', 'Tên ngành',
    'Loại báo cáo', 'Loại kỳ', 'Năm', 'Ngày kỳ',
    'Chỉ tiêu tiếng Việt', 'Giá trị'
]
DOCUMENT_METADATA_COLUMNS = [
    "Phạm vi báo cáo", "Chế độ kế toán", "Đơn vị tiền tệ", "Đơn vị gốc",
    "Phiên bản BCTC", "Ngày công bố", "Ngày kiểm toán", "Kiểm toán viên",
    "Ý kiến kiểm toán", "Mã tài liệu", "SHA256 tài liệu", "Link báo cáo gốc",
    "Giá trị nguồn", "Cách ghi trong nguồn", "Đơn vị chuẩn", "Ngày bắt đầu kỳ", "Cơ sở kỳ",
    "Trạng thái kiểm toán", "Tình trạng điều chỉnh", "Tên tài liệu nguồn",
    "Loại tài liệu nguồn", "Bảng nguồn", "Trang nguồn",
]

VN_TO_EN_MAP = {
    'Mã chứng khoán': 'ticker',
    'Tên doanh nghiệp': 'company_name',
    'Tên ngành': 'sector',
    'Loại báo cáo': 'report_type',
    'Loại kỳ': 'period_type',
    'Năm': 'year',
    'Ngày kỳ': 'report_date',
    'Chỉ tiêu tiếng Việt': 'item_vn',
    'Giá trị': 'value'
}
EN_TO_VN_MAP = {v: k for k, v in VN_TO_EN_MAP.items()}
PROVENANCE_TO_DB = {
    "Nguồn dữ liệu": "source_name",
    "Nguồn đối chiếu": "source_crosscheck",
    "Thời điểm cào UTC": "retrieved_at_utc",
    "Trạng thái kiểm tra": "quality_status",
    "Số nguồn đối chiếu": "source_count",
}

PRIORITY_MAP = {
    'OFFICIAL_FILING': 0, 'VNDIRECT_BCTC': 10, 'VN_FINANCIAL': 10,
    'INDICES': 15, 'YF_QUARTER': 20, 'YFINANCE': 20, 'VNDIRECT': 20,
    'VPS': 30, 'DAILY': 70, 'COMMUNITY': 80, 'SUPABASE_HIGH': 90, 'SUPABASE': 90,
}

UPSTREAM_SOURCES = (
    "Hugging Face FINEX mirror",
    "vnfinancialdata financial statements",
    "Yahoo Finance via yfinance",
    "TCBS market data",
    "VNDirect Finfo/DChart",
    "VPS market-data endpoint",
)
# Six upstream integrations; the two Hugging Face-hosted datasets are not treated
# as two fully independent confirmations. Supabase is a destination/legacy fallback.
SOURCE_REGISTRY = {
    "DAILY": "Hugging Face · FINEX daily mirror",
    "VN_FINANCIAL": "vnfinancialdata · HSX financial statements",
    "YFINANCE": "Yahoo Finance via yfinance",
    "YF_QUARTER": "Yahoo Finance via yfinance",
    "INDICES": "Yahoo Finance / TCBS / VNDirect",
    "TCBS": "TCBS OpenAPI or legacy market endpoint",
    "VNDIRECT": "VNDirect Finfo/DChart",
    "VNDIRECT_BCTC": "VNDirect Finfo financial statements",
    "VPS": "VPS market-data endpoint",
    "COMMUNITY": "FINEX Community submission · chưa xác minh độc lập",
    "SUPABASE": "Supabase legacy snapshot",
    "SUPABASE_HIGH": "Supabase legacy snapshot",
    "DERIVED": "FINEX derived formula",
}
PROVENANCE_COLUMNS = [
    "Nguồn dữ liệu", "Nguồn đối chiếu", "Thời điểm cào UTC",
    "Trạng thái kiểm tra", "Số nguồn đối chiếu",
    "Nhãn nguồn nguyên bản", "Mã chỉ tiêu nguồn", "Kỳ nguồn",
    "Nhà cung cấp ghi nhận", "URL nguồn", "Mức độ tin cậy",
]
OUTPUT_COLUMNS = STANDARD_COLUMNS + PROVENANCE_COLUMNS
OUTPUT_COLUMNS += DOCUMENT_METADATA_COLUMNS
CROSS_SOURCE_RELATIVE_TOLERANCE = float(os.environ.get("CROSS_SOURCE_RELATIVE_TOLERANCE", "0.10"))
REALTIME_MAX_AGE_DAYS = int(os.environ.get("REALTIME_MAX_AGE_DAYS", "10"))
MIN_TICKER_COVERAGE_RATIO = float(os.environ.get("MIN_TICKER_COVERAGE_RATIO", "0.85"))
MIN_CLEAN_ROWS = int(os.environ.get("MIN_CLEAN_ROWS", "1000"))
REQUIRE_SUPABASE_WRITE = os.environ.get("REQUIRE_SUPABASE_WRITE", "false").strip().lower() in ("1", "true", "yes", "y")

# 🆕 v22: quản lý client tập trung — tạo lại khi dính lỗi mạng
_SUPABASE_STATE = {'client': None}

def init_supabase(force_new=False):
    if not force_new and _SUPABASE_STATE['client'] is not None:
        return _SUPABASE_STATE['client']
    if not HAS_SUPABASE_LIB:
        print("⚠️ [SUPABASE] Thiếu thư viện supabase.")
        return None
    if not SUPABASE_URL or not SUPABASE_KEY:
        print("⚠️ [SUPABASE] Thiếu URL / KEY.")
        return None
    try:
        try:
            from supabase import create_client as _cc, ClientOptions
            opts = None
            try:
                opts = ClientOptions(postgrest_client_timeout=90)
            except Exception:
                opts = None
            _SUPABASE_STATE['client'] = _cc(SUPABASE_URL, SUPABASE_KEY, options=opts) if opts else _cc(SUPABASE_URL, SUPABASE_KEY)
        except Exception:
            from supabase import create_client as _cc
            _SUPABASE_STATE['client'] = _cc(SUPABASE_URL, SUPABASE_KEY)
        print("✅ [SUPABASE] Đã kết nối (client mới).")
        return _SUPABASE_STATE['client']
    except Exception as e:
        print(f"❌ [SUPABASE] Lỗi kết nối: {e}")
        return None

_NETWORK_KEYS = ('connectionterminated', 'connection', 'timeout', 'timed out', 'reset',
                 'broken pipe', 'goaway', 'go away', 'server disconnected', 'protocolerror',
                 'remoteprotocolerror', 'streamid', 'eof', 'closed')

def _is_network_err(e):
    if type(e).__name__ in ('ConnectionTerminated', 'ConnectionError', 'ConnectError', 'ReadError',
                            'WriteError', 'RemoteProtocolError', 'ProtocolError', 'ReadTimeout',
                            'ConnectTimeout', 'PoolTimeout', 'TimeoutException', 'OSError', 'IOError'):
        return True
    s = str(e).lower()
    return any(k in s for k in _NETWORK_KEYS)

def _retry(fn, max_retries=3, backoff=2, label="SUPABASE", refresh_client=False):
    last_err = None
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            last_err = e
            if refresh_client and _is_network_err(e):
                init_supabase(force_new=True)
            if attempt == max_retries - 1: break
            print(f"⚠️ [{label}] Lỗi lần {attempt+1} ({type(e).__name__}), thử lại sau {backoff**attempt}s...")
            time.sleep(backoff ** attempt)
    raise last_err

def _normalize_to_standard(df, fill_company=True):
    if df is None or df.empty: return pd.DataFrame(columns=STANDARD_COLUMNS)
    col_alias = {
        'ticker': 'Mã chứng khoán', 'symbol': 'Mã chứng khoán', 'code': 'Mã chứng khoán',
        'company_name': 'Tên doanh nghiệp', 'company': 'Tên doanh nghiệp',
        'sector': 'Tên ngành', 'industry': 'Tên ngành',
        'report_type': 'Loại báo cáo', 'statement': 'Loại báo cáo',
        'period_type': 'Loại kỳ', 'period': 'Loại kỳ',
        'year': 'Năm', 'date': 'Ngày kỳ', 'report_date': 'Ngày kỳ',
        'item_vn': 'Chỉ tiêu tiếng Việt', 'item': 'Chỉ tiêu tiếng Việt', 'metric': 'Chỉ tiêu tiếng Việt',
        'value': 'Giá trị',
        'source_name': 'Nguồn dữ liệu', 'source_crosscheck': 'Nguồn đối chiếu',
        'retrieved_at_utc': 'Thời điểm cào UTC', 'quality_status': 'Trạng thái kiểm tra',
        'source_count': 'Số nguồn đối chiếu',
        'scope': 'Phạm vi báo cáo', 'statement_scope': 'Phạm vi báo cáo',
        'consolidation_scope': 'Phạm vi báo cáo', 'accounting_regime': 'Chế độ kế toán',
        'currency': 'Đơn vị tiền tệ', 'source_unit': 'Đơn vị gốc',
        'document_version': 'Phiên bản BCTC', 'publication_date': 'Ngày công bố',
        'audit_date': 'Ngày kiểm toán', 'auditor_name': 'Kiểm toán viên',
        'audit_opinion': 'Ý kiến kiểm toán', 'document_id': 'Mã tài liệu',
        'file_hash': 'SHA256 tài liệu', 'document_url': 'Link báo cáo gốc',
    }
    rename = {c: col_alias[str(c).lower()] for c in df.columns if str(c).lower() in col_alias and c not in STANDARD_COLUMNS}
    if rename: df = df.rename(columns=rename)

    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            if col == 'Tên doanh nghiệp' and fill_company and 'Mã chứng khoán' in df.columns:
                df[col] = df['Mã chứng khoán'].apply(lambda x: get_company_profile(x)[0])
            elif col == 'Tên ngành' and fill_company and 'Mã chứng khoán' in df.columns:
                df[col] = df['Mã chứng khoán'].apply(lambda x: get_company_profile(x)[1])
            elif col == 'Loại báo cáo': df[col] = ''
            elif col == 'Loại kỳ': df[col] = 'Không xác định'
            elif col == 'Năm': df[col] = np.nan
            elif col == 'Ngày kỳ': df[col] = ''
            else: df[col] = ''
    for col in DOCUMENT_METADATA_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    # Chỉ suy luận loại dữ liệu từ tên chỉ tiêu; tuyệt đối không gắn ngày hôm nay
    # vào bản ghi thiếu ngày vì sẽ làm dữ liệu cũ trông như dữ liệu mới.
    metric = df['Chỉ tiêu tiếng Việt'].fillna('').astype(str).str.strip().str.lower()
    market_metric = metric.str.contains(r'giá cổ phiếu|giá mở cửa|giá cao nhất|giá thấp nhất|giá đóng cửa|khối lượng giao dịch|cổ phiếu lưu hành|vốn hóa|cổ tức', regex=True)
    missing_report = df['Loại báo cáo'].fillna('').astype(str).str.strip().eq('')
    df.loc[missing_report & market_metric, 'Loại báo cáo'] = 'Chỉ số thị trường, Định giá & Cổ tức'
    missing_period = df['Loại kỳ'].fillna('').astype(str).str.strip().isin(['', 'Không xác định'])
    df.loc[missing_period & market_metric, 'Loại kỳ'] = 'Real-time'
    date_text = df['Ngày kỳ'].fillna('').astype(str).str.strip()
    year_text = df['Năm'].fillna('').astype(str).str.extract(r'(\d{4})', expand=False)
    year_from_date = date_text.str.extract(r'(\d{4})', expand=False)
    df['Năm'] = year_text.fillna(year_from_date)
    missing_date = date_text.eq('') & df['Loại kỳ'].astype(str).eq('Năm')
    annual_year = pd.to_numeric(df['Năm'], errors='coerce')
    df.loc[missing_date & annual_year.notna(), 'Ngày kỳ'] = annual_year[missing_date & annual_year.notna()].astype(int).astype(str) + '-12-31'
    # Preserve existing provenance when reusing the FINEX mirror or Supabase.
    metadata = [c for c in PROVENANCE_COLUMNS if c in df.columns]
    df = classify_dataframe(df)
    return df[STANDARD_COLUMNS + metadata + DOCUMENT_METADATA_COLUMNS].copy()

@cached(ttl=600)
def load_data_from_supabase():
    client = init_supabase()
    if client is None: return pd.DataFrame(columns=STANDARD_COLUMNS)
    def _fetch_all():
        rows, page_size, start = [], 1000, 0
        while True:
            resp = _retry(lambda s=start: client.table(SUPABASE_TABLE).select("*").range(s, s + page_size - 1).execute(),
                          max_retries=3, label="SUPABASE_SELECT", refresh_client=True)
            batch = resp.data or []
            rows.extend(batch)
            if len(batch) < page_size: break
            start += page_size
        return rows
    try:
        all_rows = _retry(_fetch_all, label="SUPABASE", refresh_client=True)
        if not all_rows: return pd.DataFrame(columns=STANDARD_COLUMNS)
        df = pd.DataFrame(all_rows).rename(columns=EN_TO_VN_MAP)
        df = _normalize_to_standard(df, fill_company=False)

        before = len(df)
        df['Giá trị'] = pd.to_numeric(df['Giá trị'], errors='coerce')
        df = df.dropna(subset=['Mã chứng khoán', 'Chỉ tiêu tiếng Việt', 'Giá trị'])
        df['Mã chứng khoán'] = df['Mã chứng khoán'].astype(str).str.strip().str.upper()
        df = df[~df['Mã chứng khoán'].isin(['', 'NAN', 'NONE', 'NULL'])]
        df['Loại báo cáo'] = df['Loại báo cáo'].map(lambda x: TRANSLATION_MAP.get(clean_text(x), clean_text(x)))
        _ky_map = {'quarter': 'Quý', 'quarterly': 'Quý', 'year': 'Năm', 'annual': 'Năm'}
        df['Loại kỳ'] = df['Loại kỳ'].map(lambda x: _ky_map.get(str(x).strip().lower(), x))
        df, n_drop = sweep_labels(df)
        print(f"✅ [SUPABASE] Đã tải {len(df):,} dòng (🧹 lọc bỏ {before - len(df):,} dòng bẩn/Anh/rác).")
        return df
    except Exception as e:
        print(f"❌ [SUPABASE] Lỗi tải: {type(e).__name__}: {e}")
        return pd.DataFrame(columns=STANDARD_COLUMNS)

# 🆕 v22: helpers payload upsert
def _est_bytes(records):
    try:
        return len(json.dumps(records, ensure_ascii=False).encode('utf-8'))
    except Exception:
        return len(records) * 300

def _split_by_size(records, max_bytes):
    if _est_bytes(records) <= max_bytes: return [records]
    out = []
    def rec(chunk):
        if len(chunk) <= 1 or _est_bytes(chunk) <= max_bytes:
            out.append(chunk); return
        mid = len(chunk) // 2
        rec(chunk[:mid]); rec(chunk[mid:])
    rec(records)
    return out

def upsert_to_supabase(df, batch_size=UPSERT_BATCH_START):
    """🆕 v22: upsert bền vững — batch nhỏ, chia theo size, retry + đổi client, KHÔNG fail job."""
    client = init_supabase()
    if client is None: return False
    if df is None or df.empty: return False

    try:
        payload = df.copy()
        payload = payload.dropna(subset=['Mã chứng khoán', 'Giá trị'])
        payload['Mã chứng khoán'] = payload['Mã chứng khoán'].astype(str).str.strip().str.upper()
        payload = payload[payload['Mã chứng khoán'] != '']
        payload = payload[payload['Mã chứng khoán'] != 'NAN']
        payload = payload.rename(columns={**VN_TO_EN_MAP, **PROVENANCE_TO_DB})

        valid_cols = ['ticker', 'company_name', 'sector', 'report_type', 'period_type', 'year', 'report_date', 'item_vn', 'value']
        if SUPABASE_STORE_PROVENANCE:
            valid_cols += list(PROVENANCE_TO_DB.values())
        for col in valid_cols:
            if col not in payload.columns: payload[col] = None

        records = []
        skipped_bad = 0
        for row in payload.to_dict('records'):
            ticker = str(row['ticker']).strip() if pd.notna(row['ticker']) else ''
            if not ticker: continue

            val = pd.to_numeric(row['value'], errors='coerce')
            if pd.isna(val) or not math.isfinite(float(val)): continue

            item = force_vietnamese_label(row['item_vn'], row['report_type'])
            if not item:
                skipped_bad += 1
                continue

            yr = pd.to_numeric(row['year'], errors='coerce')
            if pd.isna(yr):
                m = re.match(r'(\d{4})', str(row['report_date'] or ''))
                yr = int(m.group(1)) if m else datetime.now().year
            yr = int(yr)

            def clean_str(s):
                if pd.isna(s): return None
                s = str(s).strip()
                return s if s else None

            record = {
                'ticker': ticker,
                'company_name': clean_str(row['company_name']),
                'sector': clean_str(row['sector']),
                'report_type': clean_str(row['report_type']),
                'period_type': clean_str(row['period_type']),
                'year': yr,
                'report_date': clean_str(row['report_date']),
                'item_vn': item,
                'value': float(val)
            }
            if SUPABASE_STORE_PROVENANCE:
                source_count_value = pd.to_numeric(row.get("source_count", 0), errors="coerce")
                record.update({
                    "source_name": clean_str(row.get("source_name")),
                    "source_crosscheck": clean_str(row.get("source_crosscheck")),
                    "retrieved_at_utc": clean_str(row.get("retrieved_at_utc")),
                    "quality_status": clean_str(row.get("quality_status")),
                    "source_count": int(source_count_value) if pd.notna(source_count_value) else 0,
                })
            records.append(record)

        total = len(records)
        if skipped_bad:
            print(f"🧹 [SUPABASE] Chặn {skipped_bad:,} dòng rác/trống/Anh trước khi upsert.")
        if total == 0:
            print("⚠️ [SUPABASE] Không có bản ghi hợp lệ sau khi làm sạch.")
            return False

        chunks = []
        for i in range(0, total, batch_size):
            chunks.extend(_split_by_size(records[i:i+batch_size], UPSERT_MAX_PAYLOAD_BYTES))
        done_rows = 0; ok_batches = 0; failed_rows = 0
        print(f"📤 [SUPABASE] Upsert {total:,} bản ghi trong {len(chunks)} batch (≤{UPSERT_MAX_PAYLOAD_BYTES//1000}KB/batch)...")

        qi = 0
        while qi < len(chunks):
            chunk = chunks[qi]; qi += 1
            attempt = 0
            while True:
                try:
                    if SUPABASE_ON_CONFLICT:
                        client.table(SUPABASE_TABLE).upsert(chunk, on_conflict=SUPABASE_ON_CONFLICT).execute()
                    else:
                        client.table(SUPABASE_TABLE).upsert(chunk).execute()
                    ok_batches += 1; done_rows += len(chunk)
                    if ok_batches % 10 == 0 or done_rows == total:
                        print(f"   ✓ {done_rows:,}/{total:,} (batch {len(chunk)})")
                    if ok_batches % UPSERT_CLIENT_REFRESH_EVERY == 0:
                        client = init_supabase(force_new=True)
                    time.sleep(UPSERT_BATCH_PAUSE)
                    break
                except Exception as e:
                    attempt += 1
                    ename = type(e).__name__
                    if attempt > UPSERT_MAX_ATTEMPTS:
                        print(f"  ❌ Batch {len(chunk)} bản ghi lỗi vĩnh viễn: {ename}: {e} (sẽ đẩy lại lần chạy sau)")
                        failed_rows += len(chunk)
                        break
                    if _is_network_err(e):
                        client = init_supabase(force_new=True)
                    sl = str(e).lower()
                    if len(chunk) > UPSERT_BATCH_MIN and (_is_network_err(e) or '413' in sl or 'payload' in sl or 'too large' in sl):
                        mid = len(chunk) // 2
                        chunks.insert(qi, chunk[mid:])
                        chunk = chunk[:mid]
                        print(f"  ↘️ Chia nhỏ batch còn {len(chunk)} bản ghi (lỗi {ename})")
                        continue
                    wait = min(2 ** attempt, 30) + random.uniform(0, 1.5)
                    print(f"  ⚠️ Batch lỗi lần {attempt}/{UPSERT_MAX_ATTEMPTS} ({ename}): thử lại sau {wait:.1f}s")
                    time.sleep(wait)

        print(f"✅ [SUPABASE] Upsert xong {done_rows:,}/{total:,} bản ghi; chưa đẩy được: {failed_rows:,}")
        return done_rows > 0
    except Exception as e:
        print(f"❌ [SUPABASE] Lỗi upsert tổng: {type(e).__name__}: {e}")
        return False

def purge_supabase_bad_rows():
    client = init_supabase()
    if client is None: return
    print("🧽 [SUPABASE] Purge dòng bẩn: value NULL, item_vn rỗng/NULL, nhãn rác, nhãn Anh, nhãn [n]...")
    T = SUPABASE_TABLE

    def _run(label, fn):
        try:
            resp = _retry(fn, max_retries=2, backoff=2, label="SUPABASE_PURGE", refresh_client=True)
            n = len(getattr(resp, 'data', None) or [])
            print(f"   ✓ {label}: xoá {n:,} dòng")
        except Exception as e:
            print(f"   ⚠️ {label}: {type(e).__name__}: {e}")

    _run("value NULL",       lambda: client.table(T).delete().is_('value', 'null').execute())
    _run("item_vn NULL",     lambda: client.table(T).delete().is_('item_vn', 'null').execute())
    _run("item_vn rỗng",     lambda: client.table(T).delete().eq('item_vn', '').execute())
    junk_variants = sorted({j for j in JUNK_EXACT if j} | {j.capitalize() for j in JUNK_EXACT if j} | {j.title() for j in JUNK_EXACT if j})
    _run("nhãn rác (Của...)", lambda: client.table(T).delete().in_('item_vn', junk_variants).execute())
    _run("nhãn 'chưa xác định'", lambda: client.table(T).delete().like('item_vn', '%chưa xác định%').execute())
    _run("nhãn dính [n]",    lambda: client.table(T).delete().like('item_vn', '%[%]').execute())
    en = sorted(_ENGLISH_PURGE)
    for i in range(0, len(en), 40):
        chunk = en[i:i+40]
        _run(f"nhãn tiếng Anh đợt {i//40+1}", lambda c=chunk: client.table(T).delete().in_('item_vn', c).execute())
    print("✅ [SUPABASE] Purge hoàn tất.")

# ==========================================
# 2. TẢI DỮ LIỆU HÀNG NGÀY (GIỮ NGUYÊN)
# ==========================================
DATA_PATH = "du_lieu/dulieu_hang_ngay.csv"
HF_DATA_URL = "https://huggingface.co/datasets/trananhquan2001/finex-vn-dataset/raw/main/dulieu_hang_ngay.csv"

def load_daily_stock_data():
    if os.path.exists(DATA_PATH):
        try: return pd.read_csv(DATA_PATH)
        except Exception: pass
    try: return pd.read_csv(HF_DATA_URL)
    except Exception: return pd.DataFrame()

# ==========================================
# 4. TRANSLATION MAP (GIỮ NGUYÊN 100% + BỔ SUNG ~170 KEY)
# ==========================================
TRANSLATION_MAP = {
    'N s':'Số lượng cổ phiếu ròng','M':'Lợi ích cổ đông không kiểm soát',
    'Tổng khác f giá gốc':'Tổng chi phí khác theo giá gốc',
    'N on ngắn hạn deferred taxes liabilities':'Thuế thu nhập hoãn lại phải trả ngắn hạn',
    'Pensi onand khác post retirement benefit plans ngắn hạn':'Quỹ phúc lợi nhân viên ngắn hạn',
    'Khác payable':'Phải trả khác','Dividends payable':'Cổ tức phải trả',
    'Tổng thuê payable':'Tổng thuế phải trả',
    'Investmentsin joint venturesat cost':'Đầu tư vào liên doanh theo giá gốc',
    'Investmentsin associatesat cost':'Đầu tư vào công ty liên kết theo giá gốc',
    'Khác properties':'Bất động sản khác','Buildings and improvements':'Nhà cửa và vật kiến trúc',
    'Tiền mặt tiền mặt equivalents and short term investments':'Tiền mặt, tương đương tiền và đầu tư ngắn hạn',
    'Taxes receivable':'Thuế phải thu',
    'Investments in joint ventures at cost':'Đầu tư vào liên doanh theo giá gốc',
    'Investments in associates at cost':'Đầu tư vào công ty liên kết theo giá gốc',
    'Non ngắn hạn deferred taxes liabilities':'Thuế thu nhập hoãn lại phải trả ngắn hạn',
    'Non current deferred taxes liabilities':'Thuế thu nhập hoãn lại phải trả dài hạn',
    'Current deferred taxes liabilities':'Thuế thu nhập hoãn lại phải trả ngắn hạn',
    'Other payable':'Phải trả khác','Other payables':'Phải trả khác','Other properties':'Bất động sản khác',
    'Total tax payable':'Tổng thuế phải trả','Total lease payable':'Tổng tiền thuê phải trả',
    'Pension and other post retirement benefit plans current':'Quỹ phúc lợi nhân viên ngắn hạn',
    'Pension and other post-retirement benefit plans current':'Quỹ phúc lợi nhân viên ngắn hạn',
    'Pension and other post retirement benefit plans':'Quỹ phúc lợi nhân viên và hưu trí',
    'Pension and other post-retirement benefit plans':'Quỹ phúc lợi nhân viên và hưu trí',
    'Cash cash equivalents and short term investments':'Tiền mặt, tương đương tiền và đầu tư ngắn hạn',
    'Current tax payable':'Thuế phải trả ngắn hạn','Current tax receivables':'Thuế phải thu ngắn hạn',
    'Investments in joint ventures':'Đầu tư vào liên doanh','Investments in associates':'Đầu tư vào công ty liên kết',
    'Tax payable':'Thuế phải trả','Deferred taxes liabilities':'Thuế thu nhập hoãn lại phải trả',
    'Other current payables':'Phải trả ngắn hạn khác','Other non current payables':'Phải trả dài hạn khác',
    'Other current receivables':'Phải thu ngắn hạn khác','Other non current receivables':'Phải thu dài hạn khác',
    'Net property plant and equipment':'Tài sản cố định hữu hình thuần',
    'Gross property plant and equipment':'Nguyên giá tài sản cố định hữu hình',
    'Property plant and equipment':'Tài sản cố định hữu hình',
    'Accumulated depreciation':'Hao mòn lũy kế tài sản cố định',
    'Other intangible assets':'Tài sản cố định vô hình khác',
    'Goodwill and other intangible assets':'Lợi thế thương mại và tài sản vô hình',
    'Short term investments':'Đầu tư ngắn hạn','Long term investments':'Đầu tư dài hạn',
    'Accounts receivable':'Phải thu khách hàng','Accounts payable':'Phải trả người bán',
    'Retained earnings':'Lợi nhuận sau thuế chưa phân phối','Share premium':'Thặng dư vốn cổ phần',
    'Share capital':'Vốn góp chủ sở hữu','Total equity':'Tổng vốn chủ sở hữu',
    'Minority interest':'Lợi ích cổ đông không kiểm soát',
    'Total Expenses':'Tổng chi phí','Classesof Cash Payments':'Các khoản thanh toán tiền mặt',
    'Other Cash Paymentsfrom Operating Activities':'Các khoản thanh toán tiền mặt khác từ HĐKD',
    'Paymentson Behalfof Employees':'Thanh toán cho người lao động',
    'Classesof Cash Receiptsfrom Operating Activities':'Các khoản thu tiền mặt từ HĐKD',
    'Other Cash Receiptsfrom Operating Activities':'Các khoản thu tiền mặt khác từ HĐKD',
    'Dividends Received Cf':'Cổ tức đã nhận','Sale Of PPE':'Thu từ thanh lý tài sản cố định',
    'Purchase Of PPE':'Chi mua sắm tài sản cố định',
    'Total Unusual Items Excluding Goodwill':'Tổng các khoản mục bất thường (Không gồm lợi thế thương mại)',
    'Diluted NI Availto Com Stockholders':'Lợi nhuận ròng pha loãng phân bổ cho CĐ phổ thông',
    'Other Cash Paymentsfrom Investing Activities':'Các khoản thanh toán tiền mặt khác từ HĐ đầu tư',
    'Other Cash Receiptsfrom Investing Activities':'Các khoản thu tiền mặt khác từ HĐ đầu tư',
    'Other Cash Paymentsfrom Financing Activities':'Các khoản thanh toán tiền mặt khác từ HĐ tài chính',
    'Other Cash Receiptsfrom Financing Activities':'Các khoản thu tiền mặt khác từ HĐ tài chính',
    'Classesof Cash Paymentsfrom Investing Activities':'Các khoản thanh toán tiền mặt từ HĐ đầu tư',
    'Classesof Cash Receiptsfrom Investing Activities':'Các khoản thu tiền mặt từ HĐ đầu tư',
    'Classesof Cash Paymentsfrom Financing Activities':'Các khoản thanh toán tiền mặt từ HĐ tài chính',
    'Classesof Cash Receiptsfrom Financing Activities':'Các khoản thu tiền mặt từ HĐ tài chính',
    'Diluted NI Available to Com Stockholders':'Lợi nhuận ròng pha loãng phân bổ cho CĐ phổ thông',
    'Net Income from Continuing Operation Net Minority Interest':'Lợi nhuận ròng từ HĐKD liên tục trừ lợi ích CĐ không kiểm soát',
    'Total Unusual Items Excluding Good':'Tổng các khoản mục bất thường (Không gồm lợi thế thương mại)',
    'Net Income Common Stockholders':'Lợi nhuận ròng phân bổ cho cổ đông phổ thông',
    'Total Other Finance Cost':'Tổng chi phí tài chính khác',
    'Net Non Operating Interest Income Expense':'Thu nhập/chi phí lãi thuần ngoài HĐKD',
    'Other Income Expense':'Thu nhập/chi phí khác','Total Operating Income As Reported':'Tổng lợi nhuận HĐKD như báo cáo',
    'Reconciled Depreciation':'Khấu hao được điều chỉnh','Net Income Extraordinary':'Lợi nhuận ròng bất thường',
    'Net Income Discontinuous Operations':'Lợi nhuận ròng từ hoạt động không liên tục',
    'Net Income Continuous Operations':'Lợi nhuận ròng từ hoạt động liên tục',
    'Minority Interests':'Lợi ích cổ đông không kiểm soát','Special Income Charges':'Chi phí thu nhập đặc biệt',
    'Other Special Charges':'Chi phí đặc biệt khác','Write Off':'Xóa sổ',
    'Balance_Sheet':'Bảng cân đối kế toán','Income_Statement':'Báo cáo kết quả kinh doanh',
    'Cash_Flow':'Báo cáo lưu chuyển tiền tệ','Market_Metrics':'Chỉ số thị trường, Định giá & Cổ tức',
    'Ordinary Shares Number':'Số lượng cổ phiếu phổ thông','Share Issued':'Cổ phiếu đã phát hành',
    'Total Assets':'Tổng tài sản','Current Assets':'Tài sản ngắn hạn',
    'Cash And Cash Equivalents':'Tiền và các khoản tương đương tiền','Cash Financial':'Tiền và đầu tư tài chính ngắn hạn',
    'Cash Equivalents':'Các khoản tương đương tiền','Cash':'Tiền mặt',
    'Other Short Term Investments':'Đầu tư tài chính ngắn hạn khác','Receivables':'Các khoản phải thu',
    'Accounts Receivable':'Phải thu ngắn hạn khách hàng','Allowance For Doubtful Accounts Receivable':'Dự phòng phải thu ngắn hạn khó đòi',
    'Due From Related Parties Current':'Phải thu các bên liên quan ngắn hạn','Other Receivables':'Các khoản phải thu ngắn hạn khác',
    'Inventory':'Hàng tồn kho','Raw Materials':'Nguyên liệu, vật liệu tồn kho',
    'Work In Process':'Chi phí sản xuất kinh doanh dở dang','Finished Goods':'Thành phẩm tồn kho',
    'Prepaid Assets':'Chi phí trả trước ngắn hạn','Restricted Cash':'Tiền bị hạn chế',
    'Total Non Current Assets':'Tổng tài sản dài hạn','Net PPE':'Tài sản cố định thuần',
    'Gross PPE':'Nguyên giá tài sản cố định','Accumulated Depreciation':'Hao mòn lũy kế tài sản cố định',
    'Machinery Furniture Equipment':'Máy móc, thiết bị và phương tiện vận tải','Land And Improvements':'Đất đai và cải tạo đất',
    'Properties':'Bất động sản','Leases':'Tài sản quyền sử dụng đất và thuê tài chính',
    'Construction In Progress':'Xây dựng cơ bản dở dang','Goodwill And Other Intangible Assets':'Lợi thế thương mại và tài sản vô hình',
    'Goodwill':'Lợi thế thương mại','Other Intangible Assets':'Tài sản cố định vô hình khác',
    'Investments And Advances':'Đầu tư tài chính dài hạn','Investment in Financial Assets':'Đầu tư tài chính dài hạn',
    'Held To Maturity Securities':'Chứng khoán giữ đến ngày đáo hạn','Available For Sale Securities':'Chứng khoán sẵn sàng để bán',
    'Investment Properties':'Bất động sản đầu tư','Other Non Current Assets':'Tài sản dài hạn khác',
    'Deferred Tax Assets':'Tài sản thuế thu nhập hoãn lại',
    'Current Liabilities':'Nợ ngắn hạn','Current Debt':'Vay và nợ thuê tài chính ngắn hạn',
    'Payables':'Các khoản phải trả','Accounts Payable':'Phải trả người bán ngắn hạn',
    'Taxes Payable':'Thuế và các khoản phải nộp nhà nước','Accrued Liabilities':'Chi phí phải trả ngắn hạn',
    'Pension and Other Post-Retirement Benefit Plans Current':'Quỹ phúc lợi nhân viên ngắn hạn',
    'Other Current Liabilities':'Phải trả, phải nộp ngắn hạn khác','Total Liabilities Net Minority Interest':'Tổng nợ phải trả',
    'Total Non Current Liabilities Net Minority Interest':'Nợ dài hạn','Long Term Debt':'Vay và nợ thuê tài chính dài hạn',
    'Total Debt':'Tổng nợ vay','Net Debt':'Nợ vay ròng','Deferred Revenue':'Doanh thu chưa thực hiện dài hạn',
    'Deferred Tax Liabilities':'Thuế thu nhập hoãn lại phải trả','Other Non Current Liabilities':'Nợ dài hạn khác',
    'Stockholders Equity':'Vốn chủ sở hữu','Capital Stock':'Vốn góp chủ sở hữu','Common Stock':'Cổ phiếu phổ thông',
    'Retained Earnings':'Lợi nhuận sau thuế chưa phân phối','Additional Paid In Capital':'Thặng dư vốn cổ phần',
    'Gains Losses Not Affecting Retained Earnings':'Chênh lệch đánh giá lại tài sản và chênh lệch tỷ giá',
    'Minority Interest':'Lợi ích cổ đông không kiểm soát','Total Equity Gross Minority Interest':'Tổng vốn chủ sở hữu gồm cổ đông không kiểm soát',
    'Working Capital':'Vốn lưu động ròng',
    'Total Revenue':'Tổng doanh thu','Operating Revenue':'Doanh thu thuần',
    'Cost Of Revenue':'Giá vốn hàng bán','Gross Profit':'Lợi nhuận gộp',
    'Operating Expense':'Chi phí hoạt động','Selling General And Administration':'Chi phí bán hàng và quản lý doanh nghiệp',
    'Selling And Marketing Expense':'Chi phí bán hàng','General And Administrative Expense':'Chi phí quản lý doanh nghiệp',
    'Research And Development':'Chi phí nghiên cứu và phát triển','Other Operating Expenses':'Chi phí hoạt động khác',
    'Operating Income':'Lợi nhuận thuần từ hoạt động kinh doanh','Net Interest Income':'Thu nhập lãi thuần',
    'Interest Expense':'Chi phí lãi vay','Interest Income':'Thu nhập lãi',
    'EBIT':'Lợi nhuận trước lãi vay và thuế (EBIT)','EBITDA':'Lợi nhuận trước lãi vay, thuế và khấu hao (EBITDA)',
    'Normalized EBITDA':'Lợi nhuận trước lãi vay, thuế, khấu hao chuẩn hóa',
    'Normalized Income':'Lợi nhuận thuần chuẩn hóa','Pretax Income':'Lợi nhuận kế toán trước thuế',
    'Tax Provision':'Chi phí thuế thu nhập doanh nghiệp','Net Income':'Lợi nhuận sau thuế (Lợi nhuận ròng)',
    'Net Income Including Noncontrolling Interests':'Lợi nhuận sau thuế bao gồm lợi ích cổ đông không kiểm soát',
    'Net Income From Continuing Operation':'Lợi nhuận sau thuế từ hoạt động tiếp tục',
    'Net Income From Continuing And Discontinued Operation':'Lợi nhuận thuần từ hoạt động tiếp tục và không tiếp tục',
    'Tax Effect Of Unusual Items':'Ảnh hưởng thuế từ các khoản mục bất thường','Tax Rate For Calcs':'Thuế suất dùng để tính toán',
    'Gain On Sale Of Security':'Lãi / Lỗ từ bán chứng khoán','Other Under Preferred Stock Dividend':'Cổ tức cổ phiếu ưu đãi và điều chỉnh khác',
    'Basic EPS':'Lãi cơ bản trên cổ phiếu (Basic EPS)','Diluted EPS':'Lãi suy giảm trên cổ phiếu (Diluted EPS)',
    'Diluted Average Shares':'Số lượng cổ phiếu bình quân pha loãng','Basic Average Shares':'Số lượng cổ phiếu bình quân cơ bản',
    'Operating Cash Flow':'Lưu chuyển tiền thuần từ hoạt động kinh doanh',
    'Cash Flow From Continuing Operating Activities':'Lưu chuyển tiền thuần từ hoạt động kinh doanh tiếp tục',
    'Depreciation Amortization Depletion':'Khấu hao tài sản cố định và phân bổ',
    'Depreciation And Amortization':'Khấu hao và phân bổ','Asset Impairment Charge':'Tổn thất tài sản và dự phòng',
    'Deferred Income Tax':'Thuế thu nhập hoãn lại','Change In Working Capital':'Biến động vốn lưu động',
    'Change In Receivables':'Biến động các khoản phải thu','Change In Inventory':'Biến động hàng tồn kho',
    'Change In Payables':'Biến động các khoản phải trả','Change In Account Payable':'Biến động phải trả người bán',
    'Change In Other Working Capital':'Biến động vốn lưu động khác',
    'Investing Cash Flow':'Lưu chuyển tiền thuần từ hoạt động đầu tư',
    'Cash Flow From Continuing Investing Activities':'Lưu chuyển tiền thuần từ hoạt động đầu tư tiếp tục',
    'Capital Expenditure':'Chi phí đầu tư tài sản cố định (CapEx)','Net PPE Purchase And Sale':'Tiền mua hoặc thanh lý tài sản cố định',
    'Net Intangibles Purchase And Sale':'Tiền mua hoặc bán tài sản vô hình','Net Investment Purchase And Sale':'Tiền đầu tư góp vốn thuần',
    'Net Business Purchase And Sale':'Tiền mua bán công ty con hoặc sáp nhập','Free Cash Flow':'Dòng tiền tự do (FCF)',
    'Financing Cash Flow':'Lưu chuyển tiền thuần từ hoạt động tài chính',
    'Cash Flow From Continuing Financing Activities':'Lưu chuyển tiền thuần từ hoạt động tài chính tiếp tục',
    'Issuance Of Debt':'Tiền thu từ phát hành nợ vay','Repayment Of Debt':'Tiền chi trả nợ gốc vay',
    'Net Common Stock Issuance':'Tiền thu từ phát hành cổ phiếu hoặc bán cổ phiếu quỹ',
    'Cash Dividends Paid':'Cổ tức đã chi trả cho chủ sở hữu','Beginning Cash Position':'Tiền và tương đương tiền đầu kỳ',
    'End Cash Position':'Tiền và tương đương tiền cuối kỳ','Changes In Cash':'Ảnh hưởng thay đổi tỷ giá và tiền thuần thay đổi',
    'Current Price':'Giá cổ phiếu hiện tại','Shares Outstanding':'Tổng số lượng cổ phiếu lưu hành',
    'Market Capitalization':'Vốn hóa thị trường','Trailing EPS':'EPS cơ bản 4 quý gần nhất (Trailing EPS)',
    'Forward EPS':'EPS dự phóng (Forward EPS)','Dividend Yield':'Tỷ suất cổ tức (% Dividend Yield)',
    'Dividend Rate':'Cổ tức tiền mặt trên mỗi cổ phiếu','Trailing P/E':'Hệ số P/E cơ bản (Trailing P/E)',
    'Forward P/E':'Hệ số P/E dự phóng (Forward P/E)','Price To Book':'Hệ số P/B (Price to Book)',
    'Book Value':'Giá trị sổ sách mỗi cổ phiếu (BVPS)','Return On Equity':'Lợi nhuận trên vốn chủ sở hữu (ROE)',
    'Return On Assets':'Lợi nhuận trên tổng tài sản (ROA)','Profit Margins':'Biên lợi nhuận ròng (%)',
    'Gross Margins':'Biên lợi nhuận gộp (%)','Historical Dividend Cash':'Lịch sử trả cổ tức bằng tiền (VND/Cổ phiếu)'
}

TRANSLATION_MAP.update({
    'Depreciation': 'Khấu hao TSCĐ và BĐSĐT',
    'Reconciled Cost Of Revenue': 'Giá vốn hàng bán (điều chỉnh)',
    'Securities Amortization': 'Phân bổ chứng khoán',
    'Amortization Of Securities': 'Phân bổ chứng khoán',
    'Amortization Of Intangibles': 'Phân bổ tài sản vô hình',
    'Gain Loss On Investment Securities': 'Lãi/lỗ từ chứng khoán đầu tư',
    'Gain On Investment Securities': 'Lãi từ chứng khoán đầu tư',
    'Loss On Investment Securities': 'Lỗ từ chứng khoán đầu tư',
    'Unrealized Gain Loss On Investment Securities': 'Lãi/lỗ chưa thực hiện từ chứng khoán đầu tư',
    'Realized Gain Loss On Investment Securities': 'Lãi/lỗ đã thực hiện từ chứng khoán đầu tư',
    'Net Foreign Currency Exchange Gain': 'Lãi / Lỗ chênh lệch tỷ giá hối đoái thuần',
    'Foreign Currency Exchange Gains Losses': 'Lãi/lỗ chênh lệch tỷ giá hối đoái',
    'Gain On Sale Of PPE': 'Lãi từ thanh lý tài sản cố định',
    'Gain On Sale Of Business': 'Lãi từ bán công ty con',
    'Earnings Losses From Equity Investments': 'Lãi/lỗ từ đầu tư góp vốn',
    'Earnings From Equity Interest': 'Lãi từ công ty liên kết',
    'Earnings From Equity Interest Net Of Tax': 'Lãi từ công ty liên kết (sau thuế)',
    'Total Unusual Items': 'Tổng các khoản mục bất thường',
    'Impairment Of Capital Assets': 'Tổn thất tài sản cố định',
    'Restructuring And Mergern Acquisition': 'Chi phí tái cấu trúc và sáp nhập',
    'Restructuring And Mergers Acquisition': 'Chi phí tái cấu trúc và sáp nhập',
    'Stock Based Compensation': 'Chi phí cổ phiếu thưởng cho nhân viên',
    'Share Based Compensation': 'Chi phí cổ phiếu thưởng cho nhân viên',
    'Excess Tax Benefit From Stock Based Compensation': 'Ưu đãi thuế vượt trội từ cổ phiếu thưởng',
    'Provisionand Write Offof Assets': 'Dự phòng và xóa sổ tài sản',
    'Provision For Doubtful Accounts': 'Dự phòng phải thu khó đòi',
    'Net Issuance Payments Of Debt': 'Tiền vay/trả nợ gốc thuần',
    'Net Long Term Debt Issuance': 'Tiền thu từ đi vay dài hạn (thuần)',
    'Long Term Debt Issuance': 'Tiền thu từ đi vay dài hạn',
    'Long Term Debt Payments': 'Tiền trả nợ gốc vay dài hạn',
    'Net Short Term Debt Issuance': 'Tiền thu từ đi vay ngắn hạn (thuần)',
    'Short Term Debt Issuance': 'Tiền thu từ đi vay ngắn hạn',
    'Short Term Debt Payments': 'Tiền trả nợ gốc vay ngắn hạn',
    'Interest Received Cfi': 'Tiền lãi nhận được (HĐĐT)',
    'Interest Received Cfo': 'Tiền lãi nhận được (HĐKD)',
    'Interest Paid Cfo': 'Tiền lãi vay đã trả',
    'Interest Paid Cff': 'Tiền lãi vay đã trả (HĐTC)',
    'Interest Paid Supplemental Data': 'Tiền lãi vay đã trả (bổ sung)',
    'Income Tax Paid Supplemental Data': 'Thuế TNDN đã nộp (bổ sung)',
    'Taxes Refund Paid': 'Thuế được hoàn lại',
    'Tax Paid': 'Thuế đã nộp',
    'Dividends Paid Cfo': 'Cổ tức đã trả (HĐKD)',
    'Dividends Received Cfo': 'Cổ tức đã nhận (HĐKD)',
    'Dividend Received Cfi': 'Cổ tức đã nhận (HĐĐT)',
    'Dividends Paid': 'Cổ tức đã trả',
    'Dividends Received': 'Cổ tức đã nhận',
    'Common Stock Dividend Paid': 'Cổ tức đã trả cho cổ đông phổ thông',
    'Preferred Stock Dividend Paid': 'Cổ tức đã trả cho cổ đông ưu đãi',
    'Change In Payable': 'Biến động các khoản phải trả',
    'Change In Payables And Accrued Expense': 'Biến động phải trả và chi phí phải trả',
    'Change In Accrued Expense': 'Biến động chi phí phải trả',
    'Change In Prepaid Assets': 'Biến động chi phí trả trước',
    'Change In Other Current Assets': 'Biến động tài sản ngắn hạn khác',
    'Change In Other Current Liabilities': 'Biến động nợ ngắn hạn khác',
    'Change In Tax Payable': 'Biến động thuế phải trả',
    'Change In Dividend Payable': 'Biến động cổ tức phải trả',
    'Other Non Cash Items': 'Các khoản mục phi tiền mặt khác',
    'Other Cash Adjustment Inside Changein Cash': 'Điều chỉnh tiền khác trong biến động tiền',
    'Other Cash Adjustment Outside Changein Cash': 'Điều chỉnh tiền khác ngoài biến động tiền',
    'Effect Of Exchange Rate Changes': 'Ảnh hưởng của thay đổi tỷ giá quy đổi ngoại tệ',
    'Purchase Of Investment': 'Tiền chi đầu tư góp vốn',
    'Sale Of Investment': 'Tiền thu hồi đầu tư góp vốn',
    'Purchase Of Business': 'Tiền mua công ty con',
    'Sale Of Business': 'Tiền bán công ty con',
    'Common Stock Issuance': 'Tiền thu từ phát hành cổ phiếu',
    'Common Stock Repurchase': 'Tiền mua lại cổ phiếu quỹ',
    'Repurchase Of Capital Stock': 'Tiền mua lại cổ phiếu quỹ',
    'Issuance Of Capital Stock': 'Tiền thu từ phát hành cổ phiếu',
    'Net Other Financing Charges': 'Chi phí tài chính khác thuần',
    'Net Other Investing Changes': 'Biến động đầu tư khác thuần',
    'Total Expenses': 'Tổng chi phí',
    'Rent And Landing Fees': 'Chi phí thuê mặt bằng',
    'Insurance And Claims': 'Chi phí bảo hiểm và bồi thường',
    'Salaries And Wages': 'Chi phí lương và nhân công',
    'Other Gand A': 'Chi phí quản lý doanh nghiệp khác',
    'Other G And A': 'Chi phí quản lý doanh nghiệp khác',
    'Interest Income Non Operating': 'Thu nhập lãi ngoài hoạt động',
    'Interest Expense Non Operating': 'Chi phí lãi ngoài hoạt động',
    'Net Non Operating Interest Income Expense': 'Thu nhập/chi phí lãi thuần ngoài HĐKD',
    'Total Other Income Expense Net': 'Tổng thu nhập/chi phí khác thuần',
    'Provision For Loan Lease And Other Losses': 'Chi phí dự phòng rủi ro tín dụng',
    'Net Fee And Commission Income': 'Lãi thuần từ hoạt động dịch vụ',
    'Net Commission Income': 'Lãi thuần từ hoạt động dịch vụ',
    'Fees And Commissions': 'Thu nhập phí và hoa hồng',
    'Net Investment Income': 'Lãi thuần từ đầu tư',
    'Trading Gain Loss': 'Lãi/lỗ từ hoạt động tự doanh',
    'Net Realized Gain Loss On Investments': 'Lãi/lỗ đã thực hiện từ đầu tư',
    'Treasury Shares Number': 'Số lượng cổ phiếu quỹ',
    'Capital Lease Obligations': 'Nợ thuê tài chính',
    'Current Capital Lease Obligation': 'Nợ thuê tài chính ngắn hạn',
    'Long Term Capital Lease Obligation': 'Nợ thuê tài chính dài hạn',
    'Current Debt And Capital Lease Obligation': 'Vay và nợ thuê tài chính ngắn hạn',
    'Long Term Debt And Capital Lease Obligation': 'Vay và nợ thuê tài chính dài hạn',
    'Current Provisions': 'Dự phòng phải trả ngắn hạn',
    'Non Current Provisions': 'Dự phòng phải trả dài hạn',
    'Long Term Provisions': 'Dự phòng phải trả dài hạn',
    'Employee Benefits': 'Phải trả người lao động',
    'Current Employee Benefits': 'Phải trả người lao động ngắn hạn',
    'Non Current Employee Benefits': 'Phải trả người lao động dài hạn',
    'Long Term Employee Benefit Liabilities': 'Phải trả phúc lợi nhân viên dài hạn',
    'Non Current Pension And Other Postretirement Benefit Plans': 'Quỹ phúc lợi nhân viên và hưu trí dài hạn',
    'Tradeand Other Payables Non Current': 'Phải trả thương mại và khác dài hạn',
    'Trade And Other Payables Non Current': 'Phải trả thương mại và khác dài hạn',
    'Non Current Deferred Taxes Liabilities': 'Thuế thu nhập hoãn lại phải trả dài hạn',
    'Non Current Deferred Taxes Assets': 'Tài sản thuế thu nhập hoãn lại dài hạn',
    'Non Current Deferred Revenue': 'Doanh thu chưa thực hiện dài hạn',
    'Non Current Deferred Liabilities': 'Nợ hoãn lại dài hạn',
    'Non Current Accrued Expenses': 'Chi phí phải trả dài hạn',
    'Non Current Note Receivables': 'Phải thu theo giấy nợ dài hạn',
    'Non Current Accounts Receivable': 'Phải thu khách hàng dài hạn',
    'Non Current Prepaid Assets': 'Chi phí trả trước dài hạn',
    'Current Deferred Taxes Assets': 'Tài sản thuế thu nhập hoãn lại ngắn hạn',
    'Current Deferred Taxes Liabilities': 'Thuế thu nhập hoãn lại phải trả ngắn hạn',
    'Current Deferred Revenue': 'Doanh thu chưa thực hiện ngắn hạn',
    'Current Deferred Liabilities': 'Nợ hoãn lại ngắn hạn',
    'Current Accrued Expenses': 'Chi phí phải trả ngắn hạn',
    'Current Notes Receivable': 'Phải thu theo giấy nợ ngắn hạn',
    'Current Prepaid Assets': 'Chi phí trả trước ngắn hạn',
    'Line Of Credit': 'Hạn mức tín dụng',
    'Commercial Paper': 'Thương phiếu',
    'Other Current Borrowings': 'Vay ngắn hạn khác',
    'Other Non Current Borrowings': 'Vay dài hạn khác',
    'Derivative Product Liabilities': 'Nợ công cụ phái sinh',
    'Derivative Assets': 'Tài sản phái sinh',
    'Hedging Assets Current': 'Tài sản phòng ngừa rủi ro ngắn hạn',
    'Hedging Assets Non Current': 'Tài sản phòng ngừa rủi ro dài hạn',
    'Assets Held For Sale Current': 'Tài sản nắm giữ để bán ngắn hạn',
    'Liabilities Held For Sale Current': 'Nợ gắn với tài sản nắm giữ để bán',
    'Assets Held For Sale': 'Tài sản nắm giữ để bán',
    'Liabilities Held For Sale': 'Nợ gắn với tài sản nắm giữ để bán',
    'Restricted Investments': 'Đầu tư bị hạn chế',
    'Cash Cash Equivalents And Short Term Investments': 'Tiền, tương đương tiền và đầu tư ngắn hạn',
    'Total Money Market Investments': 'Tổng đầu tư thị trường tiền tệ',
    'Money Market Investments': 'Đầu tư thị trường tiền tệ',
    'Financial Assets': 'Tài sản tài chính',
    'Financial Assets Designatedas Fair Value Through Profitor Loss Total': 'Tài sản tài chính ghi nhận qua lãi lỗ (FVTPL)',
    'Loans Receivable': 'Các khoản cho vay phải thu',
    'Gross Loan': 'Cho vay khách hàng (gộp)',
    'Net Loan': 'Cho vay khách hàng thuần',
    'Allowance For Loans And Lease Losses': 'Dự phòng rủi ro tín dụng',
    'Securities And Investments': 'Chứng khoán và đầu tư',
    'Long Term Equity Investment': 'Đầu tư góp vốn dài hạn',
    'Investmentsin Subsidiariesat Cost': 'Đầu tư vào công ty con theo giá gốc',
    'Investments In Subsidiaries': 'Đầu tư vào công ty con',
    'Investments In Associates': 'Đầu tư vào công ty liên kết',
    'Investments In Joint Ventures': 'Đầu tư vào liên doanh',
    'Other Investments': 'Đầu tư khác',
    'Gross Accounts Receivable': 'Phải thu khách hàng (gộp)',
    'Due From Related Parties Non Current': 'Phải thu các bên liên quan dài hạn',
    'Accrued Interest Receivable': 'Lãi dự thu',
    'Dividends Receivable': 'Cổ tức phải thu',
    'Inventories Adjustments Allowances': 'Dự phòng giảm giá hàng tồn kho',
    'Other Inventories': 'Hàng tồn kho khác',
    'Preferred Stock': 'Cổ phiếu ưu đãi',
    'Treasury Stock': 'Cổ phiếu quỹ',
    'Other Equity Adjustments': 'Điều chỉnh vốn chủ sở hữu khác',
    'Foreign Currency Translation Adjustments': 'Chênh lệch tỷ giá quy đổi báo cáo',
    'Unrealized Gain Loss': 'Lãi/lỗ chưa thực hiện',
    'Fixed Assets Revaluation Reserve': 'Quỹ đánh giá lại tài sản cố định',
    'Minimum Pension Liabilities': 'Nợ lương hưu tối thiểu',
    'Common Stock Equity': 'Vốn chủ sở hữu phổ thông',
    'Total Capitalization': 'Tổng vốn hóa sổ sách',
    'Tangible Book Value': 'Giá trị sổ sách hữu hình',
    'Invested Capital': 'Vốn đầu tư',
    'Net Tangible Assets': 'Tài sản hữu hình thuần',
    'Preferred Securities Outside Stock Equity': 'Chứng khoán ưu đãi ngoài vốn cổ phần',
    'Restricted Common Stock': 'Cổ phiếu phổ thông bị hạn chế',
    'Other Equity Interest': 'Lợi ích vốn chủ sở hữu khác',
    'Payables And Accrued Expenses': 'Phải trả và chi phí phải trả',
    'Income Tax Payable': 'Thuế TNDN phải trả',
    'Total Deposits': 'Tổng tiền gửi khách hàng',
    'Depositsby Bank': 'Tiền gửi và vay các tổ chức tín dụng khác',
    'Federal Funds Purchased And Securities Sold Under Agreements To Repurchase': 'Giao dịch mua bán lại trái phiếu và vay liên ngân hàng',
    'Buildings And Improvements': 'Nhà cửa và vật kiến trúc',
    'Other Properties': 'Bất động sản khác',
    'EPS': 'Lãi cơ bản trên cổ phiếu',
    'ROE': 'Lợi nhuận trên vốn chủ sở hữu (ROE)',
    'ROA': 'Lợi nhuận trên tổng tài sản (ROA)',
    'FCF': 'Dòng tiền tự do (FCF)',
    'FVTPL': 'Tài sản tài chính ghi nhận thông qua lãi lỗ (FVTPL)',
    'HTM': 'Các khoản đầu tư nắm giữ đến ngày đáo hạn (HTM)',
    'AFS': 'Tài sản tài chính sẵn sàng để bán (AFS)',
})

# Từ điển bổ sung theo các nhãn Yahoo quarterly thực tế còn thiếu trong báo cáo BVH.
TRANSLATION_MAP.update({
    'Amortization Cash Flow': 'Khấu hao và phân bổ trên báo cáo lưu chuyển tiền tệ',
    'Current Deferred Assets': 'Tài sản hoãn lại ngắn hạn',
    'Depreciation And Amortization In Income Statement': 'Khấu hao và phân bổ trên báo cáo kết quả kinh doanh',
    'Depreciation Income Statement': 'Chi phí khấu hao trên báo cáo kết quả kinh doanh',
    'Investmentin Financial Assets': 'Đầu tư vào tài sản tài chính',
    'Investments In Other Ventures Under Equity Method': 'Đầu tư vào đơn vị khác theo phương pháp vốn chủ sở hữu',
    'Net Foreign Currency Exchange Gain Loss': 'Lãi/lỗ thuần chênh lệch tỷ giá ngoại tệ',
    'Net Income From Continuing Operations': 'Lợi nhuận sau thuế từ hoạt động tiếp tục',
    'Net Policyholder Benefits And Claims': 'Chi phí quyền lợi và bồi thường bảo hiểm thuần',
    'Non Current Deferred Assets': 'Tài sản hoãn lại dài hạn',
    'Other Current Assets': 'Tài sản ngắn hạn khác',
    'Other Non Operating Income Expenses': 'Thu nhập/chi phí ngoài hoạt động khác',
    'Otherunder Preferred Stock Dividend': 'Cổ tức cổ phiếu ưu đãi và điều chỉnh khác',
    'Pensionand Other Post Retirement Benefit Plans Current': 'Quỹ hưu trí và phúc lợi nhân viên ngắn hạn',
    'Receivables Adjustments Allowances': 'Dự phòng và điều chỉnh các khoản phải thu',
    'Rent Expense Supplemental': 'Chi phí thuê bổ sung',
})

# ==========================================
# 4.5 BẢNG TRA LOWERCASE DỰNG 1 LẦN (TỐI ƯU TỐC ĐỘ)
# ==========================================
_WHITELIST_LOWER = {v.lower(): v for v in VAS_WHITELIST}
_ALIAS_LOWER = {k.lower(): v for k, v in ALIAS_TO_VAS.items()}
_TRANS_LOWER = {k.lower(): v for k, v in TRANSLATION_MAP.items()}

_EXTRA_ENGLISH_LABELS = [
    'Depreciation And Amortization', 'Depreciation', 'Gain Loss On Investment Securities',
    'Net Foreign Currency Exchange Gain', 'Net Income From Continuing Operation Net Minority Interest',
    'Free Cash Flow', 'Repayment Of Debt', 'End Cash Position', 'Beginning Cash Position',
    'Changes In Cash', 'Financing Cash Flow', 'Net Issuance Payments Of Debt',
    'Net Long Term Debt Issuance', 'Long Term Debt Payments', 'Long Term Debt Issuance',
    'Investing Cash Flow', 'Interest Received Cfi', 'Operating Cash Flow', 'Taxes Refund Paid',
    'Interest Paid Cfo', 'Change In Working Capital', 'Change In Payable', 'Change In Prepaid Assets',
    'Change In Inventory', 'Change In Receivables', 'Other Non Cash Items', 'Gross Profit',
    'Cost Of Revenue', 'Total Revenue', 'Operating Revenue', 'Diluted Average Shares',
    'Basic Average Shares', 'Diluted EPS', 'Basic EPS', 'Selling General And Administration',
    'General And Administrative Expense', 'Tax Rate For Calcs', 'Normalized EBITDA',
    'Reconciled Depreciation', 'Reconciled Cost Of Revenue', 'EBITDA', 'EBIT',
    'Net Interest Income', 'Interest Expense', 'Interest Income', 'Normalized Income',
    'Total Expenses', 'Total Operating Income As Reported',
    'Net Income From Continuing And Discontinued Operation', 'Other assets',
]
_ENGLISH_PURGE = {k for k in list(TRANSLATION_MAP.keys()) + list(ALIAS_TO_VAS.keys())
                  if k.isascii() and re.search(r'[A-Za-z]', k)} | set(_EXTRA_ENGLISH_LABELS)

# ==========================================
# 5. LÀM SẠCH CHUYÊN SÂU (GIỮ NGUYÊN + VÁ)
# ==========================================
def format_value(x):
    if x is None:
        return None
    if isinstance(x, str):
        s = x.strip().replace(' ', '').replace('\u00a0', '')
        # These tokens mean “not reported”, never numeric zero. Providers use
        # several Unicode dash and N/A spellings for empty statement cells.
        if not s or s.casefold() in {
            'nan', 'none', 'null', '-', '--', '—', '–', '−', 'n/a', 'na',
            'n.a.', 'notavailable', 'notreported', 'undefined',
        }:
            return None
        s = s.replace('−', '-')
        neg = s.startswith('(') and s.endswith(')')
        if neg:
            s = s[1:-1]
        s = s.replace('%', '').replace(',', '')
        if s.count('.') > 1:
            s = s.replace('.', '')
        try:
            val = Decimal(s)
        except (TypeError, ValueError, InvalidOperation):
            return None
        if neg:
            val = -val
    else:
        try:
            if pd.isna(x):
                return None
            val = Decimal(str(x))
        except (TypeError, ValueError, InvalidOperation):
            return None
    if not val.is_finite() or abs(val) > Decimal('1e18'):
        return None
    # Không làm tròn BCTC: các chữ số thập phân có thể là dữ liệu thật.
    if val == val.to_integral_value() and abs(val) < Decimal('9.007e15'):
        return int(val)
    return val

def exact_numeric_text(value):
    """Canonical numeric text without changing significant digits or integer zeros."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    text = str(value).strip().replace('\u00a0', '').replace(' ', '')
    if not text or text.casefold() in {
        'nan', 'none', 'null', '-', '--', '—', '–', '−', 'n/a', 'na',
        'n.a.', 'notavailable', 'notreported', 'undefined',
    }:
        return None
    text = text.replace('−', '-')
    negative = text.startswith('(') and text.endswith(')')
    if negative:
        text = text[1:-1]
    text = text.replace('%', '').replace(',', '')
    if text.count('.') > 1:
        text = text.replace('.', '')
    try:
        number = Decimal(text)
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite():
        return None
    if negative:
        number = -number
    # format(..., 'f') avoids scientific notation. Only fractional trailing zeros
    # are insignificant; zeros to the left of the decimal point are never stripped.
    result = format(number, 'f')
    if '.' in result:
        result = result.rstrip('0').rstrip('.')
    return '0' if result in {'-0', ''} else result

def clean_text(text):
    if text is None:
        return ""
    try:
        if pd.isna(text):
            return ""
    except (TypeError, ValueError):
        pass
    text = unicodedata.normalize('NFC', str(text))
    text = re.sub(r'[\n\r\t]+', ' ', text)
    return re.sub(r'\s{2,}', ' ', text).strip()

_TRUNCATED_FIX = {
    'Các khoản phải': 'Các khoản phải thu',
    'Lợi nhuận trước': 'Lợi nhuận trước thuế',
    'Thuế và các kho': 'Thuế và các khoản phải nộp Nhà nước',
    'Tiền và tương đ': 'Tiền và tương đương tiền',
    'TỔNG CỘNG N': 'TỔNG CỘNG NỢ PHẢI TRẢ',
    'VỐN CHỦ SỞ H': 'Vốn chủ sở hữu',
    'Cổ phiếu phổ thô': 'Cổ phiếu phổ thông',
    'Đầu tư dài hạn k': 'Đầu tư tài chính dài hạn',
    'Lợi nhuận thuần': 'Lợi nhuận thuần từ hoạt động kinh doanh',
    'Lưu chuyển tiền': 'Lưu chuyển tiền thuần trong kỳ',
    'Lãi / Lỗ từ đánh': 'Lãi / Lỗ từ đánh giá lại tài sản',
    'Tổng khác f giá gốc': 'Tổng chi phí khác theo giá gốc',
    'Các công cụ tài chính phái sinh và các': 'Các công cụ tài chính phái sinh và tài sản tài chính khác',
    'Các khoản nợ chính phủ và NHNN Việ': 'Nợ Chính phủ và Ngân hàng Nhà nước',
    'Các khoản nợ chính phủ và NHNN Việt': 'Nợ Chính phủ và Ngân hàng Nhà nước',
    'Các khoản nợ chính phủ và NHNN Việt Nam': 'Nợ Chính phủ và Ngân hàng Nhà nước',
    'Chứng khoán đầu tư giữ đến ngày đáo': 'Chứng khoán đầu tư giữ đến ngày đáo hạn',
    'NỢ PHẢI TRẢ VÀ VỐN CHỦ SỞ H': 'Tổng cộng nguồn vốn',
    'NỢ PHẢI TRẢ VÀ VỐN CHỦ SỞ HỮU': 'Tổng cộng nguồn vốn',
    'TỔNG CỘNG TÀI SẢN': 'Tổng cộng tài sản',
    'TỔNG CỘNG NGUỒN VỐN': 'Tổng cộng nguồn vốn',
    'TỔNG CỘNG NỢ PHẢI TRẢ': 'Nợ phải trả',
    'VỐN CHỦ SỞ HỮU': 'Vốn chủ sở hữu',
    'Dự phòng giảm giá chứng khoán kinh': 'Dự phòng giảm giá chứng khoán kinh doanh',
    'Dự phòng giảm giá đầu tư dài hạn': 'Dự phòng đầu tư tài chính dài hạn',
    'Chi phí quản lý doanh nghiệ': 'Chi phí quản lý doanh nghiệp',
    'Chi phí bán hà': 'Chi phí bán hàng',
    'Lợi nhuận sau thuế chưa phân phố': 'Lợi nhuận sau thuế chưa phân phối',
    'Tiền và các khoản tương đương tiền': 'Tiền và các khoản tương đương tiền',
}

def fix_truncated_text(text):
    t = clean_text(text)
    return _TRUNCATED_FIX.get(t, t)

_GLUED_FIXES = [
    (r'Investmentsin', 'Investments in'),
    (r'venturesat', 'ventures at'),
    (r'associatesat', 'associates at'),
    (r'Subsidiariesat', 'Subsidiaries at'),
    (r'Pensi\s*onand', 'Pension and'),
    (r'\bN\s+on\b', 'Non'),
    (r'Classesof', 'Classes of'),
    (r'Receiptsfrom', 'Receipts from'),
    (r'Paymentsfrom', 'Payments from'),
    (r'Paymentson', 'Payments on'),
    (r'Behalfof', 'Behalf of'),
    (r'Changein', 'Change in'),
    (r'Write\s*Offof', 'Write Off of'),
    (r'Provisionand', 'Provision and'),
    (r'Designatedas', 'Designated as'),
    (r'Profitor', 'Profit or'),
    (r'Availablefor', 'Available for'),
    (r'Depositsby', 'Deposits by'),
    (r'Tradeand', 'Trade and'),
    (r'Mergern', 'Mergers'),
    (r'Availto', 'Available to'),
    (r'Excludinggoodwill', 'Excluding goodwill'),
]

def fix_yfinance_typos(text):
    for pat, rep in _GLUED_FIXES:
        text = re.sub(pat, rep, text, flags=re.IGNORECASE)
    text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
    return re.sub(r'\s{2,}', ' ', text).strip()

FALLBACK_MAP = {
    'deferred':'hoãn lại','taxes':'thuế','liabilities':'nợ phải trả','payable':'phải trả','receivable':'phải thu',
    'dividends':'cổ tức','pension':'lương hưu','post':'sau','retirement':'nghỉ hưu','benefit':'phúc lợi',
    'plans':'kế hoạch','joint':'liên doanh','ventures':'liên doanh','associates':'liên kết','cost':'giá gốc',
    'current':'ngắn hạn','non':'dài hạn','fixed':'cố định','intangible':'vô hình','tangible':'hữu hình',
    'assets':'tài sản','equity':'vốn chủ sở hữu','revenue':'doanh thu','expense':'chi phí','income':'thu nhập',
    'sales':'bán hàng','operating':'hoạt động','activities':'kinh doanh','investing':'đầu tư','financing':'tài chính',
    'cash':'tiền mặt','equivalents':'tương đương tiền','short':'ngắn hạn','term':'hạn','long':'dài hạn',
    'properties':'bất động sản','buildings':'nhà cửa','improvements':'cải tạo','lease':'thuê','total':'tổng',
    'other':'khác','investments':'đầu tư','in':'trong','at':'tại','and':'và','of':'của','on':'trên','for':'cho',
    'gross':'tổng','net':'ròng','property':'tài sản','plant':'nhà máy','equipment':'thiết bị',
    'accumulated':'lũy kế','depreciation':'khấu hao','goodwill':'lợi thế thương mại','inventory':'hàng tồn kho',
    'accounts':'các khoản','retained':'giữ lại','earnings':'thu nhập','share':'cổ phiếu','capital':'vốn',
    'premium':'thặng dư','minority':'thiểu số','interest':'lợi ích'
}
FALLBACK_MAP.update({
    'issuance':'phát hành','repayment':'trả nợ','refund':'hoàn lại','paid':'đã trả','received':'đã nhận',
    'cfi':'HĐĐT','cfo':'HĐKD','cff':'HĐTC','prepaid':'trả trước','payables':'phải trả','receivables':'phải thu',
    'continuing':'tiếp tục','discontinued':'không tiếp tục','discontinuous':'không tiếp tục','normalized':'chuẩn hóa',
    'reconciled':'điều chỉnh','unusual':'bất thường','impairment':'tổn thất','amortization':'phân bổ',
    'depletion':'khấu hao tài nguyên','securities':'chứng khoán','investment':'đầu tư','exchange':'tỷ giá',
    'foreign':'ngoại tệ','currency':'tiền tệ','gain':'lãi','loss':'lỗ','gains':'lãi','losses':'lỗ',
    'debt':'nợ vay','loan':'khoản vay','loans':'khoản vay','borrowings':'khoản vay','obligation':'nghĩa vụ',
    'obligations':'nghĩa vụ','stock':'cổ phiếu','shares':'cổ phiếu','average':'bình quân','diluted':'pha loãng',
    'basic':'cơ bản','eps':'EPS','dividend':'cổ tức','tax':'thuế','provision':'dự phòng','working':'lưu động',
    'change':'biến động','changes':'biến động','position':'số dư','beginning':'đầu kỳ','end':'cuối kỳ',
    'free':'tự do','flow':'lưu chuyển','flows':'lưu chuyển','statement':'báo cáo','balance':'cân đối',
    'sheet':'kế toán','expenses':'chi phí','accrued':'phải trả','restricted':'bị hạn chế','financial':'tài chính',
    'trading':'kinh doanh','held':'nắm giữ','maturity':'đáo hạn','available':'sẵn sàng','sale':'bán',
    'customer':'khách hàng','deposits':'tiền gửi','bank':'ngân hàng','fees':'phí','commissions':'hoa hồng',
    'fee':'phí','commission':'hoa hồng','compensation':'thù lao','wages':'lương','salaries':'lương',
    'rent':'thuê','insurance':'bảo hiểm','claims':'bồi thường','restructuring':'tái cấu trúc',
    'mergers':'sáp nhập','acquisition':'mua lại','business':'công ty con','purchase':'mua',
    'write':'xóa','off':'sổ','allowance':'dự phòng','doubtful':'khó đòi','related':'liên quan',
    'parties':'bên','due':'phải thu','notes':'giấy nợ','note':'giấy nợ','line':'hạn mức','credit':'tín dụng',
    'commercial':'thương mại','paper':'phiếu','hedging':'phòng ngừa rủi ro','derivative':'phái sinh',
    'employee':'nhân viên','benefits':'phúc lợi','treasury':'quỹ','preferred':'ưu đãi','common':'phổ thông',
    'additional':'bổ sung','translation':'quy đổi','adjustments':'điều chỉnh','adjustment':'điều chỉnh',
    'revaluation':'đánh giá lại','reserve':'quỹ','minimum':'tối thiểu','capitalization':'vốn hóa',
    'book':'sổ sách','value':'giá trị','invested':'đầu tư','outside':'ngoài',
    'money':'tiền','market':'thị trường','federal':'liên bang','funds':'quỹ','purchased':'mua',
    'sold':'bán','under':'theo','agreements':'hợp đồng','repurchase':'mua lại','land':'đất',
    'machinery':'máy móc','furniture':'nội thất','construction':'xây dựng','progress':'dở dang',
    'raw':'nguyên','materials':'vật liệu','work':'dở dang','process':'dở dang','finished':'thành phẩm',
    'goods':'hàng hóa','inventories':'hàng tồn kho','allowances':'dự phòng','leasing':'thuê',
    'supplemental':'bổ sung','data':'số liệu','effect':'ảnh hưởng','rate':'tỷ giá','unrealized':'chưa thực hiện',
    'realized':'đã thực hiện','attributable':'phân bổ','stockholders':'cổ đông',
    'noncontrolling':'không kiểm soát','interests':'lợi ích','including':'bao gồm','extraordinary':'bất thường',
    'special':'đặc biệt','charges':'chi phí','charge':'chi phí',
})

_VN_DIACRITIC_RE = re.compile(r'[àáảãạăắằẳẵặâấầẩẫậèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵđ]')
_ALLOWED_ASCII_VN = {'EBIT', 'EBITDA', 'FVTPL', 'HTM', 'AFS', 'EPS', 'ROE', 'ROA', 'FCF', 'VND', 'CIR',
                     'CTCK', 'NHNN', 'TKV', 'TNDN', 'GTGT', 'TMCP', 'CTCP', 'VN', 'HNX', 'HOSE', 'UPCOM'}

def translate_metric(metric_original, is_vn=False):
    cleaned_key = _norm_key(clean_text(metric_original))
    if not cleaned_key:
        return None
    if cleaned_key in TRANSLATION_MAP:
        return TRANSLATION_MAP[cleaned_key]
    low = cleaned_key.lower()
    if low in _TRANS_LOWER:
        return _TRANS_LOWER[low]
    if is_vn or _VN_DIACRITIC_RE.search(low):
        cleaned_key = re.sub(r'\bM\b', 'Lợi ích cổ đông không kiểm soát', cleaned_key)
        cleaned_key = re.sub(r'\bN s\b', 'Số lượng cổ phiếu ròng', cleaned_key)
        cleaned_key = cleaned_key.replace('f giá gốc', 'phí giá gốc')
        return None if is_junk_label(cleaned_key) else cleaned_key

    fixed_key = fix_yfinance_typos(cleaned_key)
    if fixed_key in TRANSLATION_MAP:
        return TRANSLATION_MAP[fixed_key]
    if fixed_key.lower() in _TRANS_LOWER:
        return _TRANS_LOWER[fixed_key.lower()]

    k = fixed_key.lower()
    if 'net interest income' in k: return 'Thu nhập lãi thuần'
    if 'interest expense' in k: return 'Chi phí lãi vay'
    if 'interest income' in k: return 'Thu nhập lãi'
    if 'interest' in k and 'paid' in k: return 'Tiền lãi vay đã trả'
    if 'interest' in k and 'received' in k: return 'Tiền lãi nhận được'
    if 'net income' in k and 'minority' in k: return 'LNST của công ty mẹ'
    if 'net income' in k and 'continuing' in k and 'discontinu' in k: return 'Lợi nhuận sau thuế TNDN'
    if 'net income' in k and 'continuing' in k: return 'Lợi nhuận sau thuế từ hoạt động tiếp tục'
    if 'net income' in k and 'discontinu' in k: return 'Lợi nhuận ròng từ hoạt động không liên tục'
    if 'net income' in k or 'net profit' in k: return 'Lợi nhuận sau thuế TNDN'
    if 'ebitda' in k: return 'Lợi nhuận trước lãi vay, thuế và khấu hao (EBITDA)'
    if re.search(r'\bebit\b', k): return 'Lợi nhuận trước lãi vay và thuế (EBIT)'
    if 'pretax' in k or 'before tax' in k: return 'Tổng lợi nhuận kế toán trước thuế'
    if 'gross profit' in k: return 'Lợi nhuận gộp'
    if 'operating income' in k or 'operating profit' in k: return 'Lợi nhuận thuần từ hoạt động kinh doanh'
    if 'cost of' in k or 'cogs' in k: return 'Giá vốn hàng bán'
    if 'revenue' in k or 'sales' in k: return 'Doanh thu thuần'
    if 'tax provision' in k or 'tax expense' in k or 'income tax' in k: return 'Chi phí thuế thu nhập doanh nghiệp'
    if 'taxes refund' in k or 'tax refund' in k: return 'Thuế được hoàn lại'
    if 'depreciation' in k or 'amortization' in k or 'depletion' in k: return 'Khấu hao TSCĐ và BĐSĐT'
    if 'gain' in k and 'loss' in k and ('securit' in k or 'investment' in k): return 'Lãi/lỗ từ chứng khoán đầu tư'
    if 'gain' in k and 'loss' in k: return 'Lãi / Lỗ từ đánh giá hoặc thanh lý tài sản'
    if 'exchange' in k or 'foreign currency' in k: return 'Lãi / Lỗ chênh lệch tỷ giá hối đoái thuần'
    if 'repayment of debt' in k or 'debt payments' in k: return 'Tiền trả nợ gốc vay'
    if 'issuance of debt' in k or 'debt issuance' in k: return 'Tiền thu từ đi vay'
    if 'dividend' in k and ('paid' in k or 'payable' in k): return 'Cổ tức, lợi nhuận đã trả cho chủ sở hữu'
    if 'dividend' in k and 'received' in k: return 'Cổ tức đã nhận'
    if 'dividend' in k: return 'Cổ tức'
    if 'cash flow' in k and 'operating' in k: return 'Lưu chuyển tiền thuần từ HĐKD'
    if 'cash flow' in k and 'investing' in k: return 'Lưu chuyển tiền thuần từ HĐĐT'
    if 'cash flow' in k and 'financing' in k: return 'Lưu chuyển tiền thuần từ HĐTC'
    if 'cash flow' in k or 'free cash flow' in k: return 'Lưu chuyển tiền thuần'
    if 'beginning cash' in k: return 'Tiền và tương đương tiền đầu kỳ'
    if 'end cash' in k: return 'Tiền và tương đương tiền cuối kỳ'
    if 'changes in cash' in k: return 'Lưu chuyển tiền thuần trong kỳ'
    if 'working capital' in k: return 'Biến động vốn lưu động'
    if 'change in' in k and 'inventor' in k: return 'Tăng/giảm hàng tồn kho'
    if 'change in' in k and 'receivable' in k: return 'Tăng/giảm các khoản phải thu'
    if 'change in' in k and ('payable' in k or 'accrued' in k): return 'Tăng/giảm các khoản phải trả'
    if 'change in' in k and 'prepaid' in k: return 'Tăng/giảm chi phí trả trước'
    if 'non cash items' in k: return 'Các khoản mục phi tiền mặt khác'
    if 'shares' in k and ('average' in k or 'diluted' in k or 'basic' in k): return 'Số lượng cổ phiếu bình quân'
    if 'eps' in k: return 'Lãi cơ bản trên cổ phiếu'
    if 'other' in k and 'assets' in k: return 'Tài sản khác'
    if 'other' in k and 'liabilities' in k: return 'Nợ phải trả khác'

    words = fixed_key.split()
    translated_words = []
    n_translated = 0
    for w in words:
        if _VN_DIACRITIC_RE.search(w.lower()):
            translated_words.append(w); n_translated += 1; continue
        w_clean = re.sub(r'[^a-zA-Z]', '', w).lower()
        if w_clean in FALLBACK_MAP:
            translated_words.append(FALLBACK_MAP[w_clean]); n_translated += 1
        elif w.isupper() and len(w) <= 5 and w in _ALLOWED_ASCII_VN:
            translated_words.append(w)
    result = " ".join(translated_words)
    result = re.sub(r'\s{2,}', ' ', result).strip()
    if n_translated < 2 or len(result) < 4:
        return None
    if is_junk_label(result):
        return None
    if result.isascii() and result.upper() not in _ALLOWED_ASCII_VN:
        return None
    return result.capitalize()

# ==========================================
# 5.5 🆕 v23.4: CHUẨN HOÁ ĐƠN VỊ NGAY KHI CÀO (chặn giá/vốn hoá/SLCP sai thang)
# ==========================================
PRICE_MIN, PRICE_MAX = 100.0, 5_000_000.0        # VNĐ/cổ phiếu
SHARES_MIN, SHARES_MAX = 1_000_000.0, 5e11      # số cổ phiếu
MCAP_MIN, MCAP_MAX = 1e9, 5e16                  # VNĐ

def norm_price(v):
    fv = format_value(v)
    if fv is None: return None
    fv = float(fv)
    if not (PRICE_MIN <= fv <= PRICE_MAX): return None
    return int(fv) if fv == int(fv) else round(fv, 2)

def norm_shares(v):
    fv = format_value(v)
    if fv is None: return None
    fv = float(fv)
    if 1.0 <= fv < SHARES_MIN:
        fv *= 1_000_000.0
    elif fv < 1.0:
        return None
    if not (SHARES_MIN <= fv <= SHARES_MAX): return None
    return int(round(fv))

def norm_market_cap(v, price=None, shares=None):
    fv = format_value(v)
    if fv is None: return None
    fv = float(fv)
    if 1.0 <= fv < 1e9:
        fv *= 1e9
    if price and shares:
        ref = float(price) * float(shares)
        if ref > 0 and abs(fv - ref) / ref > 0.5:
            fv = ref
    if not (MCAP_MIN <= fv <= MCAP_MAX): return None
    return int(round(fv))

# ==========================================
# 6. HTTP SESSION (GIỮ NGUYÊN)
# ==========================================
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
})

VND_HOSTS = ["https://finfo-api.vndirect.com.vn", "https://api-finfo.vndirect.com.vn"]
VND_PAGE_SIZE = 1000
VND_MAX_PAGES = 60
VND_MIN_YEAR = 2000
VND_REQ_INTERVAL = 0.15
VND_TIMEOUT = 8

_thread_local = threading.local()
def get_session():
    s = getattr(_thread_local, 'session', None)
    if s is None:
        s = requests.Session()
        s.headers.update(session.headers)
        s.mount('https://', HTTPAdapter(pool_connections=8, pool_maxsize=8))
        _thread_local.session = s
    return s

_throttle_lock = threading.Lock()
_next_slot = [0.0]
def _throttle():
    with _throttle_lock:
        wait = _next_slot[0] - time.monotonic()
        if wait > 0: time.sleep(wait)
        _next_slot[0] = time.monotonic() + VND_REQ_INTERVAL

_vnd_host_idx = 0
_vnd_lock = threading.Lock()
def vnd_get(path, params, max_retries=1, label=""):
    global _vnd_host_idx
    if SKIP_VNDIRECT: return None
    last_err = None
    for attempt in range(max_retries):
        with _vnd_lock:
            host = VND_HOSTS[_vnd_host_idx]
        _throttle()
        try:
            r = get_session().get(host + path, params=params, timeout=VND_TIMEOUT)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 404, 422):
                return None
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = type(e).__name__
        with _vnd_lock:
            _vnd_host_idx = (_vnd_host_idx + 1) % len(VND_HOSTS)
        if attempt == max_retries - 1: break
        time.sleep(min(2 ** attempt, 8) + random.uniform(0, 0.5))
    print(f"  ⚠️ [VND] {label}: bỏ qua sau {max_retries} lần thử ({last_err})")
    return None

# ==========================================
# 6.1. VNDIRECT BCTC API (TẮT MẶC ĐỊNH)
# ==========================================
def _item_key(it):
    return it.get('id') or (it.get('reportDate'), it.get('itemCode'),
                            it.get('quarter'), it.get('numericValue'))

def _period_from_item(it, report_type):
    rd = str(it.get('reportDate') or it.get('fiscalDate') or '')
    year = it.get('year')
    if not year:
        m = re.match(r'(\d{4})', rd)
        year = m.group(1) if m else None
    if not year: return None, None
    year = str(year)
    if report_type == 'YEAR':
        return year, f"{year}-12-31"
    q = None
    try: q = int(it.get('quarter'))
    except (TypeError, ValueError): pass
    if q not in (1, 2, 3, 4):
        lr = None
        try: lr = int(it.get('lengthReport'))
        except (TypeError, ValueError): pass
        if lr in (6, 9):
            q = lr // 3
        else:
            m = re.match(r'\d{4}-(\d{2})', rd)
            if m and int(m.group(1)) in (3, 6, 9, 12):
                q = int(m.group(1)) // 3
            elif lr == 12:
                q = 4
    if q not in (1, 2, 3, 4): return year, None
    return year, f"{year}-Q{q}"

def _fetch_vnd_by_year(symbol, stmt_code, report_type, base_q):
    out, seen = [], set()
    for y in range(VND_MIN_YEAR, datetime.now().year + 1):
        q = f"{base_q}~reportDate:gte:{y}-01-01~reportDate:lte:{y}-12-31"
        data = vnd_get('/v4/financial_statements',
                       {'q': q, 'sort': 'reportDate:asc', 'size': VND_PAGE_SIZE, 'page': 1},
                       label=f"{symbol}/{stmt_code}/{report_type}/{y}")
        for it in (data or {}).get('data') or []:
            k = _item_key(it)
            if k not in seen:
                seen.add(k); out.append(it)
    return out

def _fetch_vnd_statement(symbol, stmt_code, report_type):
    base_q = f"code:{symbol}~reportType:{report_type}~financialStatement:{stmt_code}"
    out, seen = [], set()
    total_hint, page = None, 1
    while page <= VND_MAX_PAGES:
        data = vnd_get('/v4/financial_statements',
                       {'q': base_q, 'sort': 'reportDate:asc', 'size': VND_PAGE_SIZE, 'page': page},
                       label=f"{symbol}/{stmt_code}/{report_type}/p{page}")
        if data is None: break
        batch = data.get('data') or []
        if not batch: break
        if total_hint is None:
            total_hint = data.get('total') or data.get('hits')
        fresh = 0
        for it in batch:
            k = _item_key(it)
            if k in seen: continue
            seen.add(k); out.append(it); fresh += 1
        tp = data.get('totalPages')
        if tp and page >= int(tp): break
        if total_hint and len(out) >= int(total_hint): break
        if len(batch) < VND_PAGE_SIZE: break
        if fresh == 0:
            return _fetch_vnd_by_year(symbol, stmt_code, report_type, base_q)
        page += 1
    return out

def fetch_vndirect_bctc_financials(symbol):
    if SKIP_VNDIRECT: return []
    records = []
    company_name, sector_name = get_company_profile(symbol)
    statement_map = {
        'BALANCE_SHEET': 'Bảng cân đối kế toán',
        'INCOME_STATEMENT': 'Báo cáo kết quả kinh doanh',
        'CASH_FLOW': 'Báo cáo lưu chuyển tiền tệ'
    }
    for stmt_code, stmt_vn in statement_map.items():
        for report_type, ky_bao_cao in (('QUARTER', 'Quý'), ('YEAR', 'Năm')):
            for item in _fetch_vnd_statement(symbol, stmt_code, report_type):
                year_val, date_period = _period_from_item(item, report_type)
                if not date_period: continue
                fv = format_value(item.get('numericValue'))
                if fv is None: continue  # Giá trị 0 là số liệu BCTC hợp lệ, không tự ý loại.
                metric_vn = clean_text(item.get('itemName', ''))
                if not metric_vn:
                    metric_vn = fix_truncated_text(item.get('itemCode', ''))
                metric_vn = force_vietnamese_label(metric_vn, stmt_vn)
                if not metric_vn: continue
                records.append({
                    'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                    'Tên ngành': sector_name, 'Loại báo cáo': stmt_vn,
                    'Loại kỳ': ky_bao_cao, 'Năm': str(year_val), 'Ngày kỳ': date_period,
                    'Chỉ tiêu tiếng Việt': metric_vn, 'Giá trị': fv,
                    '_raw_metric_label': str(item.get('itemName', '') or ''),
                    '_raw_item_code': str(item.get('itemCode', '') or ''),
                    '_raw_period_type': str(report_type),
                    '_raw_period_date': str(item.get('reportDate') or item.get('period') or date_period),
                    '_source_url': 'https://api-finfo.vndirect.com.vn/v4/financial_statements',
                    'Phạm vi báo cáo': str(item.get('scope') or item.get('reportScope') or ''),
                    'Chế độ kế toán': str(item.get('accountingRegime') or item.get('accountingStandard') or ''),
                    'Đơn vị tiền tệ': str(item.get('currency') or ''),
                    'Đơn vị gốc': str(item.get('unit') or item.get('unitName') or ''),
                })
    return records

# ==========================================
# 6.2. FALLBACK Giá + SLCP (🆕 v22: chuẩn đơn vị bằng norm_*)
# ==========================================
def fetch_vndirect_fallback(symbol):
    if SKIP_VNDIRECT: return []
    records = []
    company_name, sector_name = get_company_profile(symbol)
    current_year = str(datetime.now().year)
    today_str = datetime.today().strftime('%Y-%m-%d')
    try:
        url_p = f"https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date:desc&q=code:{symbol}&size=1"
        res = session.get(url_p, timeout=10)
        if res.status_code == 200:
            data = res.json()
            if data.get('data') and len(data['data']) > 0:
                fv = norm_price(data['data'][0].get('close'))
                if fv:
                    records.append({'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name, 'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức', 'Loại kỳ': 'Real-time', 'Năm': current_year, 'Ngày kỳ': today_str, 'Chỉ tiêu tiếng Việt': 'Giá cổ phiếu hiện tại', 'Giá trị': fv})
    except Exception: pass
    try:
        url_s = f"https://api-finfo.vndirect.com.vn/v4/company_statistics?q=code:{symbol}"
        res = session.get(url_s, timeout=10)
        if res.status_code == 200:
            data = res.json()
            if data.get('data') and len(data['data']) > 0:
                shares = data['data'][0].get('listedShare') or data['data'][0].get('issueShare')
                fv = norm_shares(shares)
                if fv:
                    records.append({'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name, 'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức', 'Loại kỳ': 'Real-time', 'Năm': current_year, 'Ngày kỳ': today_str, 'Chỉ tiêu tiếng Việt': 'Tổng số lượng cổ phiếu lưu hành', 'Giá trị': fv})
    except Exception: pass
    return records

def fetch_vps_fallback(symbol):
    records = []
    company_name, sector_name = get_company_profile(symbol)
    current_year = str(datetime.now().year)
    today_str = datetime.today().strftime('%Y-%m-%d')
    try:
        url = f"https://bgapidatafeed.vps.com.vn/getliststockdata/{symbol}"
        res = session.get(url, timeout=10)
        if res.status_code == 200:
            data = res.json()
            if isinstance(data, list) and len(data) > 0:
                item = data[0]
                price = item.get('lastPrice') or item.get('closePrice')
                shares = item.get('listedShare') or item.get('issueShare')
                fv_p = norm_price(price)
                fv_s = norm_shares(shares)
                if fv_p:
                    records.append({'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name, 'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức', 'Loại kỳ': 'Real-time', 'Năm': current_year, 'Ngày kỳ': today_str, 'Chỉ tiêu tiếng Việt': 'Giá cổ phiếu hiện tại', 'Giá trị': fv_p})
                if fv_s:
                    records.append({'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name, 'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức', 'Loại kỳ': 'Real-time', 'Năm': current_year, 'Ngày kỳ': today_str, 'Chỉ tiêu tiếng Việt': 'Tổng số lượng cổ phiếu lưu hành', 'Giá trị': fv_s})
    except Exception: pass
    return records

# ==========================================
# 7. YFINANCE CRAWLERS (GIỮ KHUNG + CỔNG DỊCH + 🆕 v22 CHUẨN ĐƠN VỊ)
# ==========================================
def parse_financial_df(symbol, df, statement_type_raw, ky_bao_cao, min_year=2000):
    records = []
    company_name, sector_name = get_company_profile(symbol)
    statement_type_vn = TRANSLATION_MAP.get(statement_type_raw, statement_type_raw)
    try:
        if df is not None and not df.empty:
            for col in df.columns:
                date_str = str(col).split('T')[0].split(' ')[0]
                parts = date_str.split('-')
                if not parts[0].isdigit() or int(parts[0]) < min_year: continue
                year_val = parts[0]
                if ky_bao_cao == 'Quý' and len(parts) >= 2:
                    date_period = f"{year_val}-Q{(int(parts[1]) - 1) // 3 + 1}"
                else:
                    date_period = date_str
                for row_idx, val in df[col].items():
                    if pd.notna(val):
                        fv = format_value(val)
                        if fv is not None and fv != 0:  # Bỏ dòng BCTC 0/ô trống ngay lúc cào.
                            metric_vn = force_vietnamese_label(str(row_idx).strip(), statement_type_vn)
                            if not metric_vn:
                                continue
                            records.append({
                                'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                                'Tên ngành': sector_name, 'Loại báo cáo': statement_type_vn,
                                'Loại kỳ': ky_bao_cao, 'Năm': year_val, 'Ngày kỳ': date_period,
                                'Chỉ tiêu tiếng Việt': metric_vn, 'Giá trị': fv,
                                '_raw_metric_label': str(row_idx),
                                '_raw_item_code': '',
                                '_raw_period_type': str(ky_bao_cao),
                                '_raw_period_date': str(col),
                                '_source_url': f"https://finance.yahoo.com/quote/{symbol}.VN/financials/",
                                'Phạm vi báo cáo': '', 'Chế độ kế toán': '',
                                'Đơn vị tiền tệ': '', 'Đơn vị gốc': '',
                            })
    except Exception: pass
    return records

def fetch_historical_dividends(symbol, ticker_obj, min_year=2000):
    records = []
    company_name, sector_name = get_company_profile(symbol)
    try:
        divs = ticker_obj.dividends
        if divs is not None and not divs.empty:
            for date_idx, div_val in divs.items():
                date_str = str(date_idx).split('T')[0].split(' ')[0]
                year_val = date_str.split('-')[0]
                if year_val.isdigit() and int(year_val) >= min_year:
                    if pd.notna(div_val):
                        fv = format_value(div_val)
                        if fv is not None and fv != 0:
                            records.append({
                                'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                                'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức',
                                'Loại kỳ': 'Sự kiện cổ tức', 'Năm': year_val, 'Ngày kỳ': date_str,
                                'Chỉ tiêu tiếng Việt': 'Lịch sử trả cổ tức bằng tiền (VND/Cổ phiếu)', 'Giá trị': fv,
                                '_raw_metric_label': 'Dividends', '_raw_period_date': date_str,
                                '_source_url': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                                'Nguồn dữ liệu': 'Yahoo Finance via yfinance',
                                'Nguồn đối chiếu': 'Chưa đối chiếu công bố VSDC/HOSE/doanh nghiệp',
                                'Trạng thái kiểm tra': 'Sự kiện lịch sử · chưa xác minh độc lập',
                                'Số nguồn đối chiếu': 0,
                                'Nhà cung cấp ghi nhận': 'Yahoo Finance',
                                'URL nguồn': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                            })
                            cash_amount = float(fv)
                            if cash_amount > 0:
                                records.append({
                                    'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                                    'Tên ngành': sector_name,
                                    'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức',
                                    'Loại kỳ': 'Sự kiện cổ tức', 'Năm': year_val, 'Ngày kỳ': date_str,
                                    'Chỉ tiêu tiếng Việt': 'Tỷ lệ cổ tức tiền mặt trên mệnh giá (%)',
                                    'Giá trị': round(cash_amount / 100.0, 6),
                                    '_raw_metric_label': 'Cash dividend / par value (%)',
                                    '_raw_period_date': date_str,
                                    '_source_url': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                                    'Nguồn dữ liệu': 'Yahoo Finance via yfinance',
                                    'Nguồn đối chiếu': 'Chưa đối chiếu công bố VSDC/HOSE/doanh nghiệp',
                                    'Trạng thái kiểm tra': 'Tỷ lệ suy ra từ tiền/cp và mệnh giá 10.000 · chưa xác minh độc lập',
                                    'Số nguồn đối chiếu': 0,
                                    'Nhà cung cấp ghi nhận': 'Yahoo Finance',
                                    'URL nguồn': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                                })
    except Exception: pass
    # Yahoo actions include split factors (for example 2.0 means two shares for
    # each old share). Keep them explicitly separate from cash dividends and
    # label them as unverified until matched to a VSDC/HOSE issuer notice.
    try:
        splits = ticker_obj.splits
        if splits is not None and not splits.empty:
            for date_idx, split_factor in splits.items():
                date_str = str(date_idx).split('T')[0].split(' ')[0]
                year_val = date_str[:4]
                factor = format_value(split_factor)
                if (year_val.isdigit() and int(year_val) >= min_year and
                        factor is not None and float(factor) > 1.0):
                    additional_pct = (float(factor) - 1.0) * 100.0
                    records.append({
                        'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                        'Tên ngành': sector_name,
                        'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức',
                        'Loại kỳ': 'Sự kiện cổ tức', 'Năm': year_val, 'Ngày kỳ': date_str,
                        'Chỉ tiêu tiếng Việt': 'Lịch sử chia tách cổ phiếu (tỷ lệ tăng số cổ phiếu %)',
                        'Giá trị': round(additional_pct, 6),
                        '_raw_metric_label': 'Stock Splits', '_raw_period_date': date_str,
                        '_source_url': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                        'Nguồn dữ liệu': 'Yahoo Finance via yfinance',
                        'Nguồn đối chiếu': 'Chưa đối chiếu công bố VSDC/HOSE/doanh nghiệp',
                        'Trạng thái kiểm tra': 'Sự kiện chia tách · chưa xác minh độc lập',
                        'Số nguồn đối chiếu': 0,
                        'Nhà cung cấp ghi nhận': 'Yahoo Finance',
                        'URL nguồn': f"https://finance.yahoo.com/quote/{symbol}.VN/history/",
                    })
    except Exception:
        pass
    return records

def fetch_market_and_valuation_metrics(symbol, ticker_obj, balance_sheet_df):
    records = []
    company_name, sector_name = get_company_profile(symbol)
    current_year = str(datetime.now().year)
    today_str = datetime.today().strftime('%Y-%m-%d')
    current_price = 0.0; shares_out = 0.0; market_cap = 0.0; div_yield = 0.0
    try:
        if ticker_obj:
            try:
                hist = ticker_obj.history(period="5d")
                if not hist.empty: current_price = float(hist['Close'].iloc[-1])
            except: pass
            try:
                info = ticker_obj.info
                if not current_price: current_price = float(info.get('regularMarketPrice', 0) or info.get('previousClose', 0) or 0)
                shares_out = float(info.get('sharesOutstanding', 0) or 0)
                market_cap = float(info.get('marketCap', 0) or 0)
                div_yield = float(info.get('dividendYield', 0) or 0) * 100 if info.get('dividendYield') else 0.0
            except: pass
        if (not shares_out or shares_out == 0.0) and balance_sheet_df is not None and not balance_sheet_df.empty:
            for row_idx in balance_sheet_df.index:
                row_str = str(row_idx).lower()
                if 'ordinary shares number' in row_str or 'share issued' in row_str or 'common stock' in row_str:
                    for col in balance_sheet_df.columns:
                        val = balance_sheet_df.loc[row_idx, col]
                        if pd.notna(val) and float(val) > 0: shares_out = float(val); break
                    if shares_out: break
        if (not market_cap or market_cap == 0.0) and current_price > 0 and shares_out > 0:
            market_cap = current_price * shares_out

        # 🆕 v22: CHUẨN ĐƠN VỊ NGAY KHI CÀO — chặn số 14 chữ số kiểu 36.166.511.658.185
        current_price = norm_price(current_price) if current_price else None
        shares_out = norm_shares(shares_out) if shares_out else None
        market_cap = norm_market_cap(market_cap, current_price, shares_out) if market_cap else None
        if (current_price is None) and market_cap and shares_out:
            current_price = norm_price(market_cap / shares_out)
        if (market_cap is None) and current_price and shares_out:
            market_cap = norm_market_cap(current_price * shares_out, current_price, shares_out)
        if div_yield is not None and not (0.0 <= float(div_yield) <= 30.0):
            div_yield = 0.0

        metrics = [('Current Price', current_price), ('Shares Outstanding', shares_out), ('Market Capitalization', market_cap), ('Dividend Yield', div_yield)]
        for eng_key, val in metrics:
            if val is not None and val != 0:
                fv = format_value(val)
                if fv is not None and fv != 0:
                    metric_vn = TRANSLATION_MAP.get(eng_key, eng_key)
                    records.append({
                        'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                        'Tên ngành': sector_name, 'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức',
                        'Loại kỳ': 'Real-time', 'Năm': current_year, 'Ngày kỳ': today_str,
                        'Chỉ tiêu tiếng Việt': metric_vn, 'Giá trị': fv
                    })
    except Exception: pass
    return records

def _normalize_vnindex_ohlcv(raw):
    """Chuẩn hóa nhiều biến thể cột OHLCV và loại nến lỗi/không đầy đủ."""
    if raw is None or not isinstance(raw, pd.DataFrame) or raw.empty:
        return pd.DataFrame()
    frame = raw.copy()
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = [str(col[-1] if col[-1] else col[0]) for col in frame.columns]
    aliases = {
        "date": ("date", "time", "timestamp", "trading_date", "tradingdate", "ngày", "ngay"),
        "open": ("open", "o", "giá mở cửa", "gia mo cua"),
        "high": ("high", "h", "giá cao nhất", "gia cao nhat"),
        "low": ("low", "l", "giá thấp nhất", "gia thap nhat"),
        "close": ("close", "c", "giá đóng cửa", "gia dong cua"),
        "volume": ("volume", "vol", "khối lượng giao dịch", "khoi luong giao dich"),
    }
    by_lower = {str(col).strip().lower(): col for col in frame.columns}
    rename = {}
    for canonical, choices in aliases.items():
        for choice in choices:
            if choice in by_lower:
                rename[by_lower[choice]] = canonical
                break
    frame = frame.rename(columns=rename)
    if "date" not in frame.columns:
        frame = frame.reset_index()
        first_col = frame.columns[0]
        if first_col not in ("open", "high", "low", "close", "volume"):
            frame = frame.rename(columns={first_col: "date"})
    if not {"date", "open", "high", "low", "close"}.issubset(frame.columns):
        return pd.DataFrame()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce", utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.tz_localize(None).dt.normalize()
    for col in ("open", "high", "low", "close", "volume"):
        if col in frame.columns:
            frame[col] = pd.to_numeric(frame[col], errors="coerce")
    if "volume" not in frame.columns:
        frame["volume"] = 0.0
    frame = frame.dropna(subset=["date", "open", "high", "low", "close"])
    frame = frame[(frame[["open", "high", "low", "close"]] > 0).all(axis=1)]
    frame = frame[(frame["high"] >= frame[["open", "close", "low"]].max(axis=1)) &
                  (frame["low"] <= frame[["open", "close", "high"]].min(axis=1))]
    return frame.sort_values("date").drop_duplicates("date", keep="last").set_index("date")


def fetch_market_indices():
    """Chọn nguồn VN-Index có phiên mới nhất; không dừng ở nguồn đủ số phiên nhưng cũ."""
    market_records = []
    history = pd.DataFrame()
    source_label = None
    source_candidates = []
    today_vn = pd.Timestamp.now(tz="Asia/Ho_Chi_Minh").normalize().tz_localize(None)
    max_stale_calendar_days = 5

    def add_candidate(label, candidate_history):
        if candidate_history is None or len(candidate_history) < 20:
            print(f"⚠️ [VN-INDEX] {label}: thiếu 20 phiên OHLC hợp lệ; bỏ qua.")
            return
        last_date = pd.Timestamp(candidate_history.index.max()).normalize()
        stale_days = int((today_vn - last_date).days)
        if stale_days < 0:
            print(f"⚠️ [VN-INDEX] {label}: ngày mới nhất ở tương lai ({last_date.date()}); bỏ qua.")
            return
        print(f"ℹ️ [VN-INDEX] {label}: {len(candidate_history):,} phiên; mới nhất {last_date.date()} ({stale_days} ngày).")
        if stale_days > max_stale_calendar_days:
            print(f"⚠️ [VN-INDEX] {label}: dữ liệu cũ quá {max_stale_calendar_days} ngày; bỏ qua.")
            return
        label_lower = label.casefold()
        priority = (40 if "dchart" in label_lower else
                    35 if "tcbs openapi" in label_lower else
                    30 if "tcbs legacy" in label_lower else
                    20 if "yahoo" in label_lower else 10)
        source_candidates.append((last_date, priority, label, candidate_history))

    # Thử tất cả nguồn: Yahoo đủ 20 phiên nhưng có thể chậm phiên mới nhất.
    for candidate in ("^VNINDEX.VN", "^VNINDEX"):
        try:
            # Để yfinance tự tạo session tương thích curl_cffi; session=requests.Session() toàn cục chỉ dùng cho nguồn HTTP khác.
            raw = yf.Ticker(candidate).history(
                period="1y", interval="1d", auto_adjust=False, actions=False,
                raise_errors=True,
            )
            candidate_history = _normalize_vnindex_ohlcv(raw)
            add_candidate(f"Yahoo Finance {candidate}", candidate_history)
        except Exception as exc:
            print(f"⚠️ [VN-INDEX] Yahoo {candidate}: {type(exc).__name__}: {str(exc)[:160]}")

    # Mỗi provider độc lập; lỗi/timeout của một host không ngăn các host còn lại.
    end_epoch = int(time.time())
    start_epoch = end_epoch - 550 * 86400

    def parse_bars(payload):
        if isinstance(payload, dict):
            if payload.get("t") and all(k in payload for k in ("o", "h", "l", "c")):
                bars = [{"t": t, "o": o, "h": h, "l": l, "c": c,
                         "v": payload.get("v", [0] * len(payload["t"]))[i]}
                        for i, (t, o, h, l, c) in enumerate(zip(payload["t"], payload["o"], payload["h"], payload["l"], payload["c"]))]
            else:
                bars = payload.get("data") or payload.get("items") or payload.get("result") or []
        elif isinstance(payload, list):
            bars = payload
        else:
            bars = []
        if isinstance(bars, dict):
            bars = bars.get("data", [])
        frame = pd.DataFrame(bars)
        if frame.empty:
            return pd.DataFrame()
        aliases = {"tradingdate":"date", "trading_date":"date", "time":"date", "timestamp":"date",
                   "t":"date", "o":"open", "h":"high", "l":"low", "c":"close", "v":"volume"}
        frame = frame.rename(columns={str(c).strip().lower(): aliases.get(str(c).strip().lower(), str(c).strip().lower()) for c in frame.columns})
        if "date" in frame:
            sample = pd.to_numeric(frame["date"], errors="coerce")
            if sample.notna().any():
                unit = "ms" if sample.dropna().median() > 10**12 else "s"
                frame["date"] = pd.to_datetime(sample, unit=unit, errors="coerce", utc=True)
        return _normalize_vnindex_ohlcv(frame)

    legacy_url = "https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term"
    tcbs_params = {"ticker":"VNINDEX", "type":"index", "resolution":"D", "from":start_epoch, "to":end_epoch}
    tcbs_sources = [("TCBS legacy index", legacy_url, tcbs_params, {})]
    tcbs_key = os.getenv("TCBS_API_KEY", "").strip()
    if tcbs_key:
        tcbs_sources.insert(0, ("TCBS OpenAPI index", "https://openapi.tcbs.com.vn/nyx/v2/stock/bars-long-term",
                                {"ticker":"VNINDEX", "type":"index", "resolution":"D", "to":end_epoch, "countBack":400},
                                {"Authorization":f"Bearer {tcbs_key}"}))
    for label, url, params, extra_headers in tcbs_sources:
        try:
            response = requests.get(url, params=params, headers={"User-Agent":"Mozilla/5.0", "Accept":"application/json", **extra_headers}, timeout=(5, 15))
            response.raise_for_status()
            candidate_history = parse_bars(response.json())
            add_candidate(label, candidate_history)
        except Exception as exc:
            print(f"⚠️ [VN-INDEX] {label}: {type(exc).__name__}: {str(exc)[:180]}")

    vndirect_sources = [
        ("VNDirect finfo", "https://finfo-api.vndirect.com.vn/tradingView/history", {"symbol":"VNINDEX"}),
        ("VNDirect finfo alternate host", "https://api-finfo.vndirect.com.vn/tradingView/history", {"symbol":"VNINDEX"}),
        ("VNDirect dchart", "https://dchart-api.vndirect.com.vn/dchart/history", {"resolution":"D", "symbol":"VNINDEX", "from":start_epoch, "to":end_epoch}),
    ]
    for label, url, params in vndirect_sources:
        try:
            response = requests.get(url, params=params, headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36", "Accept":"application/json, text/plain, */*", "Origin":"https://dstock.vndirect.com.vn", "Referer":"https://dstock.vndirect.com.vn/"}, timeout=(5, 12))
            response.raise_for_status()
            payload = response.json()
            if isinstance(payload, dict) and payload.get("s") == "no_data":
                raise RuntimeError("API phản hồi no_data")
            candidate_history = parse_bars(payload)
            add_candidate(label, candidate_history)
        except Exception as exc:
            print(f"⚠️ [VN-INDEX] {label}: {type(exc).__name__}: {str(exc)[:180]}")
    if not source_candidates:
        raise RuntimeError(
            "VN-INDEX không có nguồn nào trả tối thiểu 20 phiên và phiên mới nhất không cũ quá "
            f"{max_stale_calendar_days} ngày. Dừng xuất bản để không đẩy dữ liệu thị trường cũ như mới."
        )

    latest_available_date = max(item[0] for item in source_candidates)
    freshest = [item for item in source_candidates if item[0] == latest_available_date]
    _, _, source_label, history = max(freshest, key=lambda item: item[1])
    same_day_closes = [float(item[3]["close"].iloc[-1]) for item in freshest]
    if len(same_day_closes) > 1 and max(same_day_closes) - min(same_day_closes) > 1.0:
        print(
            "⚠️ [VN-INDEX] Nguồn cùng ngày lệch giá đóng cửa "
            f"{max(same_day_closes) - min(same_day_closes):.2f} điểm; dùng nguồn ưu tiên {source_label}."
        )

    print(f"✅ [VN-INDEX] Dùng nguồn mới nhất {source_label}, {len(history):,} phiên; phiên {history.index.max().date()}.")
    metric_columns = [
        ("open", "Giá mở cửa"), ("high", "Giá cao nhất"),
        ("low", "Giá thấp nhất"), ("close", "Giá đóng cửa"),
        ("volume", "Khối lượng giao dịch"),
    ]
    for session_date, row in history.iterrows():
        for source_col, metric_name in metric_columns:
            try:
                value = float(row[source_col])
            except (TypeError, ValueError):
                continue
            if not np.isfinite(value) or value <= 0:
                continue
            market_records.append({
                "Mã chứng khoán": "VN-INDEX",
                "_provider": source_label,
                "Tên doanh nghiệp": "Chỉ số VN-INDEX",
                "Tên ngành": "Chỉ số thị trường",
                "Loại báo cáo": "Chỉ số thị trường OHLCV",
                "Loại kỳ": "Ngày",
                "Năm": int(session_date.year),
                "Ngày kỳ": session_date.strftime("%Y-%m-%d"),
                "Chỉ tiêu tiếng Việt": metric_name,
                "Giá trị": value,
            })

    latest = history.iloc[-1]
    close_value = float(latest["close"])
    previous_close = float(history["close"].iloc[-2])
    change_value = close_value - previous_close
    change_pct = (change_value / previous_close * 100.0) if previous_close else 0.0
    latest_date = history.index[-1]
    for metric_name, value in [
        ("Giá trị chỉ số", close_value),
        ("Biến động điểm", change_value),
        ("Biến động phần trăm", change_pct),
    ]:
        if np.isfinite(value) and value != 0:
            market_records.append({
                "Mã chứng khoán": "VN-INDEX",
                "_provider": source_label,
                "Tên doanh nghiệp": "Chỉ số VN-INDEX",
                "Tên ngành": "Chỉ số thị trường",
                "Loại báo cáo": "Chỉ số thị trường, Định giá & Cổ tức",
                "Loại kỳ": "Real-time hằng ngày",
                "Năm": int(latest_date.year),
                "Ngày kỳ": latest_date.strftime("%Y-%m-%d"),
                "Chỉ tiêu tiếng Việt": metric_name,
                "Giá trị": value,
            })
    print(f"✅ [VN-INDEX] Đã tạo {len(history):,} phiên OHLCV / {len(market_records):,} dòng.")
    return market_records

def find_value_column(df):
    for name in ['value','ratio_value','value_ratio','Value','ratio','val']:
        if name in df.columns: return name
    for col in df.columns:
        if df[col].dtype in ['float64','int64']: return col
    return None

def fetch_vnfinancialdata_bulk(ticker_market_map):
    if vnf is None: return []
    records = []
    statements = {"balance_sheet": "Bảng cân đối kế toán", "income_statement": "Báo cáo kết quả kinh doanh", "cash_flow": "Báo cáo lưu chuyển tiền tệ"}
    target_symbols = set(ticker_market_map.keys())
    # Universe crawler chỉ gồm HOSE; không quét nguồn BCTC HNX.
    for exchange in ["HSX"]:
        for stmt_key, stmt_name in statements.items():
            try:
                print(f"  📥 Đang tải {stmt_name} cho sàn {exchange}...")
                df = vnf.load(exchange=exchange, statement=stmt_key)
                if df is None or df.empty: continue
                value_col = find_value_column(df)
                if not value_col: continue
                rename_map = {'ticker': 'Mã chứng khoán', 'year': 'Năm', 'item_name': 'Chỉ tiêu tiếng Việt'}
                if value_col != 'value': rename_map[value_col] = 'Giá trị'
                else: rename_map['value'] = 'Giá trị'
                if 'item_name' not in df.columns and 'item' in df.columns: rename_map['item'] = 'Chỉ tiêu tiếng Việt'
                df = df.rename(columns=rename_map)
                if 'Giá trị' not in df.columns or 'Mã chứng khoán' not in df.columns: continue
                df['Mã chứng khoán'] = df['Mã chứng khoán'].astype(str).str.strip().str.upper()
                df = df[df['Mã chứng khoán'].isin(target_symbols)]
                for _, row in df.iterrows():
                    fv = format_value(row['Giá trị'])
                    if fv is None or fv == 0: continue  # Bỏ ô thiếu/0 trong dòng BCTC.
                    symbol = row['Mã chứng khoán']
                    company_name, sector_name = get_company_profile(symbol)
                    year_number = pd.to_numeric(row['Năm'], errors='coerce')
                    if pd.isna(year_number):
                        continue
                    year_val = str(int(year_number))
                    metric_vn = force_vietnamese_label(row['Chỉ tiêu tiếng Việt'], stmt_name)
                    if not metric_vn: continue
                    records.append({
                        'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name,
                        'Tên ngành': sector_name, 'Loại báo cáo': stmt_name,
                        'Loại kỳ': 'Năm', 'Năm': year_val, 'Ngày kỳ': f"{year_val}-12-31",
                        'Chỉ tiêu tiếng Việt': metric_vn, 'Giá trị': fv,
                        '_raw_metric_label': str(row.get('item_name', row.get('item', '')) or ''),
                        '_raw_item_code': str(row.get('item_code', '') or ''),
                        '_raw_period_type': 'YEAR', '_raw_period_date': str(row.get('report_date', year_val)),
                        # This library abstracts its upstream HTTP endpoint; do
                        # not invent a URL when the adapter does not expose one.
                        '_source_url': '',
                        'Phạm vi báo cáo': str(row.get('scope', row.get('report_scope', '')) or ''),
                        'Chế độ kế toán': str(row.get('accounting_regime', row.get('accounting_standard', '')) or ''),
                        'Đơn vị tiền tệ': str(row.get('currency', '') or ''),
                        'Đơn vị gốc': str(row.get('unit', row.get('unit_name', '')) or ''),
                    })
            except Exception as e:
                print(f"  ⚠️ Lỗi {stmt_name} {exchange}: {e}")
    return records

# ==========================================
# 9. YFINANCE MULTITHREAD (GIỮ NGUYÊN)
# ==========================================
def process_single_ticker(symbol, category):
    recs = []
    # Universe HOSE: chỉ dùng hậu tố Yahoo Finance của HOSE.
    suffixes = ['.VN']
    for suffix in suffixes:
        try:
            ticker = yf.Ticker(f"{symbol}{suffix}", session=session)
            before = len(recs)
            bs_df = getattr(ticker, 'balance_sheet', None)
            for attr, raw, ky in (('balance_sheet', 'Balance_Sheet', 'Năm'),
                                  ('quarterly_balance_sheet', 'Balance_Sheet', 'Quý'),
                                  ('financials', 'Income_Statement', 'Năm'),
                                  ('quarterly_financials', 'Income_Statement', 'Quý'),
                                  ('cashflow', 'Cash_Flow', 'Năm'),
                                  ('quarterly_cashflow', 'Cash_Flow', 'Quý')):
                try:
                    recs.extend(parse_financial_df(symbol, getattr(ticker, attr, None), raw, ky))
                except Exception:
                    pass
            recs.extend(fetch_market_and_valuation_metrics(symbol, ticker, bs_df))
            recs.extend(fetch_historical_dividends(symbol, ticker))
            if len(recs) > before or suffix == suffixes[-1]:
                break
        except Exception as exc:
            if suffix == suffixes[-1]:
                print(f"  ⚠️ Yahoo {symbol} ({category}): {type(exc).__name__}")
    return recs

# ==========================================
# 9.5. BÙ BCTC QUÝ BẰNG YFINANCE ĐA LUỒNG (GIỮ NGUYÊN)
# ==========================================
QUARTER_WORKERS = 8
QUARTER_TICKER_BUDGET = 20
QUARTER_TOTAL_BUDGET = 600
QUARTER_MIN_PERIODS = 4

def fetch_yf_quarter_single(symbol, category=None):
    recs = []
    t0 = time.monotonic()
    # Universe HOSE: không thử mã HNX.
    suffixes = ['.VN']
    for suffix in suffixes:
        try:
            ticker = yf.Ticker(f"{symbol}{suffix}")
        except Exception:
            continue
        before = len(recs)
        for attr, raw in (('quarterly_balance_sheet', 'Balance_Sheet'),
                          ('quarterly_income_stmt', 'Income_Statement'),
                          ('quarterly_cashflow', 'Cash_Flow')):
            if time.monotonic() - t0 > QUARTER_TICKER_BUDGET:
                break
            try:
                df = getattr(ticker, attr, None)
                recs.extend(parse_financial_df(symbol, df, raw, 'Quý'))
            except Exception:
                pass
        if len(recs) > before or suffix == suffixes[-1]:
            break
    return recs

def fetch_quarter_multithread(symbols, market_map=None):
    all_recs = []
    if not symbols: return all_recs
    total = len(symbols)
    done = 0
    executor = ThreadPoolExecutor(max_workers=QUARTER_WORKERS)
    market_map = market_map or {}
    futures = {executor.submit(fetch_yf_quarter_single, s, market_map.get(s)): s for s in symbols}
    try:
        for future in as_completed(futures, timeout=QUARTER_TOTAL_BUDGET):
            done += 1
            sym = futures[future]
            try:
                res = future.result()
                if res:
                    all_recs.extend(res)
                    if done % 20 == 0 or done == total:
                        print(f"  ✓ [{done}/{total}] {sym}: +{len(res):,} dòng quý")
            except Exception:
                pass
    except Exception as e:
        print(f"  ⚠️ Hết ngân sách thời gian bù quý ({type(e).__name__}) — dùng phần đã cào được ({done}/{total}).")
    finally:
        executor.shutdown(wait=False, cancel_futures=True)
    return all_recs

# ==========================================
# 10. CLEANING & SOURCE TRACKING (5 TẦNG + CỔNG DỊCH + 🆕 v22 CHUẨN ĐƠN VỊ)
# ==========================================
def _add_source(records, source_name, priority=None):
    if priority is None: priority = PRIORITY_MAP.get(source_name, 99)
    fetched_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    provider = SOURCE_REGISTRY.get(source_name, source_name)
    for r in records:
        r.setdefault('_source_label', r.get('_raw_metric_label', r.get('Chỉ tiêu tiếng Việt', '')))
        r.setdefault('_source_item_code', r.get('_raw_item_code', ''))
        r.setdefault('_source_period', r.get('_raw_period_date', r.get('Ngày kỳ', '')))
        r.setdefault('_source_provider', r.get('_provider') or provider)
        r['_source'] = source_name
        r['_priority'] = priority
        inherited_provider = ""
        for candidate in (r.get('_provider'), r.get('Nguồn dữ liệu')):
            try:
                if candidate is None or pd.isna(candidate):
                    continue
            except (TypeError, ValueError):
                pass
            candidate_text = str(candidate).strip()
            if candidate_text.lower() not in {"", "nan", "none", "null", "unknown"}:
                inherited_provider = candidate_text
                break
        r['_provider'] = inherited_provider or str(provider)
        fetched_value = r.get('_fetched_at')
        try:
            if fetched_value is None or pd.isna(fetched_value) or str(fetched_value).strip().lower() in {"", "nan", "none", "null"}:
                fetched_value = fetched_at
        except (TypeError, ValueError):
            fetched_value = fetched_at
        r['_fetched_at'] = str(fetched_value)
    return records


_BUSINESS_IDENTITY_COLUMNS = (
    'Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Năm', 'Ngày kỳ',
    'Chỉ tiêu tiếng Việt',
)
_REPORT_BASIS_COLUMNS = (
    'Phạm vi báo cáo', 'Chế độ kế toán', 'Đơn vị tiền tệ', 'Đơn vị chuẩn',
    'Cơ sở kỳ', 'Ngày bắt đầu kỳ', 'Tình trạng điều chỉnh',
)


def _business_duplicate_mask(frame):
    """Match the same reported fact without conflating scopes or accounting bases."""
    if frame is None:
        return pd.Series(dtype=bool)
    if frame.empty:
        return pd.Series(False, index=frame.index)
    columns = [c for c in _BUSINESS_IDENTITY_COLUMNS + _REPORT_BASIS_COLUMNS if c in frame.columns]
    normalized = pd.DataFrame(index=frame.index)
    for position, column in enumerate(columns):
        values = frame[column].fillna('').astype(str).str.replace(r'\s+', ' ', regex=True).str.strip().str.casefold()
        values = values.replace({'nan': '', 'none': '', 'null': '', 'n/a': '', 'na': '', '--': '', '-': ''})
        if column == 'Phạm vi báo cáo':
            values = values.replace({'consolidated': 'hợp nhất', 'separate': 'riêng lẻ'})
        normalized[f'key_{position}'] = values
    return normalized.duplicated(keep='first')


def _drop_business_duplicates(frame):
    """Drop repeated business facts after priority sorting; return removed count."""
    if frame is None or frame.empty:
        return frame, 0
    work = frame.copy()
    if '_priority' in work.columns:
        sort_columns = ['_priority'] + (['_fetched_at'] if '_fetched_at' in work.columns else [])
        ascending = [True] + ([False] if '_fetched_at' in work.columns else [])
        work = work.sort_values(sort_columns, ascending=ascending, kind='stable')
    duplicate_mask = _business_duplicate_mask(work)
    removed = int(duplicate_mask.sum())
    return work.loc[~duplicate_mask].copy(), removed

def apply_first_principles_cleaning_legacy(df):
    print("\n🧹 BƯỚC 6: 5 TẦNG CLEANING...")
    if df is None or df.empty:
        return pd.DataFrame(columns=STANDARD_COLUMNS)

    df = df.copy()
    df['Giá trị'] = pd.to_numeric(df['Giá trị'].astype(str).str.replace(',', '').str.strip(), errors='coerce')
    df = df.dropna(subset=['Mã chứng khoán', 'Chỉ tiêu tiếng Việt', 'Giá trị'])
    df['Mã chứng khoán'] = df['Mã chứng khoán'].astype(str).str.strip().str.upper()
    df = df[~df['Mã chứng khoán'].isin(['', 'NAN', 'NONE', 'NULL'])]
    df = df[df['Chỉ tiêu tiếng Việt'].astype(str).str.strip().ne('')]
    df = df[~df['Chỉ tiêu tiếng Việt'].astype(str).str.strip().str.lower().isin(['nan', 'none', 'null'])]

    # 🆕 v22: CHUẨN ĐƠN VỊ giá / SLCP / vốn hoá ngay trong cleaning (chặn cả dữ liệu cũ từ Supabase)
    m_price = df['Chỉ tiêu tiếng Việt'] == 'Giá cổ phiếu hiện tại'
    if m_price.any():
        df.loc[m_price, 'Giá trị'] = df.loc[m_price, 'Giá trị'].map(norm_price)
    m_sh = df['Chỉ tiêu tiếng Việt'] == 'Tổng số lượng cổ phiếu lưu hành'
    if m_sh.any():
        df.loc[m_sh, 'Giá trị'] = df.loc[m_sh, 'Giá trị'].map(norm_shares)
    m_mc = df['Chỉ tiêu tiếng Việt'] == 'Vốn hóa thị trường'
    if m_mc.any():
        df.loc[m_mc, 'Giá trị'] = df.loc[m_mc, 'Giá trị'].map(norm_market_cap)
    before_unit = len(df)
    df = df.dropna(subset=['Giá trị'])
    if before_unit - len(df):
        print(f"  [Tầng 1b] 🆕 v22: loại {before_unit - len(df):,} dòng giá/SLCP/vốn hoá ngoài thang đơn vị.")
    print(f"  [Tầng 1] Loại NULL/NaN/Inf; còn {len(df):,} dòng.")

    before2 = len(df)
    df, _ = sweep_labels(df)
    print(f"  [Tầng 2] Ép chuẩn VAS + dịch Anh + bóc [n] + chặn rác. Còn {len(df):,} dòng (bỏ {before2 - len(df):,}).")

    mask = (df['Loại kỳ'] == 'Quý') & df['Ngày kỳ'].astype(str).str.match(r'^\d{4}-\d{2}-\d{2}$')
    if mask.any():
        s = df.loc[mask, 'Ngày kỳ'].astype(str)
        df.loc[mask, 'Ngày kỳ'] = s.str[:4] + '-Q' + ((s.str[5:7].astype(int) - 1) // 3 + 1).astype(str)
        print(f"  [Tầng 2.5] Chuẩn hoá {int(mask.sum()):,} nhãn quý về 'YYYY-Qn'.")

    df, removed_duplicates = _drop_business_duplicates(df)
    print(f"  [Tầng 3] Deduplication theo mã/kỳ/phạm vi/đơn vị: bỏ {removed_duplicates:,}; còn {len(df):,} dòng.")

    print("  [Tầng 4] Kiểm tra Cân đối kế toán (Chỉ cảnh báo)...")
    bctc_df = df[df['Loại báo cáo'].astype(str).str.contains('Bảng cân đối', na=False)]
    if not bctc_df.empty:
        try:
            pivot = bctc_df.pivot_table(index=['Mã chứng khoán', 'Ngày kỳ'], columns='Chỉ tiêu tiếng Việt', values='Giá trị', aggfunc='first').reset_index()
            col_assets = next((c for c in pivot.columns if 'Tổng cộng tài sản' in str(c) or 'Tổng tài sản' in str(c)), None)
            col_liab = next((c for c in pivot.columns if 'Nợ phải trả' in str(c)), None)
            col_equity = next((c for c in pivot.columns if 'Vốn chủ sở hữu' in str(c)), None)

            if col_assets and col_liab and col_equity:
                pivot['_diff'] = (pivot[col_assets] - (pivot[col_liab] + pivot[col_equity])).abs()
                invalid_count = len(pivot[pivot['_diff'] > 1000])
                print(f"  [Tầng 4] ⚠️ Phát hiện {invalid_count} kỳ BCTC lệch Cân đối (Vẫn giữ lại).")
            else:
                print("  [Tầng 4] ⚠️ Không đủ 3 cột để kiểm tra.")
        except Exception: pass

    print("  [Tầng 5] Chuẩn hóa giá trị số và loại dòng thiếu dữ liệu...")

    vals = pd.to_numeric(df['Giá trị'], errors='coerce')
    keep = vals.notna() & np.isfinite(vals)
    df = df.loc[keep].copy()
    vals = vals.loc[keep]
    if df.empty:
        return pd.DataFrame(columns=STANDARD_COLUMNS)
    fmt = df['Giá trị'].map(exact_numeric_text)
    df['Giá trị'] = fmt
    df = df[df['Giá trị'].astype(str).str.strip().ne('')]

    if 'Năm' in df.columns:
        nam = pd.to_numeric(df['Năm'], errors='coerce')
        nam_tu_ngay = pd.to_numeric(df['Ngày kỳ'].astype(str).str.extract(r'(\d{4})')[0], errors='coerce')
        df['Năm'] = nam.fillna(nam_tu_ngay).fillna(datetime.now().year).astype(int)

    print(f"  [Tầng 5] ✅ Đã xóa dòng trắng. Còn {len(df):,} dòng.")
    return df[STANDARD_COLUMNS]


def apply_first_principles_cleaning(df):
    """Five-stage gate: schema, normalization, plausibility, consensus, output provenance."""
    print("\n🧹 BƯỚC 6: 5 TẦNG KIỂM SOÁT DỮ LIỆU...")
    empty = pd.DataFrame(columns=OUTPUT_COLUMNS)
    if df is None or df.empty:
        return empty
    work = df.copy()
    for col in STANDARD_COLUMNS + DOCUMENT_METADATA_COLUMNS:
        if col not in work.columns:
            work[col] = np.nan if col in ("Năm", "Giá trị") else ""
    for col, default in (("_source", "UNKNOWN"), ("_provider", "UNKNOWN"),
                         ("_priority", 99), ("_fetched_at", "")):
        if col not in work.columns:
            work[col] = default
    before = len(work)

    # Tier 1 is maintained in its own module so the same ingestion rules can
    # be reused by scheduled jobs and future community-data tooling.
    work, input_audit = validate_input_dataframe(
        work,
        standard_columns=STANDARD_COLUMNS,
        document_metadata_columns=DOCUMENT_METADATA_COLUMNS,
        allowed_symbols=HOSE_TICKER_SET | ALLOWED_INDEX_TICKERS,
        format_value=format_value,
        exact_numeric_text=exact_numeric_text,
    )
    if work.empty:
        return empty

    # Tier 2: units, report periods, VAS and Vietnamese labels.
    work["Loại báo cáo"] = work["Loại báo cáo"].fillna("").astype(str).str.strip()
    work["Loại kỳ"] = work["Loại kỳ"].fillna("").astype(str).str.strip()
    period_map = {"annual": "Năm", "year": "Năm", "yearly": "Năm",
                  "quarter": "Quý", "quarterly": "Quý", "realtime": "Real-time"}
    work["Loại kỳ"] = work["Loại kỳ"].map(lambda x: period_map.get(x.lower(), x))
    for label, normalizer in (("Giá cổ phiếu hiện tại", norm_price),
                              ("Tổng số lượng cổ phiếu lưu hành", norm_shares),
                              ("Vốn hóa thị trường", norm_market_cap)):
        mask = work["Chỉ tiêu tiếng Việt"].eq(label)
        if mask.any():
            work.loc[mask, "Giá trị"] = work.loc[mask, "Giá trị"].map(normalizer)
            work.loc[mask, "_value_exact"] = work.loc[mask, "Giá trị"].map(exact_numeric_text)
    work = work.dropna(subset=["Giá trị"])
    before_labels = len(work)
    work, _ = sweep_labels(work)
    print(f"  [Tầng 2/5] Chuẩn đơn vị + VAS + nhãn: {len(work):,}/{before_labels:,} dòng.")
    if work.empty:
        return empty

    # Tier 3: valid reporting periods, no fabricated dates, no future/stale quotes.
    work["Ngày kỳ"] = work["Ngày kỳ"].fillna("").astype(str).str.strip()
    iso_date_prefix = work["Ngày kỳ"].str.extract(r"^(\d{4}-\d{2}-\d{2})", expand=False)
    work.loc[iso_date_prefix.notna(), "Ngày kỳ"] = iso_date_prefix[iso_date_prefix.notna()]
    year_from_period = work["Ngày kỳ"].str.extract(r"(\d{4})", expand=False)
    # The period date is authoritative when the stored year disagrees with it.
    years = pd.to_numeric(year_from_period, errors="coerce").fillna(pd.to_numeric(work["Năm"], errors="coerce"))
    work["Năm"] = years
    valid_year = years.between(1990, datetime.now().year + 1)
    # Canonicalize all quarter encodings before consensus/deduplication:
    #   (Quý, 2026-Q3), (Quý 3, 2026-09-30), and (Quarter 3, 2026-Q3)
    # become (Quý, 2026-09-30). This prevents duplicate rows from period aliases.
    period_text = work["Loại kỳ"].astype(str).str.strip()
    quarter_from_type = period_text.str.extract(r"(?i)^(?:quý|quarter)\s*([1-4])$", expand=False)
    quarter_from_code = work["Ngày kỳ"].str.extract(r"^(\d{4})-Q([1-4])$", flags=re.IGNORECASE)[1]
    quarter_number = quarter_from_code.fillna(quarter_from_type)
    iso_month = pd.to_numeric(work["Ngày kỳ"].str.extract(r"^\d{4}-(\d{2})-\d{2}$", expand=False), errors="coerce")
    month_quarter = (((iso_month - 1) // 3) + 1).where(period_text.str.lower().isin({"quý", "quarter"})).dropna().astype(int).astype(str)
    quarter_number = quarter_number.fillna(month_quarter)
    quarter_end = quarter_number.map({"1": "03-31", "2": "06-30", "3": "09-30", "4": "12-31"})
    quarter_mask = quarter_number.notna() & quarter_end.notna() & years.notna()
    if quarter_mask.any():
        work.loc[quarter_mask, "Loại kỳ"] = "Quý"
        work.loc[quarter_mask, "Ngày kỳ"] = (
            years.loc[quarter_mask].astype(int).astype(str) + "-" + quarter_end.loc[quarter_mask]
        )
    has_period = work["Ngày kỳ"].str.match(r"^\d{4}-12-31$|^\d{4}-Q[1-4]$|^\d{4}-\d{2}-\d{2}$")
    work = work[valid_year & has_period].copy()
    date_part = work["Ngày kỳ"].str.match(r"^\d{4}-\d{2}-\d{2}$")
    parsed_dates = pd.to_datetime(work.loc[date_part, "Ngày kỳ"], errors="coerce")
    invalid_date_idx = parsed_dates[parsed_dates.isna()].index
    if len(invalid_date_idx):
        work = work.drop(index=invalid_date_idx)
        parsed_dates = parsed_dates.drop(index=invalid_date_idx)
    future_idx = parsed_dates[parsed_dates > pd.Timestamp.now().normalize() + pd.Timedelta(days=1)].index
    if len(future_idx):
        work = work.drop(index=future_idx)
    live_metric = work["Chỉ tiêu tiếng Việt"].isin({"Giá cổ phiếu hiện tại", "Tổng số lượng cổ phiếu lưu hành", "Vốn hóa thị trường"})
    live_dates = pd.to_datetime(work.loc[live_metric, "Ngày kỳ"], errors="coerce")
    stale_idx = live_dates[(pd.Timestamp.now().normalize() - live_dates).dt.days > REALTIME_MAX_AGE_DAYS].index
    if len(stale_idx):
        work = work.drop(index=stale_idx)
    print(f"  [Tầng 3/5] Kỳ hợp lệ + chặn ngày tương lai/giá quá cũ: còn {len(work):,} dòng.")
    if work.empty:
        return empty

    # Tier 4: compare independent providers only; mirrors/cached FINEX are not confirmation.
    # Keep distinct statement scope/currency/accounting bases as separate facts.
    # A blank or unknown basis never gets merged into a known consolidated row.
    for col in (
        "Phạm vi báo cáo", "Chế độ kế toán", "Đơn vị tiền tệ", "Đơn vị chuẩn",
        "Cơ sở kỳ", "Ngày bắt đầu kỳ", "Tình trạng điều chỉnh",
    ):
        if col not in work:
            work[col] = ""
        normalized = work[col].fillna("").astype(str).str.strip().str.casefold()
        if col == "Phạm vi báo cáo":
            normalized = normalized.replace({"consolidated": "hợp nhất", "separate": "riêng lẻ"})
        work[f"_group_{col}"] = normalized
    keys = [
        "Mã chứng khoán", "Loại báo cáo", "Loại kỳ", "Ngày kỳ", "Chỉ tiêu tiếng Việt",
        "_group_Phạm vi báo cáo", "_group_Chế độ kế toán",
        "_group_Đơn vị tiền tệ", "_group_Đơn vị chuẩn",
        "_group_Cơ sở kỳ", "_group_Ngày bắt đầu kỳ", "_group_Tình trạng điều chỉnh",
    ]
    work["_priority"] = pd.to_numeric(work["_priority"], errors="coerce").fillna(99)
    work["_provider"] = work["_provider"].fillna("").astype(str).str.strip().replace("", "Không rõ nguồn · cần xác minh")
    work["_source"] = work["_source"].fillna("").astype(str).str.strip().replace("", "UNKNOWN")
    missing_provider = work["_provider"].str.lower().isin({"unknown", "nan", "none", "null", "undefined"})
    if missing_provider.any():
        mapped_provider = work.loc[missing_provider, "_source"].map(SOURCE_REGISTRY)
        work.loc[missing_provider, "_provider"] = mapped_provider.fillna("Không rõ nguồn · cần xác minh")
    independent_sources = {"VN_FINANCIAL", "YFINANCE", "YF_QUARTER", "VNDIRECT_BCTC", "OFFICIAL_FILING"}
    work = work.sort_values(["_priority", "_fetched_at"], ascending=[True, False], kind="stable")
    # Assign group ids once and do detailed Python-level reconciliation only
    # for duplicated keys. The previous loop visited every one of ~460k rows
    # as a separate group, causing the 20-minute workflow timeout.
    work["_audit_group_id"] = work.groupby(keys, dropna=False, sort=False).ngroup()
    group_sizes = work.groupby("_audit_group_id", sort=False).size()
    duplicate_group_ids = set(group_sizes[group_sizes.gt(1)].index.tolist())
    duplicate_rows_removed = int((group_sizes[group_sizes.gt(1)] - 1).sum())
    winner_rows = work.drop_duplicates("_audit_group_id", keep="first").copy()
    winner_rows["_audit_sources"] = ""
    winner_rows["_audit_count"] = 0
    winner_rows["_recorded_provider_count"] = 0
    winner_rows["_comparable_sources"] = ""
    winner_rows["_audit_status"] = "Chưa đối chiếu độc lập"
    audit_by_group = {}
    duplicate_rows = work[work["_audit_group_id"].isin(duplicate_group_ids)]
    for group_id, group in duplicate_rows.groupby("_audit_group_id", sort=False):
        independent = group[group["_source"].isin(independent_sources)]
        # Two APIs are only a numeric cross-check when currency, unit,
        # accounting basis, and consolidation scope are explicit and equal.
        compare_meta = [
            "Đơn vị tiền tệ", "Đơn vị chuẩn", "Chế độ kế toán", "Phạm vi báo cáo",
            "Cơ sở kỳ", "Ngày bắt đầu kỳ", "Tình trạng điều chỉnh",
        ]
        for col in compare_meta:
            if col not in independent:
                independent[col] = ""
            independent[col] = independent[col].fillna("").astype(str).str.strip().str.casefold()
        comparable = independent.copy()
        if not comparable.empty:
            unknown_meta = {"", "not_stated", "không nêu", "unknown", "n/a", "na", "chưa rõ", "khác", "other"}
            complete_meta = comparable[compare_meta].apply(
                lambda column: column.astype(str).str.strip().str.casefold().map(lambda value: value not in unknown_meta)
            ).all(axis=1)
            comparable = comparable.loc[complete_meta]
        meta_signature_count = comparable[compare_meta].drop_duplicates().shape[0] if not comparable.empty else 0
        if meta_signature_count != 1:
            comparable = comparable.iloc[0:0]
        per_provider = comparable.groupby("_provider", sort=False)["Giá trị"].median()
        source_values = pd.to_numeric(per_provider, errors="coerce").dropna()
        source_count = int(source_values.index.nunique())
        spread = 0.0
        provider_inconsistent = False
        for _, provider_rows in comparable.groupby("_provider", sort=False):
            provider_vals = pd.to_numeric(provider_rows["Giá trị"], errors="coerce").dropna()
            if len(provider_vals) > 1:
                provider_spread = (float(provider_vals.max()) - float(provider_vals.min())) / max(abs(float(provider_vals.median())), 1.0)
                if provider_spread > CROSS_SOURCE_RELATIVE_TOLERANCE:
                    provider_inconsistent = True
                    break
        if source_count > 1:
            center = float(np.median(source_values.values))
            spread = (float(source_values.max()) - float(source_values.min())) / max(abs(center), 1.0)
        recorded_provider_count = int(independent["_provider"].nunique()) if not independent.empty else 0
        # Even when scope/unit metadata is incomplete, detect differing numbers
        # across providers and flag the chosen representative instead of hiding it.
        raw_provider_values = pd.to_numeric(independent["Giá trị"], errors="coerce") if not independent.empty else pd.Series(dtype=float)
        raw_by_provider = independent.assign(_numeric_value=raw_provider_values).dropna(subset=["_numeric_value"]).groupby("_provider", sort=False)["_numeric_value"].median() if not independent.empty else pd.Series(dtype=float)
        raw_cross_provider_conflict = False
        raw_within_provider_conflict = False
        if not independent.empty:
            for _, raw_provider_rows in independent.assign(_numeric_value=raw_provider_values).dropna(subset=["_numeric_value"]).groupby("_provider", sort=False):
                raw_numbers = raw_provider_rows["_numeric_value"]
                if len(raw_numbers) > 1:
                    provider_center = float(np.median(raw_numbers.values))
                    provider_spread = (float(raw_numbers.max()) - float(raw_numbers.min())) / max(abs(provider_center), 1.0)
                    if provider_spread > CROSS_SOURCE_RELATIVE_TOLERANCE:
                        raw_within_provider_conflict = True
                        break
        if raw_by_provider.size > 1:
            raw_center = float(np.median(raw_by_provider.values))
            raw_spread = (float(raw_by_provider.max()) - float(raw_by_provider.min())) / max(abs(raw_center), 1.0)
            raw_cross_provider_conflict = raw_spread > CROSS_SOURCE_RELATIVE_TOLERANCE
        status = ("Cần đối chiếu: cùng nguồn có nhiều giá trị nhưng metadata thiếu/khác" if raw_within_provider_conflict and meta_signature_count != 1
                  else "Cần đối chiếu: các nguồn có số khác nhau nhưng metadata thiếu/khác" if raw_cross_provider_conflict and meta_signature_count != 1
                  else "Cần đối chiếu: cùng nguồn có số liệu mâu thuẫn" if provider_inconsistent
                  else "Cần đối chiếu" if spread > CROSS_SOURCE_RELATIVE_TOLERANCE
                  else "Đã đối chiếu độc lập" if source_count > 1
                  else "Một nguồn độc lập" if source_count == 1
                  else "Chưa đối chiếu: thiếu metadata tương thích" if recorded_provider_count > 1
                  else "Chưa đối chiếu độc lập")
        source_names = " | ".join(str(x) for x in source_values.index.tolist())
        if not source_names and not raw_by_provider.empty:
            source_names = " | ".join(str(x) for x in raw_by_provider.index.tolist())
        audit_by_group[group_id] = {
            "_audit_sources": source_names,
            "_audit_count": source_count,
            "_recorded_provider_count": recorded_provider_count,
            "_comparable_sources": source_names,
            "_audit_status": status,
        }
    if audit_by_group:
        audit_map = pd.DataFrame.from_dict(audit_by_group, orient="index")
        audit_map.index.name = "_audit_group_id"
        audit_map = audit_map.reindex(columns=["_audit_sources", "_audit_count", "_recorded_provider_count", "_comparable_sources", "_audit_status"])
        winner_rows = winner_rows.set_index("_audit_group_id", drop=False)
        for col in audit_map.columns:
            winner_rows[col] = audit_map[col].reindex(winner_rows.index).combine_first(winner_rows[col])
        winner_rows = winner_rows.reset_index(drop=True)
    work = winner_rows
    conflicts = int(work["_audit_status"].astype(str).str.startswith("Cần đối chiếu").sum())
    print(f"  [Tầng 4/5] Đối chiếu nguồn: gộp {duplicate_rows_removed:,} bản ghi cùng khóa nghiệp vụ; còn {len(work):,}; {conflicts:,} nhóm cần rà vì lệch số.")

    # Tier 5: balance-sheet consistency, format and persist per-row provenance.
    warning_periods = set()
    bctc = work[work["Loại báo cáo"].astype(str).str.contains("Bảng cân đối", na=False)]
    if not bctc.empty:
        try:
            wide = bctc.pivot_table(index=["Mã chứng khoán", "Loại kỳ", "Ngày kỳ", "Phạm vi báo cáo"], columns="Chỉ tiêu tiếng Việt", values="Giá trị", aggfunc="first")
            assets = next((c for c in wide.columns if "Tổng tài sản" in str(c) or "Tổng cộng tài sản" in str(c)), None)
            liabs = next((c for c in wide.columns if "Nợ phải trả" in str(c)), None)
            equity = next((c for c in wide.columns if "Vốn chủ sở hữu" in str(c)), None)
            if assets and liabs and equity:
                diff = (wide[assets] - wide[liabs] - wide[equity]).abs()
                bad = diff > np.maximum(wide[assets].abs() * 0.03, 1_000_000)
                warning_periods = set(diff[bad].index.tolist())
        except Exception as exc:
            print(f"  ⚠️ Không chạy được kiểm tra cân đối BCTC: {type(exc).__name__}")

    output_rows = []
    def has_export_text(value):
        try:
            if value is None or pd.isna(value):
                return False
        except (TypeError, ValueError):
            pass
        return str(value).strip().casefold() not in {"", "nan", "none", "null", "n/a", "-", "--"}

    for row in work.to_dict("records"):
        value = float(row["Giá trị"])
        if not math.isfinite(value):
            continue
        formatted = row.get("_value_exact") or exact_numeric_text(value)
        if formatted is None:
            continue
        quality = row.get("_audit_status", "Một nguồn")
        row_key = (row["Mã chứng khoán"], row["Loại kỳ"], row["Ngày kỳ"], str(row.get("Phạm vi báo cáo", "")))
        if "Bảng cân đối" in str(row.get("Loại báo cáo", "")) and row_key in warning_periods:
            quality = "Cần đối chiếu BCTC" if quality == "Đã đối chiếu" else f"{quality}; lệch cân đối"
        item = {col: row.get(col, "") for col in STANDARD_COLUMNS}
        item.update({col: row.get(col, "") for col in DOCUMENT_METADATA_COLUMNS})
        item["Giá trị"] = formatted
        item["Năm"] = int(float(row["Năm"]))
        profile_name, profile_sector = get_company_profile(str(item.get("Mã chứng khoán", "")))
        if not has_export_text(item.get("Tên doanh nghiệp")):
            item["Tên doanh nghiệp"] = profile_name or "Chưa có tên doanh nghiệp"
        if not has_export_text(item.get("Tên ngành")):
            item["Tên ngành"] = profile_sector or "Chưa phân loại ngành"
        source_name = str(row.get("_provider") or SOURCE_REGISTRY.get(row.get("_source"), row.get("_source", "UNKNOWN"))).strip()
        item["Nguồn dữ liệu"] = source_name or "Không rõ nguồn · cần xác minh"
        # Empty cross-check cells are ambiguous in exported tables. State clearly
        # when an independent source was not available; never imply a match.
        crosscheck_value = row.get("_audit_sources", "")
        crosscheck_sources = str(crosscheck_value).strip() if has_export_text(crosscheck_value) else ""
        item["Nguồn đối chiếu"] = crosscheck_sources or "Chưa có nguồn đối chiếu độc lập"
        item["Thời điểm cào UTC"] = str(row.get("_fetched_at", ""))
        item["Nhãn nguồn nguyên bản"] = str(row.get("_source_label", row.get("_raw_metric_label", "")) or "")
        item["Mã chỉ tiêu nguồn"] = str(row.get("_source_item_code", row.get("_raw_item_code", "")) or "")
        item["Kỳ nguồn"] = str(row.get("_source_period", row.get("_raw_period_date", row.get("Ngày kỳ", ""))) or "")
        item["Nhà cung cấp ghi nhận"] = str(row.get("_source_provider", row.get("_provider", "")) or "")
        item["URL nguồn"] = str(row.get("_source_url", "") or "")
        if item["Nguồn dữ liệu"] == "Không rõ nguồn · cần xác minh":
            quality = f"{quality}; thiếu nguồn gốc"
        if (str(row.get("_source", "")).strip().upper() == "DAILY"
                and "mirror" in item["Nguồn dữ liệu"].lower()):
            quality = f"{quality}; kế thừa từ mirror, chưa xác minh nguồn gốc ban đầu"
        metric_name = str(item.get("Chỉ tiêu tiếng Việt", "")).strip().lower()
        if metric_name in {"lãi cơ bản trên cổ phiếu", "lãi suy giảm trên cổ phiếu"} and abs(value) > 1_000_000:
            quality = f"{quality}; EPS ngoại lệ >1.000.000 đồng/cp, cần kiểm tra BCTC gốc"
        report_name = str(item.get("Loại báo cáo", "")).casefold()
        is_financial_statement = any(token in report_name for token in ("bảng cân đối", "kết quả kinh doanh", "lưu chuyển tiền"))
        if value == 0 and is_financial_statement and str(row.get("_source", "")).strip().upper() != "DERIVED":
            quality = f"{quality}; giá trị 0 từ nguồn, cần xác minh BCTC gốc"
        item["Trạng thái kiểm tra"] = quality
        item["Số nguồn đối chiếu"] = int(row.get("_audit_count", 0))
        status_text = str(quality).casefold()
        if "lệch" in status_text or "cần đối chiếu" in status_text or "thiếu nguồn gốc" in status_text:
            item["Mức độ tin cậy"] = "D · cần rà soát"
        elif "đã đối chiếu" in status_text or "khớp số với bctc gốc" in status_text:
            item["Mức độ tin cậy"] = "B · đã có đối chiếu"
        elif str(row.get("_source", "")).upper() == "DERIVED":
            item["Mức độ tin cậy"] = "E · chỉ số tính toán"
        else:
            item["Mức độ tin cậy"] = "C · một nguồn/chưa xác minh"
        # Do not publish visually blank records. Optional audit/document fields
        # may be blank when the provider does not expose them, but core fields
        # and the cross-check cell must always be explicit.
        if not all(has_export_text(item.get(col, "")) for col in (
            "Mã chứng khoán", "Tên doanh nghiệp", "Tên ngành", "Loại báo cáo",
            "Loại kỳ", "Ngày kỳ", "Chỉ tiêu tiếng Việt", "Giá trị",
            "Nguồn dữ liệu", "Nguồn đối chiếu", "Trạng thái kiểm tra",
        )):
            continue
        output_rows.append(item)
    result = pd.DataFrame(output_rows, columns=OUTPUT_COLUMNS)
    # Final defensive gate: no empty required text or non-finite/missing value.
    if not result.empty:
        required_text = [
            "Mã chứng khoán", "Tên doanh nghiệp", "Tên ngành", "Loại báo cáo",
            "Loại kỳ", "Ngày kỳ", "Chỉ tiêu tiếng Việt", "Nguồn dữ liệu",
            "Nguồn đối chiếu", "Trạng thái kiểm tra",
        ]
        for col in required_text:
            result[col] = result[col].fillna("").astype(str).str.strip()
        numeric_value = pd.to_numeric(result["Giá trị"], errors="coerce")
        valid = numeric_value.notna() & np.isfinite(numeric_value)
        for col in required_text:
            valid &= ~result[col].str.casefold().isin({"", "nan", "none", "null", "n/a", "-", "--"})
        removed_final = int((~valid).sum())
        result = result.loc[valid].copy()
        if removed_final:
            print(f"  [Tầng 5/5] 🧹 Cổng xuất loại {removed_final:,} dòng còn thiếu trường bắt buộc.")
    print(f"  [Tầng 5/5] Chốt lưu: {len(result):,} dòng; {result['Nguồn dữ liệu'].nunique() if not result.empty else 0} nguồn/provider; ô đối chiếu rỗng=0.")
    return result

# ==========================================
# 10.5 🆕 v23.4: CHỈ SỐ ĐỊNH GIÁ DẪN XUẤT BẰNG PANDAS/NUMPY (hết dòng P/E, P/B, ROE = 0)
# ==========================================
VAL_METRIC_ALIASES = {
    'LNST': ['Lợi nhuận sau thuế TNDN', 'LNST của công ty mẹ', 'Lợi nhuận sau thuế thu nhập doanh nghiệp'],
    'VCSH': ['Vốn chủ sở hữu', 'Tổng vốn chủ sở hữu gồm cổ đông không kiểm soát'],
    'TTS':  ['Tổng cộng tài sản', 'Tổng tài sản'],
    'DT':   ['Doanh thu thuần', 'Doanh thu bán hàng và cung cấp dịch vụ', 'Tổng doanh thu'],
    'LG':   ['Lợi nhuận gộp'],
    'SLCP': ['Số lượng cổ phiếu phổ thông', 'Cổ phiếu đã phát hành'],
}

def _bounded_ratio(numerator, denominator, *, scale=1.0, abs_limit=None, positive_only=False):
    """Return a finite ratio only when inputs and result pass plausibility checks."""
    try:
        n, d = float(numerator), float(denominator)
        if not (math.isfinite(n) and math.isfinite(d)) or d == 0:
            return np.nan
        value = (n / d) * scale
        if not math.isfinite(value) or (positive_only and value <= 0):
            return np.nan
        if abs_limit is not None and abs(value) > abs_limit:
            return np.nan
        return value
    except (TypeError, ValueError, OverflowError):
        return np.nan

def compute_derived_valuation_metrics(df):
    """Calculate EPS, BVPS, ROE, ROA, margins, P/E, P/B and market cap.

    Unsafe/missing inputs produce no metric. Guardrails intentionally reject suspicious
    ratios instead of manufacturing a valuation when source units are inconsistent.
    Financial statement values are expected to share the same currency scale (VND).
    """
    if df is None or df.empty:
        return []
    try:
        d = df.copy()
        required = {'Giá trị', 'Chỉ tiêu tiếng Việt', 'Loại kỳ', 'Mã chứng khoán', 'Ngày kỳ', 'Năm'}
        if not required.issubset(d.columns):
            return []
        d['Giá trị số'] = pd.to_numeric(d['Giá trị'], errors='coerce')
        d = d[np.isfinite(d['Giá trị số'])]
        if d.empty:
            return []

        def latest(label):
            x = d[d['Chỉ tiêu tiếng Việt'].eq(label)].copy()
            if x.empty:
                return pd.Series(dtype=float)
            x = x.sort_values('Ngày kỳ', kind='stable')
            return x.groupby('Mã chứng khoán')['Giá trị số'].last()

        # Historical valuation multiples require a quote from the same ticker
        # and exact period date. Never carry today's quote back across old years.
        quote_rows = d[d['Chỉ tiêu tiếng Việt'].eq('Giá cổ phiếu hiện tại')].copy()
        quote_rows['_quote_date'] = quote_rows['Ngày kỳ'].astype(str).str.strip()
        quote_prices_series = quote_rows.groupby(
            ['Mã chứng khoán', '_quote_date'], sort=False
        )['Giá trị số'].last()
        quote_prices = {
            (str(symbol).strip().upper(), str(period_date)): float(value)
            for (symbol, period_date), value in quote_prices_series.items()
            if np.isfinite(value) and float(value) > 0
        }
        grp = d[d['Loại kỳ'].isin(['Năm', 'Quý'])].copy()
        if grp.empty:
            return []
        # Match opening/closing balances only within the same reporting scope,
        # accounting basis, currency and normalized unit. Missing metadata stays
        # its own group so consolidated and separate accounts never blend.
        scope_cols = [c for c in ('Phạm vi báo cáo', 'Chế độ kế toán',
                                   'Đơn vị tiền tệ', 'Đơn vị chuẩn', 'Cơ sở kỳ',
                                   'Ngày bắt đầu kỳ', 'Tình trạng điều chỉnh') if c in grp.columns]
        for c in scope_cols:
            grp[c] = grp[c].fillna('').astype(str).str.strip()
        index_columns = ['Mã chứng khoán', 'Loại kỳ', 'Ngày kỳ', 'Năm'] + scope_cols
        pivot = grp.pivot_table(index=index_columns,
                                columns='Chỉ tiêu tiếng Việt', values='Giá trị số', aggfunc='first')
        if pivot.empty:
            return []

        def col(key):
            values = np.full(len(pivot), np.nan, dtype=float)
            for name in VAL_METRIC_ALIASES[key]:
                if name in pivot.columns:
                    candidate = pd.to_numeric(pivot[name], errors='coerce').to_numpy(dtype=float)
                    fill = ~np.isfinite(values) & np.isfinite(candidate)
                    values[fill] = candidate[fill]
            return values

        income = col('LNST')
        equity = col('VCSH')
        assets = col('TTS')
        revenue = col('DT')
        gross_profit = col('LG')
        period_shares = col('SLCP')
        idx = pivot.index
        symbols = idx.get_level_values('Mã chứng khoán')
        # Shares are period-specific too. If the historical statement has no
        # share count, leave per-share metrics blank rather than borrowing the
        # current share count.
        shares = np.array([period_shares[i] if np.isfinite(period_shares[i]) and period_shares[i] > 0
                           else np.nan for i in range(len(idx))], dtype=float)
        period_dates = idx.get_level_values('Ngày kỳ')
        price = np.array([
            quote_prices.get((str(symbol).strip().upper(), str(period_date).strip()), np.nan)
            for symbol, period_date in zip(symbols, period_dates)
        ], dtype=float)

        # Core per-share values. Reject implausible EPS/BVPS rather than propagating
        # unit errors into a web valuation (e.g. market cap or millions treated as VND).
        eps = np.array([_bounded_ratio(income[i], shares[i], abs_limit=1_000_000) for i in range(len(idx))])
        bvps = np.array([_bounded_ratio(equity[i], shares[i], abs_limit=500_000) for i in range(len(idx))])
        # ROE/ROA are annual ratios using average opening/closing balances.
        # Quarterly statement values can be YTD or standalone depending on the
        # provider, so skip quarterly ratios instead of silently mixing periods.
        annual_mask = np.array([str(period_type) == "Năm" for period_type in idx.get_level_values("Loại kỳ")])
        annual_balance = {}
        for j, key in enumerate(idx):
            sym, period_type, _date, year = key[:4]
            scope_key = tuple(key[4:])
            if str(period_type) == "Năm":
                try:
                    annual_balance[(str(sym).upper(), int(year), scope_key)] = (equity[j], assets[j])
                except (TypeError, ValueError):
                    continue
        avg_equity = np.full(len(idx), np.nan, dtype=float)
        avg_assets = np.full(len(idx), np.nan, dtype=float)
        for i, key in enumerate(idx):
            sym, period_type, _date, year = key[:4]
            scope_key = tuple(key[4:])
            if not annual_mask[i]:
                continue
            try:
                opening = annual_balance.get((str(sym).upper(), int(year) - 1, scope_key))
            except (TypeError, ValueError):
                opening = None
            if opening:
                if np.isfinite(opening[0]) and np.isfinite(equity[i]):
                    avg_equity[i] = (opening[0] + equity[i]) / 2.0
                if np.isfinite(opening[1]) and np.isfinite(assets[i]):
                    avg_assets[i] = (opening[1] + assets[i]) / 2.0
        roe = np.array([_bounded_ratio(income[i], avg_equity[i], scale=100)
                        if annual_mask[i] else np.nan for i in range(len(idx))])
        roa = np.array([_bounded_ratio(income[i], avg_assets[i], scale=100, abs_limit=100)
                        if annual_mask[i] else np.nan for i in range(len(idx))])
        net_margin = np.array([_bounded_ratio(income[i], revenue[i], scale=100, abs_limit=500) for i in range(len(idx))])
        gross_margin = np.array([_bounded_ratio(gross_profit[i], revenue[i], scale=100, abs_limit=500) for i in range(len(idx))])
        pe = np.array([_bounded_ratio(price[i], eps[i], abs_limit=200, positive_only=True)
                       if np.isfinite(price[i]) and price[i] > 0 and np.isfinite(eps[i]) and eps[i] > 0 else np.nan
                       if annual_mask[i] else np.nan for i in range(len(idx))])
        pb = np.array([_bounded_ratio(price[i], bvps[i], abs_limit=100, positive_only=True)
                       if np.isfinite(price[i]) and price[i] > 0 and np.isfinite(bvps[i]) and bvps[i] > 0 else np.nan
                       for i in range(len(idx))])
        mcap = np.array([_bounded_ratio(price[i], shares[i], abs_limit=MCAP_MAX, positive_only=True)
                         if np.isfinite(price[i]) and price[i] > 0 and np.isfinite(shares[i]) and shares[i] > 0 else np.nan
                         for i in range(len(idx))])

        outputs = [('Lãi cơ bản trên cổ phiếu', eps, 2), ('Giá trị sổ sách mỗi cổ phiếu', bvps, 2),
                   ('ROE tính từ LNST / VCSH bình quân', roe, 4), ('Lợi nhuận trên tổng tài sản', roa, 4),
                   ('Biên lợi nhuận ròng', net_margin, 4), ('Biên lợi nhuận gộp', gross_margin, 4),
                   ('Hệ số P/E cơ bản', pe, 4), ('Hệ số P/B', pb, 4), ('Vốn hóa thị trường', mcap, 0)]
        records = []
        for i, key in enumerate(idx):
            symbol, period_type, period_date, year = key[:4]
            scope_values = dict(zip(scope_cols, key[4:]))
            company_name, sector_name = get_company_profile(symbol)
            for label, values, digits in outputs:
                value = values[i]
                if not np.isfinite(value):
                    continue
                clean_value = int(round(float(value))) if digits == 0 else round(float(value), digits)
                record = {'Mã chứng khoán': symbol, 'Tên doanh nghiệp': company_name, 'Tên ngành': sector_name,
                                'Loại báo cáo': 'Chỉ số thị trường, Định giá & Cổ tức',
                                'Loại kỳ': period_type, 'Năm': int(year), 'Ngày kỳ': period_date,
                                'Chỉ tiêu tiếng Việt': label, 'Giá trị': clean_value}
                record.update(scope_values)
                if label == 'ROE tính từ LNST / VCSH bình quân':
                    record['Nguồn dữ liệu'] = SOURCE_REGISTRY['DERIVED']
                    record['Nguồn đối chiếu'] = 'Công thức LNST / VCSH bình quân; cùng kỳ, cùng phạm vi/đơn vị'
                    record['Trạng thái kiểm tra'] = 'Giá trị dẫn xuất · bình quân đầu-cuối năm'
                    record['Mức độ tin cậy'] = 'E · công thức từ BCTC đã gắn nguồn'
                records.append(record)
        print(f'  🧮 [v23] Đã tính {len(records):,} chỉ số; các tỷ lệ ngoài giới hạn đã bị loại.')
        return records
    except Exception as exc:
        print(f'  ⚠️ [v23] Không tính được chỉ số dẫn xuất: {type(exc).__name__}: {exc}')
        return []
def export_coverage_report(df, tickers):
    q = df[df['Loại kỳ'] == 'Quý']
    g = df.groupby(['Mã chứng khoán', 'Loại kỳ']).size().unstack(fill_value=0)
    qp = q.groupby('Mã chứng khoán')['Ngày kỳ'].agg(['nunique', 'min', 'max'])
    rep = pd.DataFrame({'ticker': sorted(tickers)}).set_index('ticker')
    rep['so_ky_quy'] = qp['nunique'].reindex(rep.index).fillna(0).astype(int)
    rep['quy_dau'] = qp['min'].reindex(rep.index).fillna('')
    rep['quy_cuoi'] = qp['max'].reindex(rep.index).fillna('')
    rep['so_dong_quy'] = g.get('Quý', pd.Series(dtype=int)).reindex(rep.index).fillna(0).astype(int)
    rep['so_dong_nam'] = g.get('Năm', pd.Series(dtype=int)).reindex(rep.index).fillna(0).astype(int)
    rep = rep.sort_values('so_ky_quy').reset_index()
    rep.to_csv('data/_coverage_report.csv', index=False, encoding='utf-8-sig')
    weak = rep[rep['so_ky_quy'] < QUARTER_MIN_PERIODS]
    print(f"  📋 Coverage: {len(rep) - len(weak)}/{len(rep)} mã có ≥ {QUARTER_MIN_PERIODS} kỳ quý.")
    if not weak.empty:
        print("  ⚠️ Mã thiếu quý:", ", ".join(f"{r.ticker}({r.so_ky_quy})" for r in weak.itertuples()))
    return rep

def _cleanup_temp_files():
    targets = ['data/_checkpoint.csv', 'data/_emergency_backup.csv', 'data/_emergency_backup.parquet',
               '_checkpoint.csv']
    for pattern in ('data/bao_cao_*.csv', 'bao_cao_*.csv', 'du_lieu/bao_cao_*.csv'):
        targets.extend(glob.glob(pattern))
    removed = 0
    for f in targets:
        if os.path.exists(f):
            try:
                os.remove(f)
                removed += 1
            except Exception:
                pass
    if removed:
        print(f"  🧽 Đã dọn {removed} file tạm.")

def run_penman_cleaning_module(df):
    """Classify BCTC rows and add transparent Penman review labels."""
    if df is None or df.empty:
        return df
    statement_mask = df["Loại báo cáo"].fillna("").astype(str).str.contains(
        r"bảng cân đối|kết quả kinh doanh|kết quả hoạt động|lưu chuyển tiền|balance sheet|income statement|cash flow",
        case=False, regex=True, na=False,
    )
    if not statement_mask.any():
        print("  ℹ️ [Penman] Không có dòng BCTC để phân loại.")
        return df

    row_id = "_finex_penman_row_id"
    work = df.copy()
    work[row_id] = np.arange(len(work), dtype="int64")
    financial_rows = work.loc[statement_mask].copy()
    classified, audit = clean_and_classify(financial_rows, expected_tickers=set(HOSE_TICKER_SET))
    valid_ids = set(pd.to_numeric(classified[row_id], errors="coerce").dropna().astype(int))
    before = int(statement_mask.sum())
    work = work.loc[~statement_mask | work[row_id].isin(valid_ids)].copy()
    if not classified.empty:
        classified["_penman_display"] = (
            classified["Trạng thái đối chiếu Penman"].fillna("").astype(str)
            + "; nhóm=" + classified["Phân loại hoạt động/tài chính"].fillna("UNCLASSIFIED").astype(str)
            + "; ánh xạ=" + classified["Trạng thái ánh xạ Penman"].fillna("Chưa có ánh xạ").astype(str)
        )
        status_by_id = classified.set_index(row_id)["_penman_display"]
        selected = work[row_id].isin(status_by_id.index)
        addition = work.loc[selected, row_id].map(status_by_id)
        old_status = work.loc[selected, "Trạng thái kiểm tra"].fillna("").astype(str).str.strip()
        work.loc[selected, "Trạng thái kiểm tra"] = old_status + " | Penman: " + addition.astype(str)

    print(
        f"  🧭 [Penman] BCTC hợp lệ {len(classified):,}/{before:,}; "
        "đã gắn nhãn chờ đối chiếu; artifact nén sẽ được tạo từ dữ liệu cuối trong workflow."
    )
    return work.drop(columns=[row_id], errors="ignore")


# ==========================================
# 11. MAIN (GIỮ KHUNG BƯỚC 0->8 + 🆕 v22 BƯỚC 6.5 + CHỈ 2 FILE OUTPUT)
# ==========================================
def main():
    global _ALL_RECORDS_GLOBAL
    print("=" * 62)
    print("🚀 FINEX VN STOCK DATABASE CRAWLER — v25.9 (120 HOSE + SCOPE-AWARE DEDUP + SOURCE RECONCILIATION)")
    print("=" * 62)
    print(f"  ⚙️ SKIP_VNDIRECT = {SKIP_VNDIRECT} | PURGE = {PURGE_SUPABASE_BAD} | BATCH = {UPSERT_BATCH_START}")
    print(f"  📚 Từ điển: VAS={len(VAS_WHITELIST)} | ALIAS={len(ALIAS_TO_VAS)} | TRANSLATION={len(TRANSLATION_MAP)}")
    print("  📡 6 nguồn: " + " | ".join(UPSTREAM_SOURCES))
    print("  🧹 5 tầng: cấu trúc | chuẩn hóa | hợp lệ/độ mới | đối chiếu | provenance/lưu trữ")

    ticker_market_map = load_120_hose_tickers()
    if set(ticker_market_map) != HOSE_TICKER_SET:
        raise RuntimeError("Danh sách chạy và danh sách HOSE chuẩn không khớp.")
    print(f"  🏦 Universe HOSE đồng bộ app: {len(ticker_market_map)} mã duy nhất.")
    all_master_records = []

    def _accumulate(recs, source):
        global _ALL_RECORDS_GLOBAL
        if not recs: return
        kept, dropped, dropped_outside = [], 0, 0
        for r in recs:
            symbol = str(r.get('Mã chứng khoán') or '').strip().upper()
            report_type = str(r.get('Loại báo cáo') or '').lower()
            if symbol not in ticker_market_map and symbol not in ALLOWED_INDEX_TICKERS:
                dropped_outside += 1
                continue
            raw_label = str(r.get('_raw_metric_label') or r.get('Chỉ tiêu tiếng Việt') or '')
            r.setdefault('_raw_metric_label', raw_label)
            r.setdefault('_raw_item_code', '')
            r.setdefault('_raw_period_date', str(r.get('Ngày kỳ', '') or ''))
            r.setdefault('_source_url', '')
            year_value = pd.to_numeric(pd.Series([r.get('Năm')]), errors='coerce').iloc[0]
            r['Năm'] = str(int(year_value)) if pd.notna(year_value) else ''
            lab = force_vietnamese_label(r.get('Chỉ tiêu tiếng Việt'), r.get('Loại báo cáo'))
            if lab is None:
                dropped += 1
                continue
            r['Chỉ tiêu tiếng Việt'] = lab
            kept.append(r)
        if dropped_outside:
            print(f"  🧹 [{source}] loại {dropped_outside:,} dòng ngoài {len(HOSE_TICKER_SET)} mã HOSE / VN-INDEX.")
        if dropped:
            print(f"  🧹 [{source}] chặn {dropped:,} nhãn Anh/rác ngay khi nạp.")
        if not kept: return
        _add_source(kept, source)
        all_master_records.extend(kept)
        _ALL_RECORDS_GLOBAL = all_master_records

    def _save_checkpoint(label):
        if not all_master_records: return
        try:
            os.makedirs('data', exist_ok=True)
            df_tmp = pd.DataFrame(all_master_records)
            df_tmp.to_csv('data/_checkpoint.csv', index=False, encoding='utf-8-sig')
            q = len(df_tmp[df_tmp['Loại kỳ'] == 'Quý']) if 'Loại kỳ' in df_tmp.columns else 0
            print(f"  💾 [CKPT:{label}] {len(df_tmp):,} dòng (Quý: {q:,})")
        except Exception as e:
            print(f"  ⚠️ CKPT fail: {e}")

    # BƯỚC 0
    print("\n🚀 BƯỚC 0: Tải dữ liệu hàng ngày [DAILY]...")
    hf_df = load_daily_stock_data()
    if not hf_df.empty:
        hf_df = _normalize_to_standard(hf_df, fill_company=True)
        if not hf_df.empty:
            _accumulate(hf_df.to_dict('records'), 'DAILY')
            print(f" ✅ Đã nạp {len(hf_df):,} dòng.")

    # BƯỚC 1
    print("\n🚀 BƯỚC 1: Tải BCTC Năm bulk [VN_FINANCIAL]...")
    vnf_recs = fetch_vnfinancialdata_bulk(ticker_market_map)
    if vnf_recs: _accumulate(vnf_recs, 'VN_FINANCIAL')
    _save_checkpoint("sau_VN_FINANCIAL")

    # BƯỚC 2
    print("\n📈 BƯỚC 2: Cào chỉ số vĩ mô [INDICES]...")
    index_recs = fetch_market_indices()
    if index_recs: _accumulate(index_recs, 'INDICES')

    # BƯỚC 3
    if SKIP_VNDIRECT:
        print("\n⏭️ BƯỚC 3: BỎ QUA [VNDIRECT_BCTC] (SKIP_VNDIRECT=true).")
    else:
        print(f"\n⭐ BƯỚC 3: Cào BCTC Quý + Năm [VNDIRECT_BCTC] cho {len(ticker_market_map)} mã...")
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_vndirect_bctc_financials, symbol): symbol for symbol in ticker_market_map.keys()}
            done = 0
            for future in as_completed(futures):
                done += 1
                sym = futures[future]
                try:
                    res = future.result()
                    if res:
                        _accumulate(res, 'VNDIRECT_BCTC')
                        nq = len({r['Ngày kỳ'] for r in res if r['Loại kỳ'] == 'Quý'})
                        print(f"  ✓ [{done}/{len(ticker_market_map)}] {sym}: {nq} kỳ Quý | {len(res):,} dòng")
                    else:
                        print(f"  ✗ [{done}/{len(ticker_market_map)}] {sym}: 0 dòng")
                except Exception as e:
                    print(f"  ✗ {sym}: {type(e).__name__}: {e}")
                if done % 25 == 0:
                    _save_checkpoint(f"VNDIRECT_{done}/{len(ticker_market_map)}")
        _save_checkpoint("sau_VNDIRECT_BCTC")

    # BƯỚC 4
    print(f"\n🔄 BƯỚC 4: Cào Yfinance song song [YFINANCE]...")
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(process_single_ticker, symbol, cat): symbol for symbol, cat in ticker_market_map.items()}
        for future in as_completed(futures):
            try:
                res = future.result()
                if res: _accumulate(res, 'YFINANCE')
            except Exception: pass
    _save_checkpoint("sau_YFINANCE")

    # BƯỚC 5
    print(f"\n🐢 BƯỚC 5: Kiểm tra thiếu + fallback Giá/SLCP...")
    df_temp = pd.DataFrame(all_master_records)

    if not df_temp.empty:
        q_periods = df_temp[df_temp['Loại kỳ'] == 'Quý'].groupby('Mã chứng khoán')['Ngày kỳ'].nunique()
        q_syms = set(q_periods[q_periods >= QUARTER_MIN_PERIODS].index)
        print(f"  📊 Đã có {len(q_syms)}/{len(ticker_market_map)} mã có ≥ {QUARTER_MIN_PERIODS} kỳ Quý.")

        missing_q = [s for s in ticker_market_map.keys() if s not in q_syms]
        if missing_q:
            print(f"  🩹 {len(missing_q)} mã thiếu Quý. Bù bằng yfinance đa luồng ({QUARTER_WORKERS} luồng)...")
            q_recs = fetch_quarter_multithread(missing_q, ticker_market_map)
            if q_recs:
                _accumulate(q_recs, 'YF_QUARTER')
                print(f"  ✅ Bù quý xong: +{len(q_recs):,} dòng.")
            _save_checkpoint("sau_YF_QUARTER_BU_QUY")

        prices = df_temp[(df_temp['Chỉ tiêu tiếng Việt'] == 'Giá cổ phiếu hiện tại') & (pd.to_numeric(df_temp['Giá trị'], errors='coerce') > 0)]
        symbols_with_price = set(prices['Mã chứng khoán'].unique()) if not prices.empty else set()
        shares = df_temp[(df_temp['Chỉ tiêu tiếng Việt'] == 'Tổng số lượng cổ phiếu lưu hành') & (pd.to_numeric(df_temp['Giá trị'], errors='coerce') > 0)]
        symbols_with_shares = set(shares['Mã chứng khoán'].unique()) if not shares.empty else set()

        missing_price_shares = [s for s in ticker_market_map.keys() if s not in symbols_with_price or s not in symbols_with_shares]
        if missing_price_shares:
            print(f"  🎯 {len(missing_price_shares)} mã thiếu Giá/SLCP. Cào bù VNDirect + VPS...")
            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = {}
                for s in missing_price_shares:
                    futures[executor.submit(fetch_vndirect_fallback, s)] = (s, 'VNDIRECT')
                    futures[executor.submit(fetch_vps_fallback, s)] = (s, 'VPS')
                for future in as_completed(futures):
                    try:
                        res = future.result()
                        symbol, source_name = futures[future]
                        if res:
                            for record in res:
                                record.setdefault('_source_url', (
                                    f"https://bgapidatafeed.vps.com.vn/getliststockdata/{symbol}"
                                    if source_name == 'VPS' else
                                    f"https://api-finfo.vndirect.com.vn/v4/stock_prices|company_statistics?code={symbol}"
                                ))
                            _accumulate(res, source_name)
                    except Exception: pass

    df_check = pd.DataFrame(all_master_records)
    if not df_check.empty:
        q_count = len(df_check[df_check['Loại kỳ'] == 'Quý'])
        y_count = len(df_check[df_check['Loại kỳ'] == 'Năm'])
        print(f"\n  📊 KIỂM CHỨNG: {q_count:,} QUÝ | {y_count:,} NĂM | Tổng: {len(df_check):,}")

    # BƯỚC 5.5
    print(f"\n🆕 BƯỚC 5.5: Tải bổ sung từ Supabase (đã lọc bẩn + dịch nhãn Anh cũ)...")
    supabase_df = load_data_from_supabase()
    if not supabase_df.empty:
        _accumulate(supabase_df.to_dict('records'), 'SUPABASE_HIGH' if SUPABASE_PRIORITY == 'high' else 'SUPABASE')

    # Community files are inert until a maintainer reviews them and moves them
    # from inbox/ to approved/. They still pass all existing cleaning and audit.
    print("\n🤝 BƯỚC 5.6: Nạp đóng góp cộng đồng đã duyệt...")
    approved_community_rows = load_approved_contributions(
        'community_submissions/approved', set(ticker_market_map.keys())
    )
    if approved_community_rows:
        print(f"  ✅ Nạp {len(approved_community_rows):,} dòng đã duyệt; nguồn vẫn được gắn là đóng góp cộng đồng.")
        _accumulate(approved_community_rows, 'COMMUNITY')
    else:
        print("  ℹ️ Không có CSV cộng đồng đã duyệt.")

    # BƯỚC 6
    df_master = pd.DataFrame(all_master_records)
    df_clean = apply_first_principles_cleaning(df_master) if not df_master.empty else pd.DataFrame(columns=OUTPUT_COLUMNS)

    # BƯỚC 6.5: bỏ các chỉ số FINEX dẫn xuất cũ để không giữ kết quả lịch sử
    # đã tính bằng giá/cổ phiếu hiện tại; sau đó chỉ tạo lại khi đủ đầu vào cùng kỳ.
    if not df_clean.empty:
        derived_metric_labels = {
            'Lãi cơ bản trên cổ phiếu', 'Giá trị sổ sách mỗi cổ phiếu',
            'Lợi nhuận trên vốn chủ sở hữu', 'ROE tính từ LNST / VCSH bình quân',
            'Lợi nhuận trên tổng tài sản',
            'Biên lợi nhuận ròng', 'Biên lợi nhuận gộp', 'Hệ số P/E cơ bản',
            'Hệ số P/B', 'Vốn hóa thị trường',
        }
        derived_status = df_clean['Trạng thái kiểm tra'].fillna('').astype(str).str.contains(
            'giá trị dẫn xuất', case=False, regex=False
        )
        derived_source = df_clean['Nguồn dữ liệu'].fillna('').astype(str).str.contains(
            'FINEX derived formula', case=False, regex=False
        )
        stale_derived = (
            (derived_status | derived_source)
            & df_clean['Chỉ tiêu tiếng Việt'].isin(derived_metric_labels)
            & df_clean['Loại kỳ'].isin({'Năm', 'Quý'})
        )
        if stale_derived.any():
            print(f"  🧹 [Audit] Loại {int(stale_derived.sum()):,} chỉ số FINEX cũ để tính lại theo đúng kỳ.")
            df_clean = df_clean.loc[~stale_derived].copy()

    # BƯỚC 6.6: tính các chỉ số dẫn xuất; thiếu giá/SLCP đúng kỳ thì không tính P/E/P/B/vốn hóa.
    if not df_clean.empty:
        derived = compute_derived_valuation_metrics(df_clean)
        if derived:
            df_der = pd.DataFrame(derived).reindex(columns=OUTPUT_COLUMNS)
            df_der["Nguồn dữ liệu"] = SOURCE_REGISTRY["DERIVED"]
            df_der["Nguồn đối chiếu"] = "Không áp dụng · chỉ số do FINEX tính"
            df_der["Thời điểm cào UTC"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            df_der["Trạng thái kiểm tra"] = "Giá trị dẫn xuất · kiểm tra công thức"
            df_der["Số nguồn đối chiếu"] = 0
            df_der["Nhà cung cấp ghi nhận"] = SOURCE_REGISTRY["DERIVED"]
            df_der["Mức độ tin cậy"] = "E · chỉ số tính toán"
            roe_derived_mask = df_der["Chỉ tiêu tiếng Việt"].eq("ROE tính từ LNST / VCSH bình quân")
            df_der.loc[roe_derived_mask, "Nguồn đối chiếu"] = (
                "Công thức LNST / VCSH bình quân; cùng kỳ, cùng phạm vi/đơn vị"
            )
            df_der.loc[roe_derived_mask, "Trạng thái kiểm tra"] = (
                "Giá trị dẫn xuất · bình quân đầu-cuối năm; chưa phải ROE do nguồn công bố"
            )
            df_der.loc[roe_derived_mask, "Mức độ tin cậy"] = (
                "E · công thức từ BCTC đã gắn nguồn"
            )
            df_all = pd.concat([df_clean.reindex(columns=OUTPUT_COLUMNS), df_der.reindex(columns=OUTPUT_COLUMNS)], ignore_index=True)
            # Dữ liệu nguồn đứng trước; chỉ số dẫn xuất chỉ bù khóa còn thiếu.
            derived_keys = ['Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Ngày kỳ', 'Chỉ tiêu tiếng Việt']
            derived_keys += [c for c in ('Phạm vi báo cáo', 'Chế độ kế toán', 'Đơn vị tiền tệ',
                                          'Đơn vị chuẩn', 'Cơ sở kỳ', 'Ngày bắt đầu kỳ',
                                          'Tình trạng điều chỉnh') if c in df_all.columns]
            df_all = df_all.drop_duplicates(subset=derived_keys, keep='first')
            df_clean = df_all[OUTPUT_COLUMNS]
            print(f"  ✅ [BƯỚC 6.5] Gộp chỉ số dẫn xuất -> tổng {len(df_clean):,} dòng.")

    # CHỐT CUỐI: quét lại toàn bộ trước khi ghi file
    if not df_clean.empty:
        df_clean['Mã chứng khoán'] = df_clean['Mã chứng khoán'].astype(str).str.strip().str.upper()
        allowed_output = HOSE_TICKER_SET | ALLOWED_INDEX_TICKERS
        before_ticker_gate = len(df_clean)
        df_clean = df_clean[df_clean['Mã chứng khoán'].isin(allowed_output)].copy()
        print(f"  [Cổng mã cuối] Giữ {len(df_clean):,}/{before_ticker_gate:,} dòng thuộc danh mục HOSE hiện tại và VN-INDEX.")
        df_clean, n_sweep = sweep_labels(df_clean)
        df_clean, n_duplicate_business = _drop_business_duplicates(df_clean)
        print(
            f"  [Cổng cuối] Quét lại nhãn: loại {n_sweep:,} nhãn Anh/rác và "
            f"{n_duplicate_business:,} dòng trùng cùng mã/kỳ/phạm vi/đơn vị; còn {len(df_clean):,}."
        )
        # Đối chiếu BCTC với PDF gốc online theo ticker/kỳ/loại báo cáo trong manifest.
        # Không tìm thấy URL hoặc không đọc được tài liệu sẽ được ghi là chưa xác minh.
        df_clean = reconcile_with_official_filings(df_clean)
        # Chỉ gắn cờ EPS lệch mạnh so với LNST/số cổ phiếu cùng kỳ; không ghi đè số nguồn.
        df_clean = flag_eps_unit_mismatches(df_clean)
        # Penman: phân loại sau đối chiếu nguồn; các mục chưa xác minh được gắn nhãn.
        df_clean = run_penman_cleaning_module(df_clean)
        # Tier 5 export guard: remove any row that became blank/non-numeric
        # during reconciliation or derived-metric assembly. A genuine 0 remains
        # numeric and is retained; missing markers are never rewritten as 0.
        normalized_export_values = df_clean["Giá trị"].map(format_value)
        has_numeric_value = normalized_export_values.map(lambda value: value is not None)
        removed_no_value = int((~has_numeric_value).sum())
        if removed_no_value:
            df_clean = df_clean.loc[has_numeric_value].copy()
            normalized_export_values = normalized_export_values.loc[has_numeric_value]
            print(f"  [Tầng 5/5] 🧹 Loại {removed_no_value:,} dòng không có giá trị số trước khi xuất.")
        df_clean["Giá trị"] = normalized_export_values
        duplicate_rows = int(_business_duplicate_mask(df_clean).sum())
        if duplicate_rows:
            raise RuntimeError(
                f"Chặn xuất dữ liệu: còn {duplicate_rows:,} dòng trùng cùng mã/kỳ/phạm vi/đơn vị sau chuẩn hóa."
            )
        missing_source = df_clean['Nguồn dữ liệu'].fillna('').astype(str).str.strip().eq('').sum()
        if missing_source:
            raise RuntimeError(f"Chặn xuất dữ liệu: còn {int(missing_source):,} dòng thiếu nguồn dữ liệu.")
        missing_status = df_clean['Trạng thái kiểm tra'].fillna('').astype(str).str.strip().eq('').sum()
        if missing_status:
            raise RuntimeError(f"Chặn xuất dữ liệu: còn {int(missing_status):,} dòng thiếu trạng thái kiểm tra.")
        missing_crosscheck = df_clean['Nguồn đối chiếu'].fillna('').astype(str).str.strip().eq('').sum()
        if missing_crosscheck:
            raise RuntimeError(f"Chặn xuất dữ liệu: còn {int(missing_crosscheck):,} dòng có ô đối chiếu rỗng.")
        unknown_source = df_clean['Nguồn dữ liệu'].astype(str).str.contains(
            'không rõ nguồn|chưa xác minh', case=False, regex=True, na=False
        )
        needs_review = df_clean['Trạng thái kiểm tra'].astype(str).str.contains(
            'cần đối chiếu|lệch cân đối|ngoại lệ|chưa xác minh|chưa đối chiếu',
            case=False, regex=True, na=False
        )
        print(
            f"  🔎 Audit cuối: nguồn chưa rõ={int(unknown_source.sum()):,}; "
            f"dòng cần rà={int(needs_review.sum()):,}; status trống=0."
        )

    # Không thay dữ liệu tốt đã có bằng một lượt cào rỗng/thiếu phủ.
    stock_rows = df_clean[df_clean["Mã chứng khoán"].isin(HOSE_TICKER_SET)] if not df_clean.empty else df_clean
    covered_tickers = int(stock_rows["Mã chứng khoán"].nunique()) if not stock_rows.empty else 0
    coverage_ratio = covered_tickers / max(len(HOSE_TICKER_SET), 1)
    print(f"  🛡️ Cổng lưu: {len(df_clean):,} dòng sạch · độ phủ {covered_tickers}/{len(HOSE_TICKER_SET)} ({coverage_ratio:.1%}).")
    if len(df_clean) < MIN_CLEAN_ROWS:
        raise RuntimeError(f"Từ chối ghi đè dữ liệu: chỉ có {len(df_clean):,} dòng sạch; cần ≥{MIN_CLEAN_ROWS:,}.")
    if coverage_ratio < MIN_TICKER_COVERAGE_RATIO:
        raise RuntimeError(f"Từ chối ghi đè dữ liệu: độ phủ {coverage_ratio:.1%} thấp hơn ngưỡng {MIN_TICKER_COVERAGE_RATIO:.1%}.")

    # BƯỚC 7 — CHỈ LƯU ĐÚNG 2 FILE CHÍNH; chuẩn hóa schema tránh ArrowTypeError mixed types.
    os.makedirs('data', exist_ok=True)
    csv_path = 'data/vietnam_stock_database_tong_hop.csv'
    parquet_path = 'data/vietnam_stock_database.parquet'

    _cleanup_temp_files()

    # Preserve text values for the CSV before creating the numeric Parquet column.
    exact_csv_values = df_clean['Giá trị'].map(exact_numeric_text)
    df_store = df_clean.copy()
    value_num = pd.to_numeric(
        df_store['Giá trị'].astype('string').str.replace(',', '', regex=False),
        errors='coerce'
    )
    invalid_values = value_num.isna() | ~np.isfinite(value_num.astype(float))
    if invalid_values.any():
        raise RuntimeError(
            f"Từ chối ghi dữ liệu: cột Giá trị có {int(invalid_values.sum())} ô không phải số hữu hạn."
        )
    df_store['Giá trị'] = value_num.astype('float64')

    year_num = pd.to_numeric(df_store['Năm'], errors='coerce')
    if year_num.isna().any():
        raise RuntimeError(f"Từ chối ghi dữ liệu: cột Năm thiếu/sai tại {int(year_num.isna().sum())} dòng.")
    df_store['Năm'] = year_num.astype('int64')

    if 'Số nguồn đối chiếu' in df_store.columns:
        count_num = pd.to_numeric(df_store['Số nguồn đối chiếu'], errors='coerce').fillna(0)
        df_store['Số nguồn đối chiếu'] = count_num.astype('int64')

    numeric_columns = {'Năm', 'Giá trị', 'Số nguồn đối chiếu'}
    for column in df_store.columns:
        if column not in numeric_columns:
            df_store[column] = df_store[column].fillna('').astype(str)

    # CSV duy trì dạng số gọn cho người đọc; Parquet lưu số thực để app/analytics dùng trực tiếp.
    df_csv = df_store.copy()
    df_csv['Giá trị'] = exact_csv_values

    csv_tmp = csv_path + '.tmp'
    parquet_tmp = parquet_path + '.tmp'
    try:
        df_csv.to_csv(csv_tmp, index=False, encoding='utf-8-sig')
        df_store.to_parquet(parquet_tmp, engine='pyarrow', index=False)
        os.replace(csv_tmp, csv_path)
        os.replace(parquet_tmp, parquet_path)
    except Exception:
        for temp_path in (csv_tmp, parquet_tmp):
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except OSError:
                pass
        raise

    # Upsert cùng schema đã được chuẩn hóa kiểu dữ liệu.
    df_clean = df_store
    print(f"\n💾 ĐÃ LƯU ĐÚNG 2 FILE CHÍNH:")
    print(f"   → CSV:     {csv_path}")
    print(f"   → PARQUET: {parquet_path} ({os.path.getsize(parquet_path)/1024/1024:.2f} MB)")

    if COVERAGE_REPORT and not df_clean.empty:
        export_coverage_report(df_clean, set(ticker_market_map.keys()))

    # BƯỚC 8 — Supabase là bắt buộc khi workflow bật REQUIRE_SUPABASE_WRITE.
    if PUSH_TO_SUPABASE:
        print("\n📤 BƯỚC 8: Đẩy Supabase (engine bền vững v22)...")
        try:
            ok = upsert_to_supabase(df_clean)
            if not ok and REQUIRE_SUPABASE_WRITE:
                raise RuntimeError("Supabase không xác nhận upsert thành công; workflow sẽ không công bố bản dữ liệu mới.")
            if ok and PURGE_SUPABASE_BAD:
                purge_supabase_bad_rows()
        except Exception as e:
            if REQUIRE_SUPABASE_WRITE:
                raise
            print(f"⚠️ BƯỚC 8 lỗi đã chặn: {type(e).__name__}: {e} (dữ liệu vẫn an toàn trong 2 file chính)")

    _cleanup_temp_files()

    print("=" * 62)
    print(f" 🎉 HOÀN TẤT! Tổng: {len(df_clean):,} dòng")
    if not df_clean.empty:
        print(f" - Số mã cổ phiếu HOSE: {df_clean[df_clean['Mã chứng khoán'].isin(HOSE_TICKER_SET)]['Mã chứng khoán'].nunique()}/{len(HOSE_TICKER_SET)}")
        print(f" - Có dữ liệu VN-INDEX: {'Có' if 'VN-INDEX' in set(df_clean['Mã chứng khoán']) else 'Không'}")
        for k, v in df_clean['Loại kỳ'].value_counts().items():
            print(f"     • {k}: {v:,}")
        en_left = int(df_clean['Chỉ tiêu tiếng Việt'].map(_looks_english).sum())
        print(f" - Nhãn thuần tiếng Anh còn sót TOÀN FILE: {en_left} (mục tiêu = 0)")
        px_chk = pd.to_numeric(df_clean[df_clean['Chỉ tiêu tiếng Việt'] == 'Giá cổ phiếu hiện tại']['Giá trị'], errors='coerce')
        if not px_chk.empty:
            print(f" - Giá cp: min={px_chk.min():,.0f} | max={px_chk.max():,.0f} VNĐ (thang hợp lệ 100 -> 5.000.000)")
    print("=" * 62)

# ==============================================================================
# Fail-safe: lưu bản emergency nhưng báo lỗi để workflow không công bố dữ liệu cũ như mới.
# ==============================================================================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n⚠️ Bị dừng bởi người dùng.")
        sys.exit(130)
    except Exception:
        print("\n🛑 LỖI TỔNG: giữ nguyên dữ liệu đã công bố và đánh dấu lượt cào thất bại.")
        traceback.print_exc()
        try:
            if _ALL_RECORDS_GLOBAL:
                os.makedirs('data', exist_ok=True)
                pd.DataFrame(_ALL_RECORDS_GLOBAL).to_csv('data/_emergency_backup.csv', index=False, encoding='utf-8-sig')
                print("  💾 Đã lưu khẩn cấp data/_emergency_backup.csv")
        except Exception:
            pass
        sys.exit(1)




