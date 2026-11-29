"""Memuat data: bandara (CSV statis), sampel offline, atau data live (adsb.lol, cadangan OpenSky).

Prinsip: aplikasi tidak boleh gagal hanya karena internet mati atau sumber live
menolak. Karena itu setiap pemanggilan live memiliki cadangan sampel.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import adsb, opensky

DIR_PROYEK = Path(__file__).resolve().parent.parent
DIR_DATA = DIR_PROYEK / "data"
FILE_BANDARA = DIR_DATA / "bandara.csv"
FILE_SAMPEL = DIR_DATA / "sample" / "snapshots.csv"

KOLOM_WAJIB = ["icao24", "callsign", "negara_asal", "lat", "lon", "waktu_snapshot"]


def muat_bandara(path: Path = FILE_BANDARA) -> pd.DataFrame:
    """Daftar bandara utama beserta koordinat (sumber: Wikipedia, dibulatkan 4 desimal)."""
    df = pd.read_csv(path)
    wajib = {"kode", "nama", "kota", "negara", "lat", "lon"}
    hilang = wajib - set(df.columns)
    if hilang:
        raise ValueError(f"Kolom bandara hilang: {sorted(hilang)}")
    # Koordinat berupa teks ("-") membuat between() gagal untuk seluruh tabel; jadikan angka dulu.
    df = df.assign(lat=pd.to_numeric(df["lat"], errors="coerce"), lon=pd.to_numeric(df["lon"], errors="coerce"))
    df = df.dropna(subset=["lat", "lon"])
    df = df[df["lat"].between(-12, 7) & df["lon"].between(94, 142)]
    # Kode " cgk" dan "CGK" adalah bandara yang sama; baris ganda membuat bandara tersibuk tampil dua kali.
    # Kode kosong (NaN) jangan jadi bandara bernama "NAN": tanpa kode, label lokasi tidak bisa dibentuk.
    kode = df["kode"].where(df["kode"].notna(), "").astype(str).str.strip().str.upper()
    df = df.assign(kode=kode)[kode != ""]
    return df.drop_duplicates("kode", keep="first").reset_index(drop=True)


def muat_sampel(path: Path = FILE_SAMPEL) -> pd.DataFrame:
    """Sampel offline: gabungan banyak snapshot OpenSky yang sudah direkam ke CSV."""
    df = pd.read_csv(path, dtype={"icao24": str, "callsign": str, "squawk": str})
    hilang = set(KOLOM_WAJIB) - set(df.columns)
    if hilang:
        raise ValueError(f"Kolom sampel hilang: {sorted(hilang)}")
    df["callsign"] = df["callsign"].fillna("").astype(str).str.strip()
    # Data live selalu memakai hex huruf kecil; "7C1234" dan "7c1234 " harus dihitung satu pesawat.
    df["icao24"] = df["icao24"].str.strip().str.lower()
    df["di_darat"] = df["di_darat"].fillna(False).astype(bool)
    # Baris dengan waktu snapshot atau koordinat berupa teks rusak dibuang, bukan menggagalkan seluruh sampel.
    for kol in ("waktu_snapshot", "lat", "lon"):
        df[kol] = pd.to_numeric(df[kol], errors="coerce")
    df = df.dropna(subset=["waktu_snapshot", "lat", "lon"])
    # Kolom angka lain (ketinggian, kecepatan, laju vertikal) berupa teks rusak membuat perkaya()
    # gagal saat mengalikan ke kaki/km per jam; samakan dengan data live: jadikan angka, yang rusak kosong.
    for kol in ("alt_baro_m", "kecepatan_ms", "arah", "laju_vertikal", "alt_geo_m"):
        if kol in df.columns:
            df[kol] = pd.to_numeric(df[kol], errors="coerce")
    df["waktu_snapshot"] = df["waktu_snapshot"].astype("int64")
    df["waktu"] = pd.to_datetime(df["waktu_snapshot"], unit="s", utc=True)
    return df.reset_index(drop=True)


def info_sampel(df: pd.DataFrame) -> dict:
    """Ringkasan sampel untuk ditampilkan: jumlah snapshot, rentang waktu, pesawat unik."""
    if df.empty:
        return {"snapshot": 0, "mulai": None, "selesai": None, "pesawat": 0, "baris": 0}
    return {
        "snapshot": int(df["waktu_snapshot"].nunique()),
        "mulai": df["waktu"].min(),
        "selesai": df["waktu"].max(),
        "pesawat": int(df["icao24"].nunique()),
        "baris": len(df),
    }


def snapshot_terakhir(df: pd.DataFrame) -> pd.DataFrame:
    """Hanya baris dari snapshot paling akhir (posisi "sekarang" dalam sampel)."""
    if df.empty:
        return df
    t = df["waktu_snapshot"].max()
    return df[df["waktu_snapshot"] == t].reset_index(drop=True)


def muat_live_atau_sampel() -> tuple[pd.DataFrame, str, str]:
    """Mencoba adsb.lol, lalu OpenSky; jika keduanya gagal, memakai sampel.

    Mengembalikan (DataFrame satu snapshot, sumber, pesan) dengan
    ``sumber`` bernilai "live" atau "sampel".
    """
    kesalahan: list[str] = []
    try:
        df, info = adsb.ambil_dataframe()
        if df.empty:
            raise adsb.AdsbError("adsb.lol mengembalikan 0 pesawat untuk kotak Indonesia.")
        catatan = "" if info["berhasil"] == info["total"] else f" ({info['berhasil']}/{info['total']} wilayah terjawab)"
        return df, "live", f"Data live adsb.lol, {len(df)} pesawat{catatan}."
    except adsb.AdsbError as exc:
        kesalahan.append(str(exc))
    try:
        df = opensky.ambil_dataframe()
        if df.empty:
            raise opensky.OpenSkyError("OpenSky mengembalikan 0 pesawat untuk kotak Indonesia.")
        return df, "live", f"Data live OpenSky, {len(df)} pesawat."
    except opensky.OpenSkyError as exc:
        kesalahan.append(str(exc))
    sampel = snapshot_terakhir(muat_sampel())
    return sampel, "sampel", " ".join(kesalahan) + " Menampilkan sampel offline."
