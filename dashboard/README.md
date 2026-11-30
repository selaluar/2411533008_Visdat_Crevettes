# Crevettes Seafood Bistro: Dashboard Analitik Restoran

*Treasures from the Deepest Sea*

Proyek Akhir Visualisasi Data (DIF61143), S1 Informatika, Universitas Andalas
**Arya Pratama Hendri (2411533008)**. Dosen pengampu: Dr. Derisma, MT.

Dashboard manajemen restoran seafood fiktif dengan 3 cabang di Sumatera Barat (Padang, Pariaman, Bukittinggi).
Dashboard ini mengubah data operasional menjadi visualisasi dan peringatan otomatis untuk mendukung keputusan bisnis.

## Fitur
- **7 halaman** di navigasi atas: Overview, Orders & Kitchen, Tables, Menu & Profit, Inventory, Customers & Feedback, Branch Map
- **Filter periode** 7 Hari / 30 Hari / 1 Tahun / Selama ini, atau rentang tanggal khusus, ditambah filter cabang dan kategori menu
- **8 KPI** lengkap dengan target dan perbandingan terhadap periode sebelumnya
- **5 aturan insight otomatis**: Low Margin, Kitchen Delay, Low Stock, High Waste, dan Rating Drop
- **Peta cabang**: Google Maps asli (sematan), mode semua pin (Leaflet) dengan popup & fokus cabang, dan peta offline
- **Visualisasi kualitatif** (word cloud ulasan, diagram Sankey alur pesanan), **kuantitatif** (heatmap, box plot, histogram, KDE Seaborn, area, bar, bubble), dan **geografis** (peta cabang)

## Menjalankan di komputer sendiri
```bash
cd dashboard
pip install -r requirements.txt
streamlit run app/main.py
```
Dashboard terbuka di http://localhost:8501. Kalau folder `data/clean` belum ada, data akan dibuat otomatis.

Membuat ulang dataset dari awal (dari dalam folder `dashboard`):
```bash
python src/generate_data.py   # data/raw/*.csv (seed tetap, hasil selalu sama)
python src/clean.py           # data/clean/*.csv + log pembersihan
python src/metrics.py         # KPI dasar untuk laporan
```

## Struktur
```
app/        main.py (navigasi & filter), core.py (data, KPI, aturan, komponen UI), views.py (isi halaman)
src/        generate_data.py, clean.py, metrics.py
data/raw/   data mentah (sengaja kotor untuk latihan pembersihan)
data/clean/ data bersih yang dipakai dashboard
assets/     logo, favicon, font brand
reports/    hasil metrik dasar
```

## Dataset (sintetis, 1 Sep 2025 – 29 Nov 2026)
| Tabel | Baris mentah | Kunci |
|---|---:|---|
| branches | 3 | branch_id (lat/lon) |
| menu | 24 | menu_id |
| tables | 46 | table_id → branch_id |
| staff | 24 | staff_id → branch_id |
| orders | 77.227 (76.977 bersih) | order_id → branch_id, table_id, staff_id |
| order_items | 467.041 | order_item_id → order_id, menu_id |
| inventory_daily | 16.380 | branch_id + item_id + date |
| feedback | 28.517 | feedback_id → order_id |

## Identitas brand
| Token | Nilai |
|---|---|
| Biru laut (primary) | `#0B3C5D` |
| Coral udang (accent) | `#E8603C` / `#C2410C` |
| Krem pasir | `#F7F1E8` |
| Sukses / Peringatan / Bahaya | `#2F855A` / `#B7791F` / `#C53030` |
| Wordmark | Playfair Display Bold |
| Tagline | Parisienne |
| Antarmuka | Inter |

Font berlisensi SIL Open Font License (Google Fonts).
