"""Isi tiap halaman dashboard. Setiap fungsi menerima konteks filter (core.Ctx)."""
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
import streamlit as st

from core import (BRAND, BRANCH_COLORS, LATE_MIN, STATION_COLORS, TARGETS, Ctx, banners, card_header, chart,
                  card_box, delta, icon, insights, kpi_card, num, rp, rp_axis, rp_short, style)

GRAN_TXT = {"D": "harian", "W": "mingguan", "M": "bulanan"}
DAYS_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def period_series(c: Ctx, df, col, how="sum", by="city"):
    g = df.set_index("date").groupby([pd.Grouper(freq={"D": "D", "W": "W-MON", "M": "MS"}[c.gran], label="left", closed="left"), by])[col]
    return (g.sum() if how == "sum" else g.mean()).reset_index()


def fmt_date(d):
    return f"{d.day} {BULAN[d.month-1]} {d.year}"


# ================================================================== OVERVIEW
KPI_STYLE = {  # gradien ikon bulat bernuansa laut + warna cahaya
    "wallet": ("radial-gradient(circle at 30% 25%,#7DD3FC,#0EA5E9 55%,#0369A1)", "rgba(14,165,233,.40)"),
    "receipt": ("radial-gradient(circle at 30% 25%,#A5F3FC,#22D3EE 55%,#0891B2)", "rgba(34,211,238,.40)"),
    "clock": ("radial-gradient(circle at 30% 25%,#A5F3FC,#06B6D4 55%,#0E7490)", "rgba(6,182,212,.40)"),
    "alert": ("radial-gradient(circle at 30% 25%,#FCA5A5,#EF4444 55%,#B91C1C)", "rgba(239,68,68,.40)"),
    "table": ("radial-gradient(circle at 30% 25%,#93C5FD,#3B82F6 55%,#1D4ED8)", "rgba(59,130,246,.40)"),
    "trend": ("radial-gradient(circle at 30% 25%,#99F6E4,#14B8A6 55%,#0F766E)", "rgba(20,184,166,.40)"),
    "trash": ("radial-gradient(circle at 30% 25%,#A5F3FC,#0EA5E9 55%,#0284C7)", "rgba(14,165,233,.40)"),
    "star": ("radial-gradient(circle at 30% 25%,#99F6E4,#2DD4BF 55%,#0D9488)", "rgba(45,212,191,.40)"),
}


def kpi_row(c: Ctx):
    K, P = c.K, c.Kprev or {}
    nd, share = c.n_days, len(c.cities) / 3
    cards = [
        ("Total Pendapatan", rp_short(K["rev"]), "wallet", delta(K["rev"], P.get("rev")),
         f"≥ {rp_short(TARGETS['rev_day'] * share)}/hari", K["rev"] / nd >= TARGETS["rev_day"] * share),
        ("Total Pesanan", num(K["orders"], 0), "receipt", delta(K["orders"], P.get("orders")),
         f"≥ {num(TARGETS['orders_day'] * share, 0)}/hari", K["orders"] / nd >= TARGETS["orders_day"] * share),
        ("Waktu Persiapan", f"{num(K['prep'])} mnt", "clock", delta(K["prep"], P.get("prep"), good_up=False), "≤ 15 mnt", K["prep"] <= TARGETS["prep"]),
        ("Pesanan Terlambat", f"{num(K['late'])}%", "alert", delta(K["late"], P.get("late"), good_up=False, unit="pt"), "< 20%", K["late"] < TARGETS["late"]),
        ("Okupansi Meja", f"{num(K['occ'])}%", "table", delta(K["occ"], P.get("occ"), unit="pt"), "≥ 25%", K["occ"] >= TARGETS["occ"]),
        ("Margin Laba Kotor", f"{num(K['margin'])}%", "trend", delta(K["margin"], P.get("margin"), unit="pt"), "≥ 50%", K["margin"] >= TARGETS["margin"]),
        ("Limbah Bahan", f"{num(K['waste'])}%", "trash", delta(K["waste"], P.get("waste"), good_up=False, unit="pt"), "≤ 4%", K["waste"] <= TARGETS["waste"]),
        ("Rating Pelanggan", f"{num(K['rating'], 2)} / 5", "star", delta(K["rating"], P.get("rating")), "≥ 4,0", K["rating"] >= TARGETS["rating"]),
    ]
    st.html('<div class="kpiwrap"><div class="kpis">' +
            "".join(kpi_card(lbl, val, ic, *KPI_STYLE[ic], dt, tg, ok) for lbl, val, ic, dt, tg, ok in cards) + "</div></div>")


def glow_line(fig, x, y, name, color, fill_rgba):
    """Garis halus bercahaya dengan isian gradasi di bawahnya."""
    fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines", line=dict(color=color, width=6, shape="spline", smoothing=.8),
                             opacity=.10, hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines", line=dict(color=color, width=2.6, shape="spline", smoothing=.8),
                             fill="tozeroy", fillgradient=dict(type="vertical", colorscale=[[0, "rgba(0,0,0,0)"], [1, fill_rgba]]),
                             hovertemplate="%{y:,.0f}<extra>" + name + "</extra>"))


def _branch_info(c: Ctx):
    src = c.br.copy()
    perf = c.OC.groupby("city").agg(revenue=("revenue", "sum"), n=("order_id", "count"), late=("is_late", "mean"))
    src = src.join(perf, on="city")
    src["revenue"] = src.revenue.fillna(0)
    src["rating"] = src.city.map(c.FB.groupby("city").rating.mean())
    src["active"] = src.city.isin(c.cities)
    return src


def _gmaps_url(r):
    return f"https://www.google.com/maps/search/?api=1&query={r.latitude},{r.longitude}"


def _pin_svg(color, size=38, dim=False):
    op = ".45" if dim else "1"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{int(size * 1.33)}" viewBox="0 0 24 32" style="opacity:{op};'
            f'filter:drop-shadow(0 3px 3px rgba(0,0,0,.35))"><path d="M12 0C5.4 0 0 5.3 0 11.9 0 20.8 12 32 12 32s12-11.2 12-20.1C24 5.3 18.6 0 12 0z" '
            f'fill="{color}" stroke="#fff" stroke-width="1.5"/><circle cx="12" cy="11.5" r="4.6" fill="#fff"/></svg>')


def map_interactive(c: Ctx, h, key):
    """Peta gaya Google Maps (Leaflet): jalan berwarna, satelit, zoom, layar penuh, pin, popup."""
    import folium
    from folium.plugins import Fullscreen
    from streamlit_folium import st_folium
    src = _branch_info(c)
    m = folium.Map(location=[-0.62, 100.25], zoom_start=9, tiles=None, control_scale=True, zoom_control=True)
    folium.TileLayer("CartoDB Voyager", name="Peta", attr="© OpenStreetMap, © CARTO").add_to(m)
    folium.TileLayer("OpenStreetMap", name="Peta OSM").add_to(m)
    folium.TileLayer(tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                     attr="Esri World Imagery", name="Satelit").add_to(m)
    for r in src.itertuples():
        col = BRANCH_COLORS[r.city]
        size = 34 + 16 * (r.revenue / max(src.revenue.max(), 1))
        stats = (f"Pendapatan <b>{rp_short(r.revenue)}</b><br>Pesanan <b>{num(r.n, 0)}</b><br>"
                 f"Terlambat <b>{num(r.late * 100)}%</b><br>Rating <b>{num(r.rating, 2)}</b>") if r.active else "Tidak dalam filter saat ini."
        popup = (f'<div style="font-family:Inter,Arial;font-size:13px;line-height:1.5;min-width:190px">'
                 f'<div style="font-weight:700;font-size:14px;color:#0F172A">{r.branch_name}</div>'
                 f'<div style="color:#64748B;margin-bottom:6px">{r.city}, Sumatera Barat</div>{stats}'
                 f'<div style="margin-top:8px"><a href="{_gmaps_url(r)}" target="_blank" style="color:#1A73E8;font-weight:600">Buka di Google Maps ↗</a></div></div>')
        icon_html = (f'<div style="display:flex;flex-direction:column;align-items:center;transform:translate(-50%,-100%);width:120px">'
                     f'{_pin_svg(col, int(size), not r.active)}'
                     f'<div style="margin-top:2px;background:#fff;border-radius:6px;padding:1px 7px;font:600 12px Inter,Arial;color:#202124;'
                     f'box-shadow:0 1px 3px rgba(0,0,0,.3);white-space:nowrap;opacity:{1 if r.active else .6}">{r.city}</div></div>')
        folium.Marker([r.latitude, r.longitude], tooltip=r.city, popup=folium.Popup(popup, max_width=260),
                      icon=folium.DivIcon(html=icon_html, icon_size=(0, 0), icon_anchor=(0, 0))).add_to(m)
    m.fit_bounds([[src.latitude.min() - .12, src.longitude.min() - .12], [src.latitude.max() + .12, src.longitude.max() + .12]])
    Fullscreen(position="topright", title="Layar penuh", title_cancel="Keluar layar penuh").add_to(m)
    folium.LayerControl(position="topright", collapsed=True).add_to(m)
    out = st_folium(m, height=h, use_container_width=True, returned_objects=["last_object_clicked_tooltip"], key=key)
    city = (out or {}).get("last_object_clicked_tooltip")
    seen = st.session_state.get(key + "_seen")
    if city in BRANCH_COLORS and city != seen:
        st.session_state[key + "_seen"] = city
        if st.session_state.get("branch") != city:
            st.session_state["_pending_branch"] = city
            st.rerun()


def map_figure(c: Ctx, h=380, base="Offline"):
    """Peta offline (tanpa internet): peta dasar ilustrasi + pin cabang; klik pin untuk fokus."""
    import base64, json
    from core import ASSETS
    meta = json.load(open(ASSETS / "basemap_sumbar.json"))
    b64 = base64.b64encode((ASSETS / "basemap_sumbar.png").read_bytes()).decode()
    src = _branch_info(c)
    src["info"] = [f"<b>{r.branch_name}</b><br>{r.city}<br>Pendapatan {rp_short(r.revenue)}<br>Pesanan {num(r.n, 0) if r.n == r.n else '–'}"
                   f"<br>Terlambat {num(r.late * 100) if r.late == r.late else '–'}%<br>Rating {num(r.rating, 2)}" for r in src.itertuples()]
    fig = go.Figure()
    for r in src.itertuples():
        size = 20 + 22 * (r.revenue / max(src.revenue.max(), 1))
        col = BRANCH_COLORS[r.city]
        fig.add_trace(go.Scattermap(lat=[r.latitude], lon=[r.longitude], mode="markers", marker=dict(size=size + 8, color="#FFFFFF",
                                    opacity=.95 if r.active else .5), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scattermap(lat=[r.latitude], lon=[r.longitude], mode="markers", name=r.city, customdata=[r.city],
                                    marker=dict(size=size, color=col, opacity=1 if r.active else .4), hovertemplate=r.info + "<extra></extra>"))
    style_json = {"version": 8, "sources": {"bm": {"type": "image", "url": "data:image/png;base64," + b64,
                  "coordinates": [[meta["lon0"], meta["lat1"]], [meta["lon1"], meta["lat1"]], [meta["lon1"], meta["lat0"]], [meta["lon0"], meta["lat0"]]]}},
                  "layers": [{"id": "bg", "type": "background", "paint": {"background-color": "#AADAFF"}},
                             {"id": "bm", "type": "raster", "source": "bm"}]}
    fig.update_layout(map=dict(style=style_json, center=dict(lat=-0.60, lon=100.27), zoom=8.0 if h < 350 else 8.4),
                      showlegend=False, clickmode="event+select")
    return style(fig, h, False).update_layout(margin=dict(l=0, r=0, t=0, b=0))


ALL_LOC = "Semua cabang"


def _gmaps_embed(c: Ctx, pick):
    """URL sematan Google Maps (tanpa API key). Satu cabang = pin berlabel; semua cabang = rute A-B-C."""
    from urllib.parse import quote
    br = c.br.set_index("city")
    if pick == ALL_LOC:
        pts = [f"{r.latitude},{r.longitude}" for r in c.br.itertuples()]
        return f"https://maps.google.com/maps?saddr={pts[0]}&daddr={'+to:'.join(pts[1:])}&hl=id&output=embed"
    r = br.loc[pick]
    return f"https://maps.google.com/maps?q={r.latitude},{r.longitude}({quote(r.branch_name)})&hl=id&z=16&output=embed"


def _loc_buttons(c: Ctx, key):
    """Tombol pilih lokasi: klik = peta pindah ke cabang itu."""
    k = key + "_loc"
    if k not in st.session_state or st.session_state[k] is None:
        st.session_state[k] = c.cities[0] if len(c.cities) == 1 else ALL_LOC
    sub = {ALL_LOC: "", "Padang": "Pantai Purus", "Pariaman": "Gandoriah", "Bukittinggi": "Jam Gadang"}
    for opt in [ALL_LOC, *BRANCH_COLORS]:
        sel = st.session_state[k] == opt
        st.button(f"**{opt}**" + (f" · {sub[opt]}" if sub[opt] else ""), key=f"{k}_{opt}", width="stretch",
                  type="primary" if sel else "secondary",
                  icon=":material/storefront:" if opt == ALL_LOC else ":material/location_on:",
                  on_click=lambda o=opt: st.session_state.__setitem__(k, o))
    return st.session_state[k]


def _loc_stats(c: Ctx, pick):
    """Ringkasan singkat lokasi yang dipilih (untuk mengisi panel kanan peta)."""
    g = c.OC.groupby("city").agg(rev=("revenue", "sum"), n=("order_id", "count"), late=("is_late", "mean"))
    rows = [pick] if pick != ALL_LOC else list(BRANCH_COLORS)
    html = '<div class="locs">'
    for city in rows:
        col = BRANCH_COLORS[city]
        if city in g.index:
            r = g.loc[city]
            html += (f'<div class="ls"><i style="background:{col}"></i><b>{city}</b>'
                     f'<span class="rv">{rp_short(r.rev)}</span><span class="sm">{num(r.n, 0)} pesanan · {num(r.late * 100)}% telat</span></div>')
        else:
            html += f'<div class="ls off"><i style="background:{col}"></i><b>{city}</b><span class="sm">tidak dalam filter</span></div>'
    st.html(html + "</div>")


def map_google(c: Ctx, h, key, side=False):
    """Google Maps asli (sematan tanpa API key): peta jalan, satelit, nama tempat, dan rute seperti biasa."""
    import streamlit.components.v1 as components
    if side:
        m, r = st.columns([2.2, 1], gap="medium")
        with r:
            st.html('<div class="loc-h">Pilih lokasi</div>')
            pick = _loc_buttons(c, key)
            _loc_stats(c, pick)
    else:
        m = st.container()
        cities = [ALL_LOC, *BRANCH_COLORS]
        k = key + "_seg"
        default = c.cities[0] if len(c.cities) == 1 else ALL_LOC
        pick = st.segmented_control("Lokasi Google Maps", cities, default=default, key=k,
                                    label_visibility="collapsed") or default
    with m:
        title = pick if pick == ALL_LOC else c.br.set_index("city").branch_name[pick]
        components.html(f'<iframe src="{_gmaps_embed(c, pick)}" width="100%" height="{h}" style="border:0;border-radius:14px" '
                        f'loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen title="Google Maps {title}"></iframe>',
                        height=h + 6)
        b1, b2 = st.columns(2)
        if pick == ALL_LOC:
            b1.link_button("Buka di Google Maps", "https://www.google.com/maps/search/?api=1&query=Crevettes",
                           icon=":material/open_in_new:", width="stretch")
        else:
            r = c.br.set_index("city").loc[pick]
            b1.link_button(f"Buka {pick} di Google Maps", f"https://www.google.com/maps/search/?api=1&query={r.latitude},{r.longitude}",
                           icon=":material/open_in_new:", width="stretch")
        b2.link_button("Rute Padang → Pariaman → Bukittinggi",
                       "https://www.google.com/maps/dir/" + "/".join(f"{x.latitude},{x.longitude}" for x in c.br.itertuples()),
                       icon=":material/directions_car:", width="stretch")
    return pick


def map_widget(c: Ctx, h, key, side=False):
    mode = st.session_state.get(key + "_mode") or "Google Maps"
    if mode == "Google Maps":
        map_google(c, h, key, side)
        st.caption("Peta Google Maps asli: geser, zoom, dan ganti ke satelit seperti biasa. Butuh internet.")
    elif mode == "Semua pin":
        try:
            map_interactive(c, h, key + "_fol")
            st.caption("Ketiga cabang sekaligus. Klik pin untuk info, tautan Google Maps, dan fokus ke cabang itu.")
        except ImportError:
            st.warning("Mode ini butuh paket tambahan. Jalankan `pip install folium streamlit-folium`, lalu muat ulang halaman.")
    else:
        chart(map_figure(c, h), key=key + "_off", on_select=lambda: _pick_branch_from_map(key + "_off"), selection_mode="points")
        st.caption("Mode offline: peta ilustrasi, tidak butuh internet. Klik lingkaran untuk fokus ke cabang.")


def branch_list(c: Ctx):
    g = c.OC.groupby("city").agg(rev=("revenue", "sum"), n=("order_id", "count"), late=("is_late", "mean"))
    html = '<div class="mini">'
    for city in BRANCH_COLORS:
        name = c.br.set_index("city").branch_name[city].replace("Crevettes ", "")
        if city in g.index:
            r = g.loc[city]
            html += (f'<div class="m"><div class="ai" style="background:{BRANCH_COLORS[city]}">{icon("pin", "#fff", 18)}</div>'
                     f'<div><b>{city}</b><span>{name}</span><span class="rv">{rp_short(r.rev)}</span>'
                     f'<span>{num(r.n, 0)} pesanan · {num(r.late * 100)}% telat</span></div></div>')
        else:
            html += (f'<div class="m off"><div class="ai" style="background:{BRANCH_COLORS[city]}">{icon("pin", "#fff", 18)}</div>'
                     f'<div><b>{city}</b><span>{name}</span><span>tidak dalam filter</span></div></div>')
    st.html(html + "</div>")


def overview(c: Ctx):
    kpi_row(c)
    K, P = c.K, c.Kprev or {}

    a, b = st.columns([1.6, 1], gap="medium")
    with a, card_box():
        card_header("Arus pendapatan", f"{GRAN_TXT[c.gran].capitalize()}", "Pendapatan vs biaya bahan (food cost) pesanan selesai. PB-01")
        g = c.OC.set_index("date").resample({"D": "D", "W": "W-MON", "M": "MS"}[c.gran])[["revenue", "cogs"]].sum().reset_index()
        fig = go.Figure()
        glow_line(fig, g.date, g.revenue, "Pendapatan", "#10B981", "rgba(16,185,129,.22)")
        glow_line(fig, g.date, g.cogs, "Food cost", "#3B82F6", "rgba(59,130,246,.16)")
        rp_axis(fig, "y")
        fig.update_layout(hovermode="x unified", showlegend=True)
        chart(style(fig, 330))
    with b, card_box():
        card_header("Laba & rugi", "periode ini")
        waste_prev = P.get("waste_val")
        rows = [("Pendapatan", K["rev"], P.get("rev"), True), ("Biaya bahan", K["cogs"], P.get("cogs"), False),
                ("Laba kotor", K["rev"] - K["cogs"], (P["rev"] - P["cogs"]) if P else None, True),
                ("Nilai limbah", K["waste_val"], waste_prev, False)]
        html = '<table class="pl">'
        for lbl, v, pv, up in rows:
            html += f'<tr><td>{lbl}</td><td class="v">{rp_short(v)}</td><td class="d">{delta(v, pv, up).split("</span>")[0]}</span></td></tr>'
        net = K["rev"] - K["cogs"] - K["waste_val"]
        pnet = (P["rev"] - P["cogs"] - P["waste_val"]) if P else None
        html += (f'<tr class="spacer"><td colspan="3"></td></tr><tr class="net"><td>Laba bersih</td><td class="v">{rp_short(net)}</td>'
                 f'<td class="d">{delta(net, pnet).split("</span>")[0]}</span></td></tr></table>')
        st.html(html)
        st.caption("Laba bersih = laba kotor − nilai limbah bahan. Panah = perubahan dibanding periode sebelumnya.")

    a, b = st.columns([1.15, 1], gap="medium")
    with a, card_box():
        card_header("Komposisi pendapatan", "per kategori · PB-02")
        cat = c.IC.groupby("category").revenue.sum().sort_values(ascending=False)
        pal = ["#3B82F6", "#2DD4BF", "#A78BFA", "#F59E0B", "#E07A5F", "#38BDF8", "#64748B"]
        d1, d2 = st.columns([1, 1.25], vertical_alignment="center")
        with d1:
            fig = go.Figure(go.Pie(labels=cat.index, values=cat.values, hole=.66, sort=False, marker=dict(colors=pal, line=dict(color="#FFFFFF", width=3)),
                                   textinfo="none", hovertemplate="%{label}<br>%{percent}<br>Rp%{value:,.0f}<extra></extra>"))
            fig.add_annotation(text=f"<b>{rp_short(cat.sum())}</b><br><span style='font-size:11px;color:#64748B'>total</span>",
                               showarrow=False, font=dict(size=17, color="#0F172A"))
            chart(style(fig, 240, False))
        with d2:
            tot = cat.sum()
            html = '<div class="lg">'
            for (k, v), col in zip(cat.items(), pal):
                html += (f'<div class="li"><i style="background:{col}"></i><span class="k">{k}<small>{num(v / tot * 100, 0)}% dari total</small></span>'
                         f'<span class="v">{rp_short(v)}</span></div>')
            st.html(html + "</div>")
    with b, card_box():
        card_header("Pendapatan vs food cost", "6 bulan terakhir")
        end = c.d1
        start = (end - pd.DateOffset(months=5)).replace(day=1)
        all_o = st.session_state.get("_all_orders")
        src = all_o if all_o is not None else c.OC
        src = src[(src.date >= start) & (src.date <= end) & src.city.isin(c.cities) & (src.status == "Completed")]
        m = src.set_index("date").resample("MS")[["revenue", "cogs"]].sum().reset_index()
        m["bulan"] = m.date.map(lambda d: f"{BULAN[d.month-1]} {str(d.year)[2:]}")
        fig = go.Figure([go.Bar(x=m.bulan, y=m.revenue, name="Pendapatan", marker=dict(color="#10B981", cornerradius=6)),
                         go.Bar(x=m.bulan, y=m.cogs, name="Food cost", marker=dict(color="#3B82F6", cornerradius=6))])
        fig.update_layout(barmode="group", bargap=.35, bargroupgap=.12)
        rp_axis(fig, "y")
        chart(style(fig, 380))

    with card_box():
        card_header("Peta cabang", "PB-12", "Klik cabang di kanan, peta Google Maps langsung pindah ke lokasinya.")
        st.segmented_control("Latar peta", ["Google Maps", "Semua pin", "Offline"], default="Google Maps", key="map_ov_mode",
                             label_visibility="collapsed")
        if (st.session_state.get("map_ov_mode") or "Google Maps") == "Google Maps":
            map_widget(c, 430, "map_ov", side=True)
        else:
            map_widget(c, 470, "map_ov")
            branch_list(c)
        if st.session_state.get("branch") != "Semua cabang":
            if st.button("Tampilkan semua cabang", icon=":material/storefront:", width="stretch"):
                st.session_state["_pending_branch"] = "Semua cabang"
                st.rerun()

    a, b = st.columns(2, gap="medium")
    with a, card_box():
        card_header("Pencapaian target", "KPI")
        items = [
            ("Pendapatan/hari", K["rev"] / c.n_days, TARGETS["rev_day"] * len(c.cities) / 3, True, rp_short),
            ("Pesanan/hari", K["orders"] / c.n_days, TARGETS["orders_day"] * len(c.cities) / 3, True, lambda v: num(v, 0)),
            ("Tepat waktu", 100 - K["late"], 100 - TARGETS["late"], True, lambda v: f"{num(v)}%"),
            ("Okupansi meja", K["occ"], TARGETS["occ"], True, lambda v: f"{num(v)}%"),
            ("Margin kotor", K["margin"], TARGETS["margin"], True, lambda v: f"{num(v)}%"),
            ("Rating", K["rating"], TARGETS["rating"], True, lambda v: num(v, 2)),
        ]
        html = '<div class="tg">'
        for lbl, v, t, _, f in items:
            pct = v / t * 100 if t else 0
            col = "#22C55E" if pct >= 100 else ("#F59E0B" if pct >= 85 else "#EF4444")
            html += (f'<div class="r"><div class="top"><span class="n">{lbl}</span><span class="v">{f(v)} / target {f(t)}</span></div>'
                     f'<div class="bot"><div class="bar"><i style="width:{min(pct, 100):.0f}%;background:{col};color:{col}"></i></div>'
                     f'<div class="p">{num(pct, 0)}%</div></div></div>')
        st.html(html + "</div>")
        st.caption("Hijau = target tercapai · kuning = ≥ 85% · merah = di bawah 85%.")

    with b, card_box():
        al = insights(c)
        card_header("Insight otomatis", f"{len(al)} peringatan", "Aturan bisnis Bab I.7.")
        lv = {"danger": ("#DC2626", "#FEE2E2", "#DC2626"), "warning": ("#D97706", "#FEF3C7", "#D97706")}
        icn = {"Low Margin Alert": "trend", "Kitchen Delay Alert": "flame", "Low Stock Alert": "box", "High Waste Alert": "trash",
               "Rating Drop Alert": "msg"}
        html = ""
        for l, t, txt, link, cta in al[:5]:
            c1, bg, c2 = lv[l]
            html += (f'<div class="act"><div class="ai" style="background:{bg}">{icon(icn.get(t, "alert"), c2, 18)}</div>'
                     f'<div class="at"><b style="color:{c2}">{t}</b><span>{txt}</span></div>'
                     f'<a href="/{link}" target="_self" style="color:#2563EB;font-size:12.5px;white-space:nowrap">{cta} →</a></div>')
        st.html(html or '<div class="banner success"><b>Aman.</b> Tidak ada aturan yang terlanggar.</div>')

    with card_box():
        card_header("Pesanan terbaru", "8 terakhir")
        last = c.O.sort_values("order_datetime", ascending=False).head(8)
        tcls = {"Dine-in": "din", "Takeaway": "tak", "Delivery": "del"}
        rows = ""
        for r in last.itertuples():
            pill = ('<span class="st-pill cx">Dibatalkan</span>' if r.status == "Cancelled" else
                    '<span class="st-pill late">Terlambat</span>' if r.is_late else '<span class="st-pill ok">Tepat waktu</span>')
            rows += (f"<tr><td style='white-space:nowrap'>{r.order_datetime:%d/%m %H:%M}</td><td>{r.city}</td>"
                     f'<td><span class="st-pill {tcls[r.order_type]}">{r.order_type}</span></td>'
                     f'<td class="n">Rp{num(r.revenue, 0)}</td><td>{pill}</td></tr>')
        st.html('<div style="overflow-x:auto"><table class="t"><thead><tr><th>Waktu</th><th>Cabang</th><th>Tipe</th>'
                f'<th class="n">Nilai</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>')


# ================================================================== ORDERS & KITCHEN
def orders(c: Ctx):
    banners(insights(c), only=["Kitchen Delay Alert"])
    a, b = st.columns(2, gap="medium")
    with a, card_box():
        card_header("Kapan pesanan paling ramai?", "PB-03", "Rata-rata jumlah pesanan per jam untuk setiap hari.")
        weeks = max(c.n_days / 7, 1)
        hm = c.OC.groupby(["dow", "hour"]).size().div(weeks).unstack(fill_value=0).reindex(range(7), fill_value=0)
        fig = go.Figure(go.Heatmap(
            z=hm.values, x=[f"{h:02d}" for h in hm.columns], y=DAYS_ID, xgap=3, ygap=3,
            colorscale=[[0, "#F8FAFC"], [.35, "#BFDBFE"], [.7, "#FDBA74"], [1, "#EA580C"]],
            text=np.round(hm.values, 1), texttemplate="%{text:.0f}", textfont=dict(size=11, color="#0F172A"),
            hovertemplate="%{y} %{x}<br>%{z:.1f} pesanan rata-rata<extra></extra>",
            colorbar=dict(title=dict(text="pesanan", side="right"), thickness=10, len=.9, outlinewidth=0)))
        fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")
        fig.update_xaxes(ticks="", tickangle=0, tickfont=dict(size=11), type="category", title="Jam")
        chart(style(fig, 330, False))
    with b, card_box():
        card_header("Station mana yang paling lambat?", "PB-05", "Waktu persiapan menurut station paling lambat di pesanan.")
        d = c.OC[c.OC.station.isin(["grill", "wok", "fryer", "bar"])]
        fig = px.box(d, x="station", y="prep_time_min", color="station", color_discrete_map=STATION_COLORS,
                     category_orders={"station": ["grill", "wok", "fryer", "bar"]}, points=False,
                     labels={"station": "", "prep_time_min": "Menit"})
        fig.add_hline(y=LATE_MIN, line_dash="dash", line_color=BRAND["danger"], line_width=1.5,
                      annotation_text="batas 20 mnt", annotation_position="top left", annotation_font_color=BRAND["danger"])
        late = d.groupby("station").is_late.mean().mul(100)
        fig.update_xaxes(ticktext=[f"{s}<br><span style='font-size:11px;color:#6B7280'>{num(late.get(s, 0), 0)}% terlambat</span>"
                                   for s in ["grill", "wok", "fryer", "bar"]], tickvals=["grill", "wok", "fryer", "bar"])
        chart(style(fig, 330, False))
    a, b = st.columns(2, gap="medium")
    with a, card_box():
        card_header("Sebaran waktu persiapan", "", "Batang merah = pesanan terlambat (> 20 menit).")
        bins = np.arange(0, 62, 2)
        h, e = np.histogram(c.OC.prep_time_min.clip(upper=60), bins=bins)
        fig = go.Figure(go.Bar(x=e[:-1] + 1, y=h, width=1.8, marker_color=[BRAND["danger"] if x >= LATE_MIN else BRAND["primary"] for x in e[:-1]],
                               hovertemplate="%{x:.0f} menit: %{y} pesanan<extra></extra>"))
        fig.update_xaxes(title="Menit"); fig.update_yaxes(title="Pesanan")
        chart(style(fig, 300, False))
    with b, card_box():
        card_header("Jam puncak membuat dapur lebih lambat", "PB-06", "Rata-rata waktu persiapan menurut jumlah item.")
        s = c.OC.assign(n=c.OC.n_items.clip(upper=14), Jam=np.where(c.OC.peak, "Jam puncak", "Di luar jam puncak"))
        g = s.groupby(["n", "Jam"]).prep_time_min.mean().reset_index()
        fig = px.line(g, x="n", y="prep_time_min", color="Jam", markers=True,
                      color_discrete_map={"Jam puncak": BRAND["accent"], "Di luar jam puncak": BRAND["sky"]},
                      labels={"n": "Jumlah item dalam pesanan (14 = 14+)", "prep_time_min": "Menit"})
        fig.add_hline(y=LATE_MIN, line_dash="dot", line_color=BRAND["danger"], line_width=1)
        chart(style(fig, 300))
    with card_box():
        card_header("Kepadatan waktu persiapan per station", "Seaborn", "Kurva KDE: grill bergeser paling jauh melewati batas 20 menit.")
        smp = c.OC[c.OC.station.isin(["grill", "wok", "fryer"])]
        smp = smp.sample(min(len(smp), 8000), random_state=1)
        fig2, ax = plt.subplots(figsize=(14, 3), facecolor="#FFFFFF"); ax.set_facecolor("#FFFFFF")
        sns.kdeplot(data=smp, x="prep_time_min", hue="station", palette=STATION_COLORS, fill=True, common_norm=False,
                    alpha=.22, linewidth=1.6, ax=ax, clip=(0, 70))
        sns.move_legend(ax, "upper right", title=None, frameon=False, fontsize=10)
        ax.axvline(LATE_MIN, ls="--", color=BRAND["danger"], lw=1.2)
        ax.set_xlabel("Waktu persiapan (menit)", color=BRAND["muted"]); ax.set_ylabel("")
        ax.tick_params(colors=BRAND["muted"], labelsize=9); ax.set_yticks([]); sns.despine(left=True)
        leg = ax.get_legend()
        if leg:
            [t.set_color("#334155") for t in leg.get_texts()]
        for sp in ax.spines.values(): sp.set_color("#E2E8F0")
        st.pyplot(fig2, width="stretch")


# ================================================================== TABLES
def tables(c: Ctx):
    a, b = st.columns([3, 2], gap="medium")
    with a, card_box():
        card_header("Okupansi meja per jam", "PB-07", "Persentase meja terisi (asumsi satu pesanan dine-in = 60 menit).")
        dn = c.OC[c.OC.order_type == "Dine-in"].groupby(["city", "hour"]).size().reset_index(name="n").merge(c.BR[["city", "n_tables"]])
        dn["occ"] = dn.n / (dn.n_tables * c.n_days) * 100
        fig = px.line(dn, x="hour", y="occ", color="city", markers=True, color_discrete_map=BRANCH_COLORS,
                      labels={"hour": "Jam", "occ": "Okupansi (%)"})
        fig.add_hrect(y0=0, y1=25, fillcolor="rgba(239,68,68,.10)", opacity=1, line_width=0)
        fig.add_hline(y=25, line_dash="dot", line_color=BRAND["neutral"], annotation_text="target 25%", annotation_position="top left")
        fig.update_xaxes(dtick=1, tickformat="02d")
        chart(style(fig, 340))
    with b, card_box():
        card_header("Tipe pesanan per cabang", "PB-04")
        t = c.OC.groupby(["city", "order_type"]).size().reset_index(name="n")
        t["pct"] = t.n / t.groupby("city").n.transform("sum") * 100
        fig = px.bar(t, y="city", x="pct", color="order_type", orientation="h", text=t.pct.map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"Dine-in": BRAND["primary"], "Takeaway": BRAND["sky"], "Delivery": BRAND["accent"]},
                     labels={"city": "", "pct": "% pesanan", "order_type": ""})
        fig.update_traces(textposition="inside", insidetextfont=dict(color="white"))
        chart(style(fig, 340))
    with card_box():
        card_header("Metode pembayaran", "PB-04")
        p = c.OC.payment_method.value_counts().sort_values().reset_index()
        p["pct"] = p["count"] / p["count"].sum() * 100
        fig = px.bar(p, x="count", y="payment_method", orientation="h", color_discrete_sequence=[BRAND["primary"]],
                     text=p.pct.map(lambda v: f"{v:.0f}%"), labels={"count": "Pesanan", "payment_method": ""})
        fig.update_traces(textposition="outside", cliponaxis=False)
        chart(style(fig, 260, False))


# ================================================================== MENU & PROFIT
def menu_profit(c: Ctx):
    banners(insights(c), only=["Low Margin Alert"])
    m = c.IC.groupby(["menu_name", "category", "margin"]).agg(qty=("qty", "sum"), revenue=("revenue", "sum"), cogs=("cogs", "sum")).reset_index()
    m["profit"] = m.revenue - m.cogs
    m["Status"] = np.where(m.margin < .25, "Margin < 25%", "Margin aman")
    cm = {"Margin < 25%": BRAND["danger"], "Margin aman": BRAND["primary"]}
    a, b = st.columns(2, gap="medium")
    with a, card_box():
        card_header("Popularitas vs margin", "PB-11", "Ukuran gelembung = pendapatan. Arahkan kursor untuk nama menu.")
        fig = px.scatter(m, x="qty", y=m.margin * 100, size="revenue", color="Status", hover_name="menu_name",
                         color_discrete_map=cm, size_max=42, labels={"qty": "Porsi terjual", "y": "Margin (%)"},
                         hover_data={"revenue": ":,.0f", "Status": False})
        fig.add_hrect(y0=0, y1=25, fillcolor="rgba(239,68,68,.10)", opacity=1, line_width=0)
        fig.update_yaxes(title="Margin (%)", range=[10, 85])
        chart(style(fig, 400))
    with b, card_box():
        card_header("10 menu dengan pendapatan tertinggi", "PB-02")
        top = m.sort_values("revenue", ascending=False).head(10).sort_values("revenue")
        fig = px.bar(top, x="revenue", y="menu_name", orientation="h", color="Status", color_discrete_map=cm,
                     text=top.revenue.map(rp_short), labels={"revenue": "", "menu_name": ""})
        fig.update_traces(textposition="inside", insidetextanchor="end", textfont=dict(color="#fff", size=12), marker_cornerradius=4)
        fig.update_xaxes(visible=False)
        fig.update_yaxes(categoryorder="total ascending")
        chart(style(fig, 400))
    with card_box():
        sh = m.groupby("Status")[["revenue", "profit"]].sum()
        lo = sh.loc["Margin < 25%"] / sh.sum() * 100 if "Margin < 25%" in sh.index else pd.Series({"revenue": 0, "profit": 0})
        card_header("Menu bermargin tipis: laku, tapi sedikit untungnya", "",
                    f"Menyumbang {num(lo.revenue)}% pendapatan, tetapi hanya {num(lo.profit)}% laba kotor.")
        sh = (sh / sh.sum() * 100).reset_index().melt(id_vars="Status", var_name="U", value_name="pct")
        sh["U"] = sh.U.map({"revenue": "Pendapatan", "profit": "Laba kotor"})
        fig = px.bar(sh, x="pct", y="U", color="Status", orientation="h", text=sh.pct.map(lambda v: f"{num(v)}%"),
                     color_discrete_map=cm, labels={"pct": "", "U": ""}, category_orders={"Status": ["Margin < 25%", "Margin aman"]})
        fig.update_traces(textposition="inside", insidetextfont=dict(color="white"))
        fig.update_xaxes(visible=False)
        chart(style(fig, 200))
    with st.expander("Tabel margin semua menu"):
        st.dataframe(c.menu.assign(margin=(c.menu.margin * 100).round(1)).sort_values("margin")
                     [["menu_name", "category", "station", "price", "food_cost", "margin"]],
                     hide_index=True, width="stretch",
                     column_config={"menu_name": "Menu", "category": "Kategori", "station": "Station",
                                    "price": st.column_config.NumberColumn("Harga", format="Rp%d"),
                                    "food_cost": st.column_config.NumberColumn("Food cost", format="Rp%d"),
                                    "margin": st.column_config.ProgressColumn("Margin (%)", min_value=0, max_value=100, format="%.1f%%")})


# ================================================================== INVENTORY
def inventory(c: Ctx):
    banners(insights(c), only=["Low Stock Alert", "High Waste Alert"])
    a, b = st.columns(2, gap="medium")
    with a, card_box():
        card_header("Bahan dengan limbah terbesar", "PB-09", "Nilai bahan yang terbuang per cabang.")
        w = c.INV.groupby(["item_name", "city"]).waste_val.sum().reset_index()
        order = list(w.groupby("item_name").waste_val.sum().sort_values(ascending=False).index)
        fig = px.bar(w, x="waste_val", y="item_name", color="city", orientation="h", color_discrete_map=BRANCH_COLORS,
                     category_orders={"item_name": order, "city": list(BRANCH_COLORS)}, labels={"waste_val": "Rp", "item_name": ""})
        rp_axis(fig, "x", top=w.groupby("item_name").waste_val.sum().max())
        chart(style(fig, 420))
    with b, card_box():
        items = sorted(c.INV.item_name.unique())
        hc, sc = st.columns([3, 2])
        with hc:
            card_header("Stok akhir harian", "PB-10", "Garis titik = reorder level tiap cabang.")
        item = sc.selectbox("Bahan", items, index=items.index("Udang Vaname"), label_visibility="collapsed")
        s = c.INV[c.INV.item_name == item]
        if c.n_days > 62:
            s = s.set_index("date").groupby([pd.Grouper(freq="W-MON"), "city"]).agg(closing_stock=("closing_stock", "min"),
                                                                                      reorder_level=("reorder_level", "first"), unit=("unit", "first")).reset_index()
        fig = px.line(s, x="date", y="closing_stock", color="city", color_discrete_map=BRANCH_COLORS,
                      labels={"date": "", "closing_stock": f"Stok ({s.unit.iloc[0]})"}, markers=c.n_days <= 62)
        for city in s.city.unique():
            fig.add_hline(y=s[s.city == city].reorder_level.iloc[0], line_dash="dot", line_color=BRANCH_COLORS[city], opacity=.7)
        chart(style(fig, 368))
        if c.n_days > 62:
            st.caption("Periode panjang: ditampilkan stok terendah per minggu.")
    with card_box():
        crit = c.INV[c.INV.closing_stock < c.INV.reorder_level].groupby(["city", "item_name"]).agg(
            kejadian=("date", "count"), habis=("closing_stock", lambda x: int((x == 0).sum())), terakhir=("date", "max")).reset_index()
        card_header("Riwayat stok di bawah reorder level", f"{len(crit)} kombinasi cabang–bahan")
        if len(crit):
            st.dataframe(crit.sort_values("kejadian", ascending=False), hide_index=True, width="stretch",
                         column_config={"city": "Cabang", "item_name": "Bahan", "kejadian": "Hari di bawah reorder",
                                        "habis": "Hari stok habis", "terakhir": st.column_config.DateColumn("Terakhir", format="D MMM YYYY")})
        else:
            st.success("Tidak ada stok kritis pada filter ini.")


# ================================================================== CUSTOMERS & FEEDBACK
@st.cache_data(show_spinner=False)
def wordcloud_png(freqs: tuple, cmap: str):
    from wordcloud import WordCloud
    pal = ["#1D4ED8", "#2563EB", "#0369A1", "#0F766E"] if cmap == "Blues" else ["#B91C1C", "#C2410C", "#DC2626", "#9A3412"]
    wc = WordCloud(width=900, height=380, background_color="#FFFFFF", prefer_horizontal=.95, margin=6, max_font_size=70,
                   random_state=3, color_func=lambda *a, **k: pal[hash(a[0]) % len(pal)]).generate_from_frequencies(dict(freqs))
    fig, ax = plt.subplots(figsize=(9, 3.8), facecolor="#FFFFFF"); ax.imshow(wc, interpolation="bilinear"); ax.axis("off")
    fig.tight_layout(pad=0)
    return fig


def customers(c: Ctx):
    banners(insights(c), only=["Rating Drop Alert"])
    a, b = st.columns(2, gap="medium")
    for col, good, title, cmap in [(a, True, "Yang paling sering dipuji", "Blues"), (b, False, "Yang paling sering dikeluhkan", "Reds")]:
        with col, card_box():
            sub = c.FB[(c.FB.rating >= 4) if good else (c.FB.rating <= 3)]
            card_header(title, "PB-13", f"Word cloud dari {num(len(sub), 0)} ulasan rating {'≥ 4' if good else '≤ 3'}.")
            freqs = Counter(p.strip().lower() for t in sub.comment for p in t.split(","))
            if freqs:
                st.pyplot(wordcloud_png(tuple(freqs.most_common(40)), cmap), width="stretch")
            else:
                st.info("Belum ada ulasan pada filter ini.")
    a, b = st.columns([2, 3], gap="medium")
    with a, card_box():
        card_header("Rating saat terlambat vs tepat waktu", "PB-13")
        r = c.FB.assign(Status=np.where(c.FB.is_late, "Terlambat", "Tepat waktu")).groupby(["Status", "rating"]).size().reset_index(name="n")
        r["pct"] = r.n / r.groupby("Status").n.transform("sum") * 100
        fig = px.bar(r, x="rating", y="pct", color="Status", barmode="group",
                     color_discrete_map={"Terlambat": BRAND["danger"], "Tepat waktu": BRAND["primary"]},
                     labels={"rating": "Rating (bintang)", "pct": "% ulasan"})
        avg = c.FB.groupby("is_late").rating.mean()
        st.html(f'<p class="card-sub">Rata-rata: tepat waktu <b>{num(avg.get(False, np.nan), 2)}</b> · terlambat <b>{num(avg.get(True, np.nan), 2)}</b></p>')
        chart(style(fig, 330))
    with b, card_box():
        card_header("Alur pesanan: tipe → station → hasil", "PB-08", "Lebar aliran = jumlah pesanan.")
        f = pd.concat([c.O[c.O.status == "Cancelled"].assign(W="Dibatalkan"),
                       c.OC.assign(W=np.where(c.OC.is_late, "Terlambat", "Tepat waktu"))])
        f["station"] = f.station.fillna("lainnya").map(lambda s: f"Station {s}")
        labels, src, tgt, val = [], [], [], []
        def ix(x):
            if x not in labels:
                labels.append(x)
            return labels.index(x)
        for c1, c2 in [("order_type", "station"), ("station", "W")]:
            for (x, y), v in f.groupby([c1, c2]).size().items():
                src.append(ix(str(x))); tgt.append(ix(str(y))); val.append(int(v))
        col = {"Terlambat": BRAND["danger"], "Tepat waktu": BRAND["success"], "Dibatalkan": "#9AA5B1",
               **{f"Station {k}": v for k, v in STATION_COLORS.items()}}
        fig = go.Figure(go.Sankey(node=dict(label=labels, pad=16, thickness=14, line=dict(width=0),
                                            color=[col.get(l, BRAND["primary"]) for l in labels]),
                                  link=dict(source=src, target=tgt, value=val,
                                            color=["rgba(220,38,38,.22)" if labels[t] == "Terlambat" else "rgba(100,116,139,.16)" for t in tgt])))
        fig.update_traces(textfont=dict(color="#0F172A", size=12))
        chart(style(fig, 370, False))


# ================================================================== BRANCH MAP
def branch_map(c: Ctx):
    pf = c.OC.groupby("city").agg(revenue=("revenue", "sum"), cogs=("cogs", "sum"), late=("is_late", "mean"), n=("order_id", "count")).reset_index()
    pf["profit"] = pf.revenue - pf.cogs
    a, b = st.columns([3, 2], gap="medium")
    with a, card_box():
        card_header("Peta cabang Crevettes", "PB-12", "Google Maps asli per cabang, atau semua pin sekaligus.")
        st.segmented_control("Latar peta", ["Google Maps", "Semua pin", "Offline"], default="Google Maps", key="map_pg_mode",
                             label_visibility="collapsed")
        map_widget(c, 500, "map_pg")
    with b:
        with card_box():
            card_header("Daftar cabang", "klik peta atau sidebar")
            branch_list(c)
            if st.session_state.get("branch") != "Semua cabang":
                if st.button("Tampilkan semua cabang", icon=":material/storefront:", width="stretch", key="all_pg"):
                    st.session_state["_pending_branch"] = "Semua cabang"
                    st.rerun()
        with card_box():
            card_header("Pendapatan & laba kotor", "")
            pm = pf.melt(id_vars="city", value_vars=["revenue", "profit"], var_name="U", value_name="Rp")
            pm["U"] = pm.U.map({"revenue": "Pendapatan", "profit": "Laba kotor"})
            fig = px.bar(pm, x="city", y="Rp", color="U", barmode="group", color_discrete_sequence=["#10B981", "#3B82F6"],
                         labels={"city": "", "Rp": ""}, category_orders={"city": list(BRANCH_COLORS)})
            fig.update_traces(marker_cornerradius=6)
            rp_axis(fig, "y")
            chart(style(fig, 250))
    with card_box():
        card_header("Asal kota pelanggan", "", "Jumlah pesanan menurut kota asal pelanggan dan cabang tujuan.")
        cc = c.OC[c.OC.customer_city != "Tidak diketahui"].groupby(["customer_city", "city"]).size().reset_index(name="n")
        fig = px.bar(cc, x="n", y="customer_city", color="city", orientation="h", color_discrete_map=BRANCH_COLORS,
                     labels={"n": "Pesanan", "customer_city": ""}, category_orders={"city": list(BRANCH_COLORS)})
        fig.update_yaxes(categoryorder="total ascending")
        chart(style(fig, 320))
