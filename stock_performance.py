import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

TICKERS = [
    "NVDA", "AVGO", "ANET", "VRT", "MU", "ASML", "MRVL", "AMAT",
    "KLAC", "ARM", "AMD", "ORCL", "CEG", "ALAB", "AMZN", "GOOG",
    "CRDO", "LITE", "PWR", "DELL"
]

# Download ~14 months of daily adjusted-close data (auto_adjust=True makes "Close" = adj close)
raw = yf.download(TICKERS, period="14mo", auto_adjust=True, progress=False)
close = raw["Close"]


def get_prior_price(series: pd.Series, ref_date, approx_days: int) -> float:
    """Return the last available close at or before (ref_date - approx_days)."""
    target = ref_date - timedelta(days=approx_days)
    available = series.loc[:target].dropna()
    return float(available.iloc[-1]) if not available.empty else np.nan


def pct_change(current: float, prior: float) -> float:
    if pd.isna(prior) or prior == 0:
        return np.nan
    return round((current - prior) / prior * 100, 2)


records = []

for ticker in TICKERS:
    if ticker not in close.columns:
        continue

    s = close[ticker].dropna()
    if s.empty:
        continue

    latest_date = s.index[-1]
    price = float(s.iloc[-1])

    # --- Prior prices for each return window ---
    p_1d = float(s.iloc[-2]) if len(s) >= 2 else np.nan
    p_1w = get_prior_price(s, latest_date, 7)
    p_1m = get_prior_price(s, latest_date, 30)
    p_3m = get_prior_price(s, latest_date, 91)
    p_6m = get_prior_price(s, latest_date, 182)
    p_1y = get_prior_price(s, latest_date, 365)

    # YTD: first trading day of the current calendar year
    year_start_slice = s.loc[f"{latest_date.year}-01-01":].dropna()
    p_ytd = float(year_start_slice.iloc[0]) if not year_start_slice.empty else np.nan

    # --- Moving averages ---
    ma20  = round(float(s.rolling(20).mean().iloc[-1]),  2)
    ma50  = round(float(s.rolling(50).mean().iloc[-1]),  2)
    ma200 = round(float(s.rolling(200).mean().iloc[-1]), 2)

    records.append({
        "Ticker"      : ticker,
        "Date"        : latest_date.strftime("%Y-%m-%d"),
        "Price"       : round(price, 2),
        "1D Ret %"    : pct_change(price, p_1d),
        "1W Ret %"    : pct_change(price, p_1w),
        "1M Ret %"    : pct_change(price, p_1m),
        "3M Ret %"    : pct_change(price, p_3m),
        "6M Ret %"    : pct_change(price, p_6m),
        "1Y Ret %"    : pct_change(price, p_1y),
        "YTD Ret %"   : pct_change(price, p_ytd),
        "MA20"        : ma20,
        "MA50"        : ma50,
        "MA200"       : ma200,
        "Above MA20"  : bool(price > ma20),
        "Above MA50"  : bool(price > ma50),
        "Above MA200" : bool(price > ma200),
    })

df = (
    pd.DataFrame(records)
    .sort_values("1D Ret %", ascending=False)
    .reset_index(drop=True)
)
df.insert(0, "Rank", range(1, len(df) + 1))

DISPLAY_COLS = [
    "Rank", "Ticker", "Date", "Price",
    "1D Ret %", "1W Ret %", "1M Ret %", "3M Ret %",
    "6M Ret %", "1Y Ret %", "YTD Ret %",
    "MA20", "MA50", "MA200", "Above MA20", "Above MA50", "Above MA200",
]

# -----------------------------------------------------------------------
# Console output
# -----------------------------------------------------------------------
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)
pd.set_option("display.float_format", "{:.2f}".format)

print("=" * 130)
print(f"  DAILY STOCK PERFORMANCE TABLE  |  Generated: {datetime.today().strftime('%Y-%m-%d')}")
print("=" * 130)
print(df[DISPLAY_COLS].to_string(index=False))

print("\n" + "=" * 60)
print("  TOP 3 PERFORMERS — 1D Return")
print("=" * 60)
print(df.head(3)[["Rank", "Ticker", "Price", "1D Ret %"]].to_string(index=False))

print("\n" + "=" * 60)
print("  BOTTOM 3 PERFORMERS — 1D Return")
print("=" * 60)
print(df.tail(3)[["Rank", "Ticker", "Price", "1D Ret %"]].to_string(index=False))

# -----------------------------------------------------------------------
# Excel export
# -----------------------------------------------------------------------
OUTPUT_FILE = "stock_performance.xlsx"

with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
    df[DISPLAY_COLS].to_excel(writer, sheet_name="Performance", index=False)
    ws = writer.sheets["Performance"]

    from openpyxl.styles import PatternFill, Font, Alignment
    from openpyxl.utils import get_column_letter

    # Column widths
    col_widths = {"Ticker": 8, "Date": 12, "Price": 10,
                  "Above MA20": 12, "Above MA50": 12, "Above MA200": 13}
    for col_idx, col in enumerate(DISPLAY_COLS, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(col, 11)

    # Header row styling
    header_fill = PatternFill(fill_type="solid", fgColor="1F3864")
    for cell in ws[1]:
        cell.fill      = header_fill
        cell.font      = Font(bold=True, color="FFFFFF", size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 20

    # Fills for data cells
    green_fill  = PatternFill(fill_type="solid", fgColor="C6EFCE")
    red_fill    = PatternFill(fill_type="solid", fgColor="FFC7CE")
    gold_fill   = PatternFill(fill_type="solid", fgColor="FFD700")
    silver_fill = PatternFill(fill_type="solid", fgColor="D3D3D3")
    bronze_fill = PatternFill(fill_type="solid", fgColor="F4CCCC")  # light red for bottom 3

    # Indices (1-based) of return columns
    ret_col_indices = {
        col: DISPLAY_COLS.index(col) + 1
        for col in ("1D Ret %", "1W Ret %", "1M Ret %", "3M Ret %",
                    "6M Ret %", "1Y Ret %", "YTD Ret %")
    }

    n_rows = len(df)

    for row_idx, row_tuple in enumerate(df.itertuples(index=False), start=2):
        rank = row_tuple.Rank

        # Row-level highlight for top 3 / bottom 3
        if rank == 1:
            row_fill = gold_fill
        elif rank in (2, 3):
            row_fill = silver_fill
        elif rank >= n_rows - 2:
            row_fill = bronze_fill
        else:
            row_fill = None

        if row_fill:
            for c in range(1, len(DISPLAY_COLS) + 1):
                ws.cell(row=row_idx, column=c).fill = row_fill

        # Per-cell green/red on return columns (only when no row highlight)
        if row_fill is None:
            for col_name, col_idx in ret_col_indices.items():
                cell = ws.cell(row=row_idx, column=col_idx)
                try:
                    val = float(cell.value)
                    cell.fill = green_fill if val >= 0 else red_fill
                except (TypeError, ValueError):
                    pass

    # Freeze top row
    ws.freeze_panes = "A2"

print(f"\n[OK] Excel saved -> {OUTPUT_FILE}")
