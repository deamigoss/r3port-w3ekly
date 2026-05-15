"""
utils/date_utils.py
Parse Indonesian weekly period strings to proper dates for sorting.
"""
import re
import pandas as pd

MONTH_MAP = {
    'jan':'01','feb':'02','mar':'03','apr':'04','mei':'05','may':'05',
    'jun':'06','jul':'07','aug':'08','agu':'08','sep':'09',
    'okt':'10','oct':'10','nov':'11','des':'12','dec':'12'
}


def period_to_date(tanggal: str, tahun) -> pd.Timestamp:
    try:
        s = str(tanggal).strip().lower()
        yr = int(tahun)
        parts = re.split(r'\s*-\s*', s, maxsplit=1)
        start_tokens = parts[0].strip().split()
        day = int(re.sub(r'\D', '', start_tokens[0]))
        month = None
        for t in start_tokens[1:]:
            if t[:3] in MONTH_MAP:
                month = MONTH_MAP[t[:3]]; break
        if not month and len(parts) > 1:
            for t in parts[1].strip().split():
                if t[:3] in MONTH_MAP:
                    month = MONTH_MAP[t[:3]]; break
        if not month:
            return pd.NaT
        return pd.Timestamp(f'{yr}-{month}-{day:02d}')
    except Exception:
        return pd.NaT


def sort_df_by_period(df, tanggal_col='tanggal', tahun_col='tahun',
                      ascending=True):
    if df.empty: return df
    df = df.copy()
    df['_sort_date'] = df.apply(
        lambda r: period_to_date(r[tanggal_col], r[tahun_col]), axis=1)
    df = df.sort_values('_sort_date', ascending=ascending)
    return df.drop(columns=['_sort_date']).reset_index(drop=True)


def get_sorted_periods(table: str, ascending: bool = False) -> list:
    from utils.db import get_conn
    conn = get_conn()
    try:
        df = pd.read_sql(f"SELECT DISTINCT tanggal, tahun FROM {table}", conn)
    except Exception:
        return []
    finally:
        conn.close()
    if df.empty: return []
    df['_date'] = df.apply(lambda r: period_to_date(r['tanggal'], r['tahun']), axis=1)
    df = df.sort_values('_date', ascending=ascending)
    return [f"{r['tanggal']} {int(r['tahun'])}" for _, r in df.iterrows()]


def get_latest_two_periods(table: str) -> tuple:
    periods = get_sorted_periods(table, ascending=False)
    latest = periods[0] if len(periods) >= 1 else None
    prev   = periods[1] if len(periods) >= 2 else None
    return latest, prev
