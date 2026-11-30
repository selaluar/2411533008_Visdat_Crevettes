# Crevettes Seafood Bistro: Dashboard Analitik Restoran

Proyek Akhir Visualisasi Data (DIF61143), S1 Informatika, Universitas Andalas
**Arya Pratama Hendri (2411533008)**

## Isi folder
```
dashboard/   kode dashboard Streamlit, dataset, aset brand, skrip pembuat & pembersih data
  app/         main.py (navigasi & filter), core.py (data, KPI, tema), views.py (isi 7 halaman)
  src/         generate_data.py, clean.py, metrics.py
  data/        raw/ (data mentah) dan clean/ (data bersih)
  assets/      logo, ikon, font, hiasan tema laut, peta offline
  tools/       make_basemap.py (pembuat peta offline)
  reports/     baseline_metrics.txt (angka KPI untuk laporan)
laporan/     laporan proyek akhir (.docx)
docs/        uji_pengguna/ (rekap uji pengguna .xlsx), skrip video demo (.pdf)
```
Penjelasan lengkap dashboard ada di [`dashboard/README.md`](dashboard/README.md).

## Menjalankan
```bash
cd dashboard
pip install -r requirements.txt
streamlit run app/main.py
```

## Deploy ke Streamlit Community Cloud
- Repository: `selaluar/2411533008_Visdat_Crevettes`
- Branch: `main`
- Main file path: `dashboard/app/main.py`

`requirements.txt` dan `.streamlit/config.toml` di folder utama adalah salinan untuk Streamlit Cloud.
