"""Who Owns the Sky? — peta pesawat di atas Indonesia dari data ADS-B publik (adsb.lol).

Jalankan: streamlit run app.py
Struktur file ini dibaca dari atas ke bawah: konfigurasi → data → sidebar → KPI → tab.
"""

from __future__ import annotations

import os
from datetime import timezone, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from src import (
    adsb, aksesibel, analisis, cuplikan, dua_periode, glosarium, kamus_data, kesegaran, klasemen, laporan, muat_data,
    mulai_cepat, opensky, panduan, pencarian, peta, sitasi, tautan,
)
from src import maskapai as mk

# ------------------------------------------------------------------ konfigurasi
st.set_page_config(page_title="Who Owns the Sky?", page_icon="✈️", layout="wide")

# Sumber live utama adalah adsb.lol (tanpa akun). OpenSky hanya cadangan; kredensialnya
# opsional dan di Streamlit Community Cloud diisi lewat menu Secrets:
#   [opensky]
#   client_id = "..."
#   client_secret = "..."
# Jika semua sumber live gagal, aplikasi jatuh ke sampel offline.
try:
    _opensky = st.secrets.get("opensky", {})
    for _kunci in ("client_id", "client_secret"):
        if _opensky.get(_kunci):
            os.environ.setdefault(f"OPENSKY_{_kunci.upper()}", str(_opensky[_kunci]))
except Exception:  # tidak ada berkas secrets: akses anonim
    pass

WIB = timezone(timedelta(hours=7))
EMAS = "#f2b705"
ABU = "#6c7a89"
TEMPLATE = "plotly_dark"
MAKS_SNAPSHOT_SESI = 120  # batas jejak yang disimpan di memori saat mode live


def fmt_wib(ts) -> str:
    """Timestamp UTC → teks WIB, misalnya '01 Nov 2026 01:05 WIB'."""
    if ts is None or pd.isna(ts):
        return "-"
    return pd.Timestamp(ts).tz_convert(WIB).strftime("%d %b %Y %H:%M:%S WIB")


def grafik_batang(df: pd.DataFrame, x: str, y: str, judul: str, sorot: str | None = None, hover=None) -> go.Figure:
    """Batang horizontal satu warna; satu kategori (misalnya Indonesia) bisa disorot emas."""
    warna = [EMAS if v == sorot else ABU for v in df[y]] if sorot else EMAS
    fig = go.Figure(
        go.Bar(
            x=df[x], y=df[y], orientation="h",
            marker_color=warna, marker_line_width=0,
            text=df[x], textposition="outside", cliponaxis=False,
            customdata=df[hover] if hover else None,
            hovertemplate="<b>%{y}</b><br>%{x} pesawat" + ("<br>%{customdata}%" if hover else "") + "<extra></extra>",
        )
    )
    fig.update_layout(
        template=TEMPLATE, title=judul, height=max(300, 28 * len(df) + 90),
        margin=dict(l=10, r=40, t=50, b=10), yaxis=dict(autorange="reversed", title=""),
        xaxis=dict(title="pesawat unik", showgrid=True, gridcolor="#223"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


@st.cache_data(show_spinner=False)
def bandara_df() -> pd.DataFrame:
    return muat_data.muat_bandara()


@st.cache_data(show_spinner=False)
def sampel_df() -> pd.DataFrame:
    return analisis.perkaya(muat_data.muat_sampel(), bandara_df())


@st.cache_data(ttl=30, show_spinner=False)
def live_df() -> tuple[pd.DataFrame, str, str]:
    """Snapshot live (cache 30 detik agar tidak membebani adsb.lol). Jatuh ke sampel bila gagal."""
    df, sumber, pesan = muat_data.muat_live_atau_sampel()
    return analisis.perkaya(df, bandara_df()), sumber, pesan


def tambah_ke_jejak_sesi(snapshot: pd.DataFrame) -> pd.DataFrame:
    """Mode live: kumpulkan snapshot yang pernah dilihat agar heatmap punya jejak."""
    jejak = st.session_state.get("jejak_live")
    if jejak is None or jejak.empty:
        jejak = snapshot
    elif snapshot["waktu_snapshot"].iloc[0] not in set(jejak["waktu_snapshot"].unique()):
        jejak = pd.concat([jejak, snapshot], ignore_index=True)
        waktu = sorted(jejak["waktu_snapshot"].unique())
        if len(waktu) > MAKS_SNAPSHOT_SESI:
            jejak = jejak[jejak["waktu_snapshot"].isin(waktu[-MAKS_SNAPSHOT_SESI:])]
    st.session_state["jejak_live"] = jejak
    return jejak


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    # APA: nilai awal filter bisa datang dari URL, dibaca sekali per sesi. MENGAPA: tautan yang dibagikan
    # membuka tampilan yang sama, dan URL rusak cukup diabaikan.
    if "params_awal" not in st.session_state:
        st.session_state.params_awal = st.query_params.to_dict()
    params_url = st.session_state.params_awal

    st.title("✈️ Who Owns the Sky?")
    st.caption("Setiap pesawat meninggalkan jejak.")

    sumber_pilihan = st.radio(
        "Data source",
        ["Live (adsb.lol)", "Offline sample"],
        index=1 if tautan.baca_pilihan(params_url, "sumber", ["live", "sampel"], "live") == "sampel" else 0,
        help="Live menarik data ADS-B terbaru dari adsb.lol (gratis, tanpa akun), dengan OpenSky sebagai cadangan. "
             "Sampel offline adalah rekaman beberapa snapshot yang disertakan dalam repositori.",
    )
    kol_a, kol_b = st.columns(2)
    if kol_a.button("🔄 Refresh", width="stretch", help="Ambil snapshot baru (cache 30 detik)."):
        live_df.clear()
    if kol_b.button("🧹 Clear trail", width="stretch", help="Kosongkan jejak yang terkumpul di mode live."):
        st.session_state.pop("jejak_live", None)

    bandara = bandara_df()
    if sumber_pilihan.startswith("Live"):
        terkini, sumber, pesan = live_df()
        if sumber == "live":
            jejak = tambah_ke_jejak_sesi(terkini)
        else:
            jejak = sampel_df()
            terkini = muat_data.snapshot_terakhir(jejak)
    else:
        jejak = sampel_df()
        terkini = muat_data.snapshot_terakhir(jejak)
        sumber, pesan = "sampel", "Sampel offline dari repositori."

    st.divider()
    st.subheader("Filter")
    negara_opsi = sorted(terkini["negara_asal"].dropna().unique().tolist())
    negara_pilih = st.multiselect("Registration country", negara_opsi,
                                 default=tautan.baca_daftar(params_url, "negara", negara_opsi, []))
    maskapai_opsi = analisis.hitung_unik(terkini, "maskapai")["maskapai"].tolist()
    maskapai_pilih = st.multiselect("Airline", maskapai_opsi,
                                   default=tautan.baca_daftar(params_url, "maskapai", maskapai_opsi, []))
    sembunyikan_darat = st.checkbox("Hide aircraft on ground", value=tautan.baca_saklar(params_url, "hanya_udara", False))
    alt_maks = int(max(45000, (terkini["alt_kaki"].max() if terkini["alt_kaki"].notna().any() else 45000)))
    rentang_alt = st.slider("Altitude (ft)", 0, alt_maks, (0, alt_maks), step=1000)

    st.divider()
    # APA: filter aktif ditulis ke URL. MENGAPA: alamat halaman bisa disalin untuk membagikan tampilan ini;
    # nilai bawaan tidak ditulis supaya tautan tetap pendek.
    nilai_url = {"sumber": "live" if sumber_pilihan.startswith("Live") else "sampel", "negara": negara_pilih,
                 "maskapai": maskapai_pilih, "hanya_udara": sembunyikan_darat}
    bawaan_url = {"sumber": "live", "negara": [], "maskapai": [], "hanya_udara": False}
    tautan.terapkan(st.query_params, tautan.buat_params(nilai_url, bawaan_url), list(bawaan_url))
    st.caption("🔗 Filter tersimpan di alamat halaman. Salin URL untuk membagikan tampilan ini.")

    mode_belajar = st.toggle("🎓 Learning mode", value=False, help="Tampilkan penjelasan konsep di setiap bagian.")
    st.caption(
        "Data: [adsb.lol](https://adsb.lol) (cadangan [OpenSky](https://opensky-network.org)) · peta dasar Esri. "
        "Posisi pesawat berasal dari penerima sukarelawan, sehingga cakupan di Indonesia timur tipis."
    )


def terapkan_filter(df: pd.DataFrame) -> pd.DataFrame:
    hasil = df
    if negara_pilih:
        hasil = hasil[hasil["negara_asal"].isin(negara_pilih)]
    if maskapai_pilih:
        hasil = hasil[hasil["maskapai"].isin(maskapai_pilih)]
    if sembunyikan_darat:
        hasil = hasil[~hasil["di_darat"] & (hasil["fase"] != "Di darat")]
    lo, hi = rentang_alt
    if (lo, hi) != (0, alt_maks):
        alt = hasil["alt_kaki"].fillna(0)
        hasil = hasil[alt.between(lo, hi)]
    return hasil


terkini_f = terapkan_filter(terkini)
jejak_f = terapkan_filter(jejak)

# ------------------------------------------------------------------ judul & KPI
st.title("Who Owns the Sky?")
st.markdown(
    "Siapa yang menguasai ruang udara Indonesia **saat ini**? Setiap ikon adalah satu pesawat yang "
    "memancarkan sinyal ADS-B dan tertangkap jaringan penerima publik (adsb.lol). "
    "Warna menunjukkan negara registrasi, arah ikon mengikuti arah terbang."
)

if sumber == "live":
    st.success(f"🟢 {pesan} Snapshot {fmt_wib(terkini['waktu'].iloc[0]) if len(terkini) else '-'}.", icon=None)
elif sumber_pilihan.startswith("Live"):
    st.warning(f"🟠 {pesan} Snapshot sampel: {fmt_wib(terkini['waktu'].iloc[0]) if len(terkini) else '-'}.")
else:
    info = muat_data.info_sampel(jejak)
    st.info(
        f"📼 Sampel offline: {info['snapshot']} snapshot, {info['pesawat']} pesawat unik, "
        f"{fmt_wib(info['mulai'])} sampai {fmt_wib(info['selesai'])}."
    )

darurat = analisis.pesawat_darurat(terkini)
for _, d in darurat.iterrows():
    st.error(f"🚨 Squawk {d['squawk']} ({d['arti']}): {d.get('callsign') or d['icao24']} "
             f"di {d['lat']:.2f}, {d['lon']:.2f}. Kode bisa juga salah ketik pilot; cek sumber resmi.")

ringkas = analisis.ringkasan_kepemilikan(terkini_f)
k1, k2, k3, k4, k5 = st.columns([1, 1.1, 1, 1.5, 1.9])
k1.metric("Pesawat terdeteksi", ringkas["total"])
k2.metric("Registrasi Indonesia", f"{ringkas['persen_indonesia']}%", f"{ringkas['indonesia']} pesawat", delta_color="off")
k3.metric("Registrasi asing", ringkas["asing"], f"{ringkas['jumlah_negara']} negara", delta_color="off")
k4.metric("Negara teratas", ringkas["negara_teratas"])
k5.metric("Maskapai teratas", ringkas["maskapai_teratas"])

if mode_belajar:
    with st.expander("🎓 Apa itu ADS-B dan dari mana angka ini berasal?", expanded=True):
        st.markdown(
            """
            **ADS-B** (Automatic Dependent Surveillance–Broadcast) adalah sinyal radio yang dipancarkan pesawat
            sekitar satu kali per detik, berisi identitas (alamat ICAO 24-bit), posisi GPS, ketinggian, kecepatan,
            dan arah. Sinyal ini tidak terenkripsi, sehingga siapa pun dengan antena murah dapat menerimanya.

            **adsb.lol** mengumpulkan sinyal dari ribuan penerima sukarelawan dan menyediakannya lewat API gratis
            tanpa akun. Aplikasi ini memanggil `GET /v2/lat/{lat}/lon/{lon}/dist/{dist}` untuk dua lingkaran
            yang menutup Indonesia (`src/adsb.py`), lalu:

            1. menggabungkan hasil kedua lingkaran, mengubah kaki dan knot ke meter dan m/s (`ac_ke_dataframe`),
            2. menebak maskapai dari 3 huruf pertama callsign (`src/maskapai.py`),
            3. menebak fase terbang dari ketinggian dan laju vertikal (`src/analisis.py`).

            **"Registrasi Indonesia"** adalah negara tempat pesawat terdaftar, ditebak dari awalan registrasi
            (`PK-` = Indonesia) atau blok alamat ICAO 24-bit, bukan negara maskapai yang mengoperasikannya.
            Jika adsb.lol tidak dapat dihubungi, aplikasi mencoba OpenSky Network, lalu sampel offline.
            """
        )

# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("Posisi pesawat" + ("" if sumber == "live" else " (sampel offline)"), jejak["waktu"],
                              "langsung" if sumber == "live" else "statis"),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


# Navigasi memakai segmented control, bukan st.tabs: tab tersembunyi berukuran 0 piksel
# membuat Leaflet (terutama HeatMap) gagal menggambar peta kedua. Hanya satu halaman dirender.
HALAMAN = ["🛩️ Live map", "🔥 Trail heatmap", "👑 Who owns the sky", "📋 Data & sources", "🧭 How it works"]
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak halaman; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(HALAMAN))
halaman = st.segmented_control("Halaman", HALAMAN, default=HALAMAN[0], label_visibility="collapsed")
if halaman is None:
    halaman = HALAMAN[0]
tampilkan_tip(halaman)

# ------------------------------------------------------------------ tab peta
if halaman == HALAMAN[0]:
    if terkini_f.empty:
        st.warning("Tidak ada pesawat yang lolos filter.")
    else:
        m = peta.peta_pesawat(terkini_f, bandara)
        st_folium(m, use_container_width=True, height=560, returned_objects=[], key="peta_pesawat")
        legenda = " · ".join(
            f"<span style='color:{w};font-weight:700'>■</span> {k}" for k, w in peta.WARNA_KELOMPOK.items()
        )
        st.markdown(f"<div style='font-size:13px'>{legenda} · <span style='color:#fff'>●</span> bandara</div>",
                    unsafe_allow_html=True)
        st.caption("Klik ikon untuk detail: callsign, maskapai, ketinggian, kecepatan, bandara terdekat.")

    if mode_belajar:
        with st.expander("🎓 Bagaimana ikon pesawat diputar sesuai arah?"):
            st.markdown(
                """
                Folium tidak punya marker berbentuk pesawat, jadi `src/peta.py` membuat **DivIcon**: potongan HTML
                berisi SVG pesawat dengan gaya `transform: rotate(<arah>deg)`. Kolom `arah` dari ADS-B adalah
                *true track* dalam derajat searah jarum jam dari utara, dan SVG-nya digambar menghadap ke atas,
                sehingga keduanya langsung cocok tanpa konversi.

                ```python
                svg = f'<svg ... style="transform: rotate({arah:.0f}deg)"><path d="..." fill="{warna}"/></svg>'
                folium.DivIcon(html=svg, icon_size=(22, 22), icon_anchor=(11, 11))
                ```
                `icon_anchor` di tengah penting agar pesawat berputar pada porosnya, bukan pada sudut kiri atas.
                """
            )

# ------------------------------------------------------------------ tab heatmap
if halaman == HALAMAN[1]:
    info_jejak = muat_data.info_sampel(jejak_f)
    if sumber == "live" and info_jejak["snapshot"] < 3:
        st.info(
            f"Jejak live baru {info_jejak['snapshot']} snapshot. Tekan **Refresh** beberapa kali (jeda 30 detik) "
            "agar jejak terkumpul, atau beralih ke **Sampel offline** untuk melihat heatmap dari rekaman penuh."
        )
    kh1, kh2, kh3 = st.columns(3)
    ukuran_sel = kh1.select_slider("Ukuran sel kepadatan (derajat)", [0.25, 0.5, 1.0], value=0.5)
    radius_heat = kh2.slider("Radius heatmap", 6, 30, 14)
    jumlah_sel = kh3.slider("Sel terpadat ditandai", 0, 10, 5)
    grid = analisis.grid_kepadatan(jejak_f, ukuran_sel)
    teratas = grid.head(jumlah_sel).copy()
    if not teratas.empty:
        teratas["label"] = [analisis.label_lokasi(a, b, bandara) for a, b in zip(teratas["lat_tengah"], teratas["lon_tengah"])]
    if jejak_f.empty:
        st.warning("Tidak ada jejak yang lolos filter.")
    else:
        m2 = peta.peta_heatmap(jejak_f, bandara, teratas if jumlah_sel else None, radius=radius_heat, blur=radius_heat + 4)
        st_folium(m2, use_container_width=True, height=560, returned_objects=[], key="peta_heatmap")
    st.caption(
        f"Heatmap dibangun dari {info_jejak['baris']:,} posisi, {info_jejak['snapshot']} snapshot, "
        f"{info_jejak['pesawat']} pesawat unik ({fmt_wib(info_jejak['mulai'])} – {fmt_wib(info_jejak['selesai'])})."
    )

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Busiest grid cells")
        if teratas.empty:
            st.write("-")
        else:
            tampil = teratas.rename(columns={"label": "Lokasi", "pesawat": "Pesawat unik", "titik": "Posisi terekam",
                                             "lat_tengah": "Lat", "lon_tengah": "Lon"})
            st.dataframe(tampil[["Lokasi", "Pesawat unik", "Posisi terekam", "Lat", "Lon"]],
                         width="stretch", hide_index=True)
    with c2:
        st.subheader("Longest trails")
        pj = analisis.panjang_jejak_km(jejak_f).head(10)
        if pj.empty:
            st.write("Perlu minimal 2 snapshot.")
        else:
            st.dataframe(pj.rename(columns={"callsign": "Callsign", "maskapai": "Maskapai", "segmen": "Segmen", "km": "Jarak (km)"})
                         [["Callsign", "Maskapai", "Segmen", "Jarak (km)"]], width="stretch", hide_index=True)

    if mode_belajar:
        with st.expander("🎓 Mengapa heatmap bisa menunjukkan 'rute' padahal datanya hanya titik?"):
            st.markdown(
                """
                Satu snapshot hanya berisi **posisi sesaat**. Namun jika snapshot diambil setiap 20 detik selama
                20 menit, sebuah pesawat berkecepatan 850 km/jam akan meninggalkan 60 titik sepanjang sekitar 280 km.
                Ratusan pesawat yang melakukan hal yang sama akan menggambar koridor penerbangan dengan sendirinya;
                heatmap hanya "menyalakan" tempat yang banyak titiknya.

                **Grid kepadatan** (`grid_kepadatan` di `src/analisis.py`) bekerja lebih sederhana lagi: koordinat
                dibulatkan ke bawah ke kelipatan ukuran sel, lalu dihitung per sel.

                ```python
                g["lat_sel"] = np.floor(g["lat"] / ukuran_deg)
                g["lon_sel"] = np.floor(g["lon"] / ukuran_deg)
                agg = g.groupby(["lat_sel", "lon_sel"]).agg(titik=("icao24", "size"), pesawat=("icao24", "nunique"))
                ```
                Perhatikan dua ukuran berbeda: `titik` menghitung semua posisi (pesawat lambat atau yang berputar
                menunggu mendarat akan menumpuk), sedangkan `pesawat` menghitung pesawat unik (icao24).
                """
            )

# ------------------------------------------------------------------ tab pemilik
if halaman == HALAMAN[2]:
    if terkini_f.empty:
        st.warning("Tidak ada pesawat yang lolos filter.")
    else:
        temuan = analisis.temuan_cepat(terkini_f)
        if temuan:
            st.markdown("**Temuan cepat:**\n" + "\n".join(f"- {k}" for k in temuan))
        g1, g2 = st.columns(2)
        per_negara = analisis.hitung_unik(terkini_f, "negara_asal", 12)
        aksesibel.tampilkan_grafik(g1, "g1", 
            grafik_batang(per_negara, "pesawat", "negara_asal", "Negara registrasi (snapshot terkini)", sorot="Indonesia", hover="persen"),
            width="stretch",
        )
        per_maskapai = analisis.hitung_unik(
            terkini_f[~terkini_f["maskapai"].isin([mk.TIDAK_DIKENAL, mk.PENERBANGAN_UMUM])], "maskapai", 12
        )
        indo_maskapai = {nama for nama, negara in mk.MASKAPAI.values() if negara == "Indonesia"}
        fig_m = grafik_batang(per_maskapai, "pesawat", "maskapai", "Maskapai dari callsign (snapshot terkini)", hover="persen")
        fig_m.update_traces(marker_color=[EMAS if m_ in indo_maskapai else ABU for m_ in per_maskapai["maskapai"]])
        aksesibel.tampilkan_grafik(g2, "g2", fig_m, width="stretch")
        st.caption("Emas = Indonesia. Pesawat tanpa callsign maskapai (penerbangan umum, militer, kosong) tidak masuk grafik maskapai.")

        g3, g4 = st.columns(2)
        per_fase = analisis.hitung_unik(terkini_f, "fase")
        aksesibel.tampilkan_grafik(g3, "g3", grafik_batang(per_fase, "pesawat", "fase", "Fase penerbangan", hover="persen"), width="stretch")

        alt = terkini_f["alt_kaki"].dropna()
        fig_alt = px.histogram(alt, nbins=18, template=TEMPLATE, title="Sebaran ketinggian (kaki)",
                               color_discrete_sequence=[EMAS])
        fig_alt.update_layout(showlegend=False, xaxis_title="kaki", yaxis_title="pesawat", bargap=0.08,
                              margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", height=360)
        fig_alt.update_traces(hovertemplate="%{x} kaki<br>%{y} pesawat<extra></extra>")
        aksesibel.tampilkan_grafik(g4, "g4", fig_alt, width="stretch")

        arah = analisis.sebaran_arah(terkini_f)
        fig_arah = px.bar_polar(arah, r="pesawat", theta="arah", template=TEMPLATE, color_discrete_sequence=[EMAS],
                                title="Ke mana pesawat menuju? (pesawat di udara per arah)")
        fig_arah.update_layout(margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)", height=360,
                               polar=dict(angularaxis=dict(direction="clockwise", rotation=90)))
        fig_arah.update_traces(hovertemplate="%{theta}<br>%{r} pesawat<extra></extra>")
        aksesibel.tampilkan_grafik(st, "g5", fig_arah, width="stretch")

        rekor = analisis.rekor_terkini(terkini_f)
        r1, r2 = st.columns(2)
        if rekor["tertinggi"] is not None:
            t = rekor["tertinggi"]
            r1.metric("Terbang paling tinggi", f"{t['alt_kaki']:,.0f} kaki", f"{t['callsign'] or t['icao24']} · {t['maskapai']}", delta_color="off")
        if rekor["tercepat"] is not None:
            c = rekor["tercepat"]
            r2.metric("Paling cepat", f"{c['kecepatan_kmh']:,.0f} km/jam", f"{c['callsign'] or c['icao24']} · {c['maskapai']}", delta_color="off")

        st.subheader("Bandara tersibuk (perkiraan dari pesawat rendah di sekitarnya)")
        sibuk = analisis.bandara_tersibuk(jejak_f, bandara).head(12)
        if sibuk.empty:
            st.write("Tidak ada pesawat rendah di sekitar bandara dalam daftar.")
        else:
            sibuk["label"] = sibuk["kota"] + " (" + sibuk["kode"] + ")"
            aksesibel.tampilkan_grafik(st, "g6", 
                grafik_batang(sibuk, "pesawat", "label", "Pesawat unik < 3.500 m dalam 60 km, sepanjang rekaman",
                              sorot=None),
                width="stretch",
            )
            st.caption("Bandara di luar daftar `data/bandara.csv` tidak dihitung. Changi dan Hang Nadim hanya "
                       "terpaut 30 km, sehingga setiap posisi dihitung untuk bandara terdekatnya saja.")

        st.subheader("Bandingkan dua maskapai")
        daftar_maskapai = list(per_maskapai["maskapai"]) or sorted(terkini_f["maskapai"].dropna().unique())
        if daftar_maskapai:
            m1, m2 = st.columns(2)
            maskapai_a = m1.selectbox("Maskapai pertama", daftar_maskapai, index=0, key="banding_a")
            maskapai_b = m2.selectbox("Maskapai kedua", daftar_maskapai, index=min(1, len(daftar_maskapai) - 1), key="banding_b")
            st.dataframe(analisis.bandingkan_maskapai(terkini_f, maskapai_a, maskapai_b), width="stretch", hide_index=True)

        st.subheader("Siapa yang sedang di sekitar bandara?")
        d1, d2 = st.columns([3, 1])
        label_bandara = dict(zip(bandara["kode"], bandara["kota"] + " · " + bandara["nama"] + " (" + bandara["kode"] + ")"))
        kode_dipilih = d1.selectbox("Bandara", list(label_bandara), format_func=label_bandara.get)
        radius_dipilih = d2.number_input("Radius (km)", 5, 300, 50, 5)
        sekitar = analisis.pesawat_dekat_bandara(terkini_f, bandara, kode_dipilih, radius_dipilih)
        if sekitar.empty:
            st.caption("Tidak ada pesawat dalam radius ini pada snapshot terkini.")
        else:
            st.dataframe(
                sekitar[["callsign", "maskapai", "fase", "alt_kaki", "kecepatan_kmh", "jarak_km"]],
                width="stretch", hide_index=True,
                column_config={
                    "callsign": "Callsign", "maskapai": "Maskapai", "fase": "Fase",
                    "alt_kaki": st.column_config.NumberColumn("Ketinggian (kaki)", format="%.0f"),
                    "kecepatan_kmh": st.column_config.NumberColumn("Kecepatan (km/jam)", format="%.0f"),
                    "jarak_km": st.column_config.NumberColumn("Jarak (km)", format="%.1f"),
                },
            )

    if mode_belajar:
        with st.expander("🎓 Mengapa menghitung pesawat unik, bukan baris?"):
            st.markdown(
                """
                Dalam jejak, satu pesawat muncul di banyak snapshot. Jika yang dihitung adalah **baris**, pesawat
                yang terbang lama (atau yang berputar menunggu giliran mendarat) akan terlihat seperti 60 pesawat.
                Karena itu seluruh grafik memakai `groupby(...)["icao24"].nunique()`: alamat transponder 24-bit
                bersifat unik per badan pesawat, sehingga hitungannya benar-benar jumlah pesawat.

                Perbedaan **negara registrasi** dan **negara maskapai** juga penting: pesawat sewaan (leasing)
                bisa terdaftar di Irlandia atau Malta tetapi dioperasikan maskapai Indonesia. Kolom
                `negara_maskapai` pada tabel data mencoba menebak dari callsign; kolom `negara_asal` adalah
                registrasi menurut data ADS-B.
                """
            )

# ------------------------------------------------------------------ tab data
if halaman == HALAMAN[3]:
    st.subheader("Latest snapshot")
    teks_cari = st.text_input("🔎 Cari callsign, icao24, atau maskapai", placeholder="mis. GIA, LNI BTK, 8a01af")
    tabel_cari = analisis.cari_pesawat(terkini_f, teks_cari)
    if teks_cari.strip():
        st.caption(f"{len(tabel_cari)} dari {len(terkini_f)} pesawat cocok.")
    kolom_tampil = ["callsign", "maskapai", "negara_asal", "negara_maskapai", "fase", "alt_kaki", "kecepatan_kmh",
                    "arah", "laju_vertikal", "lat", "lon", "bandara_terdekat", "jarak_bandara_km", "icao24", "squawk", "waktu"]
    st.dataframe(tabel_cari[kolom_tampil].sort_values("callsign"), width="stretch", hide_index=True, height=420)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download snapshot terkini (CSV)", terkini_f.to_csv(index=False).encode("utf-8"),
                       "snapshot_terkini.csv", "text/csv", width="stretch")
    d2.download_button("⬇️ Download seluruh jejak (CSV)", jejak_f.to_csv(index=False).encode("utf-8"),
                       "jejak.csv", "text/csv", width="stretch")
    st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(terkini_f).encode("utf-8"),
                       "laporan_langit.md", "text/markdown",
                       help="Angka utama, negara registrasi, maskapai, dan fase terbang sesuai filter dalam format Markdown.")
    with st.expander("📣 Teks ringkas untuk dibagikan"):
        st.caption("Satu paragraf (maks. 280 karakter) yang merangkum snapshot saat ini. Salin dari kotak di bawah.")
        st.code(laporan.teks_bagikan(terkini_f), language=None)
    with st.expander("🩺 Cek kualitas data (snapshot sesuai filter)"):
        st.caption("Pemeriksaan otomatis: icao24 ganda, koordinat di luar jangkauan, ketinggian atau kecepatan tidak wajar, "
                   "callsign kosong. Baris berstatus *perhatian* perlu dicek sebelum angka dikutip.")
        st.dataframe(laporan.cek_kualitas(terkini_f), width="stretch", hide_index=True)
    with st.expander("📖 Kamus kolom"):
        st.caption("Tipe data, persentase terisi, dan contoh nilai setiap kolom; berguna sebelum mengolah CSV hasil unduhan.")
        st.dataframe(
            laporan.kamus_kolom(terkini_f), width="stretch", hide_index=True,
            column_config={"terisi_persen": st.column_config.ProgressColumn("Terisi", format="%.0f%%", min_value=0, max_value=100)},
        )

    st.subheader("Reference airports")
    st.dataframe(bandara, width="stretch", hide_index=True, height=260)

    st.subheader("Sources & limitations")
    st.markdown(
        f"""
        - **Posisi pesawat**: [adsb.lol](https://adsb.lol) REST API, endpoint `/v2/lat/{{lat}}/lon/{{lon}}/dist/{{dist}}`,
          {len(adsb.TITIK_CAKUPAN)} lingkaran beradius {adsb.RADIUS_NM} mil laut, hasil dipotong ke kotak batas lintang
          {opensky.BBOX_INDONESIA['lamin']} s.d. {opensky.BBOX_INDONESIA['lamax']}, bujur
          {opensky.BBOX_INDONESIA['lomin']} s.d. {opensky.BBOX_INDONESIA['lomax']}. Data adsb.lol berlisensi
          [ODbL](https://opendatacommons.org/licenses/odbl/). Cadangan: [OpenSky Network](https://opensky-network.org)
          (non-komersial, lihat [ketentuan OpenSky](https://opensky-network.org/about/terms-of-use)).
        - **Bandara**: koordinat dari Wikipedia, dibulatkan 4 desimal (`data/bandara.csv`).
        - **Maskapai**: tebakan dari 3 huruf kode ICAO pada callsign (`src/maskapai.py`). Daftar tidak lengkap.
        - **Cakupan tidak merata.** adsb.lol dan OpenSky bergantung pada penerima sukarelawan. Jawa, Bali, Sumatera bagian
          timur, dan sekitar Singapura tercakup baik; Indonesia timur dan laut lepas sering kosong. Ruang udara
          yang terlihat "sepi" belum tentu benar-benar sepi.
        - **Pesawat tanpa ADS-B tidak terlihat**: sebagian pesawat militer, pesawat kecil lama, dan penerbangan
          yang sengaja mematikan transponder.
        - **Disclaimer.** Seluruh data berasal dari sumber publik dan bersifat edukatif; bukan data operasional
          penerbangan dan tidak boleh dipakai untuk navigasi atau keputusan keselamatan. Proyek ini merupakan
          portofolio pribadi dan tidak berafiliasi dengan adsb.lol, OpenSky Network, maskapai, atau otoritas penerbangan.
        """
    )

# ------------------------------------------------------------------ tab cara kerja
if halaman == HALAMAN[4]:
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template=TEMPLATE),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(HALAMAN))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: squawk", key="cari_istilah")
        hasil_istilah = glosarium.cari_istilah(kueri_istilah)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")

    st.subheader("Data flow")
    st.graphviz_chart(
        """
        digraph G {
          rankdir=LR; bgcolor="transparent"; node [shape=box, style="rounded,filled", fillcolor="#141d2f",
          fontcolor="#e8ecf4", color="#f2b705", fontname="Helvetica"]; edge [color="#9aa5b1"];
          A [label="Pesawat\\nmemancarkan ADS-B"];
          B [label="Penerima sukarelawan\\nadsb.lol (cadangan: OpenSky)"];
          C [label="GET /v2/lat/lon/dist, 2 lingkaran\\nsrc/adsb.py"];
          D [label="DataFrame rapi\\nac_ke_dataframe"];
          E [label="perkaya()\\nmaskapai · fase · bandara terdekat\\nsrc/analisis.py"];
          F [label="Peta Folium\\nsrc/peta.py"];
          G [label="Grafik Plotly\\napp.py"];
          S [label="Sampel offline\\ndata/sample/snapshots.csv", fillcolor="#2a2f3a"];
          A -> B -> C -> D -> E; S -> D; E -> F; E -> G;
        }
        """
    )
    st.markdown(
        """
        | Langkah | File | Inti |
        |---|---|---|
        | Tarik data | `src/adsb.py` | Dua permintaan HTTP (lingkaran barat dan timur) dengan jeda 1 detik; cache 30 detik; gagal → OpenSky → sampel |
        | Rapikan | `src/adsb.py` | Gabung dan buang duplikat per alamat ICAO, kaki → meter, knot → m/s, tebak negara dari registrasi |
        | Perkaya | `src/analisis.py` | Tebak maskapai, fase terbang, bandara terdekat (haversine) |
        | Peta | `src/peta.py` | DivIcon SVG berputar sesuai arah; HeatMap dari seluruh jejak |
        | Hitung | `src/analisis.py` | Pesawat unik per negara/maskapai, grid kepadatan, bandara tersibuk, panjang jejak |
        | Rekam sampel | `scripts/kumpulkan_sampel.py` | Menyimpan N snapshot ke CSV agar aplikasi bisa dipakai offline |

        **Batas laju adsb.lol.** API ini gratis tanpa akun, tetapi menolak permintaan yang terlalu rapat (HTTP 429).
        Karena itu aplikasi hanya memanggil dua lingkaran besar dengan jeda satu detik dan menyimpan hasilnya
        30 detik. Lingkaran yang ditolak dilewati (peta tetap terisi sebagian); jika keduanya gagal, aplikasi
        mencoba OpenSky Network, lalu sampel offline, dan memberi tahu lewat pesan oranye.
        """
    )
    if mode_belajar:
        with st.expander("🎓 Rumus haversine yang dipakai untuk 'bandara terdekat'"):
            st.markdown(
                r"""
                Jarak lingkaran besar antara dua titik di permukaan bola berjari-jari $R$:

                $$a = \sin^2\!\left(\frac{\Delta\varphi}{2}\right) + \cos\varphi_1 \cos\varphi_2 \sin^2\!\left(\frac{\Delta\lambda}{2}\right),
                \qquad d = 2R \arcsin\sqrt{a}$$

                dengan $\varphi$ lintang dan $\lambda$ bujur dalam radian, $R = 6.371$ km. Untuk 50 pesawat dan 36
                bandara perhitungannya hanya 1.800 kali, jadi versi Python biasa sudah cukup cepat. Versi vektor
                (`haversine_vektor`) dipakai saat satu bandara dibandingkan dengan ribuan posisi jejak sekaligus.
                """
            )
