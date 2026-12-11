# 📒 Kamus data · Who Owns the Sky?

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:07 WIB dengan `python -m src.kamus_data`. 2 berkas data, 23 kolom, 3.380 baris. Jenis kolom: 5 angka bulat, 9 angka desimal, 2 boolean, 2 kategori, 5 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `bandara.csv` | 36 | 6 | 2 angka desimal, 1 kategori, 3 teks |
| `sample/snapshots.csv` | 3.344 | 17 | 5 angka bulat, 7 angka desimal, 2 boolean, 1 kategori, 2 teks |

## `bandara.csv`

36 baris · 6 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode` | teks | 36 | 36 |  |  | CGK · HLP · DPS |
| `nama` | teks | 36 | 36 |  |  | Soekarno-Hatta · Halim Perdanakusuma · I Gusti Ngurah Rai |
| `kota` | teks | 36 | 36 |  |  | Tangerang · Jakarta · Denpasar |
| `negara` | kategori | 36 | 5 |  |  | Indonesia · Malaysia · Brunei |
| `lat` | angka desimal | 36 | 36 | -10.17 | 5.94 | -6.13 · -6.27 · -8.75 |
| `lon` | angka desimal | 36 | 36 | 98.89 | 140.52 | 106.66 · 106.89 · 115.17 |

## `sample/snapshots.csv`

3.344 baris · 17 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `icao24` | teks | 3.344 | 79 |  |  | 8a01af · 76b862 · 76b869 |
| `callsign` | teks | 3.258 (97.4%) | 79 |  |  | LNI890 · TGW560 · TGW588 |
| `negara_asal` | kategori | 3.344 | 19 |  |  | Singapore · China · Indonesia |
| `waktu_posisi` | angka bulat | 3.344 | 600 | 1793469508 | 1793471199 | 1793469819 · 1793469739 · 1793469771 |
| `waktu_kontak` | angka bulat | 3.344 | 584 | 1793469508 | 1793471199 | 1793469819 · 1793469739 · 1793469771 |
| `lon` | angka desimal | 3.344 | 2.097 | 99.39 | 116.43 | 107.2 · 105.82 · 104.02 |
| `lat` | angka desimal | 3.344 | 2.145 | -7.44 | 6.47 | -6.37 · 1.48 · 1.39 |
| `alt_baro_m` | angka desimal | 2.883 (86.2%) | 901 | 0 | 12199.62 | 5951.22 · 8557.26 · 518.16 |
| `di_darat` | boolean | 3.344 | 2 |  |  | False · True |
| `kecepatan_ms` | angka desimal | 3.344 | 1.633 | 0 | 274.6 | 205.76 · 213.68 · 103.16 |
| `arah` | angka desimal | 3.344 | 1.510 | 1.43 | 358.53 | 103.45 · 81.69 · 38.93 |
| `laju_vertikal` | angka desimal | 2.883 (86.2%) | 115 | -20.16 | 24.38 | 7.15 · 3.58 · 5.85 |
| `alt_geo_m` | angka desimal | 2.881 (86.2%) | 916 | 15.24 | 12992.1 | 6339.84 · 7825.74 · 548.64 |
| `squawk` | angka bulat | 837 (25%) | 28 | 101 | 7554 | 2415 · 2426 · 2442 |
| `spi` | boolean | 3.344 | 1 |  |  | False |
| `sumber_posisi` | angka bulat | 3.344 | 1 | 0 | 0 | 0 |
| `waktu_snapshot` | angka bulat | 3.344 | 70 | 1793469820 | 1793471199 | 1793469820 · 1793469845 · 1793469862 |
