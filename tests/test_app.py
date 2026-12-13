"""Smoke test aplikasi: setiap halaman berjalan tanpa error dan menampilkan tips hari ini."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def label_opsi(kontrol) -> list[str]:
    """Label lengkap opsi navigasi (Streamlit 1.66 memisahkan emoji di depan label menjadi ikon)."""
    return [f"{o.content_icon} {o.content}" if o.content_icon else o.content for o in kontrol.proto.options]


def cari_data(at):
    """Isi kotak 🔍 Cari di semua data (kalau ada di halaman ini) dengan kata contoh, lalu baca hasilnya."""
    from src import pencarian
    if not [w for w in at.text_input if w.key == "cari_data"]:
        return None
    at.text_input(key="cari_data").set_value(pencarian.CONTOH).run()
    blok = next(e for e in at.expander if e.label == pencarian.JUDUL)
    return {"caption": [c.value for c in blok.caption], "pesan": [m.value for m in blok.success],
            "berkas": [list(d.value["Berkas"]) for d in blok.dataframe], "contoh": len(blok.markdown),
            "unduh": [b.label for b in blok.download_button]}

def periode_halaman(at):
    """Baca isi 📆 Bandingkan dua periode (kalau ada di halaman ini): pilihan bawaan, ringkasan, tabel, dan tombol unduh."""
    from src import dua_periode
    blok = [e for e in at.expander if e.label == dua_periode.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="periode_berkas").value,
            "opsi": list(at.selectbox(key="periode_berkas").options), "kolom": at.selectbox(key="periode_kolom").value,
            "satuan": at.radio(key="periode_satuan").value,
            "periode": (at.selectbox(key="periode_a").value, at.selectbox(key="periode_b").value),
            "metrik": list(blok.dataframe[0].value["Metrik"]), "unduh": [b.label for b in blok.download_button]}


def kamus_data_halaman(at):
    """Baca isi 📒 Kamus data (kalau ada di halaman ini): caption, daftar berkas, pilihan, kolom, dan tombol unduh."""
    from src import kamus_data
    blok = [e for e in at.expander if e.label == kamus_data.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    return {"caption": [c.value for c in blok.caption], "berkas": list(blok.dataframe[0].value["Berkas"]),
            "opsi": list(blok.selectbox[0].options), "kolom": list(blok.dataframe[1].value["Kolom"]),
            "unduh": [b.label for b in blok.download_button]}


def klasemen_halaman(at):
    """Baca isi 🏆 Klasemen (kalau ada di halaman ini): caption, pilihan bawaan, kolom tabel, dan tombol unduh."""
    from src import klasemen
    blok = [e for e in at.expander if e.label == klasemen.JUDUL]
    if not blok:
        return None
    blok = blok[0]
    angka = [w for w in at.selectbox if w.key == "klasemen_angka"]
    return {"caption": [c.value for c in blok.caption], "berkas": at.selectbox(key="klasemen_berkas").value,
            "opsi": list(at.selectbox(key="klasemen_berkas").options),
            "pilihan": (at.selectbox(key="klasemen_kategori").value, at.selectbox(key="klasemen_ukuran").value,
                        angka[0].value if angka else None),
            "n": at.radio(key="klasemen_n").value, "arah": at.radio(key="klasemen_arah").value,
            "kolom": [list(d.value.columns) for d in blok.dataframe], "unduh": [b.label for b in blok.download_button]}


@pytest.fixture(scope="module")
def per_halaman():
    """Jalankan app sekali, lalu buka setiap halaman lewat kontrol navigasi."""
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    hasil = {}
    for halaman in label_opsi(at.get("button_group")[0]):
        at.get("button_group")[0].set_value(halaman).run()
        hasil[halaman] = {
            "error": [e.value for e in at.exception],
            "tips": [c.value for c in at.caption if c.value.startswith("💡")],
            "semua_tips": [e.markdown[0].value for e in at.expander if e.label == "💡 Semua tips"],
            "mulai": [e.markdown[0].value for e in at.expander if e.label == "🚀 Mulai dari sini"],
            "sitasi": [[c.value for c in e.code] for e in at.expander if e.label == "📚 Cara mengutip"],
            "unduh_bib": [b.label for e in at.expander if e.label == "📚 Cara mengutip"
                          for b in e.download_button],
            "cuplikan": [{"caption": [c.value for c in e.caption],
                          "pesan": [m.value for m in list(e.success) + list(e.warning)],
                          "berkas": [list(d.value["Berkas"]) for d in e.dataframe],
                          "unduh": [b.label for b in e.download_button]}
                         for e in at.expander if e.label == "🔄 Apa yang berubah sejak cuplikan terakhir"],
            "cari": cari_data(at),
            "kamus": kamus_data_halaman(at),
            "periode": periode_halaman(at),
            "klasemen": klasemen_halaman(at),
        }
    return hasil


def test_semua_halaman_jalan_tanpa_error(per_halaman):
    assert len(per_halaman) >= 5
    for halaman, isi in per_halaman.items():
        assert not isi["error"], (halaman, isi["error"])


def test_setiap_halaman_punya_tips_hari_ini(per_halaman):
    from src import panduan
    for halaman, isi in per_halaman.items():
        assert isi["tips"] == [panduan.teks_tip(panduan.tip_hari_ini(halaman))], halaman


def test_tips_bisa_dimatikan():
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    next(t for t in at.sidebar.toggle if t.label == "💡 Tips per tab").set_value(False).run()
    assert not at.exception
    assert [c.value for c in at.caption if c.value.startswith("💡")] == []


def test_semua_tips_ada_di_halaman_cara_kerja(per_halaman):
    from src import panduan
    berisi = {h: isi["semua_tips"] for h, isi in per_halaman.items() if isi["semua_tips"]}
    assert len(berisi) == 1
    (halaman, teks), = berisi.items()
    assert "How it works" in halaman
    assert teks == [panduan.tips_markdown(list(per_halaman))]


def test_mulai_dari_sini_tampil_di_setiap_halaman(per_halaman):
    from src import mulai_cepat
    harapan = mulai_cepat.teks_mulai(list(per_halaman))
    assert harapan
    for halaman, isi in per_halaman.items():
        assert isi["mulai"] == [harapan], halaman


def test_cara_mengutip_ada_di_satu_halaman(per_halaman):
    from src import sitasi
    halaman = [isi for isi in per_halaman.values() if isi["sitasi"]]
    assert len(halaman) == 1
    kode = halaman[0]["sitasi"][0]
    assert kode[0] == sitasi.sitasi_proyek("APA", sitasi.hari_ini())
    assert kode[1] == sitasi.sitasi_sumber("APA", sitasi.hari_ini())


def test_kutipan_bisa_diunduh_sebagai_bib(per_halaman):
    tombol = [isi["unduh_bib"] for isi in per_halaman.values() if isi["unduh_bib"]]
    assert tombol == [["⬇️ Unduh semua kutipan (.bib)"]]


def test_apa_yang_berubah_ada_di_satu_halaman(per_halaman):
    from src import cuplikan
    blok = [isi["cuplikan"] for isi in per_halaman.values() if isi["cuplikan"]]
    assert len(blok) == 1 and len(blok[0]) == 1
    (isi,) = blok[0]
    assert isi["caption"][0] == cuplikan.PENGANTAR
    tersimpan = cuplikan.muat_cuplikan()
    hasil = cuplikan.bandingkan(tersimpan, cuplikan.buat_cuplikan())
    assert isi["pesan"] == [cuplikan.teks_ringkasan(hasil, tersimpan["dibuat"])]
    assert isi["berkas"] == [[p.nama for p in hasil]]


def test_cari_di_semua_data_menemukan_kata_contoh(per_halaman):
    from src import pencarian
    hasil_halaman = [isi["cari"] for isi in per_halaman.values() if isi["cari"]]
    assert len(hasil_halaman) == 1, "kotak pencarian ada di tepat satu halaman"
    tabel = pencarian.muat_semua()
    hasil = pencarian.cari(tabel, pencarian.CONTOH)
    assert hasil
    assert hasil_halaman[0]["caption"][0] == pencarian.PENGANTAR
    assert hasil_halaman[0]["pesan"] == [pencarian.teks_ringkasan(hasil, pencarian.CONTOH, len(tabel))]
    assert hasil_halaman[0]["berkas"] == [[c.berkas for c in hasil]]
    assert hasil_halaman[0]["contoh"] == len(hasil)


def test_kamus_data_ada_di_satu_halaman(per_halaman):
    from src import kamus_data
    hasil_halaman = [isi["kamus"] for isi in per_halaman.values() if isi["kamus"]]
    assert len(hasil_halaman) == 1, "kamus data ada di tepat satu halaman"
    kamus = kamus_data.buat_kamus()
    assert kamus
    hasil = hasil_halaman[0]
    assert hasil["caption"] == [kamus_data.PENGANTAR, kamus_data.teks_ringkasan(kamus)]
    assert hasil["berkas"] == [b.nama for b in kamus]
    assert hasil["opsi"] == [b.nama for b in kamus]
    assert hasil["kolom"] == [k.nama for k in kamus[0].kolom]
    assert hasil["unduh"] == ["⬇️ Unduh kamus data (.md)"]


def test_bandingkan_dua_periode_terakhir_dari_berkas_contoh(per_halaman):
    from src import dua_periode
    hasil = [isi["periode"] for isi in per_halaman.values() if isi["periode"]]
    assert len(hasil) == 1, "pembanding periode ada di tepat satu halaman"
    hasil = hasil[0]
    tabel = dua_periode.muat_berkas_waktu()
    assert hasil["opsi"] == list(tabel) and hasil["berkas"] == dua_periode.BERKAS_CONTOH
    df = tabel[dua_periode.BERKAS_CONTOH]
    jenis = dua_periode.kolom_waktu(df)
    assert hasil["kolom"] == next(iter(jenis))
    waktu = dua_periode.ke_waktu(df[hasil["kolom"]], jenis[hasil["kolom"]])
    assert hasil["satuan"] == dua_periode.satuan_bawaan(waktu, jenis[hasil["kolom"]])
    a, b = dua_periode.periode_bawaan(dua_periode.daftar_periode(waktu, hasil["satuan"]))
    assert hasil["periode"] == (a.label, b.label)
    baris = dua_periode.bandingkan(df, hasil["kolom"], a, b)
    assert hasil["caption"] == [dua_periode.PENGANTAR, dua_periode.teks_ringkasan(baris, a.label, b.label)]
    assert hasil["metrik"] == [r.metrik for r in baris]


def test_klasemen_bawaan_dari_berkas_contoh(per_halaman):
    from src import klasemen
    hasil = [isi["klasemen"] for isi in per_halaman.values() if isi["klasemen"]]
    assert len(hasil) == 1, "klasemen ada di tepat satu halaman"
    hasil = hasil[0]
    tabel = klasemen.muat_berkas_kategori()
    assert hasil["opsi"] == list(tabel) and hasil["berkas"] == klasemen.BERKAS_CONTOH
    df = tabel[klasemen.BERKAS_CONTOH]
    kategori, ukuran, angka = klasemen.bawaan(df)
    assert hasil["pilihan"] == (kategori, ukuran, angka)
    assert (hasil["n"], hasil["arah"]) == (klasemen.N_BAWAAN, klasemen.TERATAS)
    k = klasemen.susun(df, kategori, ukuran, angka)
    assert hasil["caption"][:2] == [klasemen.PENGANTAR, klasemen.teks_ringkasan(k)]
    assert hasil["kolom"] == [list(klasemen.tabel_klasemen(k)[0])]
