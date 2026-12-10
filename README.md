# Smart Parking Recommendation System

Proyek tugas besar Kecerdasan Buatan individual.

## Spesifikasi
- Lokasi simulasi: area parkir kampus
- Kendaraan: mobil dan motor
- Jumlah slot: 50
- Platform: Streamlit
- Algoritma: K-Nearest Neighbors (KNN)

## 1. Persiapan
Disarankan menggunakan Python 3.10 atau lebih baru.

Buka terminal pada folder proyek, lalu buat virtual environment (opsional tetapi disarankan):

```bash
python -m venv .venv
```

Aktifkan:
- Windows: `.venv\Scripts\activate`
- macOS/Linux: `source .venv/bin/activate`

## 2. Instal library

```bash
pip install -r requirements.txt
```

## 3. Buat dataset

```bash
python generate_dataset.py
```

Perintah ini membuat:
- `dataset/parking_slots.csv` (50 slot simulasi)
- `dataset/training_pairs.csv` (3.000 pasangan preferensi-slot untuk pelatihan)

## 4. Latih model AI

```bash
python train_model.py
```

Model tersimpan di `models/knn_model.pkl`. Catat nilai accuracy, precision, recall, dan F1-score yang muncul di terminal untuk laporan.

## 5. Jalankan website

```bash
streamlit run app.py
```

Website akan terbuka di browser lokal. Jika tidak terbuka otomatis, salin alamat lokal yang ditampilkan terminal ke browser.

## Fitur
- Dashboard ketersediaan slot
- Pencarian dan rekomendasi slot menggunakan KNN
- Denah parkir visual
- Riwayat pemilihan slot
- Pengubahan status slot untuk simulasi admin

## Catatan metodologi
Dataset dibuat secara sintetis untuk demonstrasi akademik. Label cocok/tidak cocok dibentuk menggunakan aturan simulasi yang dinyatakan di `generate_dataset.py`. Karena itu, evaluasi model mengukur kemampuannya mempelajari aturan pada dataset sintetis, bukan akurasi terhadap perilaku pengendara nyata. Untuk penelitian lebih kuat, dataset perlu divalidasi dengan data preferensi pengguna nyata.

Aplikasi ini belum terhubung dengan sensor, kamera, sistem pembayaran, atau perangkat parkir fisik.
