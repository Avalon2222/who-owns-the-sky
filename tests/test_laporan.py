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
