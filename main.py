# ============================================================================
# Financial Data Scraper Pipeline — v23.0 (SOURCE QUALITY + ZERO-PRESERVING)
# ============================================================================
# ✅ FIX 1: cloudscraper>=1.2.72 KHÔNG TỒN TẠI trên PyPI -> chốt ==1.2.71 (bản cao nhất)
# ✅ FIX 2: exit 128 "HEAD~1 unknown revision" -> fetch-depth: 0 + guard rev-parse
#           + bỏ git-auto-commit-action, dùng git thuần (chỉ commit đúng 2 file)
# ✅ FIX 3: chặn pandas 3.x (<3) + numpy <2.3 để đúng tuyến code đã kiểm chứng
# ✅ FIX 4: Supabase sync batch 800 -> 200 + retry + đổi client (hết ConnectionTerminated)
# ✅ FIX 5: vũ trụ mã lấy trực tiếp từ main.py; quality gate động 95% (122 mã -> tính tự động từ danh sách main.py), báo rõ mã thiếu
# ✅ VN-INDEX: xác thực tối thiểu 20 phiên OHLC thật, không commit nếu dữ liệu quá cũ hoặc thiếu cột.
# ✅ Giữ nguyên: bỏ VNDirect BCTC, quét Quý đa luồng, clean/verify, HF + Supabase
# ✅ LỊCH TỰ CHẠY: 00:17 mỗi ngày theo giờ Việt Nam (17:17 UTC), tránh đúng đầu giờ UTC.
# ✅ Chạy nối hàng đợi thay vì hủy lượt đang cào; vẫn có thể chạy thủ công bằng workflow_dispatch.
# ✅ Đọc danh mục từ raw_tickers (bản cũ) hoặc HOSE_TICKERS_120 (crawler v24.4/v24.5).
# ✅ Parquet giữ đầy đủ provenance; CSV luôn giữ nguồn/trạng thái và tự gọn tên/ngành/count khi gần giới hạn GitHub.
# ✅ Supabase mặc định nhận 9 cột schema chuẩn; có thể bật lưu provenance sau khi áp dụng SQL migration.
# ✅ CSV giữ số nguyên VND không có đuôi .0; số có phần lẻ giữ dấu chấm và phần lẻ thật. Parquet vẫn là số để tính toán.
# ✅ BCTC gốc: cài PyMuPDF, đọc danh sách URL chính thức trong config/official_filings_manifest.csv;
#    không có URL thì ghi Chưa đối chiếu báo cáo gốc, không coi mirror/Supabase là nguồn độc lập.
# ✅ v23.0: giữ số 0 tài chính hợp lệ; CSV luôn giữ nguồn/trạng thái, có thể bỏ count/tên ngành/tên doanh nghiệp khi cần gọn;
#    Parquet giữ đầy đủ schema/provenance; nguồn chưa rõ được đánh dấu cần xác minh.
# ✅ v25.0: giới hạn CSV ở 94 MiB (dưới ngưỡng 100 MB của GitHub), không lặp lại thao tác ghi cùng một schema.
# ✅ v23.0: so sánh EPS HAG 2016 với BCTC hợp nhất kiểm toán do HAGL công bố.
# ✅ Nhãn Yahoo quý đi qua force_vietnamese_label và cổng dịch cuối; loại nhãn không dịch được, không để tiếng Anh lọt ra file.
# ============================================================================
name: Financial Data Scraper Pipeline

on:
  workflow_dispatch:
  schedule:
    - cron: '17 17 * * *'   # 00:17 giờ Việt Nam (UTC+7)

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: false

permissions:
  contents: write

jobs:
  run-scraper:
    runs-on: ubuntu-24.04
    timeout-minutes: 45
    env:
      PYTHONIOENCODING: utf-8
      PYTHONUNBUFFERED: "1"
      PIP_DISABLE_PIP_VERSION_CHECK: "1"

    steps:
      # ✅ checkout@v5 (Node24) + fetch-depth 0 -> HEAD~1 LUÔN tồn tại
      - name: Checkout repository
        uses: actions/checkout@v5
        with:
          fetch-depth: 0
          persist-credentials: true

      # ✅ setup-python@v6 (Node24)
      - name: Set up Python 3.12
        uses: actions/setup-python@v6
        with:
          python-version: '3.12'
          cache: 'pip'
          cache-dependency-path: |
            requirements.txt
            **/requirements*.txt

      # ✅ FIX cloudscraper: ==1.2.71 (1.2.72 không tồn tại); chặn pandas 3 / numpy 2.3+
      - name: Install Dependencies
        run: |
          set -e
          python -m pip install --upgrade pip wheel setuptools
          pip install --no-cache-dir \
            "yfinance>=0.2.54" \
            "pandas>=2.2.3,<3" \
            "numpy>=1.26,<2.3" \
            "pyarrow>=16" \
            "httpx[http2]>=0.27" \
            "tenacity>=8.3" \
            "huggingface_hub>=0.30" \
            "supabase>=2.17" \
            "vnfinancialdata>=0.1.2" \
            "openpyxl>=3.1" \
            "tqdm>=4.66" \
            "requests>=2.32" \
            "PyMuPDF>=1.24" \
            "lxml>=5.0" \
            "beautifulsoup4>=4.12" \
            "cloudscraper==1.2.71"
          echo "📦 Đã cài:"
          pip list | grep -Ei "^(yfinance|pandas|numpy|pyarrow|httpx|supabase|cloudscraper|huggingface-hub|tenacity|pymupdf) "

      # ==========================================
      # 1. Diagnostic nhanh các nguồn
      # ==========================================
      - name: Diagnostic Sources
        run: |
          python -c "
          import yfinance as yf
          from concurrent.futures import ThreadPoolExecutor

          def check_sym(sym):
              try:
                  t = yf.Ticker(sym)
                  q_is = t.quarterly_income_stmt
                  c_is = 0 if q_is is None or getattr(q_is, 'empty', True) else q_is.size
                  return f'✅ {sym}: Q_IS={c_is}'
              except Exception as e:
                  return f'⚠️ {sym}: {type(e).__name__}: {str(e)[:80]}'

          with ThreadPoolExecutor(max_workers=3) as ex:
              for line in ex.map(check_sym, ['FPT.VN', 'ACB.VN', 'VNM.VN']):
                  print(line)
          "

      # ==========================================
      # 2. Chạy FINEX Engine (tắt hẳn VNDirect BCTC)
      # ==========================================
      - name: Run FINEX Engine
        env:
          SKIP_VNDIRECT: "true"
          SKIP_VNDIRECT_BCTC: "true"
          DISABLE_VNDIRECT: "true"
          RUN_VNDIRECT_BCTC: "false"
          PUSH_TO_SUPABASE: "false"
          USE_YFINANCE: "true"
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: |
          set -e
          echo "🚀 Starting FINEX Engine (skip VNDirect BCTC)..."
          timeout 1200 python main.py || {
            code=$?
            echo "⚠️ Engine dừng với mã thoát: $code"
            exit 1
          }
          echo "✅ FINEX Engine finished."

      # ==========================================
      # 2b. Quét dữ liệu Quý đa luồng
      # ==========================================
      - name: Fetch Quarterly Statements (Multi-threaded)
        run: |
          set -e
          python << 'PYEOF'
          import os, glob, time
          from concurrent.futures import ThreadPoolExecutor, as_completed
          import pandas as pd
          import numpy as np
          import yfinance as yf
          import main as finex_dictionary

          t0 = time.time()
          csv_path = 'data/vietnam_stock_database_tong_hop.csv'
          if not os.path.exists(csv_path):
              raise FileNotFoundError(f'Không tìm thấy {csv_path}')

          df = pd.read_csv(csv_path, low_memory=False)
          cols = list(df.columns)

          import re
          with open('main.py', 'r', encoding='utf-8') as f:
              main_source = f.read()
          ticker_match = re.search(r'(?ms)^\s*(?:raw_tickers|HOSE_TICKERS_120)\s*=\s*(?:\[(.*?)^\s*\]|\((.*?)^\s*\))', main_source)
          if not ticker_match:
              raise RuntimeError('Không đọc được raw_tickers hoặc HOSE_TICKERS_120 từ main.py')
          ticker_body = ticker_match.group(1) if ticker_match.group(1) is not None else ticker_match.group(2)
          ticker_set = set(re.findall(r"['\"]([A-Z0-9]+)['\"]", ticker_body))
          if not ticker_set:
              raise RuntimeError('Danh sách raw_tickers trong main.py rỗng')
          tickers = sorted(ticker_set)
          print(f'🎯 Quét Quý đa luồng cho {len(tickers)} mã trong danh sách chính...')

          meta_map = {}
          if 'Mã chứng khoán' in df.columns:
              for tk, grp in df.groupby(df['Mã chứng khoán'].astype(str).str.strip().str.upper()):
                  comp = grp['Tên doanh nghiệp'].dropna().iloc[0] if 'Tên doanh nghiệp' in grp.columns and not grp['Tên doanh nghiệp'].dropna().empty else ''
                  sec  = grp['Tên ngành'].dropna().iloc[0] if 'Tên ngành' in grp.columns and not grp['Tên ngành'].dropna().empty else ''
                  meta_map[tk] = (comp, sec)

          stmt_specs = [
              ('quarterly_balance_sheet', 'Bảng cân đối kế toán'),
              ('quarterly_income_stmt', 'Báo cáo kết quả kinh doanh'),
              ('quarterly_cashflow', 'Báo cáo lưu chuyển tiền tệ'),
          ]

          def fetch_one_ticker(tk):
              comp, sec = meta_map.get(tk, ('', ''))
              rows = []
              try:
                  yf_tk = yf.Ticker(f'{tk}.VN')
                  for attr, rep_name in stmt_specs:
                      try:
                          tbl = getattr(yf_tk, attr, None)
                      except Exception:
                          continue
                      if tbl is None or getattr(tbl, 'empty', True):
                          continue
                      for col_dt in tbl.columns:
                          dt_obj = pd.to_datetime(col_dt, errors='coerce')
                          if pd.isna(dt_obj):
                              continue
                          q_num = (dt_obj.month - 1) // 3 + 1
                          period_label = f'Quý {q_num}'
                          rep_date_str = dt_obj.strftime('%Y-%m-%d')
                          yr_val = int(dt_obj.year)
                          series = tbl[col_dt].dropna()
                          for item_label, val in series.items():
                              v_num = pd.to_numeric(val, errors='coerce')
                              if pd.isna(v_num) or not np.isfinite(float(v_num)):
                                  continue
                              metric_vn = finex_dictionary.force_vietnamese_label(str(item_label).strip(), rep_name)
                              if not metric_vn:
                                  continue
                              row = {c: '' for c in cols}
                              if 'Mã chứng khoán' in row: row['Mã chứng khoán'] = tk
                              if 'Tên doanh nghiệp' in row: row['Tên doanh nghiệp'] = comp
                              if 'Tên ngành' in row: row['Tên ngành'] = sec
                              if 'Loại báo cáo' in row: row['Loại báo cáo'] = rep_name
                              if 'Loại kỳ' in row: row['Loại kỳ'] = period_label
                              if 'Năm' in row: row['Năm'] = yr_val
                              if 'Ngày kỳ' in row: row['Ngày kỳ'] = rep_date_str
                              if 'Chỉ tiêu tiếng Việt' in row: row['Chỉ tiêu tiếng Việt'] = metric_vn
                              if 'Giá trị' in row: row['Giá trị'] = float(v_num)
                              if 'Nguồn dữ liệu' in row: row['Nguồn dữ liệu'] = 'Yahoo Finance via yfinance'
                              if 'Trạng thái kiểm tra' in row: row['Trạng thái kiểm tra'] = 'Một nguồn độc lập; chưa đối chiếu báo cáo gốc'
                              if 'Số nguồn đối chiếu' in row: row['Số nguồn đối chiếu'] = 1
                              rows.append(row)
              except Exception as e:
                  print(f'  ⚠️ {tk}: {type(e).__name__}')
              return tk, rows

          q_rows = []
          matched = 0
          done = 0
          errors = 0
          with ThreadPoolExecutor(max_workers=8) as pool:
              futures = {pool.submit(fetch_one_ticker, tk): tk for tk in tickers}
              for fut in as_completed(futures, timeout=600):
                  done += 1
                  try:
                      tk, r_list = fut.result(timeout=15)
                      if r_list:
                          matched += 1
                          q_rows.extend(r_list)
                  except Exception:
                      errors += 1
                  if done % 40 == 0 or done == len(tickers):
                      print(f'  ⚡ {done}/{len(tickers)} mã | Có Quý: {matched} | Dòng: {len(q_rows):,} | Lỗi: {errors} ({time.time()-t0:.1f}s)')

          if q_rows:
              df_q = pd.DataFrame(q_rows)[cols]
              dedup_cols = [c for c in ['Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Ngày kỳ', 'Chỉ tiêu tiếng Việt'] if c in df.columns]
              if dedup_cols:
                  existing_keys = set(zip(*(df[c].astype(str).str.strip() for c in dedup_cols)))
                  q_keys = list(zip(*(df_q[c].astype(str).str.strip() for c in dedup_cols)))
                  keep_mask = [k not in existing_keys for k in q_keys]
                  df_q = df_q[keep_mask]
              if len(df_q) > 0:
                  df = pd.concat([df, df_q], ignore_index=True)
                  df.to_csv(csv_path, index=False)
                  print(f'✅ Gộp thêm {len(df_q):,} dòng Quý mới trong {time.time()-t0:.1f}s')
          else:
              print(f'ℹ️ Không có dòng Quý mới từ yfinance ({time.time()-t0:.1f}s)')
          PYEOF

      # ==========================================
      # 2c. Làm sạch dữ liệu, giữ nguyên số gốc & tự điền Năm
      # ==========================================
      - name: Clean Data & Format Numbers
        run: |
          set -e
          python << 'PYEOF'
          import os
          import numpy as np
          import pandas as pd
          from decimal import Decimal, InvalidOperation

          csv_path = 'data/vietnam_stock_database_tong_hop.csv'
          pq_path  = 'data/vietnam_stock_database.parquet'

          if not os.path.exists(csv_path):
              raise FileNotFoundError(f'Không tìm thấy {csv_path}')

          df = pd.read_csv(csv_path, low_memory=False)
          before_rows = len(df)
          df = df.dropna(how='all')

          if 'Giá trị' in df.columns:
              def exact_number(raw):
                  text = str(raw).strip().replace(chr(160), '').replace(' ', '')
                  if not text or text.lower() in {'nan', 'none', 'null', '-'}:
                      return None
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
                  return number

              parsed = df['Giá trị'].map(exact_number)
              mask = parsed.map(lambda x: x is not None)
              df = df[mask].copy()
              def exact_text(number):
                  text = format(number, 'f')
                  if '.' in text:
                      text = text.rstrip('0').rstrip('.')
                  return '0' if text in {'-0', ''} else text
              df['Giá trị'] = [exact_text(value) for value in parsed[mask]]

          if 'Năm' in df.columns and 'Ngày kỳ' in df.columns:
              yr_num = pd.to_numeric(df['Năm'], errors='coerce')
              dt_parsed = pd.to_datetime(df['Ngày kỳ'], errors='coerce')
              missing_yr = yr_num.isna() & dt_parsed.notna()
              if missing_yr.any():
                  df.loc[missing_yr, 'Năm'] = dt_parsed.loc[missing_yr].dt.year.astype('int64')
              yr_final = pd.to_numeric(df['Năm'], errors='coerce')
              df.loc[yr_final.notna(), 'Năm'] = yr_final.loc[yr_final.notna()].astype('int64')

          for col in ['Mã chứng khoán', 'Chỉ tiêu tiếng Việt']:
              if col in df.columns:
                  s = df[col].astype(str).str.strip()
                  df = df[(s != '') & (s.str.upper() != 'NAN') & (s.str.upper() != 'NONE')]

          after_rows = len(df)
          df.to_csv(csv_path, index=False)
          df.to_parquet(pq_path, index=False, engine='pyarrow', compression='snappy')

          csv_mb = os.path.getsize(csv_path) / 1024 / 1024
          pq_mb  = os.path.getsize(pq_path) / 1024 / 1024 if os.path.exists(pq_path) else 0
          print(f'🧹 Làm sạch, giữ chính xác số gốc: {before_rows:,} -> {after_rows:,} dòng | CSV: {csv_mb:.2f} MB | Parquet: {pq_mb:.2f} MB')
          PYEOF

      # ==========================================
      # 2d. Tải nến VN-Index và ghi vào hai file dữ liệu chính
      # ==========================================
      - name: Recover and write VN-Index candles
        env:
          TCBS_API_KEY: ${{ secrets.TCBS_API_KEY }}
        run: |
          set -e
          python << 'PYEOF'
          import os
          import pandas as pd
          import numpy as np
          import requests
          import yfinance as yf

          def norm(raw):
              if raw is None or not isinstance(raw, pd.DataFrame) or raw.empty: return pd.DataFrame()
              x=raw.copy()
              if isinstance(x.columns,pd.MultiIndex): x.columns=[str(c[0]) for c in x.columns]
              x=x.rename(columns={c:str(c).strip().lower() for c in x.columns})
              if 'date' not in x.columns:
                  for c in ('time','timestamp','trading_date'):
                      if c in x.columns: x=x.rename(columns={c:'date'}); break
              if 'date' not in x.columns:
                  x=x.reset_index()
                  first_col=x.columns[0]
                  x=x.rename(columns={first_col:'date'})
              if not {'date','open','high','low','close'}.issubset(x.columns): return pd.DataFrame()
              x['date']=pd.to_datetime(x['date'],errors='coerce',utc=True).dt.tz_convert('Asia/Ho_Chi_Minh').dt.tz_localize(None).dt.normalize()
              for c in ('open','high','low','close','volume'):
                  if c in x: x[c]=pd.to_numeric(x[c],errors='coerce')
              if 'volume' not in x: x['volume']=0.0
              x=x.dropna(subset=['date','open','high','low','close'])
              x=x[(x[['open','high','low','close']]>0).all(axis=1)]
              x=x[(x.high>=x[['open','close','low']].max(axis=1))&(x.low<=x[['open','close','high']].min(axis=1))]
              return x.sort_values('date').drop_duplicates('date',keep='last').set_index('date')

          history=pd.DataFrame(); provider=''
          for sym in ('^VNINDEX.VN','^VNINDEX'):
              try:
                  candidate=norm(yf.Ticker(sym).history(period='1y',interval='1d',auto_adjust=False,actions=False))
                  print(f'yfinance {sym}: {len(candidate)} nến')
                  if len(candidate)>=20: history,provider=candidate,f'yfinance {sym}'; break
              except Exception as e: print(f'yfinance {sym}: {type(e).__name__}: {str(e)[:120]}')
          def parse_bars(payload):
              if isinstance(payload,dict) and payload.get('t') and all(k in payload for k in ('o','h','l','c')):
                  bars=[{'t':t,'o':o,'h':h,'l':l,'c':c,'v':payload.get('v',[0]*len(payload['t']))[i]} for i,(t,o,h,l,c) in enumerate(zip(payload['t'],payload['o'],payload['h'],payload['l'],payload['c']))]
              elif isinstance(payload,dict): bars=payload.get('data') or payload.get('items') or payload.get('result') or []
              elif isinstance(payload,list): bars=payload
              else: bars=[]
              if isinstance(bars,dict): bars=bars.get('data',[])
              frame=pd.DataFrame(bars)
              if frame.empty: return pd.DataFrame()
              aliases={'tradingdate':'date','trading_date':'date','time':'date','timestamp':'date','t':'date','o':'open','h':'high','l':'low','c':'close','v':'volume'}
              frame=frame.rename(columns={str(c).strip().lower():aliases.get(str(c).strip().lower(),str(c).strip().lower()) for c in frame.columns})
              if 'date' in frame:
                  vals=pd.to_numeric(frame['date'],errors='coerce')
                  if vals.notna().any(): frame['date']=pd.to_datetime(vals,unit='ms' if vals.dropna().median()>10**12 else 's',errors='coerce',utc=True)
              return norm(frame)

          now=int(pd.Timestamp.now(tz='UTC').timestamp()); start=now-550*86400
          sources=[('TCBS legacy index','https://apipubaws.tcbs.com.vn/stock-insight/v1/stock/bars-long-term',{'ticker':'VNINDEX','type':'index','resolution':'D','from':start,'to':now},{})]
          tcbs_key=os.getenv('TCBS_API_KEY','').strip()
          if tcbs_key:
              sources.insert(0,('TCBS OpenAPI index','https://openapi.tcbs.com.vn/nyx/v2/stock/bars-long-term',{'ticker':'VNINDEX','type':'index','resolution':'D','to':now,'countBack':400},{'Authorization':f'Bearer {tcbs_key}'}))
          for name,url,params,extra in sources:
              if not history.empty: break
              try:
                  response=requests.get(url,params=params,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json',**extra},timeout=(5,15)); response.raise_for_status()
                  candidate=parse_bars(response.json()).tail(500)
                  print(f'{name} VNINDEX: {len(candidate)} nến OHLC hợp lệ.')
                  if len(candidate)>=20: history,provider=candidate,name
              except Exception as e: print(f'{name} lỗi: {type(e).__name__}: {str(e)[:180]}')

          vndirect=[('VNDirect finfo','https://finfo-api.vndirect.com.vn/tradingView/history',{'symbol':'VNINDEX'}),('VNDirect finfo alternate host','https://api-finfo.vndirect.com.vn/tradingView/history',{'symbol':'VNINDEX'}),('VNDirect dchart','https://dchart-api.vndirect.com.vn/dchart/history',{'resolution':'D','symbol':'VNINDEX','from':start,'to':now})]
          for name,url,params in vndirect:
              if not history.empty: break
              try:
                  response=requests.get(url,params=params,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36','Accept':'application/json, text/plain, */*','Origin':'https://dstock.vndirect.com.vn','Referer':'https://dstock.vndirect.com.vn/'},timeout=(5,12)); response.raise_for_status()
                  payload=response.json()
                  if isinstance(payload,dict) and payload.get('s')=='no_data': raise RuntimeError('API phản hồi no_data')
                  candidate=parse_bars(payload).tail(500)
                  print(f'{name} VNINDEX: {len(candidate)} nến OHLC hợp lệ.')
                  if len(candidate)>=20: history,provider=candidate,name
              except Exception as e: print(f'{name} lỗi: {type(e).__name__}: {str(e)[:180]}')
          if len(history)<20: raise RuntimeError(f'Không lấy được 20 phiên nến từ nguồn nào; nhận {len(history)} phiên.')

          csv='data/vietnam_stock_database_tong_hop.csv'; parquet='data/vietnam_stock_database.parquet'
          df=pd.read_csv(csv,low_memory=False)
          required=['Mã chứng khoán','Tên doanh nghiệp','Tên ngành','Loại báo cáo','Loại kỳ','Năm','Ngày kỳ','Chỉ tiêu tiếng Việt','Giá trị']
          if any(c not in df for c in required): raise RuntimeError('CSV thiếu cột dữ liệu chuẩn.')
          ticker=df['Mã chứng khoán'].fillna('').astype(str).str.strip().str.upper()
          metric=df['Chỉ tiêu tiếng Việt'].fillna('').astype(str).str.strip().str.lower()
          labels={'giá mở cửa','giá cao nhất','giá thấp nhất','giá đóng cửa','khối lượng giao dịch'}
          df=df.loc[~(ticker.isin({'VN-INDEX','VNINDEX'})&metric.isin(labels))].copy()
          names={'open':'Giá mở cửa','high':'Giá cao nhất','low':'Giá thấp nhất','close':'Giá đóng cửa','volume':'Khối lượng giao dịch'}
          rows=[]
          for date,bar in history.iterrows():
              for key,label in names.items():
                  value=pd.to_numeric(bar.get(key),errors='coerce')
                  if pd.notna(value) and np.isfinite(value) and (value>0 if key != 'volume' else value>=0):
                      rows.append({'Mã chứng khoán':'VN-INDEX','Tên doanh nghiệp':'Chỉ số VN-INDEX','Tên ngành':'Chỉ số thị trường','Loại báo cáo':'Chỉ số thị trường OHLCV','Loại kỳ':'Ngày','Năm':int(date.year),'Ngày kỳ':date.strftime('%Y-%m-%d'),'Chỉ tiêu tiếng Việt':label,'Giá trị':float(value),'Nguồn dữ liệu':str(provider),'Trạng thái kiểm tra':'Một nguồn dữ liệu OHLCV; chưa đối chiếu độc lập','Số nguồn đối chiếu':1})
          if not rows: raise RuntimeError('Nguồn có dữ liệu nhưng không tạo được hàng OHLCV.')
          df=pd.concat([df,pd.DataFrame(rows)],ignore_index=True)
          df.to_csv(csv,index=False,encoding='utf-8-sig'); df.to_parquet(parquet,index=False,engine='pyarrow',compression='snappy')
          print(f'✅ Đã ghi {len(history)} phiên / {len(rows)} dòng VN-Index từ {provider} vào đúng CSV + Parquet.')
          PYEOF
      # ==========================================
      # 3. Verify chất lượng dữ liệu
      # ==========================================
      - name: Verify Data Quality
        run: |
          set -e
          python << 'PYEOF'
          import pandas as pd
          import os, sys, re, math
          import main as finex_dictionary

          csv_path = 'data/vietnam_stock_database_tong_hop.csv'
          pq_path  = 'data/vietnam_stock_database.parquet'

          if not os.path.exists(csv_path):
              print('❌ Không tìm thấy file CSV')
              sys.exit(1)

          # Giữ nguyên biểu diễn gốc của Giá trị để chuẩn hóa chuỗi cuối mà không tự thêm .0.
          df = pd.read_csv(csv_path, low_memory=False, dtype={'Giá trị': 'string'})
          with open('main.py', 'r', encoding='utf-8') as f:
              main_source = f.read()
          ticker_match = re.search(r'(?ms)^\s*(?:raw_tickers|HOSE_TICKERS_120)\s*=\s*(?:\[(.*?)^\s*\]|\((.*?)^\s*\))', main_source)
          if not ticker_match:
              print('❌ Không đọc được raw_tickers hoặc HOSE_TICKERS_120 từ main.py')
              sys.exit(1)
          ticker_body = ticker_match.group(1) if ticker_match.group(1) is not None else ticker_match.group(2)
          expected_tickers = set(re.findall(r"['\"]([A-Z0-9]+)['\"]", ticker_body))
          required = ['Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Năm', 'Chỉ tiêu tiếng Việt', 'Giá trị']
          missing = [c for c in required if c not in df.columns]
          if missing:
              print(f'❌ Thiếu cột bắt buộc: {missing}')
              sys.exit(1)

          # Không để trống provenance: ghi rõ các dòng cũ chưa rõ nguồn, không gán nguồn giả.
          for column, default in (
              ('Nguồn dữ liệu', 'Không rõ nguồn · cần xác minh'),
              ('Trạng thái kiểm tra', 'Chưa đối chiếu độc lập; nguồn gốc chưa xác minh'),
          ):
              if column not in df.columns:
                  df[column] = default
              else:
                  values = df[column].fillna('').astype(str).str.strip()
                  df[column] = values.mask(values.eq(''), default)
          if 'Số nguồn đối chiếu' not in df.columns:
              df['Số nguồn đối chiếu'] = 0
          df['Số nguồn đối chiếu'] = pd.to_numeric(df['Số nguồn đối chiếu'], errors='coerce').fillna(0).astype('int64')
          unknown_source_count = int(df['Nguồn dữ liệu'].astype(str).str.contains('không rõ nguồn|chưa xác minh', case=False, regex=True).sum())
          blank_status_count = int(df['Trạng thái kiểm tra'].fillna('').astype(str).str.strip().eq('').sum())
          print(f'🔎 Provenance: {len(df)-unknown_source_count:,} dòng có tên nguồn; {unknown_source_count:,} dòng chưa rõ nguồn; trạng thái trống={blank_status_count}.')

          # Chuẩn hóa toàn bộ nhãn sau khi đã gộp nguồn chính và bước bù quý Yahoo.
          raw_labels = df['Chỉ tiêu tiếng Việt'].fillna('').astype(str)
          report_types = df['Loại báo cáo'].fillna('').astype(str)
          normalized_labels = [
              finex_dictionary.force_vietnamese_label(label, report_type)
              for label, report_type in zip(raw_labels, report_types)
          ]
          labels_series = pd.Series(normalized_labels, index=df.index, dtype='object')
          translated_count = int((raw_labels != labels_series.fillna('')).sum())
          rejected_count = int(labels_series.isna().sum())
          keep_labels = labels_series.notna() & labels_series.astype(str).str.strip().ne('')
          df = df.loc[keep_labels].copy()
          df['Chỉ tiêu tiếng Việt'] = labels_series.loc[keep_labels].astype(str)
          remaining_english = df['Chỉ tiêu tiếng Việt'].map(finex_dictionary._looks_english)
          if remaining_english.any():
              samples = df.loc[remaining_english, 'Chỉ tiêu tiếng Việt'].drop_duplicates().head(20).tolist()
              raise RuntimeError(f'Cổng dịch chặn {int(remaining_english.sum())} nhãn còn tiếng Anh: {samples}')
          dedup_keys = ['Mã chứng khoán', 'Loại báo cáo', 'Loại kỳ', 'Ngày kỳ', 'Chỉ tiêu tiếng Việt']
          dedup_keys = [column for column in dedup_keys if column in df.columns]
          before_dedup = len(df)
          # Dòng main.py đã qua chọn nguồn ưu tiên; dữ liệu bù quý chỉ lấp dòng thiếu.
          df = df.drop_duplicates(subset=dedup_keys, keep='first')
          print(f'🌐 Cổng từ điển: chuẩn hóa {translated_count:,} nhãn; loại {rejected_count:,} nhãn rỗng/không dịch; gộp trùng {before_dedup-len(df):,} dòng.')

          total = len(df)
          tickers = df['Mã chứng khoán'].nunique() if 'Mã chứng khoán' in df.columns else 0
          actual_tickers = set(df['Mã chứng khoán'].dropna().astype(str).str.strip().str.upper())
          covered_tickers = expected_tickers & actual_tickers
          missing_tickers = sorted(expected_tickers - actual_tickers)
          min_coverage_count = math.ceil(len(expected_tickers) * 0.95)
          print(f'📊 Tổng dòng sạch: {total:,} | Số mã: {tickers} | Độ phủ universe: {len(covered_tickers)}/{len(expected_tickers)}')
          if missing_tickers:
              print(f'⚠️ Chưa có dữ liệu cho {len(missing_tickers)} mã: {", ".join(missing_tickers)}')

          raw_value_text = df['Giá trị'].astype('string').copy()
          val_num = pd.to_numeric(raw_value_text, errors='coerce')
          null_count = int(val_num.isna().sum())
          zero_count = int((val_num == 0).sum())
          print(f'🔍 Kiểm tra sạch: null={null_count} | zero={zero_count}')

          if null_count > 0:
              print('❌ Vẫn còn giá trị thiếu hoặc không phải số')
              sys.exit(1)
          if zero_count:
              print(f'ℹ️ Giữ {zero_count:,} giá trị 0 hợp lệ; không xem số 0 là dữ liệu lỗi.')
          # Biểu đồ nến chỉ được cập nhật bằng OHLC thật của VN-Index.
          ticker_col = df['Mã chứng khoán'].astype(str).str.strip().str.upper()
          index_df = df[ticker_col.isin(['VN-INDEX', 'VNINDEX'])].copy()
          index_df['metric'] = index_df['Chỉ tiêu tiếng Việt'].astype(str).str.strip().str.lower()
          index_df['trade_date'] = pd.to_datetime(index_df['Ngày kỳ'], errors='coerce')
          index_df['value_num'] = pd.to_numeric(index_df['Giá trị'], errors='coerce')
          ohlc = {'giá mở cửa', 'giá cao nhất', 'giá thấp nhất', 'giá đóng cửa'}
          candle_rows = index_df[index_df['metric'].isin(ohlc)].dropna(subset=['trade_date', 'value_num'])
          candles = candle_rows.pivot_table(index='trade_date', columns='metric', values='value_num', aggfunc='last')
          candles = candles.dropna(subset=list(ohlc), how='any') if set(ohlc).issubset(candles.columns) else pd.DataFrame()
          if len(candles) < 20:
              print(f'❌ VN-Index OHLCV thiếu dữ liệu nến thật: {len(candles)} phiên (cần tối thiểu 20).')
              sys.exit(1)
          latest_date = candles.index.max()
          age_days = (pd.Timestamp.utcnow().tz_localize(None).normalize() - latest_date.normalize()).days
          print(f'🕯️ VN-Index: {len(candles)} phiên OHLC thật; mới nhất {latest_date.date()} ({age_days} ngày).')
          if age_days > 7:
              print(f'❌ Dữ liệu nến VN-Index đã cũ {age_days} ngày; giữ lại dataset trước đó và dừng workflow.')
              sys.exit(1)

          if total < 80000 or len(covered_tickers) < min_coverage_count:
              print(f'❌ Dữ liệu chưa đạt ngưỡng (dòng={total}/80,000, độ phủ={len(covered_tickers)}/{len(expected_tickers)}, yêu cầu tối thiểu {min_coverage_count} mã = 95%)')
              sys.exit(1)
          print(f'✅ Đạt ngưỡng dữ liệu: {total:,} dòng, {len(covered_tickers)}/{len(expected_tickers)} mã (tối thiểu 95%).')

          # Lưu Parquet đầy đủ provenance trước; ép kiểu đồng nhất để tránh lỗi Arrow mixed types.
          df['Giá trị'] = val_num.astype('float64')
          year_num = pd.to_numeric(df['Năm'], errors='coerce')
          date_year = pd.to_datetime(df['Ngày kỳ'], errors='coerce').dt.year
          year_num = year_num.fillna(date_year)
          if year_num.isna().any():
              raise RuntimeError(f"Không thể lưu Parquet: thiếu năm ở {int(year_num.isna().sum())} dòng.")
          df['Năm'] = year_num.astype('int64')
          if 'Số nguồn đối chiếu' in df.columns:
              df['Số nguồn đối chiếu'] = pd.to_numeric(df['Số nguồn đối chiếu'], errors='coerce').fillna(0).astype('int64')
          numeric_cols = {'Giá trị', 'Năm', 'Số nguồn đối chiếu'}
          for col in df.columns:
              if col not in numeric_cols:
                  df[col] = df[col].fillna('').astype(str)
          df.to_parquet(pq_path, index=False, engine='pyarrow', compression='snappy')

          # Chuẩn hóa chuỗi số chính xác cho CSV: bỏ .0 giả ở số nguyên, giữ phần thập phân có thật.
          from decimal import Decimal, InvalidOperation
          def format_exact_number(raw):
              try:
                  number = Decimal(str(raw).strip().replace(',', ''))
              except (InvalidOperation, ValueError):
                  raise RuntimeError(f'Giá trị không thể chuẩn hóa chính xác: {raw!r}')
              if not number.is_finite():
                  raise RuntimeError(f'Giá trị không hữu hạn: {raw!r}')
              text = format(number.normalize(), 'f')
              if '.' in text:
                  text = text.rstrip('0').rstrip('.')
              return text

          # Giữ CSV dễ đọc khi vừa giới hạn; Parquet luôn chứa schema/provenance đầy đủ.
          # GitHub giới hạn file 100 MB theo hệ thập phân; đặt trần 94 MiB để có khoảng an toàn.
          csv_limit_bytes = 94 * 1024 * 1024
          compact_csv = df.drop(columns=['Nguồn đối chiếu', 'Thời điểm cào UTC'], errors='ignore').copy()
          compact_csv['Giá trị'] = [format_exact_number(v) for v in raw_value_text]
          compact_csv.to_csv(csv_path, index=False, encoding='utf-8-sig', lineterminator='\n')
          csv_bytes = os.path.getsize(csv_path)
          print(f'📄 CSV ban đầu: {csv_bytes / 1024 / 1024:.1f} MiB ({csv_bytes / 1_000_000:.1f} MB)')
          if csv_bytes > csv_limit_bytes:
              # Fallback CSV gọn: vẫn giữ ticker, kỳ, chỉ tiêu, giá trị và nhãn nguồn/trạng thái.
              # Tên doanh nghiệp/ngành có thể tra từ ticker; Parquet vẫn giữ đủ mọi cột gốc.
              print('📦 CSV vượt trần an toàn; tạo bản gọn, giữ nguồn và trạng thái kiểm tra.')
              compact_csv = compact_csv.drop(
                  columns=['Số nguồn đối chiếu', 'Tên doanh nghiệp', 'Tên ngành'], errors='ignore'
              )
              compact_csv.to_csv(csv_path, index=False, encoding='utf-8-sig', lineterminator='\n')
              csv_bytes = os.path.getsize(csv_path)
              print(f'📄 CSV gọn: {csv_bytes / 1024 / 1024:.1f} MiB ({csv_bytes / 1_000_000:.1f} MB); Parquet vẫn đầy đủ.')
          if csv_bytes > csv_limit_bytes:
              raise RuntimeError(
                  f'CSV vẫn vượt ngưỡng an toàn 94 MiB ({csv_bytes / 1_000_000:.1f} MB) sau khi gọn; '
                  'giữ workflow ở trạng thái lỗi để không push file quá giới hạn.'
              )

          if os.path.exists(pq_path):
              print(f'💾 Parquet: {os.path.getsize(pq_path)/1024/1024:.1f} MB')

          print('✅ DỮ LIỆU SẠCH & ĐẠT CHUẨN CHẤT LƯỢNG')
          PYEOF

      # ==========================================
      # 4. Commit & Push — ✅ FIX exit 128: guard HEAD~1 + git thuần, chỉ 2 file
      # ==========================================
      - name: Commit & Push Dataset (an toàn, không HEAD~1 mù)
        run: |
          set -e
          python << 'PYEOF'
          from pathlib import Path

          data_dir = Path('data')
          keep = {
              'data/vietnam_stock_database_tong_hop.csv',
              'data/vietnam_stock_database.parquet',
          }
          for name in sorted(keep):
              if not Path(name).is_file():
                  raise FileNotFoundError(f'Thiếu file dữ liệu bắt buộc: {name}')

          removed = 0
          for path in data_dir.rglob('*'):
              if path.is_file() and path.as_posix() not in keep:
                  path.unlink()
                  removed += 1
          for path in sorted((p for p in data_dir.rglob('*') if p.is_dir()),
                             key=lambda p: len(p.parts), reverse=True):
              if not any(path.iterdir()):
                  path.rmdir()

          remaining = {p.as_posix() for p in data_dir.rglob('*') if p.is_file()}
          if remaining != keep:
              raise RuntimeError(f'Data folder không đúng 2 file chính: {sorted(remaining)}')
          print(f'🧹 Đã xóa {removed} file phụ; data/ chỉ còn CSV + Parquet chính.')
          PYEOF
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

          # Chỉ undo commit auto cũ NẾU nó tồn tại VÀ HEAD~1 hợp lệ (fetch-depth=0 nên luôn ok)
          if git log -1 --pretty=%s 2>/dev/null | grep -q "Auto-update FINEX Dataset"; then
            if git rev-parse --verify -q HEAD~1 >/dev/null 2>&1; then
              git reset --soft HEAD~1 || true
              git reset HEAD >/dev/null 2>&1 || true
              echo "♻️ Đã undo commit auto cũ để gộp dữ liệu mới."
            fi
          fi

          git add -A -- data/
          python << 'PYEOF'
          import subprocess

          expected = {
              'data/vietnam_stock_database_tong_hop.csv',
              'data/vietnam_stock_database.parquet',
          }
          staged = set(subprocess.check_output(
              ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '--', 'data/'],
              text=True,
          ).splitlines())
          if staged != expected:
              raise RuntimeError(f'Git index trong data/ không đúng 2 file chính: {sorted(staged)}')
          print('✅ Git index data/ đã xác nhận đúng 2 file chính.')
          PYEOF
          if git diff --cached --quiet; then
            echo "✅ Không có thay đổi dữ liệu — bỏ qua commit."
            exit 0
          fi
          git commit -m "Auto-update FINEX Dataset $(date -u +'%Y-%m-%d %H:%M UTC') [skip ci]" --no-verify
          git pull --rebase origin "${GITHUB_REF_NAME}" || true
          git push origin HEAD:"${GITHUB_REF_NAME}"
          echo "✅ Đã push đúng 2 file data chính; các file phụ trong data/ đã được xóa khỏi repository."

      # ==========================================
      # 5. Upload HuggingFace (retry 3 lần)
      # ==========================================
      - name: Push to HuggingFace
        env:
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: |
          set -e
          python << 'PYEOF'
          from huggingface_hub import HfApi
          from tenacity import retry, stop_after_attempt, wait_exponential
          import os

          file_path = 'data/vietnam_stock_database.parquet'
          if not os.path.exists(file_path):
              raise FileNotFoundError(file_path)

          api = HfApi(token=os.environ['HF_TOKEN'])

          @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
          def upload():
              print('⬆️ Uploading to HuggingFace Space...')
              api.upload_file(
                  path_or_fileobj=file_path,
                  path_in_repo='du_lieu/dulieu_hang_ngay.parquet',
                  repo_id='trananhquan2001/trananhquan-terminal',
                  repo_type='space',
              )

          upload()
          print('✅ HuggingFace upload thành công')
          PYEOF

      # ==========================================
      # 6. Đồng bộ Supabase — ✅ batch 200 + retry + đổi client (hết ConnectionTerminated)
      # ==========================================
      - name: Sync to Supabase
        env:
          SUPABASE_URL: ${{ secrets.SUPABASE_URL }}
          SUPABASE_KEY: ${{ secrets.SUPABASE_KEY }}
          # Set true only after applying outputs/supabase_finex_provenance_migration.sql.
          SUPABASE_STORE_PROVENANCE: "false"
        run: |
          set -e
          python << 'PYEOF'
          import os, time, random
          import pandas as pd
          from datetime import datetime

          print('--- SUPABASE SYNC (batch 200 + retry + đổi client) ---')
          from supabase import create_client
          try:
              from supabase import ClientOptions
              sb = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_KEY'],
                                 options=ClientOptions(postgrest_client_timeout=90))
          except Exception:
              sb = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_KEY'])

          df = pd.read_csv('data/vietnam_stock_database_tong_hop.csv', low_memory=False)
          col_map = {
              'Mã chứng khoán': 'ticker', 'Tên doanh nghiệp': 'company_name', 'Tên ngành': 'sector',
              'Loại báo cáo': 'report_type', 'Loại kỳ': 'period_type', 'Năm': 'year',
              'Ngày kỳ': 'report_date', 'Chỉ tiêu tiếng Việt': 'item_vn', 'Giá trị': 'value'
          }
          missing_columns = [column for column in col_map if column not in df.columns]
          if missing_columns:
              raise RuntimeError(f'CSV thiếu cột cần cho Supabase: {missing_columns}')
          provenance_map = {
              'Nguồn dữ liệu': 'source_name', 'Nguồn đối chiếu': 'source_crosscheck',
              'Thời điểm cào UTC': 'retrieved_at_utc', 'Trạng thái kiểm tra': 'quality_status',
              'Số nguồn đối chiếu': 'source_count',
          }
          store_provenance = os.environ.get('SUPABASE_STORE_PROVENANCE', 'false').strip().lower() in ('1','true','yes','y')
          selected_columns = list(col_map)
          if store_provenance:
              missing_provenance = [column for column in provenance_map if column not in df.columns]
              if missing_provenance:
                  raise RuntimeError(f'Bật lưu provenance nhưng CSV thiếu cột: {missing_provenance}')
              selected_columns += list(provenance_map)
          df = df[selected_columns].rename(columns={**col_map, **provenance_map})
          df = df.dropna(subset=['ticker', 'value'])
          df['ticker'] = df['ticker'].astype(str).str.strip().str.upper()
          df = df[df['ticker'] != 'NAN']
          df['value'] = pd.to_numeric(df['value'], errors='coerce')
          df = df.dropna(subset=['value'])
          df['year'] = pd.to_numeric(df.get('year'), errors='coerce').fillna(datetime.now().year).astype(int)
          for col in ['company_name', 'sector', 'report_type', 'period_type', 'report_date', 'item_vn']:
              if col in df.columns:
                  df[col] = df[col].astype(str).replace(['nan', 'NaN', 'None', ''], None)

          records = df.to_dict('records')
          total = len(records)
          print(f'📦 Chuẩn bị upsert {total:,} bản ghi...')

          NET_KEYS = ('connectionterminated', 'connection', 'timeout', 'timed out', 'goaway',
                      'go away', 'server disconnected', 'protocolerror', 'eof', 'closed')
          def is_net(e):
              if type(e).__name__ in ('ConnectionTerminated','ConnectionError','ConnectError','ReadTimeout',
                                      'ConnectTimeout','PoolTimeout','RemoteProtocolError','ProtocolError'):
                  return True
              s = str(e).lower()
              return any(k in s for k in NET_KEYS)

          def new_client():
              global sb
              try:
                  from supabase import ClientOptions
                  sb = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_KEY'],
                                     options=ClientOptions(postgrest_client_timeout=90))
              except Exception:
                  sb = create_client(os.environ['SUPABASE_URL'], os.environ['SUPABASE_KEY'])
              print('  🔄 Tạo lại client Supabase (pool HTTP/2 mới)')

          BATCH, MAX_ATTEMPT = 200, 3
          failed = 0
          ok_batches = 0
          for i in range(0, total, BATCH):
              batch = records[i:i+BATCH]
              attempt = 0
              while True:
                  try:
                      sb.table('finex_stock_master').upsert(
                          batch, on_conflict='ticker,report_type,period_type,report_date,item_vn'
                      ).execute()
                      ok_batches += 1
                      if ok_batches % 10 == 0 or i + BATCH >= total:
                          print(f'  ✅ {min(i+BATCH, total):,}/{total:,}')
                      if ok_batches % 40 == 0:
                          new_client()
                      time.sleep(0.25)
                      break
                  except Exception as e:
                      attempt += 1
                      if is_net(e):
                          new_client()
                      if type(e).__name__ in ('APIError', 'PostgrestAPIError'):
                          code = getattr(e, 'code', None)
                          message = getattr(e, 'message', None) or str(e)
                          details = getattr(e, 'details', None)
                          hint = getattr(e, 'hint', None)
                          print(f'  ❌ Supabase từ chối batch {i}: code={code} | message={message} | details={details} | hint={hint}')
                          raise RuntimeError('Lỗi API/schema/quyền Supabase; đã dừng để tránh retry toàn bộ dataset.') from e
                      if attempt >= MAX_ATTEMPT:
                          print(f'  ❌ Batch {i} thất bại sau {MAX_ATTEMPT} lần: {type(e).__name__}: {e}')
                          failed += len(batch)
                          raise RuntimeError(f'Supabase sync chưa hoàn tất; lỗi tại batch {i}, {failed:,} dòng chưa ghi.') from e
                      wait = min(2 ** attempt, 15) + random.uniform(0, 1)
                      print(f'  ⚠️ Batch {i} lỗi lần {attempt}/{MAX_ATTEMPT}, retry sau {wait:.1f}s')
                      time.sleep(wait)

          print(f'🎉 Supabase sync hoàn tất! Đẩy được {total-failed:,}/{total:,} (lỗi giữ lại: {failed:,})')
          if failed:
              raise RuntimeError(f'Supabase sync thiếu {failed:,} bản ghi; workflow không được báo thành công.')
          PYEOF

      # ==========================================
      # 7. Báo cáo cuối
      # ==========================================
      - name: Final Report
        if: always()
        run: |
          echo "=============================================="
          echo "  FINEX Pipeline v21.5 (122 mã, kiểm tra độ phủ 95%)"
          echo "=============================================="
          ls -lh data/*.parquet data/*.csv 2>/dev/null || echo "⚠️ Không có file data"
