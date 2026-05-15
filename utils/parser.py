"""
utils/parser.py
- dataset_performance.xlsx: header=0, skiprows=[1] (row0=header, row1=notes)
- template_weekly.xlsx:     header=1, skiprows=[2] (row0=title, row1=header, row2=notes)
- Auto-detect format by checking if row 0 contains known column names
- Weekly Growth: read as-is from By Channel (already provided)
- Prime Time: Xstream only (filter out IPTV)
"""
import io, re
import pandas as pd
from utils.db import init_db, upsert_df


def _norm(col):
    return re.sub(r"[^a-z0-9]", "_", str(col).strip().lower())


def _find(df, *kws):
    for kw in kws:
        for c in df.columns:
            if kw in _norm(c):
                return c
    return None


def _to_num(series):
    return pd.to_numeric(series, errors="coerce")


def _detect_header_row(xls, sheet):
    """
    Detect:
    - dataset format  -> header di row 0
    - template format -> header di row 1
    """

    try:

        raw = xls.parse(sheet, header=None, nrows=3)

        row0 = [
            _norm(v)
            for v in raw.iloc[0]
            if str(v).strip() not in ["", "nan"]
        ]

        row1 = [
            _norm(v)
            for v in raw.iloc[1]
            if str(v).strip() not in ["", "nan"]
        ]

        expected_headers = {
            "genre",
            "tanggal",
            "tahun",
            "channel_name",
            "channel",
            "watch_hour",
            "watch",
            "rank",
        }

        # =========================
        # DATASET FORMAT
        # row0 benar-benar header
        # =========================

        row0_match = sum(
            1 for r in row0
            if r in expected_headers
        )

        # =========================
        # TEMPLATE FORMAT
        # row1 adalah header asli
        # =========================

        row1_match = sum(
            1 for r in row1
            if r in expected_headers
        )

        # kalau row1 lebih cocok -> template
        if row1_match >= row0_match:
            return 1, [2]

        return 0, [1]

    except Exception:
        return 1, [2]


def parse_and_store(file_bytes: bytes) -> dict:
    init_db()
    try:
        xls = pd.ExcelFile(io.BytesIO(file_bytes))
    except Exception as e:
        return {"success": False, "errors": [f"File tidak bisa dibaca: {e}"]}

    rows_saved, errors = {}, []
    tanggal_global, tahun_global = "Unknown", 2026

    def parse_sheet(sheet):
        hr, sr = _detect_header_row(xls, sheet)
        return xls.parse(sheet, header=hr, skiprows=sr)

    # ── By Genre ──────────────────────────────────────────────────────────
    if "By Genre" in xls.sheet_names:
        try:
            df = parse_sheet("By Genre")
            df = df.rename(columns={
                _find(df,"genre"):   "genre",
                _find(df,"tanggal"): "tanggal",
                _find(df,"tahun"):   "tahun",
                _find(df,"watch"):   "watch_hour",
            })
            df = df[[c for c in ["genre","tanggal","tahun","watch_hour"] if c in df.columns]]
            df["tahun"]      = _to_num(df["tahun"]).astype("Int64")
            df["watch_hour"] = _to_num(df["watch_hour"])
            df = df.dropna(subset=["genre","tanggal","tahun"])
            df = df[df["genre"].astype(str).str.lower() != "genre"]  # remove header rows
            df = df[~df["tanggal"].astype(str).str.lower().str.contains("contoh|tanggal", na=False)]
            tanggal_global = str(df["tanggal"].iloc[0])
            tahun_global   = int(df["tahun"].iloc[0])
            upsert_df(df, "by_genre", tanggal_global, tahun_global)
            rows_saved["By Genre"] = len(df)
        except Exception as e:
            errors.append(f"By Genre: {e}")

    # ── By Channel ────────────────────────────────────────────────────────
    if "By Channel" in xls.sheet_names:
        try:
            df = parse_sheet("By Channel")
            df = df.rename(columns={
                _find(df,"genre"):                      "genre",
                _find(df,"channel_name","channel name"):"channel_name",
                _find(df,"tanggal"):                    "tanggal",
                _find(df,"tahun"):                      "tahun",
                _find(df,"rank"):                       "rank",
                _find(df,"watch"):                      "watch_hour",
                _find(df,"share"):                      "share_pct",
                _find(df,"weekly"):                     "weekly_growth",
                _find(df,"cagr","growth_c"):            "growth_cagr",
            })
            keep = [c for c in ["genre","channel_name","tanggal","tahun","rank",
                                 "watch_hour","share_pct","weekly_growth","growth_cagr"]
                    if c in df.columns]
            df = df[keep]
            for nc in ["rank","watch_hour","share_pct","weekly_growth","growth_cagr"]:
                if nc in df.columns: df[nc] = _to_num(df[nc])
            df["tahun"] = _to_num(df["tahun"]).astype("Int64")
            df = df.dropna(subset=["channel_name","tanggal","tahun"])
            df = df[~df["channel_name"].astype(str).str.lower().str.contains("channel name|nama channel|contoh", na=False)]
            df = df[~df["tanggal"].astype(str).str.lower().str.contains("contoh|tanggal", na=False)]
            t, y = str(df["tanggal"].iloc[0]), int(df["tahun"].iloc[0])
            upsert_df(df, "by_channel", t, y)
            rows_saved["By Channel"] = len(df)
        except Exception as e:
            errors.append(f"By Channel: {e}")

    # ── By Channel Per Genre ──────────────────────────────────────────────
    if "By Channel Per Genre" in xls.sheet_names:
        try:
            df = parse_sheet("By Channel Per Genre")
            df = df.rename(columns={
                _find(df,"genre"):                      "genre",
                _find(df,"channel_name","channel name"):"channel_name",
                _find(df,"tanggal"):                    "tanggal",
                _find(df,"tahun"):                      "tahun",
                _find(df,"rank"):                       "rank",
                _find(df,"share","pct"):                "share_pct",
                _find(df,"watch"):                      "watch_hour",
                _find(df,"cagr"):                       "growth_cagr",
            })
            keep = [c for c in ["genre","channel_name","tanggal","tahun","rank",
                                 "share_pct","watch_hour","growth_cagr"] if c in df.columns]
            df = df[keep]
            for nc in ["rank","share_pct","watch_hour","growth_cagr"]:
                if nc in df.columns: df[nc] = _to_num(df[nc])
            df["tahun"] = _to_num(df["tahun"]).astype("Int64")
            if "tanggal" not in df.columns or df["tanggal"].isna().all():
                df["tanggal"] = tanggal_global
                df["tahun"]   = tahun_global
            df = df.dropna(subset=["channel_name"])
            df = df[~df["channel_name"].astype(str).str.lower().str.contains("channel name|nama channel|contoh", na=False)]
            t, y = str(df["tanggal"].iloc[0]), int(df["tahun"].iloc[0])
            upsert_df(df, "by_channel_per_genre", t, y)
            rows_saved["By Channel Per Genre"] = len(df)
        except Exception as e:
            errors.append(f"By Channel Per Genre: {e}")

    # ── By Inhouse ────────────────────────────────────────────────────────
    if "By Inhouse" in xls.sheet_names:
        try:
            df = parse_sheet("By Inhouse")
            df = df.rename(columns={
                _find(df,"genre"):                      "genre",
                _find(df,"channel_name","channel name"):"channel_name",
                _find(df,"tanggal"):                    "tanggal",
                _find(df,"tahun"):                      "tahun",
                _find(df,"rank"):                       "rank",
                _find(df,"share","pct"):                "share_pct",
                _find(df,"watch"):                      "watch_hour",
                _find(df,"view"):                       "view_count",
            })
            keep = [c for c in ["genre","channel_name","tanggal","tahun","rank",
                                 "share_pct","watch_hour","view_count"] if c in df.columns]
            df = df[keep]
            for nc in ["rank","share_pct","watch_hour","view_count"]:
                if nc in df.columns: df[nc] = _to_num(df[nc])
            df["tahun"] = _to_num(df["tahun"]).astype("Int64")
            df = df.dropna(subset=["channel_name","tanggal","tahun"])
            df = df[~df["channel_name"].astype(str).str.lower().str.contains("channel name|nama|contoh", na=False)]
            t, y = str(df["tanggal"].iloc[0]), int(df["tahun"].iloc[0])
            upsert_df(df, "by_inhouse", t, y)
            rows_saved["By Inhouse"] = len(df)
        except Exception as e:
            errors.append(f"By Inhouse: {e}")

    # ── TVN Impact ────────────────────────────────────────────────────────
    if "TVN Impact" in xls.sheet_names:
        try:
            df = parse_sheet("TVN Impact")
            df = df.rename(columns={
                _find(df,"chanel","channel"): "channel",
                _find(df,"tanggal"):          "tanggal",
                _find(df,"tahun"):            "tahun",
                _find(df,"watch"):            "watch_hour",
            })
            keep = [c for c in ["channel","tanggal","tahun","watch_hour"] if c in df.columns]
            df = df[keep]
            df["tahun"]      = _to_num(df["tahun"]).astype("Int64")
            df["watch_hour"] = _to_num(df["watch_hour"])
            df = df.dropna(subset=["channel","tanggal","tahun"])
            df = df[~df["channel"].astype(str).str.lower().str.contains("chanel|channel|contoh|nama", na=False)]
            t, y = str(df["tanggal"].iloc[0]), int(df["tahun"].iloc[0])
            upsert_df(df, "tvn_impact", t, y)
            rows_saved["TVN Impact"] = len(df)
        except Exception as e:
            errors.append(f"TVN Impact: {e}")

    # ── Prime Time — Xstream only ─────────────────────────────────────────
    if "Prime Time (Ori)" in xls.sheet_names:
        try:
            _parse_primetime_xstream(xls, rows_saved, errors)
        except Exception as e:
            errors.append(f"Prime Time: {e}")

    # ── General Overview ──────────────────────────────────────────────────
    if "General Overview" in xls.sheet_names:
        try:
            df = xls.parse("General Overview", header=1, skiprows=[2])
            df = df.rename(columns={
                _find(df, "tanggal"): "tanggal",
                _find(df, "tahun"):   "tahun",
                _find(df, "view"):    "view_count",
            })
            df = df[[c for c in ["tanggal", "tahun", "view_count"] if c in df.columns]]
            df["tahun"]      = _to_num(df["tahun"]).astype("Int64")
            df["view_count"] = _to_num(df["view_count"])
            df = df.dropna(subset=["tanggal", "tahun", "view_count"])
            df = df[~df["tanggal"].astype(str).str.lower().str.contains("contoh|tanggal", na=False)]

            from utils.db import get_conn
            conn = get_conn()
            conn.execute("""CREATE TABLE IF NOT EXISTS general_overview (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tanggal TEXT, tahun INTEGER, view_count REAL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")

            # Upsert per baris — histori minggu lalu TIDAK terhapus
            for _, row in df.iterrows():
                conn.execute(
                    "DELETE FROM general_overview WHERE tanggal=? AND tahun=?",
                    (str(row["tanggal"]), int(row["tahun"]))
                )
                conn.execute(
                    "INSERT INTO general_overview (tanggal, tahun, view_count) VALUES (?,?,?)",
                    (str(row["tanggal"]), int(row["tahun"]), float(row["view_count"]))
                )
            conn.commit()
            conn.close()
            rows_saved["General Overview"] = len(df)
        except Exception as e:
            errors.append(f"General Overview: {e}")
        
    return {
        "success": len(rows_saved) > 0,
        "period":  f"{tanggal_global} {tahun_global}",
        "rows":    rows_saved,
        "errors":  errors,
    }


def _parse_primetime_xstream(xls, rows_saved, errors):
    """Parse Prime Time sheet — XSTREAM tables only."""
    from utils.db import get_conn
    raw = xls.parse("Prime Time (Ori)", header=None)

    DAYPARTS = ["02.00 - 05.59","06.00 - 09.59","10.00 - 13.59",
                "14.00 - 17.59","18.00 - 21.59","22.00 - 01.59"]
    records = []

    def extract_paired_xstream(hdr_row, table_label):
        """Extract only Xstream columns from paired tables (IPTV left, Xstream right)."""
        header   = raw.iloc[hdr_row]
        plat_row = raw.iloc[hdr_row+1] if hdr_row+1 < len(raw) else None
        dc_positions = [i for i in range(len(header))
                        if str(header.iloc[i]).strip() == "DAYPART"]
        for dc in dc_positions:
            ch_cols = []
            for i in range(dc+1, min(dc+25, len(header))):
                v = str(header.iloc[i]).strip()
                if v in ["nan","","DAYPART"]: break
                ch_cols.append((i, v))
            if not ch_cols: continue
            # Check platform — only process Xstream
            plat = "Unknown"
            if plat_row is not None:
                pv = str(plat_row.iloc[ch_cols[0][0]]).strip().lower()
                plat = "Xstream" if "xstream" in pv else "IPTV Indihome"
            if plat != "Xstream":
                continue  # skip IPTV tables
            for r in range(hdr_row+2, hdr_row+10):
                if r >= len(raw): break
                row = raw.iloc[r]
                dp = str(row.iloc[dc]).strip()
                if dp in ["nan","1","1.0",""] or "-" not in dp: continue
                for ci, cn in ch_cols:
                    v = row.iloc[ci]
                    try: share = float(v) if pd.notna(v) else 0.0
                    except: share = 0.0
                    records.append({
                        "platform":    "Xstream",
                        "table_label": table_label,
                        "daypart":     dp,
                        "channel":     cn,
                        "share_pct":   share,
                    })

    def extract_flat_xstream(label_row, hdr_row, table_label):
        """Extract flat table (TIME header format) — Xstream only."""
        label_cell = str(raw.iloc[label_row].dropna().tolist()[0]).strip().lower() \
                     if label_row < len(raw) else ""
        if "xstream" not in label_cell:
            return  # skip non-Xstream flat tables
        header = raw.iloc[hdr_row]
        start_col = None
        for i in range(len(header)):
            v = str(header.iloc[i]).strip().lower()
            if v in ["time","daypart"]:
                start_col = i; break
        if start_col is None: return
        ch_cols = [(i, str(header.iloc[i]).strip())
                   for i in range(start_col+1, len(header))
                   if str(header.iloc[i]).strip() not in ["nan","","None"]]
        for r in range(hdr_row+1, hdr_row+8):
            if r >= len(raw): break
            row = raw.iloc[r]
            dp = str(row.iloc[start_col]).strip()
            if dp in ["nan",""] or "-" not in dp: continue
            for ci, cn in ch_cols:
                v = row.iloc[ci]
                try: share = float(v) if pd.notna(v) else 0.0
                except: share = 0.0
                records.append({
                    "platform":    "Xstream",
                    "table_label": table_label,
                    "daypart":     dp,
                    "channel":     cn,
                    "share_pct":   share,
                })

    # Row 2: FTA paired (IPTV left col2, Xstream right col13)
    extract_paired_xstream(3, "FTA")
    # Row 13: Inhouse paired
    extract_paired_xstream(14, "Inhouse")
    # Row 25: label "IPTV" → skip, Row 34: label "Xstream" → extract
    extract_flat_xstream(25, 26, "Inhouse_Flat_IPTV")   # will be skipped (IPTV)
    extract_flat_xstream(34, 35, "Inhouse_Flat_Xstream") # Xstream extended

    if records:
        df_pt = pd.DataFrame(records)
        conn = get_conn()
        conn.execute("""CREATE TABLE IF NOT EXISTS primetime (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            platform TEXT, table_label TEXT, daypart TEXT,
            channel TEXT, share_pct REAL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("DELETE FROM primetime")
        df_pt.to_sql("primetime", conn, if_exists="append", index=False)
        conn.commit()
        conn.close()
        rows_saved["Prime Time"] = len(df_pt)
