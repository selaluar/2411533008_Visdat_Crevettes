"""
Generator dataset sintetis Crevettes Seafood Bistro.
Proyek Akhir Visualisasi Data (DIF61143) - Arya Pratama Hendri (2411533008)

Periode: 1 September 2025 - 29 November 2026 (455 hari, 3 cabang).
Menghasilkan 8 tabel berelasi di data/raw/:
  branches, menu, tables, staff, orders, order_items, inventory_daily, feedback

Pola realistis yang sengaja ditanam (untuk ditemukan lewat visualisasi):
  - Jam puncak makan siang (12-13) dan makan malam (18-20); akhir pekan lebih ramai.
  - Musiman: libur akhir tahun, Ramadan (siang sepi, buka puasa ramai), libur Lebaran,
    libur sekolah Juni-Juli; Bukittinggi paling melonjak saat musim wisata.
  - Pertumbuhan pelanggan perlahan sepanjang periode.
  - Station "grill" paling lambat, makin lambat saat jam puncak.
  - Beberapa menu premium (kepiting, lobster, udang galah) bermargin < 25%.
  - Cabang Bukittinggi jauh dari laut -> limbah seafood paling tinggi, pasokan sering telat.
  - Pesanan delivery di Pariaman paling sering terlambat.

Data kotor disuntikkan ke data mentah (nilai kosong, duplikat, format tanggal campur,
label tidak konsisten, outlier, qty berupa teks) sebagai bahan Bab IV.4.

Jalankan:  python src/generate_data.py   (sekitar 1 menit)
"""
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2411533008 % (2**32)
rng = np.random.default_rng(SEED)

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

START, END = pd.Timestamp("2025-09-01"), pd.Timestamp("2026-11-29")
DAYS = pd.date_range(START, END, freq="D")

# ---------------------------------------------------------------- branches
branches = pd.DataFrame([
    ("BR01", "Crevettes Pantai Purus", "Padang",      -0.9318, 100.3516, 20, 10, 22),
    ("BR02", "Crevettes Gandoriah",    "Pariaman",    -0.6262, 100.1158, 14, 10, 22),
    ("BR03", "Crevettes Jam Gadang",   "Bukittinggi", -0.3050, 100.3693, 12, 10, 22),
], columns=["branch_id", "branch_name", "city", "latitude", "longitude", "n_tables", "open_hour", "close_hour"])
BRANCH_W = {"BR01": 1.0, "BR02": 0.62, "BR03": 0.55}

# ---------------------------------------------------------------- menu
menu = pd.DataFrame([
    ("M01", "Udang Bakar Madu", "Udang", "grill", 68000, 36000),
    ("M02", "Udang Saus Padang", "Udang", "wok", 72000, 41000),
    ("M03", "Udang Goreng Tepung", "Udang", "fryer", 58000, 27000),
    ("M04", "Udang Galah Bakar", "Udang", "grill", 145000, 112000),
    ("M05", "Crevettes à l'Ail (Udang Bawang Putih)", "Udang", "wok", 78000, 40000),
    ("M06", "Ikan Kakap Bakar", "Ikan", "grill", 95000, 58000),
    ("M07", "Ikan Nila Goreng Sambal Lado", "Ikan", "fryer", 52000, 22000),
    ("M08", "Gulai Kepala Ikan", "Ikan", "wok", 88000, 49000),
    ("M09", "Cumi Goreng Tepung", "Cumi & Kerang", "fryer", 55000, 24000),
    ("M10", "Cumi Bakar Kecap", "Cumi & Kerang", "grill", 62000, 33000),
    ("M11", "Kerang Hijau Saus Tiram", "Cumi & Kerang", "wok", 48000, 21000),
    ("M12", "Kepiting Saus Padang", "Kepiting & Lobster", "wok", 185000, 146000),
    ("M13", "Kepiting Lada Hitam", "Kepiting & Lobster", "wok", 185000, 141000),
    ("M14", "Lobster Thermidor", "Kepiting & Lobster", "grill", 325000, 262000),
    ("M15", "Nasi Putih", "Nasi & Pendamping", "cold", 8000, 2500),
    ("M16", "Nasi Goreng Seafood", "Nasi & Pendamping", "wok", 45000, 19000),
    ("M17", "Kentang Goreng", "Nasi & Pendamping", "fryer", 25000, 8000),
    ("M18", "Tumis Kangkung", "Nasi & Pendamping", "wok", 22000, 7000),
    ("M19", "Es Teh Manis", "Minuman", "bar", 10000, 2500),
    ("M20", "Es Jeruk", "Minuman", "bar", 15000, 4500),
    ("M21", "Kelapa Muda", "Minuman", "bar", 22000, 9000),
    ("M22", "Teh Talua", "Minuman", "bar", 18000, 6000),
    ("M23", "Pisang Bakar Coklat Keju", "Dessert", "grill", 28000, 10000),
    ("M24", "Es Campur Crevettes", "Dessert", "bar", 26000, 9500),
], columns=["menu_id", "menu_name", "category", "station", "price", "food_cost"])
PRICE = dict(zip(menu.menu_id, menu.price))
STATION = dict(zip(menu.menu_id, menu.station))
pop = {"M01": 9, "M02": 8, "M03": 10, "M04": 2.5, "M05": 5, "M06": 5, "M07": 7, "M08": 4, "M09": 8, "M10": 5,
       "M11": 5, "M12": 3, "M13": 2.5, "M14": 1, "M15": 18, "M16": 7, "M17": 6, "M18": 6, "M19": 16, "M20": 9,
       "M21": 7, "M22": 5, "M23": 4, "M24": 4}
GROUPS = {"main": [m for m in menu.menu_id if menu.set_index("menu_id").category[m] not in ("Minuman", "Dessert", "Nasi & Pendamping")],
          "side": ["M15", "M16", "M17", "M18"], "drink": ["M19", "M20", "M21", "M22"], "dessert": ["M23", "M24"]}
GP = {g: np.array([pop[i] for i in ids]) / sum(pop[i] for i in ids) for g, ids in GROUPS.items()}


def pick(g, k):
    return rng.choice(GROUPS[g], size=k, p=GP[g])


# ---------------------------------------------------------------- tables & staff
t_rows = []
for b in branches.itertuples():
    for n in range(1, b.n_tables + 1):
        cap = int(rng.choice([2, 4, 4, 6, 8], p=[.25, .35, .15, .15, .10]))
        t_rows.append((f"{b.branch_id}-T{n:02d}", b.branch_id, cap, "Outdoor" if n > b.n_tables * .65 else "Indoor"))
tables = pd.DataFrame(t_rows, columns=["table_id", "branch_id", "capacity", "area"])
TABLES = {b: tables[tables.branch_id == b].table_id.to_numpy() for b in BRANCH_W}

first = ["Rizky", "Fajar", "Dewi", "Putri", "Andre", "Sinta", "Yoga", "Rina", "Bayu", "Nadia", "Ilham", "Wulan",
         "Hendra", "Mega", "Taufik", "Lestari", "Rafi", "Citra", "Doni", "Ayu", "Fikri", "Salsa", "Reza", "Indah"]
roles = ["Waiter"] * 4 + ["Kasir"] + ["Cook"] * 3
staff = pd.DataFrame([(f"ST{k+1:02d}", b, first[k], r) for k, (b, r) in
                      enumerate((b, r) for b in BRANCH_W for r in roles)],
                     columns=["staff_id", "branch_id", "staff_name", "role"])
WAITERS = {b: staff[(staff.branch_id == b) & (staff.role == "Waiter")].staff_id.to_numpy() for b in BRANCH_W}


# ---------------------------------------------------------------- musiman
def season(day, branch, hour):
    """Pengali jumlah pesanan berdasarkan tanggal, cabang, dan jam."""
    m = 1.0 + 0.00035 * (day - START).days            # pertumbuhan pelanggan ~ +16% selama periode
    if day.dayofweek >= 5:
        m *= 1.45 * (1.15 if branch == "BR03" else 1)
    if pd.Timestamp("2025-12-20") <= day <= pd.Timestamp("2026-01-03"):        # libur akhir tahun
        m *= 1.35 * (1.3 if branch == "BR03" else 1)
    if pd.Timestamp("2026-02-18") <= day <= pd.Timestamp("2026-03-19"):        # Ramadan
        m *= 0.3 if hour < 17 else (1.9 if hour in (17, 18) else 1.05)
    if pd.Timestamp("2026-03-20") <= day <= pd.Timestamp("2026-03-21"):        # Idulfitri
        m *= 0.35
    if pd.Timestamp("2026-03-22") <= day <= pd.Timestamp("2026-03-29"):        # libur Lebaran
        m *= 1.5 * (1.4 if branch == "BR03" else 1)
    if pd.Timestamp("2026-06-22") <= day <= pd.Timestamp("2026-07-12"):        # libur sekolah
        m *= 1.25 * (1.3 if branch == "BR03" else 1)
    return m


HOUR_W = {10: .35, 11: .9, 12: 1.6, 13: 1.3, 14: .6, 15: .45, 16: .5, 17: .8, 18: 1.5, 19: 1.8, 20: 1.4, 21: .6}
STATION_BASE = {"grill": 13.5, "wok": 9.5, "fryer": 7.5, "cold": 2, "bar": 3}
CITIES = {
    "BR01": (["Padang", "Padang Pariaman", "Pekanbaru", "Jakarta", "Bukittinggi"], [.78, .08, .06, .05, .03]),
    "BR02": (["Pariaman", "Padang", "Padang Pariaman", "Pekanbaru", "Jakarta"], [.55, .25, .12, .05, .03]),
    "BR03": (["Bukittinggi", "Agam", "Pekanbaru", "Jakarta", "Padang", "Payakumbuh"], [.45, .15, .15, .12, .08, .05]),
}
PAYS, PAYP = ["QRIS", "Tunai", "Debit", "Kredit", "E-Wallet"], [.38, .27, .15, .07, .13]

o_rows, i_rows = [], []
oid = iid = 0
for day in DAYS:
    for b in BRANCH_W:
        for h, hw in HOUR_W.items():
            n = rng.poisson(5.2 * BRANCH_W[b] * hw * season(day, b, h))
            for _ in range(n):
                oid += 1
                ts = day + pd.Timedelta(hours=h, minutes=int(rng.integers(0, 60)))
                otype = rng.choice(["Dine-in", "Takeaway", "Delivery"], p=[.66, .16, .18])
                if otype == "Dine-in":
                    tbl, guests = rng.choice(TABLES[b]), int(rng.choice([1, 2, 2, 3, 4, 4, 5, 6]))
                else:
                    tbl, guests = None, int(rng.choice([1, 1, 2, 3]))
                its = list(pick("main", max(1, int(np.ceil(guests * rng.uniform(.5, 1))))))
                its += list(pick("side", max(1, guests - int(rng.integers(0, 2)))))
                its += list(pick("drink", max(1, guests - int(rng.integers(0, 2)))))
                if rng.random() < .25:
                    its += list(pick("dessert", 1))
                cnt = Counter(its)
                base = max(STATION_BASE[STATION[m]] for m in cnt)
                prep = rng.gamma(9, base * (1.35 if hw >= 1.3 else 1) * (1 + .025 * len(its)) / 9)
                if otype == "Delivery" and b == "BR02":
                    prep *= 1.35
                ci, cw = CITIES[b]
                o_rows.append((f"ORD{oid:06d}", b, tbl, otype, ts, guests, round(float(prep), 1),
                               rng.choice(WAITERS[b]), rng.choice(PAYS, p=PAYP), rng.choice(ci, p=cw),
                               "Completed" if rng.random() > .025 else "Cancelled"))
                for mid, q in cnt.items():
                    iid += 1
                    i_rows.append((f"OI{iid:07d}", f"ORD{oid:06d}", mid, q, PRICE[mid]))

orders = pd.DataFrame(o_rows, columns=["order_id", "branch_id", "table_id", "order_type", "order_datetime", "guests",
                                       "prep_time_min", "staff_id", "payment_method", "customer_city", "status"])
order_items = pd.DataFrame(i_rows, columns=["order_item_id", "order_id", "menu_id", "qty", "unit_price"])

# ---------------------------------------------------------------- inventory_daily
ingredients = [("IN01", "Udang Vaname", "kg", 95000, 9.0, True), ("IN02", "Udang Galah", "kg", 210000, 1.6, True),
               ("IN03", "Ikan Kakap", "kg", 85000, 4.0, True), ("IN04", "Ikan Nila", "kg", 38000, 4.5, True),
               ("IN05", "Cumi", "kg", 80000, 4.5, True), ("IN06", "Kerang Hijau", "kg", 30000, 3.0, True),
               ("IN07", "Kepiting", "kg", 180000, 2.2, True), ("IN08", "Lobster", "kg", 520000, 0.6, True),
               ("IN09", "Beras", "kg", 14000, 12.0, False), ("IN10", "Cabai Merah", "kg", 55000, 2.0, True),
               ("IN11", "Minyak Goreng", "liter", 18000, 6.0, False), ("IN12", "Kelapa Muda", "butir", 9000, 14.0, True)]
WASTE_RATE = {"BR01": .045, "BR02": .05, "BR03": .11}
daily = orders.groupby([orders.branch_id, orders.order_datetime.dt.normalize()]).size()
mean_b = daily.groupby(level=0).mean()
inv_rows = []
for b in BRANCH_W:
    for it in ingredients:
        need = it[4] * BRANCH_W[b]
        stock, reorder = need * 2.5, round(need * 1.2, 1)
        for day in DAYS:
            f = daily.get((b, day), 0) / mean_b[b]
            used = round(need * f * rng.uniform(.85, 1.15), 2)
            wasted = round(used * (WASTE_RATE[b] if it[5] else .01) * rng.uniform(.5, 1.6), 2)
            received = 0.0
            if stock - used - wasted < reorder:
                late = b == "BR03" and rng.random() < .3
                received = 0.0 if late else round(need * 2.5, 2)
            opening = round(stock, 2)
            closing = round(max(opening + received - used - wasted, 0), 2)
            inv_rows.append((f"{b}-{it[0]}", day.date(), b, it[0], it[1], it[2], it[3], opening, received,
                             used, wasted, closing, reorder))
            stock = closing
inventory = pd.DataFrame(inv_rows, columns=["inventory_id", "date", "branch_id", "item_id", "item_name", "unit", "unit_cost",
                                            "opening_stock", "received", "used", "wasted", "closing_stock", "reorder_level"])

# ---------------------------------------------------------------- feedback
pos = ["udangnya segar banget", "sambal lado mantap", "pelayanan ramah", "pemandangan pantai indah", "porsi pas",
       "bumbu saus padang juara", "tempat bersih", "harga sesuai rasa", "kelapa muda segar", "cocok untuk keluarga",
       "udang bakar madu enak", "suasana nyaman"]
neg = ["makanan lama datang", "menunggu terlalu lama", "kepiting mahal", "ikan kurang segar", "pelayan lambat",
       "meja kotor", "porsi kecil", "harga mahal", "lobster tidak sebanding harga", "pesanan salah",
       "delivery terlambat", "antrian panjang"]
done = orders[orders.status == "Completed"].sample(frac=.38, random_state=7)
f_rows = []
for k, o in enumerate(done.itertuples(), 1):
    late = o.prep_time_min > 20
    p_good = .80 - (.40 if late else 0) - (.08 if o.branch_id == "BR03" else 0)
    rating = int(np.clip(rng.normal(4.4 if rng.random() < p_good else 2.6, .6), 1, 5).round())
    words = list(rng.choice(pos if rating >= 4 else neg, size=int(rng.integers(1, 3)), replace=False))
    if late and rating < 4:
        words.append("menunggu terlalu lama")
    if o.order_type == "Delivery" and late:
        words.append("delivery terlambat")
    f_rows.append((f"FB{k:06d}", o.order_id, o.order_datetime.date(), rating, ", ".join(dict.fromkeys(words)).capitalize()))
feedback = pd.DataFrame(f_rows, columns=["feedback_id", "order_id", "feedback_date", "rating", "comment"]).sort_values("feedback_date")

# ---------------------------------------------------------------- data kotor
dirty = orders.copy()
dirty["order_datetime"] = dirty.order_datetime.dt.strftime("%Y-%m-%d %H:%M")
n = len(dirty)
idx = rng.choice(n, int(n * .03), replace=False)
dirty.loc[idx, "order_datetime"] = pd.to_datetime(dirty.loc[idx, "order_datetime"]).dt.strftime("%d/%m/%Y %H:%M")
dirty.loc[rng.choice(n, int(n * .02), replace=False), "prep_time_min"] = np.nan
dirty.loc[rng.choice(n, int(n * .015), replace=False), "customer_city"] = np.nan
dirty.loc[rng.choice(n, 40, replace=False), "prep_time_min"] = rng.choice([480.0, 615.0, -5.0, 999.0], size=40)
lab = rng.choice(n, int(n * .04), replace=False)
dirty.loc[lab, "payment_method"] = dirty.loc[lab, "payment_method"].map(
    {"QRIS": "qris", "Tunai": "cash", "Debit": "DEBIT", "Kredit": "kartu kredit", "E-Wallet": "ewallet"})
lab2 = rng.choice(n, int(n * .03), replace=False)
dirty.loc[lab2, "order_type"] = dirty.loc[lab2, "order_type"].map({"Dine-in": "dine in", "Takeaway": "take away", "Delivery": "delivery"})
dirty = pd.concat([dirty, dirty.iloc[rng.choice(n, 250, replace=False)]]).sort_values("order_id").reset_index(drop=True)
items_dirty = order_items.copy()
items_dirty["qty"] = items_dirty["qty"].astype(object)
q = rng.choice(len(items_dirty), 120, replace=False)
items_dirty.loc[q, "qty"] = items_dirty.loc[q, "qty"].astype(str) + " porsi"

for name, df in [("branches", branches), ("menu", menu), ("tables", tables), ("staff", staff), ("orders", dirty),
                 ("order_items", items_dirty), ("inventory_daily", inventory), ("feedback", feedback)]:
    df.to_csv(RAW / f"{name}.csv", index=False)
    print(f"{name:16s} {len(df):8,d} baris")
