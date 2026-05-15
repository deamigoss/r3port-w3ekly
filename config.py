from pathlib import Path

# ── Project root ───────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent

# ── Data paths ─────────────────────────────────────────────────────────────
DATA_DIR      = BASE_DIR / "data"
DB_PATH       = DATA_DIR / "db" / "xstream.db"
UPLOADS_DIR   = DATA_DIR / "uploads"
TEMPLATE_PATH = DATA_DIR / "templates" / "template_weekly.xlsx"

# ── Assets ─────────────────────────────────────────────────────────────────
ASSETS_DIR    = BASE_DIR / "assets"
LOGO_PATH     = ASSETS_DIR / "logo_transvision.png"

# ── Brand colours (Transvision palette) ───────────────────────────────────
COLORS = {
    "navy":        "#1a2744",
    "navy_light":  "#243154",
    "blue":        "#2563eb",
    "blue_light":  "#3b82f6",
    "blue_pale":   "#dbeafe",
    "pink":        "#e040b0",        # gradient start (logo V)
    "grad_start":  "#c026d3",        # magenta
    "grad_end":    "#2563eb",        # blue
    "success":     "#16a34a",
    "danger":      "#dc2626",
    "warn":        "#d97706",
    "white":       "#ffffff",
    "gray_50":     "#f8fafc",
    "gray_100":    "#f1f5f9",
    "gray_200":    "#e2e8f0",
    "gray_400":    "#94a3b8",
    "gray_600":    "#475569",
    "text":        "#0f172a",
    "sidebar_w":   "240px",
}

# ── App settings ───────────────────────────────────────────────────────────
APP_TITLE   = "Xstream · Weekly Dashboard"
DEBUG       = True
PORT        = 8050

# ── Required Excel sheet names ─────────────────────────────────────────────
REQUIRED_SHEETS = ["By Genre", "By Channel", "By Inhouse", "TVN Impact"]

# ── Top-N display limits ───────────────────────────────────────────────────
TOP_N_CHANNELS  = 15
BOTTOM_N_CHANNELS = 10
TOP_N_INHOUSE   = 10
