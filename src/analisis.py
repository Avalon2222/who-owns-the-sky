"""Perhitungan di atas DataFrame pesawat: fase terbang, kepemilikan, kepadatan, bandara.

Semua fungsi di sini murni pandas/Python tanpa Streamlit agar mudah diuji.
Istilah:
- "snapshot" = satu kali tarik data OpenSky (semua pesawat pada satu detik).
- "jejak" = gabungan banyak snapshot; satu pesawat muncul berkali-kali.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src import maskapai as mk

R_BUMI_KM = 6371.0
KAKI_PER_METER = 3.28084


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Jarak great-circle (km) antara dua koordinat, bumi dianggap bola.

    >>> round(haversine_km(-6.1256, 106.6559, -8.7482, 115.1672))  # CGK ke DPS
    983
    """
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    # Pembulatan float bisa membuat a sedikit di atas 1 (titik antipoda) -> math domain error.
    return 2 * R_BUMI_KM * math.asin(math.sqrt(min(1.0, max(0.0, a))))


def haversine_vektor(lat: pd.Series, lon: pd.Series, lat0: float, lon0: float) -> pd.Series:
    """Versi vektor dari ``haversine_km`` untuk satu titik acuan terhadap banyak titik."""
    p1 = np.radians(lat.to_numpy(dtype=float))
    p2 = math.radians(lat0)
    dp = p2 - p1
    dl = np.radians(lon0 - lon.to_numpy(dtype=float))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * math.cos(p2) * np.sin(dl / 2) ** 2
    a = np.clip(a, 0.0, 1.0)
    return pd.Series(2 * R_BUMI_KM * np.arcsin(np.sqrt(a)), index=lat.index)


def fase_terbang(alt_m: float | None, laju_vertikal: float | None, di_darat: bool) -> str:
    """Menebak fase penerbangan dari ketinggian dan laju vertikal.

    Ambang: |laju vertikal| > 2,5 m/s (sekitar 500 kaki/menit) dianggap naik/turun.
    Di bawah 300 m tanpa data lain dianggap "Di darat / rendah".

    >>> fase_terbang(11000, 0.1, False)
    'Jelajah'
    >>> fase_terbang(2000, 8.0, False)
    'Naik'
    >>> fase_terbang(1500, -6.0, False)
    'Turun'
    >>> fase_terbang(None, None, True)
    'Di darat'
    """
    # di_darat bisa NaN (truthy!) atau pd.NA (bool() melempar TypeError) di jejak CSV.
    if di_darat is True or (not pd.isna(di_darat) and bool(di_darat)):
        return "Di darat"
    # pd.isna menangkap None, NaN, dan pd.NA (kolom Float64 nullable); pd.NA < 300 melempar TypeError.
    # Ketinggian inf (data rusak) juga tidak diketahui, bukan "Jelajah".
    if pd.isna(alt_m) or not math.isfinite(float(alt_m)):
        return "Tidak diketahui"
    # Laju vertikal inf tidak bisa dipercaya; anggap datar seperti nilai kosong.
    lv = 0.0 if pd.isna(laju_vertikal) or not math.isfinite(float(laju_vertikal)) else float(laju_vertikal)
    if alt_m < 300 and abs(lv) < 2.5:
        return "Di darat"
    if lv > 2.5:
        return "Naik"
    if lv < -2.5:
        return "Turun"
    return "Jelajah"


def bandara_terdekat(lat: float, lon: float, bandara: pd.DataFrame) -> tuple[str, float]:
    """Kode bandara terdekat dan jaraknya (km) dari sebuah titik."""
    jarak = haversine_vektor(bandara["lat"], bandara["lon"], lat, lon)
    # Titik tanpa koordinat membuat semua jarak NaN; idxmin lalu melempar ValueError.
    if jarak.isna().all():
        return "-", float("nan")
    i = jarak.idxmin()
    return str(bandara.loc[i, "kode"]), float(jarak.loc[i])


def perkaya(df: pd.DataFrame, bandara: pd.DataFrame | None = None) -> pd.DataFrame:
    """Menambah kolom turunan yang dipakai di seluruh aplikasi.

    Kolom baru: maskapai, negara_maskapai, fase, alt_kaki, kecepatan_kmh,
    bandara_terdekat, jarak_bandara_km (dua terakhir hanya bila ``bandara`` diberikan).
    """
    out = df.copy()
    if out.empty:
        for kol in ["maskapai", "negara_maskapai", "fase", "alt_kaki", "kecepatan_kmh",
                    "bandara_terdekat", "jarak_bandara_km"]:
            out[kol] = pd.Series(dtype="object")
        return out

    out["maskapai"] = out["callsign"].map(mk.tebak_maskapai)
    out["negara_maskapai"] = out["callsign"].map(mk.negara_maskapai).fillna(out["negara_asal"])
    out["fase"] = [
        fase_terbang(a, v, d)
        for a, v, d in zip(out["alt_baro_m"], out["laju_vertikal"], out["di_darat"])
    ]
    out["alt_kaki"] = (out["alt_baro_m"] * KAKI_PER_METER).round()
    out["kecepatan_kmh"] = (out["kecepatan_ms"] * 3.6).round()

    if bandara is not None and not bandara.empty:
        kode, jarak = [], []
        for lat, lon in zip(out["lat"], out["lon"]):
            k, j = bandara_terdekat(lat, lon, bandara)
            kode.append(k)
            jarak.append(round(j, 1))
        out["bandara_terdekat"] = kode
        out["jarak_bandara_km"] = jarak
    return out


def hitung_unik(df: pd.DataFrame, kolom: str, n: int | None = None) -> pd.DataFrame:
    """Jumlah pesawat unik (icao24) per nilai ``kolom``, urut menurun.

    Dipakai agar jejak (banyak snapshot) tidak menggandakan hitungan.
    Hasil: DataFrame dengan kolom [kolom, "pesawat", "persen"].
    """
    if df.empty:
        return pd.DataFrame(columns=[kolom, "pesawat", "persen"])
    # groupby membuang NaN; pesawat tanpa nilai (mis. negara kosong) diberi label agar tetap terhitung.
    # Teks kosong/spasi saja (OpenSky kadang mengirim origin_country "") juga tidak diketahui.
    nilai = df[kolom].astype("object")
    kosong = nilai.isna() | nilai.map(lambda v: isinstance(v, str) and not v.strip())
    kunci = nilai.where(~kosong, "Tidak diketahui")
    # mergesort: nilai dengan jumlah sama tetap urut abjad (urutan groupby), tidak acak.
    s = df.assign(**{kolom: kunci}).groupby(kolom)["icao24"].nunique().sort_values(ascending=False, kind="mergesort")
    total = df["icao24"].nunique()
    hasil = s.reset_index().rename(columns={"icao24": "pesawat"})
    hasil["persen"] = (hasil["pesawat"] / max(total, 1) * 100).round(1)
    # n=0 berarti nol baris; hanya None yang berarti tanpa batas.
    return hasil if n is None else hasil.head(max(n, 0))


def ringkasan_kepemilikan(df: pd.DataFrame) -> dict:
    """Angka-angka ringkas untuk kartu KPI: siapa yang "memiliki" langit saat ini."""
    if df.empty:
        return {
            "total": 0, "indonesia": 0, "persen_indonesia": 0.0,
            "negara_teratas": "-", "maskapai_teratas": "-", "asing": 0,
            "jumlah_negara": 0,
        }
    total = df["icao24"].nunique()
    indo = df.loc[df["negara_asal"] == "Indonesia", "icao24"].nunique()
    # Label "Tidak diketahui" dari hitung_unik bukan negara; jangan sampai jadi negara teratas.
    ada_negara = df["negara_asal"].notna() & (df["negara_asal"].astype(str).str.strip() != "")
    negara = hitung_unik(df[ada_negara], "negara_asal")
    per_maskapai = hitung_unik(df[~df["maskapai"].isin([mk.TIDAK_DIKENAL, mk.PENERBANGAN_UMUM])], "maskapai")
    return {
        "total": int(total),
        "indonesia": int(indo),
        "asing": int(total - indo),
        "persen_indonesia": round(indo / total * 100, 1) if total else 0.0,
        "negara_teratas": str(negara.iloc[0, 0]) if not negara.empty else "-",
        "maskapai_teratas": str(per_maskapai.iloc[0, 0]) if not per_maskapai.empty else "-",
        # Teks kosong dan label "Tidak diketahui" bukan negara; jangan ikut dihitung.
        "jumlah_negara": int(df.loc[ada_negara & (df["negara_asal"] != "Tidak diketahui"), "negara_asal"].nunique()),
    }


def grid_kepadatan(df: pd.DataFrame, ukuran_deg: float = 0.5) -> pd.DataFrame:
    """Membagi peta menjadi kotak ``ukuran_deg`` derajat dan menghitung isi tiap kotak.

    Hasil: [lat_tengah, lon_tengah, titik, pesawat], urut dari yang terpadat.
    ``titik`` = jumlah posisi (semua snapshot), ``pesawat`` = icao24 unik.
    Ukuran 0,5 derajat kira-kira 55 km di khatulistiwa.
    """
    if not (ukuran_deg > 0 and math.isfinite(ukuran_deg)):
        raise ValueError(f"ukuran_deg harus bilangan positif, bukan {ukuran_deg!r}")
    if df.empty:
        return pd.DataFrame(columns=["lat_tengah", "lon_tengah", "titik", "pesawat"])
    # Posisi tanpa koordinat (termasuk inf dari data rusak) tidak punya kotak; astype(int) akan gagal.
    koordinat = df[["lat", "lon"]].apply(pd.to_numeric, errors="coerce")
    g = df[np.isfinite(koordinat).all(axis=1)].copy()
    if g.empty:
        return pd.DataFrame(columns=["lat_tengah", "lon_tengah", "titik", "pesawat"])
    g["lat_sel"] = np.floor(g["lat"] / ukuran_deg).astype(int)
    g["lon_sel"] = np.floor(g["lon"] / ukuran_deg).astype(int)
    agg = (
        g.groupby(["lat_sel", "lon_sel"])
        .agg(titik=("icao24", "size"), pesawat=("icao24", "nunique"))
        .reset_index()
    )
    agg["lat_tengah"] = (agg["lat_sel"] + 0.5) * ukuran_deg
    agg["lon_tengah"] = (agg["lon_sel"] + 0.5) * ukuran_deg
    return (
        agg[["lat_tengah", "lon_tengah", "titik", "pesawat"]]
        .sort_values(["pesawat", "titik"], ascending=False)
        .reset_index(drop=True)
    )


def label_lokasi(lat: float, lon: float, bandara: pd.DataFrame) -> str:
    """Label ramah untuk sebuah koordinat: nama bandara terdekat beserta jaraknya."""
    kode, jarak = bandara_terdekat(lat, lon, bandara)
    if kode == "-":  # titik tanpa koordinat: tidak ada bandara yang bisa dicari
        return "Lokasi tidak diketahui"
    baris = bandara.loc[bandara["kode"] == kode].iloc[0]
    if jarak < 40:
        return f"Sekitar {baris['kota']} ({kode})"
    return f"{jarak:.0f} km dari {baris['kota']} ({kode})"


def bandara_tersibuk(
    df: pd.DataFrame,
    bandara: pd.DataFrame,
    radius_km: float = 60,
    alt_maks_m: float = 3500,
) -> pd.DataFrame:
    """Jumlah pesawat unik yang rendah (< ``alt_maks_m``) di sekitar tiap bandara.

    Setiap posisi rendah hanya dihitung untuk bandara TERDEKAT-nya, dan hanya bila
    jaraknya <= ``radius_km``. Dengan begitu bandara yang bertetangga (Changi dan
    Hang Nadim hanya terpaut 30 km) tidak saling menggandakan hitungan.
    Pesawat rendah di dekat bandara hampir pasti sedang lepas landas atau mendarat.
    Hasil: [kode, nama, kota, negara, pesawat], hanya bandara dengan pesawat > 0.
    """
    kolom = ["kode", "nama", "kota", "negara", "pesawat"]
    if df.empty or bandara.empty:
        return pd.DataFrame(columns=kolom)
    # Ketinggian kosong bukan berarti rendah: hanya posisi yang jelas di bawah ambang atau
    # jelas di darat yang dihitung. di_darat kosong (NaN/None) dianggap False.
    di_darat = df["di_darat"].map(lambda v: v is True or (not pd.isna(v) and bool(v))).astype(bool)
    rendah = df[(pd.to_numeric(df["alt_baro_m"], errors="coerce") < alt_maks_m) | di_darat].copy()
    if rendah.empty:
        return pd.DataFrame(columns=kolom)
    if "bandara_terdekat" not in rendah or "jarak_bandara_km" not in rendah:
        kode, jarak = [], []
        for lat, lon in zip(rendah["lat"], rendah["lon"]):
            k, j = bandara_terdekat(lat, lon, bandara)
            kode.append(k)
            jarak.append(j)
        rendah["bandara_terdekat"] = kode
        rendah["jarak_bandara_km"] = jarak
    dekat = rendah[rendah["jarak_bandara_km"] <= radius_km]
    hitung = dekat.groupby("bandara_terdekat")["icao24"].nunique()
    hasil = bandara[["kode", "nama", "kota", "negara"]].copy()
    hasil["pesawat"] = hasil["kode"].map(hitung).fillna(0).astype(int)
    return (
        hasil[hasil["pesawat"] > 0]
        # Bandara dengan jumlah sama diurutkan menurut kode supaya tabel tidak berganti urutan.
        .sort_values(["pesawat", "kode"], ascending=[False, True], kind="mergesort")
        .reset_index(drop=True)
    )


def panjang_jejak_km(jejak: pd.DataFrame) -> pd.DataFrame:
    """Total jarak yang ditempuh tiap pesawat sepanjang jejak (menjumlahkan segmen).

    Hasil: [icao24, callsign, maskapai, segmen, km], urut dari yang terjauh.
    Hanya pesawat dengan minimal 2 posisi.
    """
    if jejak.empty:
        return pd.DataFrame(columns=["icao24", "callsign", "maskapai", "segmen", "km"])
    j = jejak.sort_values(["icao24", "waktu_snapshot"])
    hasil = []
    for icao, grup in j.groupby("icao24"):
        # Posisi tanpa koordinat dilewati; haversine_km menjepit NaN jadi 0 km sehingga
        # segmen yang melewatinya diam-diam hilang dari total.
        # Koordinat tak hingga (data rusak) juga dilewati, kalau tidak total km-nya ikut NaN.
        koordinat = grup[["lat", "lon"]].apply(pd.to_numeric, errors="coerce")
        posisi = grup[np.isfinite(koordinat).all(axis=1)]
        if len(posisi) < 2:
            continue
        lat = posisi["lat"].to_numpy(dtype=float)
        lon = posisi["lon"].to_numpy(dtype=float)
        km = sum(haversine_km(lat[i], lon[i], lat[i + 1], lon[i + 1]) for i in range(len(lat) - 1))
        # Callsign kadang kosong di sebagian snapshot; pakai yang terakhir terisi.
        terisi = grup["callsign"].fillna("").astype(str).str.strip() != ""
        terakhir = grup[terisi].iloc[-1] if terisi.any() else grup.iloc[-1]
        hasil.append({
            "icao24": icao,
            "callsign": terakhir["callsign"],
            "maskapai": terakhir["maskapai"] if "maskapai" in grup else "",
            "segmen": len(posisi) - 1,
            "km": round(km, 1),
        })
    return (
        pd.DataFrame(hasil, columns=["icao24", "callsign", "maskapai", "segmen", "km"])
        # Banyak pesawat parkir sama-sama 0,0 km; jarak sama diurutkan menurut icao24 supaya tabel stabil.
        .sort_values(["km", "icao24"], ascending=[False, True], kind="mergesort")
        .reset_index(drop=True)
    )


# Kode squawk darurat internasional (ICAO): dipancarkan pilot lewat transponder.
SQUAWK_DARURAT = {"7500": "Pembajakan", "7600": "Gangguan radio", "7700": "Keadaan darurat"}


def pesawat_darurat(df: pd.DataFrame) -> pd.DataFrame:
    """Pesawat unik yang sedang memancarkan squawk darurat (7500/7600/7700), dengan kolom ``arti``.

    Squawk dibaca sebagai teks 4 digit; angka dari CSV (7700.0) dan spasi di ujung tetap dikenali.
    """
    if df.empty or "squawk" not in df.columns:
        return df.iloc[0:0].assign(arti=pd.Series(dtype="object"))
    kode = df["squawk"].map(_kode_squawk)
    hasil = df.assign(squawk=kode, arti=kode.map(SQUAWK_DARURAT))
    hasil = hasil[hasil["arti"].notna()]
    if "waktu" in hasil.columns:
        hasil = hasil.sort_values("waktu", kind="mergesort")
    return hasil.drop_duplicates("icao24", keep="last").reset_index(drop=True)


def _kode_squawk(v) -> str | None:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    teks = str(v).strip()
    if teks.endswith(".0"):
        teks = teks[:-2]
    return teks.zfill(4) if teks.isdigit() else None


def cari_pesawat(df: pd.DataFrame, teks: str) -> pd.DataFrame:
    """Saring pesawat menurut potongan callsign, icao24, maskapai, atau registrasi (tidak peka huruf besar-kecil).

    Beberapa kata dipisah spasi dicocokkan sebagai "atau": "GIA LNI" menampilkan Garuda dan Lion sekaligus.
    """
    kata = str(teks or "").lower().split()
    if not kata:
        return df.copy()
    kolom = [k for k in ("callsign", "icao24", "maskapai", "registrasi") if k in df.columns]
    if not kolom:
        return df.iloc[0:0].copy()
    gabung = df[kolom].fillna("").astype(str).agg(" ".join, axis=1).str.lower()
    topeng = pd.Series(False, index=df.index)
    for k in kata:
        topeng |= gabung.str.contains(k, regex=False)
    return df[topeng].copy()


def rekor_terkini(df: pd.DataFrame) -> dict:
    """Pesawat tertinggi dan tercepat di snapshot: {"tertinggi": baris | None, "tercepat": baris | None}.

    Pesawat di darat dan nilai kosong/inf tidak ikut; seri dimenangkan callsign yang lebih dulu menurut abjad.
    """
    hasil = {"tertinggi": None, "tercepat": None}
    if df.empty:
        return hasil
    udara = df[~df["di_darat"].fillna(False).astype(bool)] if "di_darat" in df.columns else df
    if "callsign" in udara.columns:
        udara = udara.sort_values("callsign", kind="mergesort", na_position="last")
    for kunci, kolom in (("tertinggi", "alt_kaki"), ("tercepat", "kecepatan_kmh")):
        if kolom not in udara.columns:
            continue
        nilai = pd.to_numeric(udara[kolom], errors="coerce").replace([np.inf, -np.inf], np.nan)
        if nilai.notna().any():
            hasil[kunci] = udara.loc[nilai.idxmax()]
    return hasil


MATA_ANGIN = ["Utara", "Timur Laut", "Timur", "Tenggara", "Selatan", "Barat Daya", "Barat", "Barat Laut"]


def sebaran_arah(df: pd.DataFrame) -> pd.DataFrame:
    """Jumlah pesawat unik di udara per arah terbang (8 mata angin), untuk grafik kompas.

    Setiap arah mencakup 45° berpusat pada sudutnya (Utara = 337,5°–22,5°). Pesawat di darat dan
    arah kosong/inf tidak dihitung. Selalu delapan baris berurutan searah jarum jam.
    """
    kolom = ["arah", "sudut", "pesawat"]
    if df.empty or "arah" not in df.columns:
        return pd.DataFrame({"arah": MATA_ANGIN, "sudut": range(0, 360, 45), "pesawat": 0}, columns=kolom)
    udara = df[~df["di_darat"].fillna(False).astype(bool)] if "di_darat" in df.columns else df
    sudut = pd.to_numeric(udara["arah"], errors="coerce").replace([np.inf, -np.inf], np.nan)
    kerja = udara.assign(_sudut=sudut)[sudut.notna()]
    # (sudut + 22,5) // 45 memetakan 337,5..360 kembali ke 0 (Utara) lewat modulo 8.
    kerja = kerja.assign(_idx=(((kerja["_sudut"] % 360) + 22.5) // 45).astype(int) % 8)
    jumlah = kerja.drop_duplicates("icao24", keep="last").groupby("_idx")["icao24"].nunique()
    return pd.DataFrame({
        "arah": MATA_ANGIN,
        "sudut": list(range(0, 360, 45)),
        "pesawat": [int(jumlah.get(i, 0)) for i in range(8)],
    }, columns=kolom)


def pesawat_dekat_bandara(df: pd.DataFrame, bandara: pd.DataFrame, kode: str, radius_km: float = 50.0) -> pd.DataFrame:
    """Pesawat dalam ``radius_km`` dari bandara ``kode`` (IATA, tidak peka huruf besar-kecil), terdekat dulu.

    Menambah kolom ``jarak_km``; pesawat tanpa koordinat dilewati. Kode yang tidak ada di daftar dan radius
    tidak positif ditolak dengan ValueError.
    """
    if not (radius_km > 0 and math.isfinite(radius_km)):
        raise ValueError("radius_km harus angka positif.")
    cocok = bandara[bandara["kode"].astype(str).str.upper() == str(kode).strip().upper()]
    if cocok.empty:
        raise ValueError(f"Bandara {kode!r} tidak ada di daftar.")
    if df.empty:
        return df.assign(jarak_km=pd.Series(dtype=float))
    b = cocok.iloc[0]
    jarak = haversine_vektor(pd.to_numeric(df["lat"], errors="coerce"), pd.to_numeric(df["lon"], errors="coerce"),
                             float(b["lat"]), float(b["lon"]))
    hasil = df.assign(jarak_km=jarak.round(1))
    hasil = hasil[hasil["jarak_km"] <= radius_km]
    return hasil.sort_values("jarak_km", kind="mergesort").reset_index(drop=True)


def bandingkan_maskapai(df: pd.DataFrame, maskapai_a: str, maskapai_b: str) -> pd.DataFrame:
    """Dua maskapai berdampingan: pesawat di udara/darat, ketinggian dan kecepatan median, negara registrasi utama.

    Baris = metrik, kolom = nama maskapai; maskapai yang tidak ada di snapshot tetap muncul dengan 0 dan "-".
    Hitungan memakai icao24 unik agar jejak berulang tidak menggandakan pesawat.
    """
    metrik = ["Pesawat", "Di udara", "Di darat", "Ketinggian median (kaki)", "Kecepatan median (km/jam)",
              "Registrasi utama"]
    kolom = {}
    for nama in (maskapai_a, maskapai_b):
        bagian = df[df["maskapai"] == nama].drop_duplicates("icao24", keep="last")
        darat = bagian["di_darat"].fillna(False).astype(bool) if len(bagian) else pd.Series(dtype=bool)
        alt = pd.to_numeric(bagian.loc[~darat, "alt_kaki"], errors="coerce").replace([np.inf, -np.inf], np.nan)
        laju = pd.to_numeric(bagian.loc[~darat, "kecepatan_kmh"], errors="coerce").replace([np.inf, -np.inf], np.nan)
        negara = bagian["negara_asal"].dropna().astype(str).str.strip()
        negara = negara[negara != ""].value_counts()
        kolom[nama] = [
            len(bagian), int((~darat).sum()), int(darat.sum()),
            f"{alt.median():,.0f}" if alt.notna().any() else "-",
            f"{laju.median():,.0f}" if laju.notna().any() else "-",
            str(negara.index[0]) if len(negara) else "-",
        ]
    return pd.DataFrame(kolom, index=metrik).astype(str).rename_axis("metrik").reset_index()


def temuan_cepat(df: pd.DataFrame) -> list[str]:
    """Kalimat temuan singkat dari snapshot terkini: porsi registrasi Indonesia, maskapai teramai, fase dominan.

    Hitungan memakai pesawat unik (icao24). Data kosong menghasilkan list kosong.
    """
    if df.empty:
        return []
    ring = ringkasan_kepemilikan(df)
    kalimat = [f"{ring['persen_indonesia']:.0f}% dari {ring['total']} pesawat di langit ini terdaftar di Indonesia."]
    if ring["maskapai_teratas"] != "-":
        per_maskapai = hitung_unik(df[df["maskapai"] == ring["maskapai_teratas"]], "maskapai")
        kalimat.append(f"Maskapai paling ramai: {ring['maskapai_teratas']} dengan {int(per_maskapai['pesawat'].iloc[0])} pesawat.")
    if "fase" in df.columns:
        fase = hitung_unik(df, "fase")
        if not fase.empty:
            kalimat.append(f"Fase terbanyak: {str(fase.iloc[0, 0]).lower()} ({fase.iloc[0]['persen']:.0f}% pesawat).")
    return kalimat
