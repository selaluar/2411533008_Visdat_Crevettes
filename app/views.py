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
                  delta_pill, insights, kpi_card, num, rp, rp_short, style)

GRAN_TXT = {"D": "harian", "W": "mingguan", "M": "bulanan"}
DAYS_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def period_series(c: Ctx, df, col, how="sum", by="city"):
    g = df.set_index("date").groupby([pd.Grouper(freq={"D": "D", "W": "W-MON", "M": "MS"}[c.gran], label="left", closed="left"), by])[col]
    return (g.sum() if how == "sum" else g.mean()).reset_index()


def fmt_date(d):
    return f"{d.day} {BULAN[d.month-1]} {d.year}"


# ================================================================== OVERVIEW
def overview(c: Ctx):
    K, P = c.K, c.Kprev or {}
    nd = c.n_days
    cards = [
        ("Total Pendapatan", rp(K["rev"]), "wallet", "#EAF2F8", BRAND["primary"], delta_pill(K["rev"], P.get("rev")),
         f"≥ {rp(TARGETS['rev_day'] * len(c.cities) / 3)}/hari", K["rev"] / nd >= TARGETS["rev_day"] * len(c.cities) / 3),
        ("Total Pesanan", num(K["orders"], 0), "receipt", "#FDEFE9", BRAND["accent_dark"], delta_pill(K["orders"], P.get("orders")),
         f"≥ {num(TARGETS['orders_day'] * len(c.cities) / 3, 0)}/hari", K["orders"] / nd >= TARGETS["orders_day"] * len(c.cities) / 3),
        ("Waktu Persiapan", f"{num(K['prep'])} mnt", "clock", "#EEF4FB", BRAND["sky"],
         delta_pill(K["prep"], P.get("prep"), good_up=False), "≤ 15 mnt", K["prep"] <= TARGETS["prep"]),
        ("Pesanan Terlambat", f"{num(K['late'])}%", "alert", "#FDECEC", BRAND["danger"],
         delta_pill(K["late"], P.get("late"), good_up=False, unit="pt"), "< 20%", K["late"] < TARGETS["late"]),
        ("Okupansi Meja", f"{num(K['occ'])}%", "table", "#F3EEFA", "#6D4AA8", delta_pill(K["occ"], P.get("occ"), unit="pt"),
         "≥ 25%", K["occ"] >= TARGETS["occ"]),
        ("Margin Laba Kotor", f"{num(K['margin'])}%", "trend", "#E7F5EC", BRAND["success"],
         delta_pill(K["margin"], P.get("margin"), unit="pt"), "≥ 50%", K["margin"] >= TARGETS["margin"]),
        ("Limbah Bahan", f"{num(K['waste'])}%", "trash", "#FFF4E0", BRAND["warning"],
         delta_pill(K["waste"], P.get("waste"), good_up=False, unit="pt"), "≤ 4%", K["waste"] <= TARGETS["waste"]),
        ("Rating Pelanggan", f"{num(K['rating'], 2)}", "star", "#FFF8DB", "#B98900",
         delta_pill(K["rating"], P.get("rating")), "≥ 4,0", K["rating"] >= TARGETS["rating"]),
    ]
    for row in (cards[:4], cards[4:]):
        cols = st.columns(4, gap="small")
        for col, cd in zip(cols, row):
            col.html(kpi_card(*cd))

    left, right = st.columns([2, 1], gap="medium")
    with left, st.container(border=True):
        card_header(f"Tren pendapatan {GRAN_TXT[c.gran]}", "PB-01", "Pendapatan pesanan selesai per cabang.")
        s = period_series(c, c.OC, "revenue")
        fig = px.area(s, x="date", y="revenue", color="city", color_discrete_map=BRANCH_COLORS,
                      labels={"date": "", "revenue": "Pendapatan (Rp)", "city": "Cabang"})
        fig.update_traces(line=dict(width=2), opacity=.9)
        fig.update_yaxes(tickprefix="Rp", tickformat="~s")
        chart(style(fig, 330))
    with right, st.container(border=True, height=420):
        al = insights(c)
        card_header("Insight otomatis", f"{len(al)} peringatan", "Dari aturan bisnis Bab I.7.")
        if al:
            banners(al)
        else:
            banners([], only=["-"])

    a, b = st.columns([1, 1], gap="medium")
    with a, st.container(border=True):
        card_header("Pendapatan per kategori menu", "PB-02")
        cat = c.IC.groupby("category").revenue.sum().sort_values().reset_index()
        fig = px.bar(cat, x="revenue", y="category", orientation="h", labels={"revenue": "", "category": ""},
                     color_discrete_sequence=[BRAND["primary"]], text=cat.revenue.map(rp_short))
        fig.update_traces(textposition="outside", cliponaxis=False, marker_line_width=0)
        fig.update_xaxes(visible=False, range=[0, cat.revenue.max() * 1.25])
        chart(style(fig, 300, False))
    with b, st.container(border=True):
        card_header("Ringkasan cabang", "PB-12")
        g = c.OC.groupby("city").agg(rev=("revenue", "sum"), n=("order_id", "count"), late=("is_late", "mean"))
        rt = c.FB.groupby("city").rating.mean()
        html = '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px">'
        for city in [x for x in BRANCH_COLORS if x in g.index]:
            r = g.loc[city]
            name = c.br.set_index("city").branch_name[city]
            html += (f'<div class="bcard" style="--c:{BRANCH_COLORS[city]}"><div class="nm">{name}</div><div class="ct">{city}</div>'
                     f'<div class="rw"><span>Omzet</span><b>{rp(r.rev).replace(" miliar", " M")}</b></div>'
                     f'<div class="rw"><span>Pesanan</span><b>{num(r.n, 0)}</b></div>'
                     f'<div class="rw"><span>Terlambat</span><b>{num(r.late * 100)}%</b></div>'
                     f'<div class="rw"><span>Rating</span><b>{num(rt.get(city, np.nan), 2)}</b></div></div>')
        st.html(html + "</div>")

    with st.container(border=True):
        card_header("Pesanan terbaru", "8 terakhir pada filter ini")
        last = c.O.sort_values("order_datetime", ascending=False).head(8)
        rows = ""
        for r in last.itertuples():
            if r.status == "Cancelled":
                pill = '<span class="st-pill cx">Dibatalkan</span>'
            elif r.is_late:
                pill = '<span class="st-pill late">Terlambat</span>'
            else:
                pill = '<span class="st-pill ok">Tepat waktu</span>'
            rows += (f"<tr><td>{r.order_id}</td><td>{r.order_datetime:%d/%m %H:%M}</td><td>{r.city}</td><td>{r.order_type}</td>"
                     f'<td class="n">{num(r.prep_time_min)} mnt</td><td class="n">Rp{num(r.revenue, 0)}</td><td>{pill}</td></tr>')
        st.html('<div style="overflow-x:auto"><table class="t"><thead><tr><th>ID</th><th>Waktu</th><th>Cabang</th><th>Tipe</th>'
                f'<th class="n">Persiapan</th><th class="n">Nilai</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>')


# ================================================================== ORDERS & KITCHEN
def orders(c: Ctx):
    banners(insights(c), only=["Kitchen Delay Alert"])
    a, b = st.columns(2, gap="medium")
    with a, st.container(border=True):
        card_header("Kapan pesanan paling ramai?", "PB-03", "Rata-rata jumlah pesanan per jam untuk setiap hari.")
        weeks = max(c.n_days / 7, 1)
        hm = c.OC.groupby(["dow", "hour"]).size().div(weeks).unstack(fill_value=0).reindex(range(7), fill_value=0)
        fig = go.Figure(go.Heatmap(
            z=hm.values, x=[f"{h:02d}" for h in hm.columns], y=DAYS_ID, xgap=3, ygap=3,
            colorscale=[[0, "#FFF6F1"], [.35, "#F8C3AE"], [.7, BRAND["accent"]], [1, "#9A2E0C"]],
            text=np.round(hm.values, 1), texttemplate="%{text:.0f}", textfont=dict(size=11),
            hovertemplate="%{y} %{x}<br>%{z:.1f} pesanan rata-rata<extra></extra>",
            colorbar=dict(title=dict(text="pesanan", side="right"), thickness=10, len=.9, outlinewidth=0)))
        fig.update_yaxes(autorange="reversed", showgrid=False, ticks="")
        fig.update_xaxes(ticks="", tickangle=0, tickfont=dict(size=11), type="category", title="Jam")
        chart(style(fig, 330, False))
    with b, st.container(border=True):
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
    with a, st.container(border=True):
        card_header("Sebaran waktu persiapan", "", "Batang merah = pesanan terlambat (> 20 menit).")
        bins = np.arange(0, 62, 2)
        h, e = np.histogram(c.OC.prep_time_min.clip(upper=60), bins=bins)
        fig = go.Figure(go.Bar(x=e[:-1] + 1, y=h, width=1.8, marker_color=[BRAND["danger"] if x >= LATE_MIN else BRAND["primary"] for x in e[:-1]],
                               hovertemplate="%{x:.0f} menit: %{y} pesanan<extra></extra>"))
        fig.update_xaxes(title="Menit"); fig.update_yaxes(title="Pesanan")
        chart(style(fig, 300, False))
    with b, st.container(border=True):
        card_header("Jam puncak membuat dapur lebih lambat", "PB-06", "Rata-rata waktu persiapan menurut jumlah item.")
        s = c.OC.assign(n=c.OC.n_items.clip(upper=14), Jam=np.where(c.OC.peak, "Jam puncak", "Di luar jam puncak"))
        g = s.groupby(["n", "Jam"]).prep_time_min.mean().reset_index()
        fig = px.line(g, x="n", y="prep_time_min", color="Jam", markers=True,
                      color_discrete_map={"Jam puncak": BRAND["accent"], "Di luar jam puncak": BRAND["sky"]},
                      labels={"n": "Jumlah item dalam pesanan (14 = 14+)", "prep_time_min": "Menit"})
        fig.add_hline(y=LATE_MIN, line_dash="dot", line_color=BRAND["danger"], line_width=1)
        chart(style(fig, 300))
    with st.container(border=True):
        card_header("Kepadatan waktu persiapan per station", "Seaborn", "Kurva KDE: grill bergeser paling jauh melewati batas 20 menit.")
        smp = c.OC[c.OC.station.isin(["grill", "wok", "fryer"])]
        smp = smp.sample(min(len(smp), 8000), random_state=1)
        fig2, ax = plt.subplots(figsize=(14, 3))
        sns.kdeplot(data=smp, x="prep_time_min", hue="station", palette=STATION_COLORS, fill=True, common_norm=False,
                    alpha=.22, linewidth=1.6, ax=ax, clip=(0, 70))
        sns.move_legend(ax, "upper right", title=None, frameon=False, fontsize=10)
        ax.axvline(LATE_MIN, ls="--", color=BRAND["danger"], lw=1.2)
        ax.set_xlabel("Waktu persiapan (menit)", color=BRAND["muted"]); ax.set_ylabel("")
        ax.tick_params(colors=BRAND["muted"], labelsize=9); ax.set_yticks([]); sns.despine(left=True)
        st.pyplot(fig2, width="stretch")


# ================================================================== TABLES
def tables(c: Ctx):
    a, b = st.columns([3, 2], gap="medium")
    with a, st.container(border=True):
        card_header("Okupansi meja per jam", "PB-07", "Persentase meja terisi (asumsi satu pesanan dine-in = 60 menit).")
        dn = c.OC[c.OC.order_type == "Dine-in"].groupby(["city", "hour"]).size().reset_index(name="n").merge(c.BR[["city", "n_tables"]])
        dn["occ"] = dn.n / (dn.n_tables * c.n_days) * 100
        fig = px.line(dn, x="hour", y="occ", color="city", markers=True, color_discrete_map=BRANCH_COLORS,
                      labels={"hour": "Jam", "occ": "Okupansi (%)"})
        fig.add_hrect(y0=0, y1=25, fillcolor="#FDECEC", opacity=.45, line_width=0)
        fig.add_hline(y=25, line_dash="dot", line_color=BRAND["neutral"], annotation_text="target 25%", annotation_position="top left")
        fig.update_xaxes(dtick=1, tickformat="02d")
        chart(style(fig, 340))
    with b, st.container(border=True):
        card_header("Tipe pesanan per cabang", "PB-04")
        t = c.OC.groupby(["city", "order_type"]).size().reset_index(name="n")
        t["pct"] = t.n / t.groupby("city").n.transform("sum") * 100
        fig = px.bar(t, y="city", x="pct", color="order_type", orientation="h", text=t.pct.map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"Dine-in": BRAND["primary"], "Takeaway": BRAND["sky"], "Delivery": BRAND["accent"]},
                     labels={"city": "", "pct": "% pesanan", "order_type": ""})
        fig.update_traces(textposition="inside", insidetextfont=dict(color="white"))
        chart(style(fig, 340))
    with st.container(border=True):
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
    with a, st.container(border=True):
        card_header("Popularitas vs margin", "PB-11", "Ukuran gelembung = pendapatan. Arahkan kursor untuk nama menu.")
        fig = px.scatter(m, x="qty", y=m.margin * 100, size="revenue", color="Status", hover_name="menu_name",
                         color_discrete_map=cm, size_max=42, labels={"qty": "Porsi terjual", "y": "Margin (%)"},
                         hover_data={"revenue": ":,.0f", "Status": False})
        fig.add_hrect(y0=0, y1=25, fillcolor="#FDECEC", opacity=.5, line_width=0)
        fig.update_yaxes(title="Margin (%)", range=[10, 85])
        chart(style(fig, 400))
    with b, st.container(border=True):
        card_header("10 menu dengan pendapatan tertinggi", "PB-02")
        top = m.sort_values("revenue", ascending=False).head(10).sort_values("revenue")
        fig = px.bar(top, x="revenue", y="menu_name", orientation="h", color="Status", color_discrete_map=cm,
                     text=top.revenue.map(rp_short), labels={"revenue": "", "menu_name": ""})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(visible=False, range=[0, top.revenue.max() * 1.3])
        fig.update_yaxes(categoryorder="total ascending")
        chart(style(fig, 400))
    with st.container(border=True):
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
    with a, st.container(border=True):
        card_header("Bahan dengan limbah terbesar", "PB-09", "Nilai bahan yang terbuang per cabang.")
        w = c.INV.groupby(["item_name", "city"]).waste_val.sum().reset_index()
        order = list(w.groupby("item_name").waste_val.sum().sort_values(ascending=False).index)
        fig = px.bar(w, x="waste_val", y="item_name", color="city", orientation="h", color_discrete_map=BRANCH_COLORS,
                     category_orders={"item_name": order, "city": list(BRANCH_COLORS)}, labels={"waste_val": "Rp", "item_name": ""})
        fig.update_xaxes(tickprefix="Rp", tickformat="~s")
        chart(style(fig, 420))
    with b, st.container(border=True):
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
    with st.container(border=True):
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
    pal = ["#0B3C5D", "#1F5F8B", "#2F7DAF", "#5FA8C8"] if cmap == "Blues" else ["#9A2E0C", "#C2410C", "#E8603C", "#C53030"]
    wc = WordCloud(width=900, height=380, background_color="white", prefer_horizontal=.95, margin=6, max_font_size=70,
                   random_state=3, color_func=lambda *a, **k: pal[hash(a[0]) % len(pal)]).generate_from_frequencies(dict(freqs))
    fig, ax = plt.subplots(figsize=(9, 3.8)); ax.imshow(wc, interpolation="bilinear"); ax.axis("off")
    fig.tight_layout(pad=0)
    return fig


def customers(c: Ctx):
    banners(insights(c), only=["Rating Drop Alert"])
    a, b = st.columns(2, gap="medium")
    for col, good, title, cmap in [(a, True, "Yang paling sering dipuji", "Blues"), (b, False, "Yang paling sering dikeluhkan", "Reds")]:
        with col, st.container(border=True):
            sub = c.FB[(c.FB.rating >= 4) if good else (c.FB.rating <= 3)]
            card_header(title, "PB-13", f"Word cloud dari {num(len(sub), 0)} ulasan rating {'≥ 4' if good else '≤ 3'}.")
            freqs = Counter(p.strip().lower() for t in sub.comment for p in t.split(","))
            if freqs:
                st.pyplot(wordcloud_png(tuple(freqs.most_common(40)), cmap), width="stretch")
            else:
                st.info("Belum ada ulasan pada filter ini.")
    a, b = st.columns([2, 3], gap="medium")
    with a, st.container(border=True):
        card_header("Rating saat terlambat vs tepat waktu", "PB-13")
        r = c.FB.assign(Status=np.where(c.FB.is_late, "Terlambat", "Tepat waktu")).groupby(["Status", "rating"]).size().reset_index(name="n")
        r["pct"] = r.n / r.groupby("Status").n.transform("sum") * 100
        fig = px.bar(r, x="rating", y="pct", color="Status", barmode="group",
                     color_discrete_map={"Terlambat": BRAND["danger"], "Tepat waktu": BRAND["primary"]},
                     labels={"rating": "Rating (bintang)", "pct": "% ulasan"})
        avg = c.FB.groupby("is_late").rating.mean()
        st.html(f'<p class="card-sub">Rata-rata: tepat waktu <b>{num(avg.get(False, np.nan), 2)}</b> · terlambat <b>{num(avg.get(True, np.nan), 2)}</b></p>')
        chart(style(fig, 330))
    with b, st.container(border=True):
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
                                            color=["rgba(197,48,48,.18)" if labels[t] == "Terlambat" else "rgba(11,60,93,.10)" for t in tgt])))
        chart(style(fig, 370, False))


# ================================================================== BRANCH MAP
def branch_map(c: Ctx):
    pf = c.OC.groupby("city").agg(revenue=("revenue", "sum"), cogs=("cogs", "sum"), late=("is_late", "mean"), n=("order_id", "count")).reset_index()
    pf["profit"] = pf.revenue - pf.cogs
    pf = pf.merge(c.br, on="city")
    pf["Pendapatan"] = pf.revenue.map(rp_short); pf["Laba kotor"] = pf.profit.map(rp_short); pf["Terlambat"] = (pf.late * 100).map(lambda v: f"{num(v)}%")
    a, b = st.columns([3, 2], gap="medium")
    with a, st.container(border=True):
        hc, sc = st.columns([3, 2])
        with hc:
            card_header("Lokasi dan kinerja cabang", "PB-12", "Ukuran lingkaran = pendapatan.")
        base = sc.segmented_control("Latar", ["Peta jalan", "Polos"], default="Peta jalan", label_visibility="collapsed")
        mstyle = "carto-positron" if base != "Polos" else "white-bg"
        fn = getattr(px, "scatter_map", None)
        kw = dict(lat="latitude", lon="longitude", size="revenue", color="city", color_discrete_map=BRANCH_COLORS,
                  hover_name="branch_name", hover_data={"latitude": False, "longitude": False, "revenue": False, "city": False,
                                                         "Pendapatan": True, "Laba kotor": True, "Terlambat": True},
                  size_max=48, zoom=8.2, center=dict(lat=-0.62, lon=100.26))
        fig = fn(pf, map_style=mstyle, **kw) if fn else px.scatter_mapbox(pf, mapbox_style=mstyle, **kw)
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
        chart(style(fig, 440, False))
        st.caption("Latar peta jalan butuh internet (OpenStreetMap/CARTO).")
    with b, st.container(border=True):
        card_header("Pendapatan dan laba kotor", "")
        pm = pf.melt(id_vars="city", value_vars=["revenue", "profit"], var_name="U", value_name="Rp")
        pm["U"] = pm.U.map({"revenue": "Pendapatan", "profit": "Laba kotor"})
        fig = px.bar(pm, x="city", y="Rp", color="U", barmode="group", color_discrete_sequence=[BRAND["primary"], BRAND["accent"]],
                     labels={"city": "", "Rp": ""}, category_orders={"city": list(BRANCH_COLORS)})
        fig.update_yaxes(tickprefix="Rp", tickformat="~s")
        chart(style(fig, 470))
    with st.container(border=True):
        card_header("Asal kota pelanggan", "", "Jumlah pesanan menurut kota asal pelanggan dan cabang tujuan.")
        cc = c.OC[c.OC.customer_city != "Tidak diketahui"].groupby(["customer_city", "city"]).size().reset_index(name="n")
        fig = px.bar(cc, x="n", y="customer_city", color="city", orientation="h", color_discrete_map=BRANCH_COLORS,
                     labels={"n": "Pesanan", "customer_city": ""}, category_orders={"city": list(BRANCH_COLORS)})
        fig.update_yaxes(categoryorder="total ascending")
        chart(style(fig, 320))
