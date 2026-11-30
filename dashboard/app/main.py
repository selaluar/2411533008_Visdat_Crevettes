"""
Crevettes Seafood Bistro - Dashboard Analitik Restoran
Proyek Akhir Visualisasi Data (DIF61143) - Arya Pratama Hendri (2411533008)

Jalankan dari folder proyek:  streamlit run app/main.py
"""
import sys
from datetime import datetime
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402
import views  # noqa: E402

st.set_page_config(page_title="Crevettes Dashboard", page_icon=str(core.ASSETS / "favicon.png"), layout="wide",
                   initial_sidebar_state="expanded")
st.html(core.CSS)
st.logo(str(core.ASSETS / "logo_sidebar.png"), size="large", icon_image=str(core.ASSETS / "favicon.png"))

data = core.load_data()
br, menu = data[0], data[1]
ss = st.session_state
ss.setdefault("period", "30 Hari")
ss.setdefault("branch", "Semua cabang")
ss.setdefault("custom_on", False)
ss["_all_orders"] = data[2]
if "_pending_branch" in ss:   # dipicu klik peta / tombol "semua cabang"
    ss.branch = ss.branch_w = ss.pop("_pending_branch")

PAGES = {
    "overview": ("Overview", ":material/space_dashboard:", views.overview, "Ringkasan kinerja Crevettes untuk periode terpilih."),
    "orders": ("Orders & Kitchen", ":material/skillet:", views.orders, "Kapan pesanan memuncak dan station mana yang memperlambat dapur."),
    "tables": ("Tables", ":material/table_restaurant:", views.tables, "Okupansi meja dan komposisi tipe pesanan."),
    "menu": ("Menu & Profit", ":material/restaurant_menu:", views.menu_profit, "Menu yang laku, yang untung, dan yang perlu ditinjau."),
    "inventory": ("Inventory", ":material/inventory_2:", views.inventory, "Limbah bahan dan stok yang perlu dipesan ulang."),
    "customers": ("Customers & Feedback", ":material/reviews:", views.customers, "Suara pelanggan dan alur pesanan."),
    "map": ("Branch Map", ":material/location_on:", views.branch_map, "Peta cabang: lokasi, kinerja, dan asal pelanggan."),
}
BRANCH_ICONS = {"Semua cabang": ":material/storefront:", "Padang": ":material/house:",
                "Pariaman": ":material/house:", "Bukittinggi": ":material/house:"}
PERIOD_ICONS = {"7 Hari": ":material/view_week:", "30 Hari": ":material/calendar_month:",
                "1 Tahun": ":material/date_range:", "Selama ini": ":material/all_inclusive:"}


def set_branch(b):
    """Dipakai sidebar dan peta: memilih cabang aktif."""
    ss.branch = b
    ss.branch_w = b


def make_page(key):
    title, ic, fn, sub = PAGES[key]

    def run():
        ctx = render_toolbar(key, title, sub)
        fn(ctx)
    run.__name__ = f"page_{key}"
    return st.Page(run, title=title, icon=ic, url_path=key, default=(key == "overview"))


def default_range():
    """Rentang awal saat 'Rentang tanggal khusus' baru dinyalakan: awal bulan terakhir sampai tanggal terakhir data."""
    dmax = data[2].date.max().date()
    return (dmax.replace(day=1), dmax)


def current_ctx():
    cities = list(core.BRANCH_COLORS) if ss.branch == "Semua cabang" else [ss.branch]
    cats = sorted(menu.category.unique())
    rng = (ss.get("range") or ss.get("range_w") or default_range()) if ss.custom_on else None
    if rng is not None and (not isinstance(rng, (list, tuple)) or len(rng) != 2):
        rng = None
    return core.build_ctx(data, ss.period, cities, cats, rng), rng


def render_toolbar(key, title, sub):
    ctx, rng = current_ctx()
    left, right = st.columns([2.6, 1.4], vertical_alignment="bottom")
    with left:
        if key == "overview":
            h = datetime.now().hour
            greet = "Selamat pagi" if h < 11 else "Selamat siang" if h < 15 else "Selamat sore" if h < 18 else "Selamat malam"
            where = "semua cabang" if ss.branch == "Semua cabang" else f"cabang {ss.branch}"
            st.html(f'<p class="ptitle">{greet}, Manajer!</p><p class="psub">Berikut ringkasan kinerja Crevettes Seafood Bistro di {where}.</p>')
        else:
            st.html(f'<p class="ptitle">{title}</p><p class="psub">{sub}</p>')
    with right:
        d0s = views.fmt_date(ctx.d0)
        label = f"{d0s.rsplit(' ', 1)[0] if ctx.d0.year == ctx.d1.year else d0s} – {views.fmt_date(ctx.d1)}"
        with st.popover(label, icon=":material/calendar_month:", width="stretch"):
            st.segmented_control("Periode", list(core.PERIODS), key="period_w", default=ss.period,
                                 format_func=lambda p: f"{PERIOD_ICONS[p]} {p}", label_visibility="collapsed",
                                 disabled=ss.custom_on, on_change=lambda: ss.update(period=ss.period_w or ss.period))
            st.toggle("Rentang tanggal khusus", key="custom_w", value=ss.custom_on,
                      on_change=lambda: ss.update(custom_on=ss.custom_w))
            if ss.custom_on:
                dmin, dmax = data[2].date.min().date(), data[2].date.max().date()
                st.date_input("Tanggal", key="range_w", value=ss.get("range", default_range()),
                              min_value=dmin, max_value=dmax, on_change=lambda: ss.update(range=ss.range_w))
            st.caption(("Rentang khusus" if rng else ss.period) +
                       (f" · dibandingkan dengan {ctx.n_days} hari sebelumnya" if ctx.Kprev else ""))
    if ctx.OC.empty:
        st.warning("Tidak ada pesanan pada kombinasi filter ini.")
        st.stop()
    return ctx


pg = st.navigation({"Menu": [make_page(k) for k in PAGES]}, position="sidebar")

with st.sidebar:
    st.html('<div class="sb-h">Cabang</div>')
    st.segmented_control("Cabang", list(BRANCH_ICONS), key="branch_w", default=ss.branch,
                         format_func=lambda b: f"{BRANCH_ICONS[b]} {b.replace(' cabang', '')}", label_visibility="collapsed",
                         on_change=lambda: ss.update(branch=ss.branch_w or ss.branch))
    ctx_sb, _ = current_ctx()
    st.html(f'<div class="sb-card"><b>Data Crevettes</b>{core.num(len(ctx_sb.O), 0)} transaksi pada filter ini.<br>'
            'Data sintetis 1 Sep 2025 – 29 Nov 2026.</div>')
    st.download_button("Unduh data (CSV)", ctx_sb.O.drop(columns=["date"]).to_csv(index=False).encode(),
                       file_name="crevettes_pesanan.csv", mime="text/csv", icon=":material/download:", width="stretch",
                       type="primary")
    st.caption("Arya Pratama Hendri · 2411533008")

core.reset_cards()
pg.run()
st.html('<p style="text-align:center;color:#94A3B8;font-size:12px;margin-top:24px">Crevettes Seafood Bistro · '
        'Visualisasi Data DIF61143 · Arya Pratama Hendri (2411533008)</p>')
