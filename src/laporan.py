"""Laporan dan pemeriksaan kualitas data snapshot pesawat.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan snapshot ADS-B, menyusun laporan
Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import analisis


def cek_kualitas(df: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas snapshot pesawat: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah pesawat", len(df), len(df) == 0)
    if df.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(df["icao24"].duplicated().sum())
    catat("icao24 ganda", dobel, dobel > 0)

    lat = pd.to_numeric(df["lat"], errors="coerce")
    lon = pd.to_numeric(df["lon"], errors="coerce")
    koordinat_aneh = int((lat.isna() | lon.isna() | (lat.abs() > 90) | (lon.abs() > 180)).sum())
    catat("Koordinat kosong atau di luar jangkauan", koordinat_aneh, koordinat_aneh > 0)

    alt = pd.to_numeric(df["alt_kaki"], errors="coerce")
    alt_aneh = int(((alt < -1000) | (alt > 60000)).sum())
    catat("Ketinggian di luar -1.000 s.d. 60.000 kaki", alt_aneh, alt_aneh > 0)

    kec = pd.to_numeric(df["kecepatan_kmh"], errors="coerce")
    kec_aneh = int(((kec < 0) | (kec > 1500)).sum())
    catat("Kecepatan negatif atau > 1.500 km/jam", kec_aneh, kec_aneh > 0)

    callsign_kosong = int(df["callsign"].fillna("").astype(str).str.strip().eq("").sum())
    catat("Callsign kosong", f"{callsign_kosong} ({callsign_kosong / len(df) * 100:.0f}%)", callsign_kosong / len(df) > 0.3)

    waktu = pd.to_datetime(df["waktu"], errors="coerce", utc=True)
    waktu_kosong = int(waktu.isna().sum())
    catat("Waktu kosong", waktu_kosong, waktu_kosong > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])
