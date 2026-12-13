# ✈️ Who Owns the Sky?

[![Tes](https://github.com/Avalon2222/who-owns-the-sky/actions/workflows/tes.yml/badge.svg)](https://github.com/Avalon2222/who-owns-the-sky/actions/workflows/tes.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://who-owns-the-sky.streamlit.app)

> **Setiap pesawat meninggalkan jejak.** Peta langsung pesawat di atas Indonesia dari data ADS-B publik
> (adsb.lol, cadangan OpenSky Network), lengkap dengan heatmap koridor tersibuk dan jawaban atas satu pertanyaan sederhana:
> siapa yang sedang menguasai ruang udara kita saat ini? Dibangun dengan Python, pandas, Streamlit, Folium, dan Plotly.

## 🇬🇧 In English

**Every aircraft leaves a trail.** A live map of every aircraft over Indonesia, built from public ADS-B signals, with a heatmap of the busiest air corridors and a running answer to one simple question: who owns the sky right now?

- **Track** aircraft rotated to their heading and colored by country of registration.
- **Spot** the busiest corridors from a density grid of every recorded position.
- **Rank** who is flying overhead by country, airline, flight phase, and altitude.
- **Stay up** with automatic fallback from adsb.lol to OpenSky Network to an offline sample.

**Built with:** Python, pandas, Folium, Plotly, Streamlit  
**Data:** adsb.lol and OpenSky Network (public ADS-B), airport reference data  
**Engineering:** pytest suite with CI on GitHub Actions, plus a learning mode that explains ADS-B and the code behind each chart

*The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [who-owns-the-sky.streamlit.app](https://who-owns-the-sky.streamlit.app)

![Peta langsung](docs/screenshots/01_peta.png)

> ℹ️ **Disclaimer.** Seluruh data berasal dari **sumber publik** (adsb.lol, OpenSky Network, Wikipedia) dan bersifat edukatif.
> Ini bukan data operasional penerbangan dan tidak boleh dipakai untuk navigasi atau keputusan keselamatan.
> Proyek ini merupakan portofolio pribadi, tidak berafiliasi dengan adsb.lol, OpenSky Network, maskapai, maupun otoritas penerbangan.

## Latar belakang

Setiap pesawat komersial memancarkan posisinya lewat ADS-B, sinyal radio terbuka yang bisa ditangkap siapa saja dengan
antena murah. Jaringan seperti adsb.lol dan OpenSky Network mengumpulkan sinyal dari ribuan penerima sukarelawan dan
membukanya lewat API gratis.
Proyek ini mengambil potongan langit di atas Indonesia dari API tersebut setiap 30 detik, lalu bertanya: berapa banyak
pesawat yang terdaftar di Indonesia, berapa yang asing, maskapai mana yang paling banyak, dan koridor mana yang paling padat?

Sekaligus, proyek ini menjadi latihan tiga hal: memakai **API publik** dengan kuota terbatas (dan selalu menyiapkan
cadangan offline), mengubah **data mentah tanpa nama kolom** menjadi tabel yang bisa dianalisis, dan membuat **peta
interaktif** dengan ikon yang berputar mengikuti arah terbang.

## 🚀 Mulai dari sini

**Pesawat siapa yang sedang terbang di atas Indonesia saat ini?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **🛩️ Live map**: Lihat posisi pesawat terkini, lalu tekan 🔄 Refresh di sidebar untuk memperbaruinya.
2. **🔥 Trail heatmap**: Lihat jalur udara terpadat dari jejak penerbangan yang sudah terkumpul.
3. **👑 Who owns the sky**: Bandingkan maskapai dan negara pemilik pesawat yang sedang terbang.

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas pilihan halaman.

## Fitur

| Tab | Isi |
|---|---|
| 🛩️ Live map | Satu ikon per pesawat, diwarnai per negara registrasi (Indonesia emas) dan diputar sesuai arah terbang. Klik untuk callsign, maskapai, fase, ketinggian, kecepatan, bandara terdekat. Lapisan bandara dan pesawat Indonesia/asing dapat dimatikan |
| 🔥 Trail heatmap | Heatmap dari seluruh posisi yang terekam (sampel offline, atau jejak yang terkumpul selama sesi live), tabel sel udara terpadat dengan label bandara terdekat, dan daftar jejak terpanjang |
| 👑 Who owns the sky | Grafik pesawat unik per negara registrasi dan per maskapai, fase penerbangan, sebaran ketinggian, dan perkiraan bandara tersibuk dari pesawat rendah di sekitarnya |
| 📋 Data & Sources | Tabel snapshot terkini, download CSV (snapshot atau seluruh jejak), daftar bandara acuan, sumber dan keterbatasan |
| 🧭 How it works | Diagram alur data dari pesawat sampai peta, tabel per langkah, penjelasan batas laju API |
| 🎓 Learning mode | Toggle di sidebar: setiap tab menampilkan expander berisi konsep (ADS-B, DivIcon berputar, grid kepadatan, pesawat unik, haversine) beserta potongan kode |

Sidebar menyediakan pilihan sumber data (**Live** dengan cadangan otomatis ke sampel bila sumber live gagal, atau
**Sampel offline**), tombol Refresh, serta filter negara, maskapai, ketinggian, dan pesawat di darat.

Mode live memakai [adsb.lol](https://adsb.lol): gratis, tanpa akun, dan dapat dihubungi dari Streamlit Community
Cloud. Dua lingkaran beradius 1.000 mil laut (`src/adsb.py`) menutup Sabang sampai Merauke; hasilnya digabung dan
dipotong ke kotak batas Indonesia. Bila adsb.lol menolak, aplikasi mencoba OpenSky Network (anonim, atau dengan akun
bila `OPENSKY_CLIENT_ID` dan `OPENSKY_CLIENT_SECRET` diisi sebagai variabel lingkungan atau di
`.streamlit/secrets.toml`), lalu sampel offline:

```toml
[opensky]
client_id = "..."
client_secret = "..."
```

![Heatmap jejak](docs/screenshots/02_heatmap.png)
![Siapa pemilik langit](docs/screenshots/03_pemilik.png)

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/who-owns-the-sky.git
cd who-owns-the-sky
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Buka `http://localhost:8501`. Jalankan pengujian dengan `python -m pytest tests/ -v` (59 tes; otomatis jalan di GitHub Actions setiap push dan pull request).
Tanpa internet, pilih **Offline sample** di sidebar; peta dasar tetap memerlukan koneksi untuk mengunduh tile Esri.

Untuk merekam sampel baru (misalnya pada jam sibuk siang hari):

```bash
python scripts/kumpulkan_sampel.py --jumlah 60 --jeda 20
```

## Cara kerja (ringkas)

```mermaid
flowchart LR
    A[Pesawat memancarkan ADS-B] --> B[Penerima sukarelawan<br/>adsb.lol, cadangan OpenSky Network]
    B --> C[src/adsb.py<br/>GET /v2/lat/lon/dist, 2 lingkaran menutup Indonesia]
    S[data/sample/snapshots.csv<br/>sampel offline] --> D
    C --> D[states_ke_dataframe<br/>17 kolom tanpa nama → DataFrame]
    D --> E[src/analisis.py<br/>maskapai · fase · bandara terdekat · grid]
    E --> F[src/peta.py<br/>Folium: ikon berputar, HeatMap]
    E --> G[app.py<br/>KPI, grafik Plotly, tabel]
    F --> G
```

| Fungsi | Yang dilakukan |
|---|---|
| `adsb.ambil_semua()` | Dua permintaan HTTP ke adsb.lol dengan jeda 1 detik; lingkaran yang ditolak (HTTP 429) dilewati, semua gagal menjadi `AdsbError` |
| `adsb.ac_ke_dataframe(daftar, waktu)` | Gabung per alamat ICAO, kaki → meter, knot → m/s, tebak negara dari registrasi, buang baris di luar kotak batas |
| `opensky.ambil_states(bbox)` | Cadangan: satu permintaan HTTP ke OpenSky; HTTP 429 dan kegagalan jaringan menjadi `OpenSkyError` |
| `opensky.states_ke_dataframe(payload)` | Memberi nama 17 kolom OpenSky (dipakai sampel dan cadangan), membersihkan callsign, menambah waktu UTC |
| `maskapai.tebak_maskapai(callsign)` | 3 huruf kode ICAO → nama maskapai; pola registrasi → penerbangan umum |
| `analisis.fase_terbang(alt, laju_vertikal, di_darat)` | Di darat / Naik / Jelajah / Turun dari ambang 2,5 m/s |
| `analisis.perkaya(df, bandara)` | Menambah maskapai, fase, ketinggian kaki, km/jam, bandara terdekat (haversine) |
| `analisis.hitung_unik(df, kolom)` | Pesawat unik (icao24) per kategori, agar jejak tidak menggandakan hitungan |
| `analisis.grid_kepadatan(df, ukuran)` | Membagi peta menjadi sel 0,25–1° dan menghitung posisi serta pesawat unik per sel |
| `analisis.bandara_tersibuk(df, bandara)` | Pesawat rendah (< 3.500 m) dalam 60 km, dihitung hanya untuk bandara terdekatnya |
| `peta.ikon_pesawat(warna, arah)` | DivIcon SVG yang diputar dengan `transform: rotate()` sesuai arah terbang |

## Data

| File | Isi |
|---|---|
| `data/sample/snapshots.csv` | 70 snapshot OpenSky berjeda 20 detik, 3.344 baris, 79 pesawat unik, direkam 01 Nov 2026 pukul 01:03–01:26 WIB |
| `data/bandara.csv` | 36 bandara utama di dalam kotak batas (30 Indonesia + tetangga) dengan koordinat Wikipedia |
| `src/maskapai.py` | Pemetaan 60-an kode ICAO maskapai ke nama dan negara |

Sampel direkam pada dini hari WIB, saat penerbangan domestik sedang sepi dan lalu lintas Changi mendominasi.
Rekam ulang pada siang hari untuk gambaran yang berbeda. Catatan keterbatasan lengkap ada di
[`data/SUMBER_DATA.md`](data/SUMBER_DATA.md): cakupan penerima OpenSky tidak merata (Indonesia timur sering kosong),
hanya pesawat ber-ADS-B yang terlihat, dan `negara_asal` adalah negara registrasi, bukan negara maskapai.

## Catatan pengamatan (pendapat pribadi)

Dari sampel dini hari dan beberapa kali memantau mode live, beberapa hal yang menarik:

1. **"Langit Indonesia" pada dini hari sebagian besar bukan milik Indonesia.** Pesawat beregistrasi Indonesia hanya
   hanya sekitar 5–15% dari yang terdeteksi; sisanya pesawat Singapura, Tiongkok, Timur Tengah, dan Australia yang
   melintas atau menuju Changi. Siang hari angkanya berbalik karena penerbangan domestik aktif.
2. **Koridor terpadat bukan di Jawa, melainkan di sekitar Singapura dan Batam**, yang berada di dalam kotak batas
   dan dilayani penerimanya dengan sangat baik. Ini juga mengingatkan bahwa yang terlihat adalah *yang tertangkap
   penerima*, bukan seluruh lalu lintas.
3. **Rute lintasan jauh terlihat jelas sebagai garis lurus**: penerbangan Australia–Asia melintasi Kalimantan dan
   Sulawesi pada ketinggian jelajah tanpa pernah menyentuh bandara Indonesia.
4. **Kekosongan di Indonesia timur** pada peta lebih banyak bercerita tentang jumlah penerima OpenSky daripada
   tentang jumlah pesawat. Memasang satu penerima di Papua akan mengubah peta ini lebih banyak daripada kode apa pun.

## Struktur repositori

```
who-owns-the-sky/
├── app.py                      # tampilan Streamlit (dibaca dari atas ke bawah)
├── src/
│   ├── adsb.py                 # klien REST adsb.lol (sumber live utama) + tebakan negara registrasi
│   ├── opensky.py              # klien REST OpenSky (cadangan) + parser state vector
│   ├── maskapai.py             # kode ICAO callsign → maskapai
│   ├── analisis.py             # haversine, fase terbang, pesawat unik, grid, bandara tersibuk
│   ├── muat_data.py            # bandara, sampel offline, live-dengan-cadangan
│   └── peta.py                 # Folium: ikon berputar, heatmap, lapisan
├── scripts/kumpulkan_sampel.py # rekam N snapshot ke CSV
├── data/
│   ├── bandara.csv
│   ├── sample/snapshots.csv
│   └── SUMBER_DATA.md
├── docs/
│   ├── BELAJAR.md              # panduan belajar langkah demi langkah
│   ├── LATIHAN.md              # latihan bertingkat dengan kunci
│   └── screenshots/
├── tests/                      # 59 tes pytest: analisis, adsb, opensky
└── requirements.txt
```

## Belajar dari proyek ini

- [`docs/BELAJAR.md`](docs/BELAJAR.md): dari apa itu ADS-B, cara membaca respons API tanpa nama kolom, menebak
  maskapai dari callsign, sampai heatmap dan ikon berputar.
- [`docs/LATIHAN.md`](docs/LATIHAN.md): 10 latihan dari menambah bandara di CSV sampai membuat filter koridor dan
  tes baru, lengkap dengan petunjuk dan kunci.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya `negara_asal` menurut jumlah baris pada `sample/snapshots.csv`, sepuluh teratas.

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/sample/snapshots.csv negara_asal "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya, misalnya `31 Okt 2026 17:00` dan `31 Okt 2026 18:00` pada `sample/snapshots.csv`.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/sample/snapshots.csv waktu_posisi jam 2026-10-31 17:00 2026-10-31 18:00
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("Jakarta"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Who Owns the Sky? [Perangkat lunak]. GitHub. https://github.com/Avalon2222/who-owns-the-sky. Aplikasi web: https://who-owns-the-sky.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [adsb.lol REST API v2](https://api.adsb.lol/docs), adsb.lol. Lisensi: ODbL
- [OpenSky Network REST API (state vectors)](https://opensky-network.org/), The OpenSky Network. Lisensi: Non-komersial dan riset (Terms of Use)
- [Wikipedia bahasa Indonesia dan Inggris (koordinat dan daftar lokasi)](https://www.wikipedia.org/), Wikimedia Foundation. Lisensi: CC BY-SA 4.0

## Lisensi

Kode berlisensi MIT. Data posisi pesawat live berasal dari [adsb.lol](https://adsb.lol) (lisensi
[ODbL](https://opendatacommons.org/licenses/odbl/)); sampel dan cadangan dari OpenSky Network tunduk pada
[ketentuan penggunaannya](https://opensky-network.org/about/terms-of-use) (non-komersial). Peta dasar oleh Esri.
