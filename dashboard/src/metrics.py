"""Metrik turunan dan KPI dasar (nilai awal untuk Bab I.6 dan bukti Bab I.2)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "data" / "clean"
LATE_MIN = 20          # batas pesanan terlambat (menit)
DINE_MIN = 60          # asumsi lama satu meja terpakai (menit)


def load():
    o = pd.read_csv(C / "orders.csv", parse_dates=["order_datetime"])
    it = pd.read_csv(C / "order_items.csv")
    m = pd.read_csv(C / "menu.csv")
    m["margin"] = (m.price - m.food_cost) / m.price
    it = it.merge(m[["menu_id", "menu_name", "category", "station", "food_cost", "margin"]], on="menu_id")
    it["revenue"] = it.qty * it.unit_price
    it["cogs"] = it.qty * it.food_cost
    o["is_late"] = o.prep_time_min > LATE_MIN
    return dict(orders=o, items=it, menu=m,
                branches=pd.read_csv(C / "branches.csv"),
                inv=pd.read_csv(C / "inventory_daily.csv", parse_dates=["date"]),
                fb=pd.read_csv(C / "feedback.csv"))


def kpis(d):
    o = d["orders"][d["orders"].status == "Completed"]
    it = d["items"][d["items"].order_id.isin(o.order_id)]
    inv, br = d["inv"], d["branches"]
    rev, cogs = it.revenue.sum(), it.cogs.sum()
    days = o.order_datetime.dt.date.nunique()
    seat_hours = (br.n_tables * (br.close_hour - br.open_hour)).sum() * days
    occ = (o.order_type == "Dine-in").sum() * DINE_MIN / 60 / seat_hours
    waste_val = (inv.wasted * inv.unit_cost).sum()
    return {
        "Total Revenue (Rp)": rev,
        "Total Orders": len(o),
        "Avg. Order Value (Rp)": rev / len(o),
        "Avg. Preparation Time (mnt)": o.prep_time_min.mean(),
        "Delayed Orders (%)": o.is_late.mean() * 100,
        "Occupancy Rate (%)": occ * 100,
        "Gross Profit Margin (%)": (rev - cogs) / rev * 100,
        "Food Waste (% nilai bahan terpakai)": waste_val / ((inv.used + inv.wasted) * inv.unit_cost).sum() * 100,
        "Food Waste (Rp)": waste_val,
        "Avg. Rating": d["fb"].rating.mean(),
    }


if __name__ == "__main__":
    d = load()
    for k, v in kpis(d).items():
        print(f"{k:38s} {v:,.2f}")
    o, it, inv = d["orders"], d["items"], d["inv"]
    oc = o[o.status == "Completed"]
    print("\nPeriode:", o.order_datetime.min(), "->", o.order_datetime.max())
    print("Cancel rate %:", round((o.status == "Cancelled").mean() * 100, 2))
    # keterlambatan per station paling lambat di pesanan
    slow = it.assign(rank=it.station.map({"grill": 5, "wok": 4, "fryer": 3, "bar": 2, "cold": 1})) \
             .sort_values("rank").groupby("order_id").station.last()
    oc = oc.assign(station=oc.order_id.map(slow), hour=oc.order_datetime.dt.hour,
                   peak=oc.order_datetime.dt.hour.isin([12, 13, 18, 19, 20]))
    print("\nLate % per station:\n", oc.groupby("station").is_late.mean().mul(100).round(1))
    print("\nLate % peak vs non-peak:\n", oc.groupby("peak").is_late.mean().mul(100).round(1))
    print("\nAvg prep per station:\n", oc.groupby("station").prep_time_min.mean().round(1))
    print("\nLate % per branch x type:\n", oc.pivot_table(index="branch_id", columns="order_type", values="is_late", aggfunc="mean").mul(100).round(1))
    print("\nOrders per branch:\n", oc.groupby("branch_id").size())
    print("\nRevenue per branch:\n", it[it.order_id.isin(oc.order_id)].merge(o[["order_id", "branch_id"]]).groupby("branch_id").revenue.sum())
    m = d["menu"].sort_values("margin")
    print("\nMenu margin <25%:\n", m[m.margin < .25][["menu_name", "price", "food_cost", "margin"]])
    itc = it[it.order_id.isin(oc.order_id)]
    low = itc[itc.margin < .25]
    print("Share revenue menu margin<25%:", round(low.revenue.sum() / itc.revenue.sum() * 100, 1),
          " share gross profit:", round((low.revenue - low.cogs).sum() / (itc.revenue - itc.cogs).sum() * 100, 1))
    inv["waste_val"] = inv.wasted * inv.unit_cost
    inv["use_val"] = (inv.used + inv.wasted) * inv.unit_cost
    g = inv.groupby("branch_id")[["waste_val", "use_val"]].sum()
    print("\nWaste per branch:\n", g.assign(pct=g.waste_val / g.use_val * 100).round(1))
    crit = inv[inv.closing_stock < inv.reorder_level]
    print("\nStock kritis (closing<reorder) baris per branch:\n", crit.groupby("branch_id").size())
    zero = inv[inv.closing_stock == 0]
    print("Stock habis (0) per branch:\n", zero.groupby("branch_id").size())
    fb = d["fb"].merge(o[["order_id", "is_late", "branch_id"]])
    print("\nRating late vs on-time:\n", fb.groupby("is_late").rating.mean().round(2))
    print("Rating per branch:\n", fb.groupby("branch_id").rating.mean().round(2))
    print("Hari:", oc.order_datetime.dt.normalize().nunique())
    m = oc.assign(bulan=oc.order_datetime.dt.to_period("M")).merge(it.groupby("order_id").revenue.sum().reset_index())
    print("\nRevenue per bulan (jt):\n", (m.groupby("bulan").revenue.sum() / 1e6).round(1))
    nd = oc.order_datetime.dt.normalize()
    wk = nd.dt.dayofweek >= 5
    dow = oc.groupby(wk).size() / nd.groupby(wk).nunique()
    print("\nAvg orders/day weekday vs weekend:\n", dow.round(1))
    print("\nOrders per hour (avg/day):\n", (oc.groupby("hour").size() / nd.nunique()).round(1))
