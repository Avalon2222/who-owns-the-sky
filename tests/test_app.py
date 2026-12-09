"""Smoke test aplikasi: setiap halaman berjalan tanpa error dan menampilkan tips hari ini."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def label_opsi(kontrol) -> list[str]:
    """Label lengkap opsi navigasi (Streamlit 1.66 memisahkan emoji di depan label menjadi ikon)."""
    return [f"{o.content_icon} {o.content}" if o.content_icon else o.content for o in kontrol.proto.options]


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
