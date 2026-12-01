"""Tes untuk parsing OpenSky, tebakan maskapai, dan perhitungan. Jalankan: python -m pytest tests/ -v"""

import math

import pandas as pd
import pytest

from src import analisis, maskapai, muat_data, opensky, peta

# ---------------------------------------------------------------- data uji
PAYLOAD = {
    "time": 1_793_469_804,
    "states": [
        # icao24, callsign, negara, t_pos, t_kontak, lon, lat, alt_baro, di_darat, kec, arah, lv, sensor, alt_geo, squawk, spi, sumber
        ["8a01af", "LNI890  ", "Indonesia", 1, 1, 107.1693, -6.3673, 5798.8, False, 204.1, 103.4, 10.4, None, 6164.6, "2415", False, 0],
        ["76b862", "TGW560  ", "Singapore", 1, 1, 105.8188, 1.4750, 8557.3, False, 213.7, 81.7, 3.6, None, 7825.7, None, False, 0],
        ["76b86c", "TGW116  ", "Singapore", 1, 1, 103.9958, 1.3591, None, True, 9.8, 202.5, None, None, None, None, False, 0],
        ["8a063a", "BTK7797 ", "Indonesia", 1, 1, 107.5825, -6.4493, 6568.4, False, 209.4, 90.4, -7.2, None, 6979.9, "2426", False, 0],
        ["abc123", "", "Indonesia", 1, 1, None, None, 1000.0, False, 100.0, 0.0, 0.0, None, None, None, False, 0],  # tanpa koordinat
        ["89647c", "UAE5CL  ", "United Arab Emirates", 1, 1, 100.0, 2.0, 11000.0, False, 250.0, 300.0, 0.1, None, 11200.0, None, False, 0],
    ],
}


@pytest.fixture
def bandara():
    return muat_data.muat_bandara()


@pytest.fixture
def df(bandara):
    return analisis.perkaya(opensky.states_ke_dataframe(PAYLOAD), bandara)


# ---------------------------------------------------------------- opensky
def test_states_ke_dataframe_membuang_baris_tanpa_koordinat():
    hasil = opensky.states_ke_dataframe(PAYLOAD)
    assert len(hasil) == 5
    assert "abc123" not in set(hasil["icao24"])


def test_states_ke_dataframe_membersihkan_callsign_dan_waktu():
    hasil = opensky.states_ke_dataframe(PAYLOAD)
    assert hasil.loc[0, "callsign"] == "LNI890"
    assert (hasil["waktu_snapshot"] == PAYLOAD["time"]).all()
    assert str(hasil["waktu"].dt.tz) == "UTC"
    assert "sensor" not in hasil.columns


def test_states_kosong_menghasilkan_dataframe_kosong_dengan_kolom():
    hasil = opensky.states_ke_dataframe({"time": 0, "states": None})
    assert hasil.empty
    assert "lat" in hasil.columns


def test_bbox_indonesia_masuk_akal():
    b = opensky.BBOX_INDONESIA
    assert b["lamin"] < -10 and b["lamax"] > 6
    assert b["lomin"] < 95 and b["lomax"] > 141


# ---------------------------------------------------------------- maskapai
@pytest.mark.parametrize(
    "callsign, harapan",
    [
        ("GIA412", "Garuda Indonesia"),
        ("LNI890", "Lion Air"),
        ("BTK7797", "Batik Air"),
        ("tgw560", "Scoot"),
        ("UAE5CL", "Emirates"),
        ("PK-LQH", maskapai.PENERBANGAN_UMUM),
        ("9VSHA", maskapai.PENERBANGAN_UMUM),
        ("ZZZ999", maskapai.TIDAK_DIKENAL),
        ("N123AB", maskapai.PENERBANGAN_UMUM),
        ("B-1234", maskapai.PENERBANGAN_UMUM),
        ("B-HNR", maskapai.PENERBANGAN_UMUM),
        # Maskapai yang belum ada di daftar bukan registrasi.
        ("BAW12", maskapai.TIDAK_DIKENAL),
        ("NCA123", maskapai.TIDAK_DIKENAL),
        ("BOX45", maskapai.TIDAK_DIKENAL),
        ("", maskapai.TIDAK_DIKENAL),
        (None, maskapai.TIDAK_DIKENAL),
        (float("nan"), maskapai.TIDAK_DIKENAL),
        ("   ", maskapai.TIDAK_DIKENAL),
    ],
)
def test_tebak_maskapai(callsign, harapan):
    assert maskapai.tebak_maskapai(callsign) == harapan


def test_prefix_dan_negara_maskapai():
    assert maskapai.prefix_callsign("CTV123") == "CTV"
    assert maskapai.prefix_callsign("PK-ABC") is None
    assert maskapai.negara_maskapai("SIA33") == "Singapura"
    assert maskapai.apakah_maskapai_indonesia("WON1234")
    assert not maskapai.apakah_maskapai_indonesia("QFA41")
    assert maskapai.prefix_callsign(float("nan")) is None
    assert maskapai.negara_maskapai(float("nan")) is None


def test_semua_kode_icao_tiga_huruf_kapital():
    for kode, (nama, negara) in maskapai.MASKAPAI.items():
        assert len(kode) == 3 and kode.isupper(), kode
        assert nama and negara


# ---------------------------------------------------------------- analisis
def test_haversine_cgk_dps_sekitar_983_km():
    assert analisis.haversine_km(-6.1256, 106.6559, -8.7482, 115.1672) == pytest.approx(983, abs=5)


def test_haversine_nol_dan_simetris():
    assert analisis.haversine_km(1, 2, 1, 2) == 0
    a = analisis.haversine_km(-6, 106, 1, 103)
    b = analisis.haversine_km(1, 103, -6, 106)
    assert a == pytest.approx(b)


def test_haversine_vektor_sama_dengan_skalar():
    lat = pd.Series([-6.2, 1.35, -8.7])
    lon = pd.Series([106.8, 103.8, 115.2])
    v = analisis.haversine_vektor(lat, lon, 0.0, 110.0)
    for i in range(3):
        assert v.iloc[i] == pytest.approx(analisis.haversine_km(lat[i], lon[i], 0.0, 110.0))


def test_haversine_antipoda_tidak_error():
    # Titik yang saling berseberangan di bumi: setengah keliling bumi, bukan ValueError.
    jarak = analisis.haversine_km(0.0, 0.0, 0.0, 180.0)
    assert jarak == pytest.approx(math.pi * analisis.R_BUMI_KM)
    v = analisis.haversine_vektor(pd.Series([0.0, 45.0]), pd.Series([180.0, 10.0]), 0.0, 0.0)
    assert not v.isna().any()
    assert v.iloc[0] == pytest.approx(math.pi * analisis.R_BUMI_KM)


@pytest.mark.parametrize(
    "alt, lv, darat, harapan",
    [
        (11000, 0.1, False, "Jelajah"),
        (2000, 8.0, False, "Naik"),
        (1500, -6.0, False, "Turun"),
        (None, None, True, "Di darat"),
        (100, 0.0, False, "Di darat"),
        (None, None, False, "Tidak diketahui"),
    ],
)
def test_fase_terbang(alt, lv, darat, harapan):
    assert analisis.fase_terbang(alt, lv, darat) == harapan


def test_perkaya_menambah_kolom_turunan(df):
    for kol in ["maskapai", "negara_maskapai", "fase", "alt_kaki", "kecepatan_kmh", "bandara_terdekat", "jarak_bandara_km"]:
        assert kol in df.columns
    lni = df[df["callsign"] == "LNI890"].iloc[0]
    assert lni["maskapai"] == "Lion Air"
    assert lni["fase"] == "Naik"
    assert lni["alt_kaki"] == pytest.approx(5798.8 * 3.28084, abs=1)
    assert lni["bandara_terdekat"] in {"CGK", "HLP"}  # di atas Jakarta/Bekasi
    tgw = df[df["callsign"] == "TGW116"].iloc[0]
    assert tgw["fase"] == "Di darat"
    assert tgw["bandara_terdekat"] == "SIN"


def test_perkaya_dataframe_kosong_tidak_error(bandara):
    kosong = opensky.states_ke_dataframe({"time": 0, "states": []})
    hasil = analisis.perkaya(kosong, bandara)
    assert hasil.empty and "maskapai" in hasil.columns


def test_hitung_unik_tidak_menggandakan_jejak(df):
    jejak = pd.concat([df, df.assign(waktu_snapshot=df["waktu_snapshot"] + 20)], ignore_index=True)
    per_negara = analisis.hitung_unik(jejak, "negara_asal")
    assert per_negara.set_index("negara_asal").loc["Indonesia", "pesawat"] == 2
    assert per_negara.set_index("negara_asal").loc["Singapore", "pesawat"] == 2
    assert per_negara["persen"].sum() == pytest.approx(100, abs=0.5)


def test_ringkasan_kepemilikan(df):
    r = analisis.ringkasan_kepemilikan(df)
    assert r["total"] == 5
    assert r["indonesia"] == 2 and r["asing"] == 3
    assert r["persen_indonesia"] == 40.0
    assert r["negara_teratas"] in {"Indonesia", "Singapore"}  # seri 2-2, urutan bebas
    assert r["maskapai_teratas"] == "Scoot"


def test_ringkasan_kosong():
    r = analisis.ringkasan_kepemilikan(pd.DataFrame(columns=["icao24", "negara_asal", "maskapai"]))
    assert r["total"] == 0 and r["negara_teratas"] == "-"


def test_grid_kepadatan_mengelompokkan_titik_berdekatan(df):
    g = analisis.grid_kepadatan(df, ukuran_deg=1.0)
    # LNI890 (-6.37, 107.17) dan BTK7797 (-6.45, 107.58) jatuh di sel yang sama
    teratas = g.iloc[0]
    assert teratas["pesawat"] == 2 and teratas["titik"] == 2
    assert teratas["lat_tengah"] == -6.5 and teratas["lon_tengah"] == 107.5
    assert g["titik"].sum() == len(df)


def test_bandara_tersibuk_memakai_bandara_terdekat(df, bandara):
    sibuk = analisis.bandara_tersibuk(df, bandara, radius_km=60, alt_maks_m=3500)
    # Hanya TGW116 yang rendah (di darat, Changi). Batam tidak boleh ikut terhitung.
    assert list(sibuk["kode"]) == ["SIN"]
    assert sibuk.iloc[0]["pesawat"] == 1


def test_label_lokasi(bandara):
    assert analisis.label_lokasi(1.36, 103.99, bandara) == "Sekitar Singapura (SIN)"
    assert "km dari" in analisis.label_lokasi(-3.0, 110.0, bandara)


def test_panjang_jejak(df):
    geser = df.copy()
    geser["waktu_snapshot"] += 20
    geser["lat"] += 0.1  # sekitar 11 km ke utara
    jejak = pd.concat([df, geser], ignore_index=True)
    hasil = analisis.panjang_jejak_km(jejak)
    assert len(hasil) == 5
    assert (hasil["segmen"] == 1).all()
    assert hasil["km"].iloc[0] == pytest.approx(11.1, abs=0.2)



def test_panjang_jejak_callsign_kosong_di_akhir():
    # Snapshot terakhir kehilangan callsign: tabel tetap menampilkan callsign terakhir yang terisi.
    jejak = pd.DataFrame({
        "icao24": ["8a01af"] * 3,
        "waktu_snapshot": [0, 20, 40],
        "lat": [-6.0, -5.9, -5.8],
        "lon": [107.0, 107.0, 107.0],
        "callsign": ["LNI890", "LNI890", ""],
        "maskapai": ["Lion Air", "Lion Air", maskapai.TIDAK_DIKENAL],
    })
    hasil = analisis.panjang_jejak_km(jejak)
    assert hasil.iloc[0]["callsign"] == "LNI890"
    assert hasil.iloc[0]["maskapai"] == "Lion Air"
    assert hasil.iloc[0]["segmen"] == 2

# ---------------------------------------------------------------- data & peta
def test_bandara_csv_valid(bandara):
    assert len(bandara) >= 30
    assert bandara["kode"].is_unique
    assert bandara["lat"].between(-12, 7).all() and bandara["lon"].between(94, 142).all()
    assert (bandara["negara"] == "Indonesia").sum() >= 25


def test_sampel_offline_bisa_dimuat():
    sampel = muat_data.muat_sampel()
    info = muat_data.info_sampel(sampel)
    assert info["snapshot"] >= 10
    assert info["pesawat"] >= 20
    terakhir = muat_data.snapshot_terakhir(sampel)
    assert terakhir["waktu_snapshot"].nunique() == 1
    assert sampel["lat"].between(-12, 7).all() and sampel["lon"].between(94, 142).all()


def test_peta_dibangun_tanpa_error(df, bandara):
    m = peta.peta_pesawat(df, bandara)
    html = m.get_root().render()
    assert "LNI890" in html and "arcgisonline" in html
    g = analisis.grid_kepadatan(df, 1.0).head(3)
    g["label"] = [analisis.label_lokasi(a, b, bandara) for a, b in zip(g["lat_tengah"], g["lon_tengah"])]
    m2 = peta.peta_heatmap(df, bandara, g)
    assert "HeatMap" in m2.get_root().render() or "heat" in m2.get_root().render().lower()


def test_warna_kelompok_negara():
    assert peta.kelompok_negara("Indonesia") == "Indonesia"
    assert peta.kelompok_negara("Hong Kong") == "Tiongkok & Hong Kong"
    assert peta.kelompok_negara("Peru") == peta.KELOMPOK_LAIN
    assert peta.warna_negara("Indonesia") == "#f2b705"
    assert peta.warna_negara(None) == peta.WARNA_KELOMPOK[peta.KELOMPOK_LAIN]


def test_fase_terbang_aman_untuk_pd_na():
    assert analisis.fase_terbang(pd.NA, 1.0, False) == "Tidak diketahui"
    assert analisis.fase_terbang(10_000.0, pd.NA, False) == "Jelajah"
    assert analisis.fase_terbang(200.0, pd.NA, False) == "Di darat"


def test_grid_kepadatan_melewati_posisi_tanpa_koordinat():
    df = pd.DataFrame({"lat": [1.1, None, 1.2], "lon": [100.1, 101.0, 100.2], "icao24": ["a", "b", "c"]})
    grid = analisis.grid_kepadatan(df)
    assert grid["titik"].sum() == 2
    assert analisis.grid_kepadatan(df.iloc[[1]]).empty


def test_bandara_terdekat_titik_tanpa_koordinat(bandara):
    kode, jarak = analisis.bandara_terdekat(float("nan"), float("nan"), bandara)
    assert kode == "-" and math.isnan(jarak)
    data = opensky.states_ke_dataframe(PAYLOAD).head(1).copy()
    data.loc[data.index[0], ["lat", "lon"]] = [float("nan"), float("nan")]
    hasil = analisis.perkaya(data, bandara)
    assert hasil["bandara_terdekat"].iloc[0] == "-"


def test_hitung_unik_n_nol_kosong(df):
    assert analisis.hitung_unik(df, "negara_asal", n=0).empty
    assert len(analisis.hitung_unik(df, "negara_asal", n=1)) == 1


def test_label_lokasi_tanpa_koordinat():
    bandara = pd.DataFrame({"kode": ["CGK"], "kota": ["Jakarta"], "lat": [-6.1256], "lon": [106.6559]})
    assert analisis.label_lokasi(float("nan"), float("nan"), bandara) == "Lokasi tidak diketahui"
    assert analisis.label_lokasi(-6.13, 106.66, bandara) == "Sekitar Jakarta (CGK)"


@pytest.mark.parametrize("di_darat", [float("nan"), pd.NA, None])
def test_fase_terbang_status_darat_kosong(di_darat):
    assert analisis.fase_terbang(11000, 0.0, di_darat) == "Jelajah"
    assert analisis.fase_terbang(2000, 8.0, di_darat) == "Naik"


def test_panjang_jejak_melewati_posisi_tanpa_koordinat():
    jejak = pd.DataFrame({
        "icao24": ["a"] * 3 + ["b"] * 2, "waktu_snapshot": [1, 2, 3, 1, 2],
        "lat": [-6.0, float("nan"), -6.1, -7.0, float("nan")], "lon": [106.0, 106.05, 106.0, 110.0, 110.0],
        "callsign": ["GIA1"] * 3 + ["LNI2"] * 2, "maskapai": ["Garuda"] * 3 + ["Lion"] * 2,
    })
    hasil = analisis.panjang_jejak_km(jejak)
    # b hanya punya satu posisi valid, jadi tidak ikut; a = satu segmen ~11,1 km, bukan 0 km.
    assert hasil["icao24"].tolist() == ["a"]
    assert hasil.iloc[0]["segmen"] == 1
    assert hasil.iloc[0]["km"] == pytest.approx(11.1, abs=0.1)


def test_bandara_tersibuk_ketinggian_kosong_bukan_rendah():
    bandara = pd.DataFrame({
        "kode": ["CGK", "DPS"], "nama": ["Soekarno-Hatta", "Ngurah Rai"], "kota": ["Jakarta", "Denpasar"],
        "negara": ["Indonesia"] * 2, "lat": [-6.1256, -8.7482], "lon": [106.6559, 115.1672],
    })
    df = pd.DataFrame({
        "icao24": ["a", "b", "c"], "alt_baro_m": [200.0, None, None], "di_darat": [False, None, True],
        "lat": [-6.13, -8.75, -8.74], "lon": [106.66, 115.17, 115.16],
    })
    hasil = analisis.bandara_tersibuk(df, bandara).set_index("kode")["pesawat"].to_dict()
    # b tidak diketahui ketinggiannya dan tidak di darat, jadi tidak dihitung; c di darat tetap dihitung.
    assert hasil == {"CGK": 1, "DPS": 1}


def test_hitung_unik_nilai_kosong_tetap_terhitung():
    df = pd.DataFrame({"icao24": ["a", "b", "c"], "negara_asal": ["Indonesia", None, float("nan")]})
    hasil = analisis.hitung_unik(df, "negara_asal")
    assert hasil["pesawat"].sum() == 3
    assert hasil.set_index("negara_asal").loc["Tidak diketahui", "pesawat"] == 2


def _pesawat_seri() -> pd.DataFrame:
    baris = []
    for i in range(60):
        for k in range(i % 3 + 1):
            baris.append({"icao24": f"{i:02d}{k}", "negara_asal": f"N{i:02d}", "lat": 1.0, "lon": 100.0})
    return pd.DataFrame(baris)


def test_hitung_unik_jumlah_seri_urut_abjad():
    hasil = analisis.hitung_unik(_pesawat_seri(), "negara_asal")
    teratas = hasil[hasil["pesawat"] == 3]["negara_asal"].tolist()
    assert teratas == sorted(teratas)


def test_grid_kepadatan_koordinat_tak_hingga_dan_ukuran_nol():
    df = _pesawat_seri()
    df.loc[0, "lat"] = float("inf")
    hasil = analisis.grid_kepadatan(df)
    assert hasil["titik"].sum() == len(df) - 1
    with pytest.raises(ValueError):
        analisis.grid_kepadatan(df, ukuran_deg=0)


def test_bandara_tersibuk_jumlah_seri_urut_kode():
    bandara = pd.DataFrame({
        "kode": [f"B{i:02d}" for i in range(60)][::-1],
        "nama": "x", "kota": "x", "negara": "x",
        "lat": [float(i) for i in range(60)][::-1], "lon": 100.0,
    })
    baris = []
    for i in range(60):
        for k in range(i % 3 + 1):
            baris.append({"icao24": f"{i:02d}{k}", "lat": float(i), "lon": 100.0,
                          "alt_baro_m": 500.0, "di_darat": False})
    hasil = analisis.bandara_tersibuk(pd.DataFrame(baris), bandara)
    tiga = hasil[hasil["pesawat"] == 3]["kode"].tolist()
    assert len(tiga) == 20
    assert tiga == sorted(tiga)


def test_panjang_jejak_lewati_koordinat_tak_hingga():
    jejak = pd.DataFrame({
        "icao24": ["a"] * 3,
        "callsign": ["GIA1"] * 3,
        "waktu_snapshot": [1, 2, 3],
        "lat": [0.0, float("inf"), 0.0],
        "lon": [100.0, 100.5, 101.0],
    })
    hasil = analisis.panjang_jejak_km(jejak)
    assert hasil.loc[0, "segmen"] == 1
    assert hasil.loc[0, "km"] == pytest.approx(111.2, abs=0.5)


def test_muat_sampel_icao24_disamakan_huruf_kecil(tmp_path):
    path = tmp_path / "snap.csv"
    pd.DataFrame({
        "icao24": ["7C1234", " 7c1234", "8a0001"],
        "callsign": ["QFA1", "QFA1", "GIA2"],
        "negara_asal": ["Australia", "Australia", "Indonesia"],
        "lat": [-6.0, -6.1, -7.0],
        "lon": [106.0, 106.1, 110.0],
        "waktu_snapshot": [1, 2, 2],
        "di_darat": [False, False, False],
    }).to_csv(path, index=False)
    df = muat_data.muat_sampel(path)
    assert df["icao24"].tolist() == ["7c1234", "7c1234", "8a0001"]
    assert muat_data.info_sampel(df)["pesawat"] == 2


def test_panjang_jejak_jarak_sama_urut_icao24():
    baris = []
    for i in range(60):
        for t in range(2):
            baris.append({
                "icao24": f"{i:06x}", "waktu_snapshot": t, "lat": float(t * (i % 3)), "lon": 100.0,
                "callsign": "X", "maskapai": "m",
            })
    hasil = analisis.panjang_jejak_km(pd.DataFrame(baris))
    for _, grup in hasil.groupby("km", sort=False):
        assert grup["icao24"].tolist() == sorted(grup["icao24"])
    assert hasil["km"].is_monotonic_decreasing


def test_negara_teratas_bukan_tidak_diketahui():
    df = pd.DataFrame({
        "icao24": ["a1", "a2", "a3", "a4"],
        "negara_asal": [None, None, None, "Singapore"],
        "maskapai": ["Tidak dikenal"] * 4,
    })
    r = analisis.ringkasan_kepemilikan(df)
    assert r["negara_teratas"] == "Singapore"
    assert r["total"] == 4


def test_muat_bandara_kode_dirapikan_dan_tidak_ganda(tmp_path):
    path = tmp_path / "bandara.csv"
    pd.DataFrame({
        "kode": ["CGK", " cgk", "DPS "],
        "nama": ["Soekarno-Hatta", "Soetta duplikat", "Ngurah Rai"],
        "kota": ["Tangerang", "Tangerang", "Denpasar"],
        "negara": ["Indonesia"] * 3,
        "lat": [-6.1256, -6.1256, -8.7482],
        "lon": [106.6559, 106.6559, 115.1672],
    }).to_csv(path, index=False)
    df = muat_data.muat_bandara(path)
    assert df["kode"].tolist() == ["CGK", "DPS"]
    assert df["nama"].iloc[0] == "Soekarno-Hatta"


@pytest.mark.parametrize(
    "alt,lv,harapan",
    [(float("inf"), 0.0, "Tidak diketahui"), (float("-inf"), 0.0, "Tidak diketahui"), (11000, float("inf"), "Jelajah")],
)
def test_fase_terbang_nilai_tak_hingga(alt, lv, harapan):
    assert analisis.fase_terbang(alt, lv, False) == harapan


def test_negara_kosong_berupa_teks_tidak_jadi_label_kosong():
    df = pd.DataFrame({
        "icao24": ["a1", "a2", "a3", "a4"],
        "negara_asal": ["", "  ", "", "Indonesia"],
        "maskapai": [maskapai.TIDAK_DIKENAL] * 4,
    })
    hasil = analisis.hitung_unik(df, "negara_asal")
    assert hasil["negara_asal"].tolist() == ["Tidak diketahui", "Indonesia"]
    assert analisis.ringkasan_kepemilikan(df)["negara_teratas"] == "Indonesia"


def test_jumlah_negara_tidak_menghitung_kosong_dan_tidak_diketahui():
    df = pd.DataFrame({
        "icao24": ["a1", "a2", "a3", "a4", "a5"],
        "negara_asal": ["", "  ", "Tidak diketahui", "Indonesia", "Singapore"],
        "maskapai": [maskapai.TIDAK_DIKENAL] * 5,
    })
    assert analisis.ringkasan_kepemilikan(df)["jumlah_negara"] == 2


def test_muat_bandara_koordinat_teks_rusak_dibuang(tmp_path):
    path = tmp_path / "bandara.csv"
    pd.DataFrame({
        "kode": ["CGK", "XXX", "DPS"],
        "nama": ["Soekarno-Hatta", "Rusak", "Ngurah Rai"],
        "kota": ["Tangerang", "?", "Denpasar"],
        "negara": ["Indonesia"] * 3,
        "lat": ["-6.1256", "-", "-8.7482"],
        "lon": ["106.6559", "106", "115.1672"],
    }).to_csv(path, index=False)
    df = muat_data.muat_bandara(path)
    assert df["kode"].tolist() == ["CGK", "DPS"]
    assert df["lat"].dtype.kind == "f"


def test_muat_sampel_waktu_snapshot_rusak_dibuang(tmp_path):
    path = tmp_path / "snap.csv"
    pd.DataFrame({
        "icao24": ["7c1234", "8a0001", "8a0002"],
        "callsign": ["QFA1", "GIA2", "GIA3"],
        "negara_asal": ["Australia", "Indonesia", "Indonesia"],
        "lat": [-6.0, -7.0, "x"],
        "lon": [106.0, 110.0, 110.0],
        "waktu_snapshot": [1, "kapan", 2],
        "di_darat": [False, False, False],
    }).to_csv(path, index=False)
    df = muat_data.muat_sampel(path)
    assert df["icao24"].tolist() == ["7c1234"]
    assert df["waktu_snapshot"].dtype.kind == "i"
    assert df["waktu"].iloc[0] == pd.Timestamp(1, unit="s", tz="UTC")


def test_muat_sampel_kolom_angka_teks_rusak_jadi_kosong(tmp_path):
    path = tmp_path / "snap.csv"
    pd.DataFrame({
        "icao24": ["7c1234", "8a0001"],
        "callsign": ["QFA1", "GIA2"],
        "negara_asal": ["Australia", "Indonesia"],
        "lat": [-6.0, -7.0],
        "lon": [106.0, 110.0],
        "waktu_snapshot": [1, 1],
        "di_darat": [False, False],
        "alt_baro_m": ["x", 11000.0],
        "kecepatan_ms": [250.0, "?"],
        "laju_vertikal": [0.0, 0.0],
    }).to_csv(path, index=False)
    df = muat_data.muat_sampel(path)
    assert df["alt_baro_m"].dtype.kind == "f" and pd.isna(df.loc[0, "alt_baro_m"])
    hasil = analisis.perkaya(df)
    assert hasil["fase"].tolist() == ["Tidak diketahui", "Jelajah"]
    assert hasil.loc[1, "alt_kaki"] == round(11000.0 * analisis.KAKI_PER_METER)


def test_muat_bandara_kode_kosong_dibuang(tmp_path):
    path = tmp_path / "bandara.csv"
    pd.DataFrame({
        "kode": ["CGK", None, "  ", "DPS"],
        "nama": ["Soekarno-Hatta", "Tanpa kode", "Spasi", "Ngurah Rai"],
        "kota": ["Tangerang", "?", "?", "Denpasar"],
        "negara": ["Indonesia"] * 4,
        "lat": [-6.1256, -6.2, -6.3, -8.7482],
        "lon": [106.6559, 106.7, 106.8, 115.1672],
    }).to_csv(path, index=False)
    df = muat_data.muat_bandara(path)
    assert df["kode"].tolist() == ["CGK", "DPS"]
    assert "NAN" not in df["kode"].tolist()


def test_pesawat_darurat_mengenali_kode_dan_format_angka():
    df = pd.DataFrame({
        "icao24": ["a1", "a2", "a3", "a4", "a1"],
        "callsign": ["GIA1", "LNI2", "BTK3", "QZ4", "GIA1"],
        "squawk": ["7700", 7600.0, " 2415 ", None, "7700"],
        "waktu": pd.to_datetime(["2026-01-01 00:00", "2026-01-01 00:00", "2026-01-01 00:00", "2026-01-01 00:00", "2026-01-01 00:01"]),
    })
    hasil = analisis.pesawat_darurat(df)
    assert list(hasil["icao24"]) == ["a2", "a1"]
    assert dict(zip(hasil["icao24"], hasil["arti"])) == {"a1": "Keadaan darurat", "a2": "Gangguan radio"}
    assert hasil.loc[hasil["icao24"] == "a2", "squawk"].iloc[0] == "7600"


def test_pesawat_darurat_tanpa_kolom_squawk():
    assert analisis.pesawat_darurat(pd.DataFrame({"icao24": ["a1"]})).empty
    assert analisis.pesawat_darurat(pd.DataFrame()).empty


def test_cari_pesawat_callsign_atau_maskapai(df):
    assert set(analisis.cari_pesawat(df, "lni")["callsign"]) == {"LNI890"}
    assert set(analisis.cari_pesawat(df, "LNI tgw")["callsign"]) == {"LNI890", "TGW560", "TGW116"}
    assert set(analisis.cari_pesawat(df, "8a063a")["callsign"]) == {"BTK7797"}
    assert len(analisis.cari_pesawat(df, "  ")) == len(df)
    assert analisis.cari_pesawat(df, "zzz").empty


def test_rekor_terkini_mengabaikan_darat_dan_inf():
    df = pd.DataFrame({
        "callsign": ["BBB", "AAA", "CCC", "DDD"],
        "di_darat": [False, False, True, False],
        "alt_kaki": [36000.0, 36000.0, 50000.0, float("inf")],
        "kecepatan_kmh": [800.0, 950.0, 2000.0, None],
    })
    rekor = analisis.rekor_terkini(df)
    assert rekor["tertinggi"]["callsign"] == "AAA"
    assert rekor["tercepat"]["callsign"] == "AAA"
    assert analisis.rekor_terkini(df.iloc[0:0]) == {"tertinggi": None, "tercepat": None}


def test_sebaran_arah_delapan_mata_angin():
    df = pd.DataFrame({
        "icao24": ["a", "b", "c", "d", "e", "f"],
        "arah": [350.0, 10.0, 90.0, 200.0, float("nan"), 45.0],
        "di_darat": [False, False, False, False, False, True],
    })
    hasil = analisis.sebaran_arah(df).set_index("arah")
    assert len(hasil) == 8
    assert hasil.loc["Utara", "pesawat"] == 2        # 350° dan 10° sama-sama utara
    assert hasil.loc["Timur", "pesawat"] == 1
    assert hasil.loc["Selatan", "pesawat"] == 1      # 200° masih dalam 157,5–202,5
    assert hasil.loc["Timur Laut", "pesawat"] == 0   # yang 45° sedang di darat
    assert hasil["pesawat"].sum() == 4


def test_sebaran_arah_kosong():
    hasil = analisis.sebaran_arah(pd.DataFrame(columns=["icao24", "arah", "di_darat"]))
    assert list(hasil["arah"])[0] == "Utara" and hasil["pesawat"].sum() == 0


def test_pesawat_dekat_bandara_urut_jarak(df, bandara):
    # LNI890 dan BTK7797 berada di sekitar Halim/Jakarta-Bandung; TGW116 di darat Changi.
    hasil = analisis.pesawat_dekat_bandara(df, bandara, "sin", radius_km=30)
    assert list(hasil["icao24"]) == ["76b86c"]
    assert hasil.loc[0, "jarak_km"] < 5
    lebar = analisis.pesawat_dekat_bandara(df, bandara, "HLP", radius_km=150)
    assert list(lebar["jarak_km"]) == sorted(lebar["jarak_km"])
    assert {"8a01af", "8a063a"} <= set(lebar["icao24"])


def test_pesawat_dekat_bandara_menolak_kode_dan_radius(df, bandara):
    with pytest.raises(ValueError, match="tidak ada"):
        analisis.pesawat_dekat_bandara(df, bandara, "XXX")
    with pytest.raises(ValueError, match="positif"):
        analisis.pesawat_dekat_bandara(df, bandara, "CGK", radius_km=0)


def test_bandingkan_maskapai_berdampingan():
    data = pd.DataFrame({
        "icao24": ["a", "a", "b", "c", "d"],
        "maskapai": ["Garuda Indonesia", "Garuda Indonesia", "Garuda Indonesia", "Lion Air", "Lion Air"],
        "di_darat": [False, False, True, False, False],
        "alt_kaki": [30000.0, 32000.0, 0.0, 10000.0, 20000.0],
        "kecepatan_kmh": [800.0, 820.0, 10.0, 500.0, 700.0],
        "negara_asal": ["Indonesia", "Indonesia", "Indonesia", "Indonesia", "Ireland"],
    })
    hasil = analisis.bandingkan_maskapai(data, "Garuda Indonesia", "Lion Air").set_index("metrik")
    # Pesawat "a" muncul dua kali di jejak tetapi dihitung sekali (posisi terakhir).
    assert hasil.loc["Pesawat", "Garuda Indonesia"] == "2"
    assert hasil.loc["Di darat", "Garuda Indonesia"] == "1"
    assert hasil.loc["Ketinggian median (kaki)", "Garuda Indonesia"] == "32,000"
    assert hasil.loc["Kecepatan median (km/jam)", "Lion Air"] == "600"


def test_bandingkan_maskapai_tidak_ada_di_snapshot(df):
    hasil = analisis.bandingkan_maskapai(df, "Lion Air", "Maskapai Fiktif").set_index("metrik")
    assert hasil.loc["Pesawat", "Maskapai Fiktif"] == "0"
    assert hasil.loc["Registrasi utama", "Maskapai Fiktif"] == "-"


def test_temuan_cepat_dari_snapshot(df):
    kalimat = analisis.temuan_cepat(df)
    # Pesawat tanpa koordinat dibuang saat parsing, jadi tersisa 5 (2 terdaftar di Indonesia).
    assert kalimat[0] == "40% dari 5 pesawat di langit ini terdaftar di Indonesia."
    assert kalimat[1].startswith("Maskapai paling ramai: ") and kalimat[1].endswith("dengan 2 pesawat.")
    assert kalimat[2].startswith("Fase terbanyak: ")


def test_temuan_cepat_kosong(df):
    assert analisis.temuan_cepat(df.iloc[0:0]) == []
