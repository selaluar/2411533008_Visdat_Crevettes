"""Data, filter, design token, dan komponen UI bersama untuk dashboard Crevettes."""
import base64
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CLEAN, ASSETS = ROOT / "data" / "clean", ROOT / "assets"

# ------------------------------------------------------------------ design tokens
BRAND = {
    "primary": "#0B3C5D", "accent": "#E8603C", "accent_dark": "#C2410C", "sand": "#F7F1E8", "sky": "#5FA8C8",
    "success": "#2F855A", "warning": "#B7791F", "danger": "#C53030", "neutral": "#4A5568",
    "ink": "#1F2933", "muted": "#6B7280", "line": "#E5E7EB", "bg": "#F6F7F9",
}
BRANCH_COLORS = {"Padang": "#2A9D8F", "Pariaman": "#E07A5F", "Bukittinggi": "#4A77A8"}
STATION_COLORS = {"grill": BRAND["accent"], "wok": BRAND["primary"], "fryer": BRAND["sky"], "bar": "#9AA5B1", "cold": "#CBD2D9"}
LATE_MIN, DINE_MIN = 20, 60
PERIODS = {"7 Hari": 7, "30 Hari": 30, "1 Tahun": 365, "Selama ini": None}
TARGETS = dict(rev_day=53.5e6, orders_day=181, prep=15, late=20, occ=25, margin=50, waste=4, rating=4.0)

ICONS = {  # ikon garis (gaya Lucide, MIT)
    "wallet": '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    "receipt": '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8"/><path d="M12 17.5v-11"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "table": '<path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>',
    "trend": '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/>',
    "trash": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "check": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
}


def icon(name, color, size=18):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    b64 = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" width="{size}" height="{size}" alt="" style="display:block">'



# ------------------------------------------------------------------ format angka Indonesia
def num(x, d=1):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rp_short(x):
    return f"Rp{num(x / 1e9, 2)} M" if abs(x) >= 1e9 else f"Rp{num(x / 1e6, 1)} jt"


def rp(x):
    if abs(x) >= 1e9:
        return f"Rp{num(x / 1e9, 2)} miliar"
    return f"Rp{num(x / 1e6, 1)} jt"


# ------------------------------------------------------------------ CSS
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.kpi, .banner, .bcard, table.t, .card-h, .card-sub, .ptitle, .psub, .prange, .chip {{ font-family: Inter, system-ui, sans-serif; }}
.stApp {{ background: {BRAND['bg']}; }}
.block-container {{ padding-top: 4.5rem; padding-bottom: 3rem; max-width: 1400px; }}
header[data-testid="stHeader"] {{ background: #fff; border-bottom: 1px solid {BRAND['line']}; }}
h1, h2, h3, h4 {{ font-family: Inter, sans-serif; color: {BRAND['ink']}; letter-spacing: -0.01em; }}

/* kartu (container border) */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #fff; border-radius: 14px !important;
    border: 1px solid {BRAND['line']} !important; box-shadow: 0 1px 2px rgba(16,24,40,.04); }}
.card-h {{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; margin:2px 0 2px; }}
.card-h b {{ font-size: 15px; color:{BRAND['ink']}; }}
.card-h span {{ font-size: 12px; color:{BRAND['muted']}; white-space:nowrap; }}
.card-sub {{ font-size: 12.5px; color:{BRAND['muted']}; margin:0 0 4px; }}

/* kepala halaman */
.phead {{ display:flex; justify-content:space-between; align-items:flex-end; gap:8px 24px; flex-wrap:wrap; margin-bottom:2px; }}
.ptitle {{ font-size: 24px; font-weight: 700; color:{BRAND['ink']}; margin:0; line-height:1.2; }}
.psub {{ font-size: 13px; color:{BRAND['muted']}; margin:2px 0 0; }}
.prange {{ font-size: 12.5px; color:{BRAND['muted']}; text-align:right; line-height:1.6; }}
.prange b {{ color:{BRAND['ink']}; font-weight:600; }}
.chip {{ display:inline-block; background:#FDEFE9; color:{BRAND['accent_dark']}; font-weight:600; font-size:12px; padding:1px 10px; border-radius:999px; margin-right:4px; }}
@media (max-width: 900px) {{ .prange {{ text-align:left; }} }}

/* sidebar biru laut berisi filter */
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,{BRAND['primary']} 0%,#082C45 100%); border-right:0; }}
[data-testid="stSidebarUserContent"] {{ padding-top:0; }}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span {{ color:#E6EEF4; }}
[data-testid="stSidebarCollapseButton"] *, [data-testid="stSidebarHeader"] * {{ color:#E6EEF4 !important; }}
.sb-h {{ font-size:12px; font-weight:600; letter-spacing:.04em; text-transform:uppercase; color:#9FC0D6; margin:12px 0 2px; font-family:Inter,sans-serif; }}
.sb-foot {{ font-size:11.5px; color:#8FAFC4; margin-top:18px; line-height:1.5; font-family:Inter,sans-serif; }}
[data-testid="stSidebar"] [data-baseweb="select"] > div {{ background:rgba(255,255,255,.08); border-color:rgba(255,255,255,.2); }}
[data-testid="stSidebar"] [data-baseweb="select"] svg {{ fill:#E6EEF4; color:#E6EEF4; }}
[data-testid="stSidebar"] [data-baseweb="tag"] {{ background:{BRAND['accent_dark']} !important; }}
[data-testid="stSidebar"] [data-baseweb="tag"] * {{ color:#fff !important; }}
[data-testid="stSidebar"] [data-testid="stDateInput"] *:not(label):not(label *) {{ color:{BRAND['ink']} !important; }}
[data-testid="stSidebar"] button[kind="secondary"] {{ background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.22); color:#E6EEF4; }}
[data-testid="stSidebar"] button[kind="secondary"]:hover {{ background:rgba(255,255,255,.16); border-color:#F08A68; color:#fff; }}

[data-testid="stSidebar"] [data-testid="stCheckbox"] label > div:not([data-testid]) {{ background:rgba(255,255,255,.28) !important; }}
[data-testid="stSidebar"] [data-testid="stCheckbox"] label:has(input:checked) > div:not([data-testid]) {{ background:{BRAND['accent']} !important; }}

/* tombol buka/tutup sidebar: besar, jelas, di tengah */
[data-testid="stSidebarHeader"] {{ justify-content:center !important; padding:14px 0 2px !important; height:auto !important; }}
[data-testid="stLogoSpacer"] {{ display:none !important; }}
[data-testid="stSidebarCollapseButton"] {{ display:block !important; visibility:visible !important; opacity:1 !important; margin:0 auto; }}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"] {{ width:46px !important; height:46px !important;
    border-radius:14px !important; display:inline-flex !important; align-items:center; justify-content:center; cursor:pointer;
    transition:background .15s, transform .15s; }}
[data-testid="stSidebarCollapseButton"] button {{ background:rgba(255,255,255,.10) !important; border:1px solid rgba(255,255,255,.22) !important; }}
[data-testid="stSidebarCollapseButton"] button:hover {{ background:{BRAND['accent']} !important; border-color:{BRAND['accent']} !important; transform:scale(1.05); }}
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"], [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{
    font-size:28px !important; color:#fff !important; }}
[data-testid="stExpandSidebarButton"] {{ background:{BRAND['primary']} !important; box-shadow:0 4px 12px rgba(11,60,93,.3); margin-left:8px; }}
[data-testid="stExpandSidebarButton"]:hover {{ background:{BRAND['accent']} !important; transform:scale(1.05); }}
[data-testid="stSidebarCollapseButton"] button:focus-visible, [data-testid="stExpandSidebarButton"]:focus-visible {{ outline:3px solid #FFD8C8 !important; outline-offset:2px; }}

/* pilihan cabang: kartu dengan lencana ikon */
[role="radiogroup"][aria-label="Cabang"] {{ display:flex !important; flex-direction:column; gap:6px; width:100% !important; max-width:none !important; }}
[role="radiogroup"][aria-label="Cabang"] button {{ width:100%; min-height:52px; justify-content:space-between !important; padding:8px 12px 8px 8px !important;
    background:rgba(255,255,255,.05) !important; border:1px solid rgba(255,255,255,.12) !important; border-radius:12px !important;
    color:#E6EEF4 !important; text-align:left; transition:background .15s, border-color .15s; }}
[role="radiogroup"][aria-label="Cabang"] button > div {{ justify-content:flex-start !important; gap:10px; }}
[role="radiogroup"][aria-label="Cabang"] button p {{ font-size:14px !important; font-weight:500; color:inherit !important; }}
[role="radiogroup"][aria-label="Cabang"] button span:has(> [data-testid="stIconMaterial"]) {{ width:34px; height:34px; border-radius:10px;
    display:inline-flex !important; align-items:center; justify-content:center; flex:none; box-shadow:0 2px 6px rgba(0,0,0,.2); }}
[role="radiogroup"][aria-label="Cabang"] button [data-testid="stIconMaterial"] {{ font-size:19px !important; color:#fff !important; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) {{ width:100% !important; }}
[data-testid="stSidebar"] [data-testid="stButtonGroup"] {{ width:100% !important; }}
[data-testid="stSidebar"] [data-testid="stButtonGroup"] > div {{ width:100% !important; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(1) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#F08A68,{BRAND['accent_dark']}); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(2) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#3BB5A6,#2A9D8F); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(3) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#F0A089,#E07A5F); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(4) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#6E97C4,#4A77A8); }}
[role="radiogroup"][aria-label="Cabang"] button::after {{ font-size:11.5px; color:#9FC0D6; white-space:nowrap; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(1)::after {{ content:"3 lokasi"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(2)::after {{ content:"Pantai Purus"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(3)::after {{ content:"Gandoriah"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(4)::after {{ content:"Jam Gadang"; }}
[role="radiogroup"][aria-label="Cabang"] button:hover {{ background:rgba(255,255,255,.10) !important; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"] {{ background:rgba(255,255,255,.14) !important; border-color:#F08A68 !important;
    box-shadow:inset 3px 0 0 #F08A68, 0 4px 12px rgba(0,0,0,.18); color:#fff !important; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"] p {{ font-weight:600; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"]::after {{ color:#FFD8C8; }}
[role="radiogroup"][aria-label="Cabang"] button:focus-visible {{ outline:2px solid #FFD8C8 !important; outline-offset:1px; }}

/* pilihan periode: kisi 2x2, yang aktif coral */
[role="radiogroup"][aria-label="Periode"] {{ display:grid !important; grid-template-columns:1fr 1fr; gap:6px; width:100% !important; max-width:none !important; }}
[role="radiogroup"][aria-label="Periode"] button {{ background:rgba(255,255,255,.07) !important; border:1px solid rgba(255,255,255,.14) !important;
    border-radius:10px !important; color:#D6E4EE !important; min-height:42px; width:100%; font-weight:500; padding:0 6px !important; }}
[role="radiogroup"][aria-label="Periode"] button p {{ font-size:13.5px !important; white-space:nowrap; }}
[role="radiogroup"][aria-label="Periode"] button * {{ color:inherit !important; }}
[role="radiogroup"][aria-label="Periode"] button:hover {{ background:rgba(255,255,255,.14) !important; color:#fff !important; }}
[role="radiogroup"][aria-label="Periode"] button[data-selected="true"] {{ background:linear-gradient(135deg,{BRAND['accent']},{BRAND['accent_dark']}) !important;
    border-color:transparent !important; color:#fff !important; font-weight:600; box-shadow:0 4px 12px rgba(232,96,60,.35); }}
[role="radiogroup"][aria-label="Periode"] button:focus-visible {{ outline:2px solid #FFD8C8 !important; outline-offset:1px; }}

/* KPI */
.kpi {{ background:#fff; border:1px solid {BRAND['line']}; border-radius:14px; padding:14px 16px 12px;
        box-shadow: 0 1px 2px rgba(16,24,40,.04); height:100%; }}
.kpi-top {{ display:flex; justify-content:space-between; align-items:flex-start; gap:8px; }}
.kpi .lbl {{ font-size:12.5px; color:{BRAND['muted']}; font-weight:500; }}
.kpi .val {{ font-size:26px; font-weight:700; color:{BRAND['ink']}; line-height:1.15; margin-top:6px; white-space:nowrap; }}
.kpi .ico {{ width:36px; height:36px; border-radius:10px; display:grid; place-items:center; flex:none; }}
.kpi .foot {{ display:flex; justify-content:space-between; align-items:center; gap:6px; margin-top:8px; flex-wrap:wrap; }}
.pill {{ font-size:11.5px; font-weight:600; padding:2px 8px; border-radius:999px; white-space:nowrap; }}
.pill.up {{ background:#DCFCE7; color:#16A34A; }} .pill.down {{ background:#FEE2E2; color:#DC2626; }}
.pill.flat {{ background:#F1F3F5; color:{BRAND['neutral']}; }}
.tgt {{ font-size:11.5px; white-space:nowrap; color:#64748B; }} .tgt i {{ font-style:normal; font-weight:700; margin-right:2px; }}
.tgt.ok i {{ color:#16A34A; }} .tgt.bad i {{ color:#DC2626; }}

/* banner peringatan */
.banner {{ display:flex; gap:10px; align-items:flex-start; border-radius:10px; padding:10px 14px; margin-bottom:8px;
           font-size:13.5px; line-height:1.45; border:1px solid; }}
.banner img {{ flex:none; margin-top:1px; }}
.banner.danger {{ background:#FEF2F2; border-color:#FECACA; border-left:4px solid #DC2626; color:#7F1D1D; }}
.banner.warning {{ background:#FFFBEB; border-color:#FDE68A; border-left:4px solid #D97706; color:#78350F; }}
.banner.danger b {{ color:#B91C1C; }} .banner.warning b {{ color:#B45309; }}
.banner.success {{ background:#ECFDF3; border-color:#C6EFD6; border-left:4px solid #16A34A; color:#14532D; }}
.banner b {{ font-weight:600; }}
.banner a {{ color:inherit; font-weight:600; margin-left:4px; white-space:nowrap; }}

/* kartu cabang & tabel */
.bcard {{ border:1px solid {BRAND['line']}; border-left:4px solid var(--c); border-radius:12px; padding:12px 14px; background:#fff; height:100%; }}
.bcard .nm {{ font-weight:600; font-size:14.5px; color:{BRAND['ink']}; }} .bcard .ct {{ font-size:12px; color:{BRAND['muted']}; margin-bottom:8px; }}
.bcard .rw {{ display:flex; justify-content:space-between; font-size:12.5px; color:{BRAND['neutral']}; padding:2px 0; }}
.bcard .rw b {{ color:{BRAND['ink']}; white-space:nowrap; }}
table.t {{ width:100%; border-collapse:collapse; font-size:13px; }}
table.t th {{ text-align:left; color:{BRAND['muted']}; font-weight:500; padding:8px 10px; border-bottom:1px solid {BRAND['line']}; }}
table.t td {{ padding:9px 10px; border-bottom:1px solid #F1F3F5; color:{BRAND['ink']}; }}
table.t td.n, table.t th.n {{ text-align:right; font-variant-numeric: tabular-nums; }}
.st-pill {{ font-size:11.5px; font-weight:600; padding:2px 8px; border-radius:999px; }}
.st-pill.ok {{ background:#E7F5EC; color:{BRAND['success']}; }} .st-pill.late {{ background:#FDECEC; color:{BRAND['danger']}; }}
.st-pill.cx {{ background:#F1F3F5; color:{BRAND['neutral']}; }}

/* navigasi atas */
[data-testid="stTopNavLink"] {{ padding:9px 14px !important; border-radius:10px !important; }}
[data-testid="stTopNavLink"] p, [data-testid="stTopNavLink"] span {{ font-size:15.5px !important; font-weight:500; }}
[data-testid="stTopNavLink"] [data-testid="stIconMaterial"] {{ font-size:22px !important; }}
[data-testid="stTopNavLink"][aria-current="page"] {{ background:#FDEFE9 !important; }}
[data-testid="stTopNavLink"][aria-current="page"] * {{ color:{BRAND['accent_dark']} !important; font-weight:600; }}
header[data-testid="stHeader"] {{ height:64px; }}
nav[data-testid="stTopNav"] {{ justify-content:flex-end !important; }}

@media (max-width: 640px) {{ .kpi .val {{ font-size:22px; }} .ptitle {{ font-size:22px; }} }}
</style>
"""


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner="Memuat data Crevettes…")
def load_data():
    if not (CLEAN / "orders.csv").exists():
        subprocess.run([sys.executable, str(ROOT / "src" / "generate_data.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "src" / "clean.py")], check=True)
    br = pd.read_csv(CLEAN / "branches.csv")
    menu = pd.read_csv(CLEAN / "menu.csv")
    menu["margin"] = (menu.price - menu.food_cost) / menu.price
    o = pd.read_csv(CLEAN / "orders.csv", parse_dates=["order_datetime"]).merge(br[["branch_id", "city"]], on="branch_id")
    o["date"] = o.order_datetime.dt.normalize()
    o["hour"] = o.order_datetime.dt.hour
    o["dow"] = o.order_datetime.dt.dayofweek
    o["is_late"] = o.prep_time_min > LATE_MIN
    o["peak"] = o.hour.isin([12, 13, 18, 19, 20])
    it = pd.read_csv(CLEAN / "order_items.csv").merge(
        menu[["menu_id", "menu_name", "category", "station", "food_cost", "margin"]], on="menu_id")
    it["revenue"] = it.qty * it.unit_price
    it["cogs"] = it.qty * it.food_cost
    rank = {"grill": 5, "wok": 4, "fryer": 3, "bar": 2, "cold": 1}
    o["station"] = o.order_id.map(it.assign(r=it.station.map(rank)).sort_values("r").groupby("order_id").station.last())
    agg = it.groupby("order_id").agg(n_items=("qty", "sum"), revenue=("revenue", "sum"), cogs=("cogs", "sum"))
    o = o.join(agg, on="order_id")
    inv = pd.read_csv(CLEAN / "inventory_daily.csv", parse_dates=["date"]).merge(br[["branch_id", "city"]], on="branch_id")
    inv["waste_val"] = inv.wasted * inv.unit_cost
    inv["use_val"] = (inv.used + inv.wasted) * inv.unit_cost
    fb = pd.read_csv(CLEAN / "feedback.csv", parse_dates=["feedback_date"]).merge(
        o[["order_id", "city", "is_late", "order_type"]], on="order_id")
    tables = pd.read_csv(CLEAN / "tables.csv")
    return br, menu, o, it, inv, fb, tables


@dataclass
class Ctx:
    br: pd.DataFrame
    menu: pd.DataFrame
    O: pd.DataFrame        # semua pesanan dalam filter (termasuk batal)
    OC: pd.DataFrame       # pesanan selesai
    IC: pd.DataFrame       # item dari pesanan selesai, kategori terpilih
    INV: pd.DataFrame
    FB: pd.DataFrame
    BR: pd.DataFrame
    tables: pd.DataFrame
    d0: pd.Timestamp
    d1: pd.Timestamp
    n_days: int
    period: str
    cities: list
    cats: list
    K: dict
    Kprev: dict | None
    gran: str              # D / W / M


def slice_ctx(data, d0, d1, cities, cats):
    br, menu, o, it, inv, fb, tables = data
    O = o[(o.date >= d0) & (o.date <= d1) & o.city.isin(cities)]
    if len(cats) < menu.category.nunique():
        keep = it.loc[it.category.isin(cats), "order_id"].unique()
        O = O[O.order_id.isin(keep)]
        IC = it[it.order_id.isin(O.order_id[O.status == "Completed"]) & it.category.isin(cats)]
    else:
        IC = None   # dihitung malas bila perlu
    OC = O[O.status == "Completed"]
    INV = inv[(inv.date >= d0) & (inv.date <= d1) & inv.city.isin(cities)]
    FB = fb[(fb.feedback_date >= d0) & (fb.feedback_date <= d1) & fb.city.isin(cities)]
    if IC is None:
        IC = it[it.order_id.isin(OC.order_id)]
    return O, OC, IC, INV, FB


def kpis(OC, IC, INV, FB, BR, n_days):
    rev = IC.revenue.sum()
    seat_hours = (BR.n_tables * (BR.close_hour - BR.open_hour)).sum() * n_days
    return {
        "rev": rev, "orders": len(OC),
        "prep": OC.prep_time_min.mean() if len(OC) else np.nan,
        "late": OC.is_late.mean() * 100 if len(OC) else np.nan,
        "occ": (OC.order_type == "Dine-in").sum() * DINE_MIN / 60 / seat_hours * 100 if seat_hours else np.nan,
        "margin": (rev - IC.cogs.sum()) / rev * 100 if rev else np.nan,
        "waste": INV.waste_val.sum() / INV.use_val.sum() * 100 if INV.use_val.sum() else np.nan,
        "rating": FB.rating.mean() if len(FB) else np.nan,
    }


def build_ctx(data, period, cities, cats, custom=None):
    br, menu, o, it, inv, fb, tables = data
    dmin, dmax = o.date.min(), o.date.max()
    if custom:
        d0, d1 = pd.Timestamp(custom[0]), pd.Timestamp(custom[1])
    elif PERIODS[period]:
        d1 = dmax
        d0 = max(dmax - pd.Timedelta(days=PERIODS[period] - 1), dmin)
    else:
        d0, d1 = dmin, dmax
    n_days = (d1 - d0).days + 1
    BR = br[br.city.isin(cities)]
    O, OC, IC, INV, FB = slice_ctx(data, d0, d1, cities, cats)
    K = kpis(OC, IC, INV, FB, BR, n_days)
    Kprev = None
    p0, p1 = d0 - pd.Timedelta(days=n_days), d0 - pd.Timedelta(days=1)
    if p0 >= dmin:
        _, pOC, pIC, pINV, pFB = slice_ctx(data, p0, p1, cities, cats)
        Kprev = kpis(pOC, pIC, pINV, pFB, BR, n_days)
    gran = "D" if n_days <= 62 else ("W" if n_days <= 400 else "M")
    return Ctx(br, menu, O, OC, IC, INV, FB, BR, tables, d0, d1, n_days, period, cities, cats, K, Kprev, gran)


# ------------------------------------------------------------------ insight otomatis (aturan bisnis Bab I.7)
def insights(c: Ctx):
    out = []
    low = c.menu[(c.menu.margin < .25) & c.menu.category.isin(c.cats)].sort_values("margin")
    if len(low):
        out.append(("warning", "Low Margin Alert",
                    f"{len(low)} menu bermargin di bawah 25%: " + ", ".join(f"{r.menu_name} ({r.margin*100:.0f}%)" for r in low.itertuples()) + ".",
                    "menu", "Tinjau menu"))
    sl = c.OC.groupby("station").is_late.mean().mul(100)
    for s, v in sl[sl > 25].sort_values(ascending=False).items():
        out.append(("danger", "Kitchen Delay Alert", f"Station {s} terlambat {num(v, 0)}% dari pesanannya (batas 25%).",
                    "orders", "Lihat dapur"))
    if len(c.INV):
        last = c.INV[c.INV.date == c.INV.date.max()]
        crit = last[last.closing_stock < last.reorder_level]
        if len(crit):
            out.append(("warning", "Low Stock Alert",
                        f"{len(crit)} bahan di bawah reorder level per {c.INV.date.max():%d %b %Y}: "
                        + ", ".join(f"{r.item_name} ({r.city})" for r in crit.head(5).itertuples()) + ".",
                        "inventory", "Buat pesanan"))
        w = c.INV.groupby("city")[["waste_val", "use_val"]].sum()
        w["p"] = w.waste_val / w.use_val * 100
        for city, r in w[w.p > 7].iterrows():
            out.append(("warning", "High Waste Alert", f"Limbah bahan cabang {city} {num(r.p)}% dari nilai bahan (batas 7%).",
                        "inventory", "Lihat limbah"))
    l7 = c.FB[c.FB.feedback_date > c.d1 - pd.Timedelta(days=7)]
    if len(l7) and l7.rating.mean() < 3.5:
        out.append(("danger", "Rating Drop Alert", f"Rata-rata rating 7 hari terakhir {num(l7.rating.mean(), 2)} (batas 3,5).",
                    "customers", "Baca ulasan"))
    return sorted(out, key=lambda x: {"danger": 0, "warning": 1, "success": 2}[x[0]])


def banners(items, only=None, limit=None):
    sel = [x for x in items if not only or x[1] in only][:limit]
    if not sel and only:
        sel = [("success", "Aman", "Tidak ada aturan bisnis yang terlanggar pada filter ini.", None, None)]
    color = {"danger": "#DC2626", "warning": "#D97706", "success": "#16A34A"}
    ico = {"danger": "alert", "warning": "alert", "success": "check"}
    html = ""
    for lvl, title, text, link, cta in sel:
        a = f'<a href="/{link}" target="_self">{cta} →</a>' if link else ""
        html += f'<div class="banner {lvl}">{icon(ico[lvl], color[lvl])}<div><b>{title}.</b> {text}{a}</div></div>'
    st.html(html)


# ------------------------------------------------------------------ komponen UI
def delta_pill(cur, prev, good_up=True, unit="%"):
    if prev is None or prev != prev or cur != cur or prev == 0:
        return '<span class="pill flat">— vs periode lalu</span>'
    if unit == "pt":
        d = cur - prev
        txt = f"{'▲' if d >= 0 else '▼'} {num(abs(d))} poin"
    else:
        d = (cur - prev) / abs(prev) * 100
        txt = f"{'▲' if d >= 0 else '▼'} {num(abs(d))}%"
    if abs(d) < 0.05:
        cls = "flat"
    else:
        cls = "up" if (d > 0) == good_up else "down"
    return f'<span class="pill {cls}" title="dibanding periode sebelumnya">{txt}</span>'


def kpi_card(label, value, ic, tint, ic_color, pill, target_txt, ok):
    return (f'<div class="kpi"><div class="kpi-top"><div><div class="lbl">{label}</div><div class="val">{value}</div></div>'
            f'<div class="ico" style="background:{tint}">{icon(ic, ic_color)}</div></div>'
            f'<div class="foot">{pill}<span class="tgt {"ok" if ok else "bad"}"><i>{"✓" if ok else "✗"}</i> target {target_txt}</span></div></div>')


def card_header(title, note="", sub=""):
    st.html(f'<div class="card-h"><b>{title}</b><span>{note}</span></div>' + (f'<p class="card-sub">{sub}</p>' if sub else ""))


PLOT_CFG = {"displayModeBar": False, "responsive": True}


def style(fig, h=330, legend=True):
    fig.update_layout(height=h, margin=dict(l=4, r=8, t=28 if legend else 8, b=4), paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(family="Inter, Arial", color=BRAND["ink"], size=12), title=None,
                      showlegend=legend, hoverlabel=dict(font_family="Inter", bgcolor="white"),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, xanchor="left", title_text="", font=dict(size=12)))
    fig.update_xaxes(showgrid=False, linecolor=BRAND["line"], ticks="outside", tickcolor=BRAND["line"], title_font=dict(size=12, color=BRAND["muted"]))
    fig.update_yaxes(gridcolor="#F1F3F5", zeroline=False, title_font=dict(size=12, color=BRAND["muted"]))
    return fig


def chart(fig):
    st.plotly_chart(fig, width="stretch", config=PLOT_CFG)
