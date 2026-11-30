"""Data, filter, design token, dan komponen UI bersama untuk dashboard Crevettes (tema gelap)."""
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

# ------------------------------------------------------------------ design tokens (gelap)
BRAND = {
    "primary": "#4C8DF6", "accent": "#E8603C", "accent_dark": "#C2410C", "sand": "#F7F1E8", "sky": "#38BDF8",
    "success": "#22C55E", "warning": "#F59E0B", "danger": "#EF4444", "neutral": "#94A3B8", "teal": "#2DD4BF",
    "ink": "#E6EEF8", "muted": "#94A3B8", "line": "rgba(148,163,184,.16)", "bg": "#06101F", "card": "#0E1C31", "navy": "#0B3C5D",
}
BRANCH_COLORS = {"Padang": "#2A9D8F", "Pariaman": "#E07A5F", "Bukittinggi": "#4A77A8"}
STATION_COLORS = {"grill": "#F97316", "wok": "#4C8DF6", "fryer": "#2DD4BF", "bar": "#A78BFA", "cold": "#64748B"}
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
    "box": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.07-2.14-.22-4.05 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.15.43-2.29 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "msg": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
}


def icon(name, color, size=18):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    b64 = base64.b64encode(svg.encode()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" width="{size}" height="{size}" alt="" style="display:block">'


# ------------------------------------------------------------------ format angka Indonesia
def num(x, d=1):
    if x != x:
        return "–"
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rp_short(x):
    return f"Rp{num(x / 1e9, 2)} M" if abs(x) >= 1e9 else f"Rp{num(x / 1e6, 1)} jt"


def rp(x):
    if abs(x) >= 1e9:
        return f"Rp{num(x / 1e9, 2)} miliar"
    return f"Rp{num(x / 1e6, 1)} jt"


# ------------------------------------------------------------------ CSS
CARD_BG = "linear-gradient(180deg, rgba(20,36,62,.92) 0%, rgba(12,25,45,.92) 100%)"
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
.kpi, .banner, .bcard, table.t, .card-h, .card-sub, .ptitle, .psub, .prange, .pl, .act, .tg, .sb-h, .sb-card {{ font-family: Inter, system-ui, sans-serif; }}
.stApp {{ background:
    radial-gradient(1100px 520px at 12% -8%, rgba(37,99,235,.20), transparent 60%),
    radial-gradient(900px 480px at 100% 0%, rgba(45,212,191,.10), transparent 60%),
    {BRAND['bg']}; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1440px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
h1, h2, h3, h4 {{ color:{BRAND['ink']}; letter-spacing:-0.01em; }}

/* kartu */
[data-testid="stVerticalBlockBorderWrapper"] {{ background:{CARD_BG}; border-radius:16px !important;
    border:1px solid rgba(110,150,210,.16) !important; box-shadow:0 10px 30px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.03); }}
.card-h {{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; margin:2px 0 2px; }}
.card-h b {{ font-size:16px; color:{BRAND['ink']}; font-weight:600; }}
.card-h span {{ font-size:11.5px; color:{BRAND['muted']}; white-space:nowrap; border:1px solid {BRAND['line']}; padding:2px 8px; border-radius:8px; }}
.card-sub {{ font-size:12.5px; color:{BRAND['muted']}; margin:0 0 4px; }}

/* kepala halaman */
.phead {{ display:flex; justify-content:space-between; align-items:flex-end; gap:8px 24px; flex-wrap:wrap; }}
.ptitle {{ font-size:26px; font-weight:700; color:#fff; margin:0; line-height:1.2; }}
.psub {{ font-size:13.5px; color:{BRAND['muted']}; margin:3px 0 0; }}
.prange {{ font-size:12px; color:{BRAND['muted']}; text-align:right; }}
[data-testid="stPopoverButton"] {{ background:rgba(15,30,55,.9) !important; border:1px solid rgba(110,150,210,.28) !important;
    color:{BRAND['ink']} !important; border-radius:12px !important; min-height:44px; font-weight:500; }}
[data-testid="stPopoverButton"]:hover {{ border-color:{BRAND['primary']} !important; }}

/* KPI */
.kpi {{ background:{CARD_BG}; border:1px solid rgba(110,150,210,.16); border-radius:16px; padding:16px 16px 14px;
        box-shadow:0 10px 30px rgba(0,0,0,.3); height:100%; display:flex; gap:14px; align-items:flex-start; }}
.kpi .ico {{ width:48px; height:48px; border-radius:50%; display:grid; place-items:center; flex:none;
             box-shadow:0 6px 18px var(--glow), inset 0 1px 0 rgba(255,255,255,.25); }}
.kpi .lbl {{ font-size:12.5px; color:{BRAND['muted']}; font-weight:500; }}
.kpi .val {{ font-size:25px; font-weight:700; color:#fff; line-height:1.15; margin-top:4px; white-space:nowrap; }}
.kpi .foot {{ margin-top:6px; font-size:12px; color:{BRAND['muted']}; line-height:1.5; }}
.kpi .tgt {{ font-size:11.5px; color:#7C8BA1; white-space:nowrap; }} .kpi .tgt i {{ font-style:normal; font-weight:700; margin-right:2px; }}
.kpi .tgt.ok i {{ color:#22C55E; }} .kpi .tgt.bad i {{ color:#EF4444; }}
.dl {{ font-weight:600; margin-right:4px; }} .dl.up {{ color:#22C55E; }} .dl.down {{ color:#EF4444; }} .dl.flat {{ color:{BRAND['muted']}; }}

/* banner peringatan */
.banner {{ display:flex; gap:10px; align-items:flex-start; border-radius:12px; padding:10px 14px; margin-bottom:8px;
           font-size:13.5px; line-height:1.45; border:1px solid; }}
.banner img {{ flex:none; margin-top:1px; }}
.banner.danger {{ background:rgba(220,38,38,.10); border-color:rgba(248,113,113,.25); border-left:4px solid #DC2626; color:#FECACA; }}
.banner.warning {{ background:rgba(217,119,6,.10); border-color:rgba(251,191,36,.22); border-left:4px solid #D97706; color:#FDE68A; }}
.banner.success {{ background:rgba(22,163,74,.10); border-color:rgba(74,222,128,.22); border-left:4px solid #16A34A; color:#BBF7D0; }}
.banner.danger b {{ color:#F87171; }} .banner.warning b {{ color:#FBBF24; }} .banner.success b {{ color:#4ADE80; }}
.banner a {{ color:inherit; font-weight:600; margin-left:4px; white-space:nowrap; }}

/* laba-rugi, aktivitas, target */
.pl {{ width:100%; border-collapse:collapse; font-size:14px; }}
.pl td {{ padding:11px 2px; color:#CBD5E1; border-bottom:1px solid rgba(148,163,184,.08); }}
.pl td.v {{ text-align:right; color:#fff; font-weight:600; font-variant-numeric:tabular-nums; white-space:nowrap; }}
.pl td.d {{ text-align:right; width:78px; white-space:nowrap; font-size:12.5px; }}
.pl tr.net td {{ border-bottom:0; padding-top:16px; font-size:16px; color:#fff; font-weight:700; }}
.pl tr.net td.v {{ color:#2DD4BF; font-size:21px; }}
.pl td:first-child {{ white-space:nowrap; }}
.act {{ display:flex; align-items:center; gap:12px; padding:9px 0; border-bottom:1px solid rgba(148,163,184,.08); }}
.act:last-child {{ border-bottom:0; }}
.act .ai {{ width:38px; height:38px; border-radius:10px; display:grid; place-items:center; flex:none; }}
.act .at {{ flex:1; min-width:0; }} .act .at b {{ display:block; font-size:13.5px; color:#fff; font-weight:600; }}
.act .at span {{ font-size:12px; color:{BRAND['muted']}; line-height:1.45; display:block; }}
.act .av {{ font-weight:700; font-size:14px; white-space:nowrap; }}
.tg {{ font-size:13px; }}
.tg .r {{ padding:7px 0; }}
.tg .top {{ display:flex; justify-content:space-between; gap:8px; margin-bottom:6px; }}
.tg .n {{ color:#E2E8F0; font-weight:500; }} .tg .v {{ color:{BRAND['muted']}; white-space:nowrap; font-size:12.5px; }}
.tg .bot {{ display:flex; align-items:center; gap:10px; }}
.tg .bar {{ flex:1; height:8px; background:rgba(148,163,184,.14); border-radius:99px; overflow:hidden; }}
.tg .bar i {{ display:block; height:100%; border-radius:99px; box-shadow:0 0 10px currentColor; }}
.tg .p {{ width:44px; text-align:right; color:#fff; font-weight:600; }}
.mini {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:10px; margin-top:4px; }}
.mini .m {{ border:1px solid rgba(110,150,210,.16); border-radius:12px; padding:10px 12px; display:flex; gap:10px; align-items:center; background:rgba(255,255,255,.02); }}
.mini .m.off {{ opacity:.45; }}
.mini .m .ai {{ width:36px; height:36px; border-radius:10px; display:grid; place-items:center; flex:none; }}
.mini .m b {{ display:block; color:#fff; font-size:13.5px; }} .mini .m span {{ display:block; color:{BRAND['muted']}; font-size:12px; }}
.mini .m .rv {{ color:#fff; font-weight:700; font-size:15px; }}
.big {{ font-size:28px; font-weight:800; color:#fff; }} .big small {{ font-size:14px; font-weight:500; color:{BRAND['muted']}; }}

/* kartu cabang & tabel */
.bcard {{ border:1px solid rgba(110,150,210,.16); border-top:3px solid var(--c); border-radius:12px; padding:12px 14px; background:rgba(255,255,255,.02); height:100%; }}
.bcard .nm {{ font-weight:600; font-size:14px; color:#fff; }} .bcard .ct {{ font-size:12px; color:{BRAND['muted']}; margin-bottom:8px; }}
.bcard .rw {{ display:flex; justify-content:space-between; font-size:12.5px; color:#AFC0D6; padding:2px 0; }}
.bcard .rw b {{ color:#fff; white-space:nowrap; }}
table.t {{ width:100%; border-collapse:collapse; font-size:13px; }}
table.t th {{ text-align:left; color:{BRAND['muted']}; font-weight:500; padding:9px 10px; border-bottom:1px solid rgba(148,163,184,.14); }}
table.t td {{ padding:10px; border-bottom:1px solid rgba(148,163,184,.07); color:#E2E8F0; }}
table.t td.n, table.t th.n {{ text-align:right; font-variant-numeric: tabular-nums; }}
.st-pill {{ font-size:11.5px; font-weight:600; padding:3px 9px; border-radius:8px; white-space:nowrap; }}
.st-pill.ok {{ background:rgba(34,197,94,.14); color:#4ADE80; }} .st-pill.late {{ background:rgba(239,68,68,.14); color:#F87171; }}
.st-pill.cx {{ background:rgba(148,163,184,.14); color:#CBD5E1; }}
.st-pill.din {{ background:rgba(76,141,246,.15); color:#93C5FD; }} .st-pill.tak {{ background:rgba(45,212,191,.14); color:#5EEAD4; }}
.st-pill.del {{ background:rgba(232,96,60,.15); color:#FDBA74; }}

/* sidebar */
[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#0A1830 0%,#071224 100%); border-right:1px solid rgba(110,150,210,.14); }}
[data-testid="stSidebarHeader"] {{ padding:18px 16px 6px !important; height:auto !important; }}
[data-testid="stSidebarLogo"], [data-testid="stSidebarHeader"] img {{ height:38px !important; width:auto !important; max-width:none !important; }}
[data-testid="stSidebarHeader"] {{ gap:10px; justify-content:space-between !important; }}
[data-testid="stSidebarCollapseButton"] {{ display:block !important; visibility:visible !important; opacity:1 !important; }}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"] {{ width:42px !important; height:42px !important;
    border-radius:12px !important; display:inline-flex !important; align-items:center; justify-content:center;
    background:rgba(255,255,255,.07) !important; border:1px solid rgba(110,150,210,.25) !important; transition:background .15s; }}
[data-testid="stSidebarCollapseButton"] button:hover, [data-testid="stExpandSidebarButton"]:hover {{ background:{BRAND['accent']} !important; }}
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"], [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {{
    font-size:26px !important; color:#fff !important; }}
[data-testid="stSidebarNav"] {{ padding-top:6px; }}
[data-testid="stSidebarNavLink"] {{ border-radius:12px !important; padding:9px 12px !important; margin:2px 0; }}
[data-testid="stSidebarNavLink"] span {{ font-size:14.5px !important; color:#C3CFDF !important; }}
[data-testid="stSidebarNavLink"] [data-testid="stIconMaterial"] {{ font-size:21px !important; color:#8EA2BD !important; }}
[data-testid="stSidebarNavLink"]:hover {{ background:rgba(255,255,255,.06) !important; }}
[data-testid="stSidebarNavLink"][aria-current="page"] {{ background:linear-gradient(135deg,#2563EB,#3B82F6) !important;
    box-shadow:0 6px 18px rgba(37,99,235,.40); }}
[data-testid="stSidebarNavLink"][aria-current="page"] span, [data-testid="stSidebarNavLink"][aria-current="page"] [data-testid="stIconMaterial"] {{ color:#fff !important; font-weight:600; }}
[data-testid="stSidebarNavSeparator"] {{ display:none; }}
.sb-h {{ font-size:11.5px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:#7F93AE; margin:6px 0 2px; }}
.sb-card {{ background:linear-gradient(160deg,rgba(37,99,235,.25),rgba(45,212,191,.10)); border:1px solid rgba(110,150,210,.25);
            border-radius:14px; padding:14px; margin-top:12px; color:#C3CFDF; font-size:12.5px; line-height:1.5; }}
.sb-card b {{ display:block; color:#fff; font-size:14px; margin-bottom:2px; }}

/* pilihan cabang */
[role="radiogroup"][aria-label="Cabang"] {{ display:flex !important; flex-direction:column; gap:6px; width:100% !important; max-width:none !important; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) {{ width:100% !important; }}
[data-testid="stSidebar"] [data-testid="stButtonGroup"] {{ width:100% !important; }}
[role="radiogroup"][aria-label="Cabang"] button {{ width:100%; min-height:50px; justify-content:space-between !important; padding:7px 12px 7px 8px !important;
    background:rgba(255,255,255,.03) !important; border:1px solid rgba(110,150,210,.16) !important; border-radius:12px !important;
    color:#D5DFEC !important; text-align:left; transition:background .15s, border-color .15s; }}
[role="radiogroup"][aria-label="Cabang"] button > div {{ justify-content:flex-start !important; gap:10px; }}
[role="radiogroup"][aria-label="Cabang"] button p {{ font-size:14px !important; font-weight:500; color:inherit !important; }}
[role="radiogroup"][aria-label="Cabang"] button span:has(> [data-testid="stIconMaterial"]) {{ width:34px; height:34px; border-radius:10px;
    display:inline-flex !important; align-items:center; justify-content:center; flex:none; box-shadow:0 4px 10px rgba(0,0,0,.3); }}
[role="radiogroup"][aria-label="Cabang"] button [data-testid="stIconMaterial"] {{ font-size:19px !important; color:#fff !important; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(1) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#F08A68,#C2410C); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(2) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#3BB5A6,#2A9D8F); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(3) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#F0A089,#E07A5F); }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(4) span:has(> [data-testid="stIconMaterial"]) {{ background:linear-gradient(135deg,#6E97C4,#4A77A8); }}
[role="radiogroup"][aria-label="Cabang"] button::after {{ font-size:11.5px; color:#7F93AE; white-space:nowrap; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(1)::after {{ content:"3 lokasi"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(2)::after {{ content:"Pantai Purus"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(3)::after {{ content:"Gandoriah"; }}
[role="radiogroup"][aria-label="Cabang"] button:nth-child(4)::after {{ content:"Jam Gadang"; }}
[role="radiogroup"][aria-label="Cabang"] button:hover {{ background:rgba(255,255,255,.07) !important; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"] {{ background:rgba(232,96,60,.12) !important; border-color:rgba(240,138,104,.7) !important;
    box-shadow:inset 3px 0 0 #F08A68; color:#fff !important; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"] p {{ font-weight:600; }}
[role="radiogroup"][aria-label="Cabang"] button[data-selected="true"]::after {{ color:#FDBA9A; }}

/* pilihan periode (di dalam popover) */
[role="radiogroup"][aria-label="Periode"] {{ display:grid !important; grid-template-columns:1fr 1fr; gap:6px; width:100% !important; max-width:none !important; }}
[role="radiogroup"][aria-label="Periode"] button {{ background:rgba(255,255,255,.04) !important; border:1px solid rgba(110,150,210,.2) !important;
    border-radius:10px !important; min-height:42px; width:100%; padding:0 8px !important; }}
[role="radiogroup"][aria-label="Periode"] button p {{ font-size:13.5px !important; white-space:nowrap; }}
[role="radiogroup"][aria-label="Periode"] button[data-selected="true"] {{ background:linear-gradient(135deg,#2563EB,#3B82F6) !important;
    border-color:transparent !important; color:#fff !important; font-weight:600; box-shadow:0 4px 14px rgba(37,99,235,.4); }}
[role="radiogroup"] button:focus-visible {{ outline:2px solid #93C5FD !important; outline-offset:1px; }}
@media (max-width: 640px) {{ .kpi .val {{ font-size:21px; }} .ptitle {{ font-size:22px; }} .kpi .ico {{ width:40px; height:40px; }} }}
</style>
"""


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
        "rev": rev, "orders": len(OC), "cogs": IC.cogs.sum(), "waste_val": INV.waste_val.sum(),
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
    color = {"danger": "#F87171", "warning": "#FBBF24", "success": "#4ADE80"}
    ico = {"danger": "alert", "warning": "alert", "success": "check"}
    html = ""
    for lvl, title, text, link, cta in sel:
        a = f'<a href="/{link}" target="_self">{cta} →</a>' if link else ""
        html += f'<div class="banner {lvl}">{icon(ico[lvl], color[lvl])}<div><b>{title}.</b> {text}{a}</div></div>'
    st.html(html)


# ------------------------------------------------------------------ komponen UI
def delta(cur, prev, good_up=True, unit="%"):
    """Teks perubahan dibanding periode sebelumnya, dengan panah dan warna."""
    if prev is None or prev != prev or cur != cur or prev == 0:
        return '<span class="dl flat">–</span> tanpa pembanding'
    d = (cur - prev) if unit == "pt" else (cur - prev) / abs(prev) * 100
    txt = f"{num(abs(d))} {'poin' if unit == 'pt' else '%'}".replace(" %", "%")
    if abs(d) < 0.05:
        return f'<span class="dl flat">● {txt}</span> vs lalu'
    cls = "up" if (d > 0) == good_up else "down"
    return f'<span class="dl {cls}">{"↑" if d > 0 else "↓"} {txt}</span> vs lalu'


def kpi_card(label, value, ic, grad, glow, dtxt, target_txt, ok):
    return (f'<div class="kpi"><div class="ico" style="background:{grad};--glow:{glow}">{icon(ic, "#ffffff", 22)}</div>'
            f'<div style="min-width:0"><div class="lbl">{label}</div><div class="val">{value}</div>'
            f'<div class="foot">{dtxt}<br><span class="tgt {"ok" if ok else "bad"}"><i>{"✓" if ok else "✗"}</i> target {target_txt}</span></div></div></div>')


def card_header(title, note="", sub=""):
    st.html(f'<div class="card-h"><b>{title}</b>{f"<span>{note}</span>" if note else ""}</div>' + (f'<p class="card-sub">{sub}</p>' if sub else ""))


PLOT_CFG = {"displayModeBar": False, "responsive": True}


def style(fig, h=330, legend=True):
    fig.update_layout(height=h, margin=dict(l=4, r=8, t=30 if legend else 8, b=4), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Arial", color="#C3CFDF", size=12), title=None,
                      showlegend=legend, hoverlabel=dict(font_family="Inter", bgcolor="#0F2036", bordercolor="#2B4468", font_color="#E6EEF8"),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, xanchor="left", title_text="", font=dict(size=12, color="#C3CFDF"),
                                  bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(showgrid=False, linecolor="rgba(148,163,184,.25)", ticks="", tickfont=dict(color="#8EA2BD"),
                     title_font=dict(size=12, color="#8EA2BD"), zeroline=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,.10)", zeroline=False, tickfont=dict(color="#8EA2BD"), title_font=dict(size=12, color="#8EA2BD"))
    return fig


def chart(fig, **kw):
    return st.plotly_chart(fig, width="stretch", config=PLOT_CFG, **kw)
