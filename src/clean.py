"""Pembersihan data mentah -> data/clean/. Mencetak log pembersihan untuk Bab IV.4."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
CLEAN.mkdir(parents=True, exist_ok=True)

log = []
orders = pd.read_csv(RAW / "orders.csv")
items = pd.read_csv(RAW / "order_items.csv")

# 1. duplikat
d = orders.duplicated().sum()
orders = orders.drop_duplicates()
log.append(("Data duplikat (orders)", d, "drop_duplicates()", len(orders)))

# 2. format tanggal campur
mixed = orders.order_datetime.str.contains("/").sum()
iso = pd.to_datetime(orders.order_datetime, format="%Y-%m-%d %H:%M", errors="coerce")
dmy = pd.to_datetime(orders.order_datetime, format="%d/%m/%Y %H:%M", errors="coerce")
orders["order_datetime"] = iso.fillna(dmy)
log.append(("Format tanggal tidak konsisten", mixed, "parse dua format", orders.order_datetime.isna().sum()))

# 3. label tidak konsisten
pay_map = {"qris": "QRIS", "cash": "Tunai", "debit": "Debit", "kartu kredit": "Kredit", "ewallet": "E-Wallet"}
bad_pay = (~orders.payment_method.isin(["QRIS", "Tunai", "Debit", "Kredit", "E-Wallet"])).sum()
orders["payment_method"] = orders.payment_method.replace({k: v for k, v in pay_map.items()} | {"DEBIT": "Debit"})
type_map = {"dine in": "Dine-in", "take away": "Takeaway", "delivery": "Delivery"}
bad_type = orders.order_type.isin(type_map).sum()
orders["order_type"] = orders.order_type.replace(type_map)
log.append(("Label tidak konsisten (payment + order_type)", bad_pay + bad_type, "mapping ke label baku", 0))

# 4. outlier tidak wajar waktu persiapan
out = ((orders.prep_time_min < 0) | (orders.prep_time_min > 180)).sum()
orders.loc[(orders.prep_time_min < 0) | (orders.prep_time_min > 180), "prep_time_min"] = np.nan
log.append(("Outlier prep_time (<0 atau >180 mnt)", out, "jadikan NaN lalu imputasi", 0))

# 5. nilai kosong
na_prep = orders.prep_time_min.isna().sum()
orders["prep_time_min"] = orders.groupby(["branch_id", "order_type"]).prep_time_min.transform(lambda s: s.fillna(s.median()))
na_city = orders.customer_city.isna().sum()
orders["customer_city"] = orders.customer_city.fillna("Tidak diketahui")
log.append(("Nilai kosong prep_time (termasuk eks-outlier)", na_prep, "imputasi median per cabang+tipe", orders.prep_time_min.isna().sum()))
log.append(("Nilai kosong customer_city", na_city, "isi 'Tidak diketahui'", 0))

# 6. tipe data salah qty
bad_qty = pd.to_numeric(items.qty, errors="coerce").isna().sum()
items["qty"] = items.qty.astype(str).str.extract(r"(\d+)")[0].astype(int)
log.append(("Tipe data salah qty (teks 'porsi')", bad_qty, "ekstrak angka -> int", 0))

orders.to_csv(CLEAN / "orders.csv", index=False)
items.to_csv(CLEAN / "order_items.csv", index=False)
for t in ["branches", "menu", "tables", "staff", "inventory_daily", "feedback"]:
    pd.read_csv(RAW / f"{t}.csv").to_csv(CLEAN / f"{t}.csv", index=False)

print(pd.DataFrame(log, columns=["masalah", "ditemukan", "teknik", "sisa_setelah"]).to_string(index=False))
print("orders bersih:", len(orders))
