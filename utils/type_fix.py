"""utils/type_fix.py - force numeric types after loading from SQLite"""
import pandas as pd

NUM_KEYWORDS = ["hour","count","rank","share","growth","cagr","tahun","pct","watch","view"]


def fix_types(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    for col in df.columns:
        cl = col.lower()
        if any(kw in cl for kw in NUM_KEYWORDS):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df
