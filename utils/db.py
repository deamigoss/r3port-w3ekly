"""utils/db.py — SQLite helper with proper date-based period sorting"""
import sqlite3
import pandas as pd
from config import DB_PATH


def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_conn()
    c = conn.cursor()
    tables = {
        "by_genre": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            genre TEXT, tanggal TEXT, tahun INTEGER, watch_hour REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "by_channel": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            genre TEXT, channel_name TEXT, tanggal TEXT, tahun INTEGER,
            rank INTEGER, watch_hour REAL, share_pct REAL,
            weekly_growth REAL, growth_cagr REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "by_channel_per_genre": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            genre TEXT, channel_name TEXT, tanggal TEXT, tahun INTEGER,
            rank INTEGER, share_pct REAL, watch_hour REAL, growth_cagr REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "by_inhouse": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            genre TEXT, channel_name TEXT, tanggal TEXT, tahun INTEGER,
            rank INTEGER, share_pct REAL, watch_hour REAL, view_count REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "tvn_impact": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT, tanggal TEXT, tahun INTEGER, watch_hour REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "primetime": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT, table_label TEXT, daypart TEXT,
            channel TEXT, share_pct REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
        "general_overview": """id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT, tahun INTEGER, view_count REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP""",
    }
    for tbl, schema in tables.items():
        c.execute(f"CREATE TABLE IF NOT EXISTS {tbl} ({schema})")
    conn.commit()
    conn.close()


def upsert_df(df: pd.DataFrame, table: str, tanggal: str, tahun: int):
    conn = get_conn()
    conn.execute(f"DELETE FROM {table} WHERE tanggal=? AND tahun=?",
                 (tanggal, tahun))
    df.to_sql(table, conn, if_exists="append", index=False)
    conn.commit()
    conn.close()


def load(table: str) -> pd.DataFrame:
    """Load table — sorted by real date via date_utils."""
    conn = get_conn()
    try:
        df = pd.read_sql(f"SELECT * FROM {table}", conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    if df.empty:
        return df
    # Sort by real date if tanggal+tahun columns exist
    if "tanggal" in df.columns and "tahun" in df.columns:
        from utils.date_utils import sort_df_by_period
        df = sort_df_by_period(df, ascending=True)
    return df


def get_periods(table: str = "by_genre") -> list:
    """Return period strings sorted newest-first by real date."""
    from utils.date_utils import get_sorted_periods
    return get_sorted_periods(table, ascending=False)


def get_latest_period(table: str = "by_genre"):
    """Return (tanggal, tahun) of the most recent period by real date."""
    from utils.date_utils import get_sorted_periods
    periods = get_sorted_periods(table, ascending=False)
    if not periods:
        return (None, None)
    p = periods[0].rsplit(" ", 1)
    return (p[0].strip(), int(p[1])) if len(p) == 2 else (None, None)


def load_primetime(platform=None, table_label=None) -> pd.DataFrame:
    conn = get_conn()
    try:
        q = "SELECT * FROM primetime"
        conds, params = [], []
        if platform:
            conds.append("platform=?"); params.append(platform)
        if table_label:
            conds.append("table_label LIKE ?"); params.append(f"%{table_label}%")
        if conds:
            q += " WHERE " + " AND ".join(conds)
        df = pd.read_sql(q, conn, params=params)
    except Exception:
        df = pd.DataFrame()
    conn.close()
    return df
