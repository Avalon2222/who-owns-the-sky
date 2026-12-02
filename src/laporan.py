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


def laporan_markdown(df: pd.DataFrame, n_teratas: int = 5) -> str:
    """Laporan Markdown: angka utama, negara registrasi teratas, maskapai teratas, dan fase terbang."""
    waktu = pd.to_datetime(df["waktu"], errors="coerce", utc=True).max() if len(df) else pd.NaT
    judul_waktu = f" ({waktu.tz_convert('Asia/Jakarta'):%d %b %Y %H:%M} WIB)" if pd.notna(waktu) else ""
    baris = [f"# Who Owns the Sky: snapshot langit Indonesia{judul_waktu}", ""]
    if df.empty:
        baris.append("_Tidak ada pesawat yang cocok dengan filter._")
        return "\n".join(baris)
    r = analisis.ringkasan_kepemilikan(df)
    baris += [
        f"- Pesawat terpantau: **{r['total']:,}** dari **{r['jumlah_negara']}** negara registrasi",
        f"- Registrasi Indonesia: **{r['indonesia']:,}** ({r['persen_indonesia']:.0f}%), asing **{r['asing']:,}**",
        f"- Negara teratas: **{r['negara_teratas']}**; maskapai teratas: **{r['maskapai_teratas']}**",
    ]
    for kalimat in analisis.temuan_cepat(df):
        baris.append(f"- {kalimat}")
    negara = analisis.hitung_unik(df, "negara_asal").head(n_teratas)
    baris += ["", "## Negara registrasi teratas", "", "| Negara | Pesawat |", "|---|---|"]
    baris += [f"| {b.iloc[0]} | {int(b.iloc[1])} |" for _, b in negara.iterrows()]
    maskapai = analisis.hitung_unik(df, "maskapai").head(n_teratas)
    baris += ["", "## Maskapai teratas", "", "| Maskapai | Pesawat |", "|---|---|"]
    baris += [f"| {b.iloc[0]} | {int(b.iloc[1])} |" for _, b in maskapai.iterrows()]
    fase = df.groupby("fase")["icao24"].nunique().sort_values(ascending=False, kind="mergesort")
    baris += ["", "## Fase terbang", "", "| Fase | Pesawat |", "|---|---|"]
    baris += [f"| {nama} | {int(jumlah)} |" for nama, jumlah in fase.items()]
    baris += ["", "_Sumber: OpenSky Network (ADS-B); diolah di Who Owns the Sky._"]
    return "\n".join(baris)


def teks_bagikan(df: pd.DataFrame, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum snapshot saat ini, siap ditempel ke media sosial."""
    if df.empty:
        return "Who Owns the Sky: tidak ada pesawat yang cocok dengan filter saat ini."
    r = analisis.ringkasan_kepemilikan(df)
    teks = (
        f"Who Owns the Sky: {r['total']:,} pesawat di langit Indonesia saat ini, {r['persen_indonesia']:.0f}% registrasi "
        f"Indonesia dan {r['asing']:,} asing dari {r['jumlah_negara']} negara. Negara teratas {r['negara_teratas']}, "
        f"maskapai teratas {r['maskapai_teratas']}. #ADSB #avgeek"
    )
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks


KETERANGAN_KOLOM = {
    "icao24": "Alamat transponder 24-bit (unik per pesawat)", "callsign": "Callsign penerbangan",
    "negara_asal": "Negara registrasi pesawat", "maskapai": "Maskapai yang ditebak dari prefiks callsign",
    "negara_maskapai": "Negara asal maskapai", "fase": "Fase terbang (darat, naik, jelajah, turun)",
    "alt_kaki": "Ketinggian barometrik (kaki)", "kecepatan_kmh": "Kecepatan terhadap tanah (km/jam)",
    "arah": "Arah terbang (derajat)", "laju_vertikal": "Laju naik/turun (m/s)",
    "lat": "Lintang", "lon": "Bujur",
    "bandara_terdekat": "Bandara referensi terdekat", "jarak_bandara_km": "Jarak ke bandara terdekat (km)",
    "squawk": "Kode transponder", "waktu": "Waktu posisi (UTC)", "waktu_snapshot": "Waktu snapshot OpenSky (epoch)",
    "di_darat": "Apakah pesawat berada di darat",
}


def kamus_kolom(df: pd.DataFrame, keterangan: dict[str, str] | None = None) -> pd.DataFrame:
    """Kamus kolom otomatis: nama, tipe data, persentase terisi, contoh nilai, dan keterangan."""
    keterangan = KETERANGAN_KOLOM if keterangan is None else keterangan
    baris = []
    for kolom in df.columns:
        seri = df[kolom]
        terisi = seri.notna() & ~seri.astype(str).str.strip().eq("")
        contoh = seri[terisi]
        baris.append({
            "kolom": kolom,
            "tipe": str(seri.dtype),
            "terisi_persen": round(float(terisi.mean() * 100), 1) if len(seri) else 0.0,
            "contoh": str(contoh.iloc[0]) if len(contoh) else "",
            "keterangan": keterangan.get(kolom, ""),
        })
    return pd.DataFrame(baris, columns=["kolom", "tipe", "terisi_persen", "contoh", "keterangan"])
