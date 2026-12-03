"""Glosarium istilah lalu lintas udara.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'ADS-B': (
        'Automatic Dependent Surveillance-Broadcast: pesawat memancarkan posisi, ketinggian, dan kecepatannya sendiri beberapa kali per detik.'
    ),
    'Alamat ICAO 24-bit': (
        'Kode heksadesimal unik untuk setiap transponder pesawat, misalnya 8a0123. Awalannya menunjukkan negara registrasi.'
    ),
    'Callsign': (
        'Nama panggilan penerbangan yang dipakai saat berkomunikasi dengan ATC, misalnya GIA123.'
    ),
    'Kode maskapai ICAO': (
        'Tiga huruf di awal callsign yang menunjukkan maskapai, misalnya GIA untuk Garuda Indonesia.'
    ),
    'Squawk': (
        'Kode empat digit transponder. Beberapa kode punya arti khusus, misalnya 7700 untuk keadaan darurat.'
    ),
    'Ketinggian barometrik': (
        'Ketinggian menurut tekanan udara, dalam kaki (ft). Standar yang dipakai di kokpit.'
    ),
    'Flight level (FL)': (
        'Ketinggian dalam ratusan kaki pada tekanan standar, misalnya FL350 = 35.000 ft.'
    ),
    'Ground speed': (
        'Kecepatan pesawat terhadap tanah, dalam knot. Bisa berbeda dari kecepatan udara karena angin.'
    ),
    'Negara registrasi': (
        'Negara tempat pesawat didaftarkan, ditebak dari blok alamat ICAO 24-bit.'
    ),
    'adsb.lol': (
        'Jaringan penerima ADS-B sukarela dengan API publik tanpa akun, sumber data live aplikasi ini.'
    ),
    'OpenSky Network': (
        'Jaringan riset ADS-B nirlaba; dipakai sebagai sumber cadangan.'
    ),
    'Knot': (
        'Satu mil laut per jam, sekitar 1,852 km/jam.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti
