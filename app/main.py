"""
Crevettes Seafood Bistro - Dashboard Analitik Restoran
Proyek Akhir Visualisasi Data (DIF61143) - Arya Pratama Hendri (2411533008)

Jalankan dari folder proyek:  streamlit run app/main.py
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402
import views  # noqa: E402

st.set_page_config(page_title="Crevettes Dashboard", page_icon=str(core.ASSETS / "favicon.png"), layout="wide",
                   initial_sidebar_state="expanded")
st.html(core.CSS)

data = core.load_data()
br, menu = data[0], data[1]

PAGES = {
    "overview": ("Overview", ":material/space_dashboard:", views.overview, "Ringkasan kinerja seluruh cabang."),
    "orders": ("Orders & Kitchen", ":material/skillet:", views.orders, "Kapan pesanan memuncak dan station mana yang memperlambat dapur."),
    "tables": ("Tables", ":material/table_restaurant:", views.tables, "Okupansi meja dan komposisi tipe pesanan."),
    "menu": ("Menu & Profit", ":material/restaurant_menu:", views.menu_profit, "Menu yang laku, yang untung, dan yang perlu ditinjau."),
    "inventory": ("Inventory", ":material/inventory_2:", views.inventory, "Limbah bahan dan stok yang perlu dipesan ulang."),
    "customers": ("Customers & Feedback", ":material/reviews:", views.customers, "Suara pelanggan dan alur pesanan."),
    "map": ("Branch Map", ":material/location_on:", views.branch_map, "Lokasi, kinerja, dan asal pelanggan tiap cabang."),
}


def make_page(key):
    title, ic, fn, sub = PAGES[key]

    def run():
        render_toolbar(title, sub)
        fn(st.session_state["_ctx"])
    run.__name__ = f"page_{key}"
    return st.Page(run, title=title, icon=ic, url_path=key, default=(key == "overview"))


def render_toolbar(title, sub):
    """Judul halaman + filter periode, cabang, dan kategori (berlaku di semua halaman)."""
    ss = st.session_state
    ss.setdefault("period", "30 Hari")
    ss.setdefault("cities", list(core.BRANCH_COLORS))
    ss.setdefault("cats", sorted(menu.category.unique()))
    ss.setdefault("custom_on", False)

    icons = {"7 Hari": ":material/view_week:", "30 Hari": ":material/calendar_month:",
             "1 Tahun": ":material/date_range:", "Selama ini": ":material/all_inclusive:"}
    dmin, dmax = data[2].date.min().date(), data[2].date.max().date()
    with st.sidebar:
        st.image(str(core.ASSETS / "logo_crevettes_light.png"), width="stretch")
        st.html('<div class="sb-h">Periode</div>')
        st.segmented_control("Periode", list(core.PERIODS), key="period_w", default=ss.period,
                             format_func=lambda p: f"{icons[p]} {p}", label_visibility="collapsed",
                             disabled=ss.custom_on, on_change=lambda: ss.update(period=ss.period_w or ss.period))
        st.toggle("Rentang tanggal khusus", key="custom_w", value=ss.custom_on,
                  on_change=lambda: ss.update(custom_on=ss.custom_w))
        if ss.custom_on:
            st.date_input("Tanggal", key="range_w", value=ss.get("range", (dmax.replace(day=1), dmax)),
                          min_value=dmin, max_value=dmax, on_change=lambda: ss.update(range=ss.range_w),
                          label_visibility="collapsed")
        st.html('<div class="sb-h">Cabang</div>')
        st.multiselect("Cabang", list(core.BRANCH_COLORS), key="cities_w", default=ss.cities,
                       on_change=lambda: ss.update(cities=ss.cities_w), label_visibility="collapsed")
        st.html('<div class="sb-h">Kategori menu</div>')
        st.multiselect("Kategori menu", sorted(menu.category.unique()), key="cats_w", default=ss.cats,
                       on_change=lambda: ss.update(cats=ss.cats_w), label_visibility="collapsed")
        if st.button("Reset filter", icon=":material/restart_alt:", width="stretch"):
            for k in ["period", "cities", "cats", "custom_on", "range", "period_w", "cities_w", "cats_w", "custom_w", "range_w"]:
                ss.pop(k, None)
            st.rerun()
        st.html('<div class="sb-foot">Data sintetis 1 Sep 2025 – 29 Nov 2026<br>Arya Pratama Hendri · 2411533008</div>')

    if not ss.cities or not ss.cats:
        st.warning("Pilih minimal satu cabang dan satu kategori menu di tombol **Filter**.")
        st.stop()
    rng = ss.get("range") if ss.custom_on else None
    if rng is not None and (not isinstance(rng, (list, tuple)) or len(rng) != 2):
        rng = None
    ctx = core.build_ctx(data, ss.period, ss.cities, ss.cats, rng)
    if ctx.OC.empty:
        st.warning("Tidak ada pesanan pada kombinasi filter ini.")
        st.stop()
    ss["_ctx"] = ctx
    label = "Rentang khusus" if rng else ss.period
    extra = []
    if len(ss.cities) < 3:
        extra.append(", ".join(ss.cities))
    if len(ss.cats) < menu.category.nunique():
        extra.append(f"{len(ss.cats)} kategori")
    st.html(f'<div class="phead"><div><p class="ptitle">{title}</p><p class="psub">{sub}</p></div>'
            f'<div class="prange"><span class="chip">{label}</span> <b>{views.fmt_date(ctx.d0)} – {views.fmt_date(ctx.d1)}</b>'
            f'{" · " + " · ".join(extra) if extra else " · semua cabang"}'
            f'{"<br>dibandingkan dengan " + str(ctx.n_days) + " hari sebelumnya" if ctx.Kprev else ""}</div></div>')


pg = st.navigation([make_page(k) for k in PAGES], position="top")
pg.run()
st.html('<p style="text-align:center;color:#9AA5B1;font-size:12px;margin-top:24px">Crevettes Seafood Bistro · '
        'Data sintetis 1 Sep 2025 – 29 Nov 2026 · Arya Pratama Hendri (2411533008) · Visualisasi Data DIF61143</p>')
