"""Input gate for FINEX raw provider rows (Tier 1 of the quality pipeline).

This module validates required fields, the canonical ticker allowlist and finite
numeric values before data proceeds to normalization, reconciliation and export.
It never converts missing values to zero. Per FINEX's current export policy,
zero-valued financial-statement rows are excluded unless raw_value=0 or an
explicit status note confirms the source reported zero. Zero market
observations are retained when their required fields are present.
"""

import numpy as np
import pandas as pd


PLACEHOLDER_TOKENS = frozenset({
    '', 'nan', 'none', 'null', 'n/a', 'na', 'n.a.', '-', '--', '—', '–', '−',
    'undefined', 'not available', 'not reported',
})
CORE_TEXT_COLUMNS = (
    'Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Ngày kỳ', 'Chỉ tiêu tiếng Việt',
)
STATEMENT_PATTERN = r'bảng cân đối|kết quả kinh doanh|kết quả hoạt động|lưu chuyển tiền'


def validate_input_dataframe(
    frame,
    *,
    standard_columns,
    document_metadata_columns,
    allowed_symbols,
    format_value,
    exact_numeric_text,
):
    """Return a cleaned copy with `_value_exact` plus input-gate statistics."""
    if frame is None:
        return pd.DataFrame(columns=list(standard_columns)), {
            'input_rows': 0, 'kept_rows': 0, 'removed_rows': 0,
            'removed_zero_statement_rows': 0,
        }

    work = frame.copy()
    for column in tuple(standard_columns) + tuple(document_metadata_columns):
        if column not in work.columns:
            work[column] = np.nan if column in ('Năm', 'Giá trị') else ''

    before = len(work)
    work['Mã chứng khoán'] = (
        work['Mã chứng khoán'].fillna('').astype(str).str.strip().str.upper()
    )
    work['Chỉ tiêu tiếng Việt'] = (
        work['Chỉ tiêu tiếng Việt'].fillna('').astype(str).str.strip()
    )
    for column in ('Loại báo cáo', 'Loại kỳ', 'Ngày kỳ'):
        work[column] = work[column].fillna('').astype(str).str.strip()

    # Keep exact decimal text for CSV while using numeric values for validation.
    normalized = work['Giá trị'].map(format_value)
    work['_value_exact'] = normalized.map(exact_numeric_text)
    work['Giá trị'] = pd.to_numeric(
        normalized.map(lambda value: str(value) if value is not None else np.nan),
        errors='coerce',
    )

    missing_core = pd.Series(False, index=work.index)
    for column in CORE_TEXT_COLUMNS:
        missing_core |= work[column].astype(str).str.strip().str.casefold().isin(
            PLACEHOLDER_TOKENS
        )

    numeric_valid = (
        work['_value_exact'].notna()
        & work['Giá trị'].notna()
        & np.isfinite(work['Giá trị'])
    )
    in_universe = work['Mã chứng khoán'].isin(set(allowed_symbols))
    statement_mask = work['Loại báo cáo'].str.casefold().str.contains(
        STATEMENT_PATTERN, regex=True, na=False
    )
    status_text = work.get(
        'Trạng thái kiểm tra', pd.Series('', index=work.index)
    ).fillna('').astype(str)
    source_zero = status_text.str.contains(
        r'(?:nguồn|báo cáo).{0,40}(?:ghi|bằng|reported).{0,20}\b0(?:[.,]0+)?\b|số 0 từ nguồn|source[- ]reported zero|reported as zero',
        case=False, regex=True, na=False,
    )
    raw_value_column = next(
        (name for name in ('Giá trị gốc', 'raw_value', 'Giá trị nguồn')
         if name in work.columns),
        None,
    )
    if raw_value_column:
        raw_zero = pd.to_numeric(work[raw_value_column], errors='coerce').eq(0)
        source_zero |= raw_zero
    # A provider name alone cannot prove that the filing itself reported zero.
    zero_statement = work['Giá trị'].eq(0) & statement_mask & ~source_zero
    valid = in_universe & ~missing_core & numeric_valid & ~zero_statement

    stats = {
        'input_rows': int(before),
        'kept_rows': int(valid.sum()),
        'removed_rows': int((~valid).sum()),
        'removed_zero_statement_rows': int(zero_statement.sum()),
    }
    work = work.loc[valid].copy()
    print(
        '  [Tầng 1/5] Cổng đầu vào: '
        f'{stats["kept_rows"]:,}/{stats["input_rows"]:,} dòng hợp lệ; '
        f'loại {stats["removed_rows"]:,} dòng thiếu/sai; '
        f'loại {stats["removed_zero_statement_rows"]:,} dòng BCTC 0 không có bằng chứng từ nguồn.'
    )
    return work, stats
