"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan, kamus kolom."""
from __future__ import annotations

import pandas as pd

from src import laporan
from tests.test_analisis import bandara, df  # noqa: F401  (fixture)


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_snapshot_bersih(df):
    hasil = _idx(laporan.cek_kualitas(df))
    assert hasil.loc["Jumlah pesawat", "nilai"] == "5"
    assert (hasil["status"] == "ok").all()
    assert hasil.loc["Callsign kosong", "nilai"] == "0 (0%)"


def test_cek_kualitas_menangkap_masalah(df):
    rusak = df.copy()
    rusak.loc[1, "icao24"] = rusak.loc[0, "icao24"]
    rusak.loc[2, "lat"] = 95.0
    rusak.loc[3, "alt_kaki"] = 70000.0
    rusak.loc[4, "kecepatan_kmh"] = 2000.0
    rusak.loc[[0, 1], "callsign"] = ""
    rusak.loc[0, "waktu"] = pd.NaT
    hasil = _idx(laporan.cek_kualitas(rusak))
    assert hasil.loc["icao24 ganda", "nilai"] == "1"
    assert hasil.loc["Koordinat kosong atau di luar jangkauan", "status"] == "perhatian"
    assert hasil.loc["Ketinggian di luar -1.000 s.d. 60.000 kaki", "nilai"] == "1"
    assert hasil.loc["Kecepatan negatif atau > 1.500 km/jam", "nilai"] == "1"
    assert hasil.loc["Callsign kosong", "nilai"] == "2 (40%)" and hasil.loc["Callsign kosong", "status"] == "perhatian"
    assert hasil.loc["Waktu kosong", "nilai"] == "1"


def test_cek_kualitas_kosong(df):
    hasil = laporan.cek_kualitas(df.iloc[0:0])
    assert len(hasil) == 1 and hasil.iloc[0]["status"] == "perhatian"


def test_laporan_markdown_lengkap(df):
    teks = laporan.laporan_markdown(df)
    assert teks.startswith("# Who Owns the Sky: snapshot langit Indonesia (")
    assert "Pesawat terpantau: **5** dari **3** negara registrasi" in teks
    assert "Registrasi Indonesia: **2** (40%), asing **3**" in teks
    assert "| Singapore | 2 |" in teks and "| Indonesia | 2 |" in teks
    assert "## Maskapai teratas" in teks and "## Fase terbang" in teks


def test_laporan_markdown_kosong(df):
    teks = laporan.laporan_markdown(df.iloc[0:0])
    assert teks.startswith("# Who Owns the Sky: snapshot langit Indonesia\n") and "Tidak ada pesawat" in teks


def test_teks_bagikan_lengkap_dan_dipotong(df):
    teks = laporan.teks_bagikan(df)
    assert teks.startswith("Who Owns the Sky: 5 pesawat di langit Indonesia saat ini, 40% registrasi Indonesia dan 3 asing dari 3 negara.")
    assert teks.endswith("#ADSB #avgeek") and len(teks) <= 280
    pendek = laporan.teks_bagikan(df, batas=45)
    assert len(pendek) == 45 and pendek.endswith("…")


def test_teks_bagikan_kosong(df):
    assert "tidak ada pesawat" in laporan.teks_bagikan(df.iloc[0:0])


def test_kamus_kolom_terisi_contoh_keterangan(df):
    kamus = laporan.kamus_kolom(df).set_index("kolom")
    assert kamus.loc["squawk", "terisi_persen"] == 40.0  # 2 dari 5 punya squawk
    assert kamus.loc["squawk", "contoh"] == "2415"
    assert kamus.loc["icao24", "keterangan"].startswith("Alamat transponder")
    assert kamus.loc["callsign", "contoh"] == "LNI890"


def test_kamus_kolom_kosong_dan_kustom():
    kamus = laporan.kamus_kolom(pd.DataFrame(columns=["x"]), {"x": "uji"})
    assert kamus.iloc[0].to_dict() == {"kolom": "x", "tipe": "object", "terisi_persen": 0.0, "contoh": "", "keterangan": "uji"}
