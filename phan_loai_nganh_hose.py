"""Canonical FINEX HOSE universe and sector classification.

This module is the single source of truth for crawler symbol membership and
industry labels. Keep the symbols synchronized with the maintained HOSE list.
"""

HOSE_TICKERS_120 = (
    'ACB', 'AGR', 'ANV', 'BAF', 'BCM', 'BFC', 'BID', 'BMI', 'BMP', 'BSI',
    'BSR', 'BVH', 'BWE', 'CII', 'CMG', 'CTD', 'CTG', 'CTI', 'CTR', 'CTS',
    'DBC', 'DCM', 'DGC', 'DGW', 'DHC', 'DIG', 'DPM', 'DPR', 'DSE',
    'DXG', 'EIB', 'EVF', 'FPT', 'FRT', 'FTS', 'GAS', 'GEE', 'GEX',
    'GMD', 'GVR', 'HAG', 'HCM', 'HDB', 'HDC', 'HDG', 'HHV', 'HPG', 'HSG',
    'HT1', 'HVN', 'IJC', 'KBC', 'KDC', 'KDH', 'LPB', 'LSS', 'MBB', 'MCH',
    'MSB', 'MSN', 'MWG', 'NAB', 'NKG', 'NLG', 'NT2', 'NVL', 'OCB', 'PAN',
    'PC1', 'PDR', 'PET', 'PHR', 'PLX', 'POW', 'PVD', 'PVT', 'REE',
    'SAB', 'SBA', 'SBT', 'SHB', 'SIP', 'SJD', 'SJS', 'SSB', 'SSI', 'STB',
    'SZC', 'TAL', 'TCB', 'TCH', 'TCM', 'TCX', 'TDC', 'TDM', 'TMP', 'TPB',
    'TTA', 'TV2', 'VCB', 'VCG', 'VCI', 'VCK', 'VGC', 'VHC', 'VHM', 'VIB',
    'VIC', 'VIX', 'VJC', 'VND', 'VNM', 'VPB', 'VPI', 'VPL', 'VPX', 'VRE',
    'VSC', 'VSH', 'VTP',
)
HOSE_TICKER_SET = frozenset(HOSE_TICKERS_120)
HOSE_UNIVERSE_SIZE = len(HOSE_TICKERS_120)
ALLOWED_INDEX_TICKERS = frozenset({'VN-INDEX'})

if not HOSE_TICKERS_120 or len(HOSE_TICKERS_120) != len(HOSE_TICKER_SET):
    raise ValueError(
        f'HOSE universe must contain unique symbols; '
        f'got {len(HOSE_TICKERS_120)} entries / {len(HOSE_TICKER_SET)} unique.'
    )

SECTOR_GROUPS = {
    'Công nghệ thông tin & Hạ tầng số': {'FPT', 'CMG', 'CTR'},
    'Ngân hàng': {
        'ACB', 'BID', 'CTG', 'EIB', 'HDB', 'LPB', 'MBB', 'MSB', 'NAB',
        'OCB', 'SSB', 'SHB', 'STB', 'TCB', 'TPB', 'VCB', 'VIB', 'VPB',
    },
    'Dịch vụ tài chính & Chứng khoán': {
        'AGR', 'BSI', 'CTS', 'DSE', 'FTS', 'HCM', 'SSI', 'VCI', 'VCK',
        'VIX', 'VND', 'TCX', 'VPX',
    },
    'Bảo hiểm': {'BMI', 'BVH'},
    'Dịch vụ tài chính khác': {'EVF'},
    'Bất động sản & Khu công nghiệp': {
        'BCM', 'DIG', 'DXG', 'HDC', 'HDG', 'IJC', 'KBC', 'KDH', 'NLG',
        'NVL', 'PDR', 'SIP', 'SJS', 'SZC', 'TAL', 'TCH', 'TDC', 'VHM',
        'VIC', 'VPI', 'VPL', 'VRE',
    },
    'Xây dựng & Hạ tầng': {'CII', 'CTD', 'CTI', 'HHV', 'PC1', 'VCG'},
    'Bán lẻ & Phân phối': {'DGW', 'FRT', 'MWG', 'PET'},
    'Năng lượng & Tiện ích': {
        'BSR', 'GAS', 'NT2', 'PLX', 'POW', 'PVD', 'PVT', 'REE', 'SBA',
        'SJD', 'TTA', 'TV2', 'TMP', 'VSH', 'BWE', 'TDM',
    },
    'Vật liệu & Hóa chất': {
        'BFC', 'BMP', 'DGC', 'DHC', 'DCM', 'DPM', 'DPR', 'GVR', 'HPG',
        'HSG', 'HT1', 'NKG', 'PHR', 'TCM', 'VGC',
    },
    'Nông nghiệp & Thực phẩm': {
        'ANV', 'BAF', 'DBC', 'HAG', 'KDC', 'LSS', 'MCH', 'MSN', 'PAN',
        'SAB', 'SBT', 'VHC', 'VNM',
    },
    'Vận tải & Logistics': {'GMD', 'HVN', 'VJC', 'VSC', 'VTP'},
    'Công nghiệp đa ngành': {'GEE', 'GEX'},
}

_SECTOR_BY_TICKER = {}
for _sector, _symbols in SECTOR_GROUPS.items():
    for _symbol in _symbols:
        if _symbol in _SECTOR_BY_TICKER:
            raise ValueError(f'Duplicate sector assignment for {_symbol}.')
        _SECTOR_BY_TICKER[_symbol] = _sector

_COMPANY_NAMES = {
    'ACB': 'Ngân hàng TMCP Á Châu',
    'DHC': 'CTCP Đông Hải Bến Tre',
    'DPR': 'CTCP Cao su Đồng Phú',
    'TCM': 'CTCP Dệt may - Đầu tư - Thương mại Thành Công',
    'TV2': 'CTCP Tư vấn Xây dựng Điện 2',
}


def load_120_hose_tickers():
    """Return the canonical {symbol: exchange} mapping consumed by crawler."""
    return {symbol: 'HOSE' for symbol in HOSE_TICKERS_120}


def get_company_profile(symbol):
    """Return a company name and sector; uncertain names remain explicit."""
    symbol = str(symbol or '').strip().upper()
    if symbol == 'VN-INDEX':
        return 'Chỉ số VN-INDEX', 'Chỉ số thị trường'
    if symbol not in HOSE_TICKER_SET:
        return symbol or 'N/A', 'Chưa phân loại · ngoài danh mục HOSE'
    return (
        _COMPANY_NAMES.get(symbol, f'Tên doanh nghiệp cần xác minh · {symbol}'),
        _SECTOR_BY_TICKER.get(symbol, 'Chưa phân loại ngành · cần xác minh'),
    )


def classify_industry(symbol):
    return get_company_profile(symbol)[1]


def classify_dataframe(frame, symbol_column='Mã chứng khoán', sector_column='Tên ngành'):
    """Apply the same ticker-to-sector labels to every provider's rows."""
    if frame is None:
        return frame
    out = frame.copy()
    if out.empty or symbol_column not in out.columns:
        return out
    out[sector_column] = out[symbol_column].map(classify_industry)
    return out
