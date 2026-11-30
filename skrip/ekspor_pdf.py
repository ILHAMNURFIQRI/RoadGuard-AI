# ==============================================================================
# ROADGUARD AI - GENERATOR LAPORAN PDF RESMI (FPDF2)
# ==============================================================================
# Menghasilkan dua jenis dokumen resmi Dinas PUPR / Bina Marga:
# 1. Berita Acara Penanganan Per Tiket (Before vs After + GPS + Pengesahan)
# 2. Rekapitulasi Laporan Bulanan (Ringkasan KPI + Tabel Tiket)
# ==============================================================================

import os
from datetime import datetime
from fpdf import FPDF
from fpdf.enums import XPos, YPos

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _safe_text(val, default="-"):
    """Membersihkan teks agar kompatibel dengan font Latin-1 FPDF2."""
    if val is None:
        return default
    text = str(val).strip()
    if not text:
        return default
    # Ganti karakter umum di luar latin-1
    replacements = {
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2265": ">=",
        "\u2264": "<=",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def _resolve_image_path(url_or_path):
    """Mengubah URL relatif (/uploads/... atau /static/...) menjadi path lokal valid."""
    if not url_or_path:
        return None
    rel = str(url_or_path).strip().lstrip("/\\")
    full_path = os.path.join(BASE_DIR, rel.replace("/", os.sep))
    if os.path.isfile(full_path):
        return full_path
    return None


class RoadGuardPDF(FPDF):
    """Subclass FPDF dengan Kop Surat resmi Dinas PUPR & footer nomor halaman."""

    def __init__(self, orientation="P", judul_dokumen="BERITA ACARA PENANGANAN JALAN"):
        super().__init__(orientation=orientation, unit="mm", format="A4")
        self.judul_dokumen = judul_dokumen
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        # Kop Surat Dinas PUPR / Bina Marga
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(36, 36, 38)
        self.cell(0, 5, "DINAS PEKERJAAN UMUM DAN PENATAAN RUANG (PUPR)", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

        self.set_font("Helvetica", "B", 13)
        self.set_text_color(217, 119, 36)  # Safety Amber
        self.cell(0, 6, "BIDANG BINA MARGA - ROADGUARD AI", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(90, 90, 95)
        self.cell(0, 4.5, "Sistem Pemantauan & Penanganan Infrastruktur Jalan Berbasis AI & Geospasial", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

        # Garis ganda kop surat
        y = self.get_y() + 2
        self.set_draw_color(36, 36, 38)
        self.set_line_width(0.8)
        self.line(10, y, self.w - 10, y)
        self.set_line_width(0.3)
        self.line(10, y + 1.2, self.w - 10, y + 1.2)
        self.ln(5)

        # Judul Dokumen
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(36, 36, 38)
        self.cell(0, 7, _safe_text(self.judul_dokumen), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        self.ln(2)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 125)
        dicetak = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(0, 6, f"Dicetak otomatis oleh RoadGuard AI pada {dicetak} | Halaman {self.page_no()}/{{nb}}", align="C")


def _gambar_baris_info(pdf, label, value, link=None):
    """Menulis pasangan label-nilai rapi pada kolom metadata."""
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(70, 70, 75)
    pdf.cell(45, 6, _safe_text(label), border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(4, 6, ":", border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
    nilai_w = pdf.w - 10 - 59
    if link:
        pdf.set_font("Helvetica", "U", 9)
        pdf.set_text_color(0, 102, 204)
        pdf.cell(nilai_w, 6, _safe_text(value), border=0, new_x=XPos.LMARGIN, new_y=YPos.NEXT, link=link)
    else:
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(36, 36, 38)
        pdf.multi_cell(nilai_w, 6, _safe_text(value), border=0, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def buat_pdf_berita_acara(tiket, petugas_sesi=None):
    """Menghasilkan bytes PDF Berita Acara Penanganan untuk satu tiket."""
    pdf = RoadGuardPDF(orientation="P", judul_dokumen="BERITA ACARA PENANGANAN KERUSAKAN JALAN")
    pdf.alias_nb_pages()
    pdf.add_page()

    # 1. Bagian Metadata Tiket
    pdf.set_fill_color(245, 243, 238)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(36, 36, 38)
    pdf.cell(0, 7, "  I. IDENTITAS & METADATA TIKET", new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True, border=1)
    pdf.ln(2)

    _gambar_baris_info(pdf, "Kode Tiket", tiket.get("kode_tiket"))
    _gambar_baris_info(pdf, "Status Penanganan", tiket.get("status"))
    _gambar_baris_info(pdf, "Tingkat Urgensi", tiket.get("severity") or "Belum Ditetapkan")
    _gambar_baris_info(pdf, "Target SLA", tiket.get("target_sla") or "-")
    _gambar_baris_info(pdf, "Waktu Lapor", tiket.get("waktu_lapor"))
    _gambar_baris_info(pdf, "Waktu Selesai", tiket.get("waktu_selesai") or "Dalam Proses / Belum Selesai")
    _gambar_baris_info(
        pdf,
        "Klasifikasi AI",
        f"{_safe_text(tiket.get('prediksi_ai'))} ({_safe_text(tiket.get('confidence_ai'))}%)"
    )
    pdf.ln(3)

    # 2. Informasi Pelapor & Lokasi GPS
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "  II. INFORMASI PELAPOR & LOKASI GEOSPASIAL", new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True, border=1)
    pdf.ln(2)

    _gambar_baris_info(pdf, "Nama Pelapor", tiket.get("nama_pelapor"))
    _gambar_baris_info(pdf, "Kontak Pelapor", tiket.get("kontak_pelapor"))
    _gambar_baris_info(pdf, "Alamat Lokasi", tiket.get("alamat_lokasi"))

    lat = tiket.get("latitude")
    lng = tiket.get("longitude")
    if lat is not None and lng is not None:
        gmaps_url = f"https://www.google.com/maps?q={lat},{lng}"
        osm_url = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lng}#map=17/{lat}/{lng}"
        _gambar_baris_info(pdf, "Koordinat GPS", f"{float(lat):.5f}, {float(lng):.5f} (Buka Google Maps)", link=gmaps_url)
        _gambar_baris_info(pdf, "Tautan Peta OSM", "Lihat Lokasi di OpenStreetMap", link=osm_url)
    else:
        _gambar_baris_info(pdf, "Koordinat GPS", "-")

    _gambar_baris_info(pdf, "Catatan Warga", tiket.get("catatan_warga") or "-")
    pdf.ln(3)

    # 3. Komparasi Visual Before vs After
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "  III. DOKUMENTASI VISUAL BEFORE VS AFTER", new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True, border=1)
    pdf.ln(3)

    box_w = 88
    box_h = 62
    y_start = pdf.get_y()
    x_left = 10
    x_right = 112

    # Label kolom
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_xy(x_left, y_start)
    pdf.cell(box_w, 6, "SEBELUM (Foto Kerusakan Awal)", border=1, align="C")
    pdf.set_xy(x_right, y_start)
    pdf.cell(box_w, 6, "SESUDAH (Foto Hasil Perbaikan)", border=1, align="C")

    y_img = y_start + 6
    pdf.rect(x_left, y_img, box_w, box_h)
    pdf.rect(x_right, y_img, box_w, box_h)

    path_before = _resolve_image_path(tiket.get("foto_kerusakan"))
    if path_before:
        try:
            pdf.image(path_before, x=x_left + 2, y=y_img + 2, w=box_w - 4, h=box_h - 4, keep_aspect_ratio=True)
        except Exception:
            pdf.set_xy(x_left + 2, y_img + 25)
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(box_w - 4, 5, "Gambar tidak dapat dimuat.", align="C")
    else:
        pdf.set_xy(x_left + 2, y_img + 25)
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(box_w - 4, 5, "Foto kerusakan tidak tersedia.", align="C")

    path_after = _resolve_image_path(tiket.get("foto_perbaikan"))
    if path_after:
        try:
            pdf.image(path_after, x=x_right + 2, y=y_img + 2, w=box_w - 4, h=box_h - 4, keep_aspect_ratio=True)
        except Exception:
            pdf.set_xy(x_right + 2, y_img + 25)
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(box_w - 4, 5, "Gambar perbaikan tidak dapat dimuat.", align="C")
    else:
        pdf.set_xy(x_right + 4, y_img + 22)
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.set_text_color(110, 110, 115)
        status_now = _safe_text(tiket.get("status"))
        pdf.multi_cell(box_w - 8, 5, f"Belum tersedia foto perbaikan.\nStatus saat ini: {status_now}", align="C")
        pdf.set_text_color(36, 36, 38)

    pdf.set_y(y_img + box_h + 4)
    _gambar_baris_info(pdf, "Catatan Perbaikan", tiket.get("catatan_perbaikan") or "-")
    if tiket.get("alasan_penolakan"):
        _gambar_baris_info(pdf, "Alasan Penolakan", tiket.get("alasan_penolakan"))

    pdf.ln(6)

    # 4. Pengesahan Petugas Pengawas
    if pdf.get_y() > 235:
        pdf.add_page()

    nama_petugas = tiket.get("nama_petugas") or (petugas_sesi or {}).get("petugas_nama") or "Petugas Pengawas PUPR"
    nip_petugas = tiket.get("nip") or (petugas_sesi or {}).get("petugas_nip") or "-"
    jabatan = tiket.get("jabatan") or (petugas_sesi or {}).get("petugas_jabatan") or "Pengawas Lapangan Dinas PUPR"

    pdf.set_x(115)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(85, 5, f"Ditetapkan pada: {datetime.now().strftime('%d %B %Y')}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_x(115)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(85, 5, _safe_text(jabatan), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.ln(16)
    pdf.set_x(115)
    pdf.set_font("Helvetica", "BU", 9.5)
    pdf.cell(85, 5, _safe_text(nama_petugas), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_x(115)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.cell(85, 5, f"NIP. {_safe_text(nip_petugas)}", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

    return bytes(pdf.output())


def buat_pdf_rekap_bulanan(tiket_list, stats, filter_status="SEMUA"):
    """Menghasilkan bytes PDF Rekapitulasi Laporan Penanganan Jalan (Landscape A4)."""
    pdf = RoadGuardPDF(orientation="L", judul_dokumen="REKAPITULASI LAPORAN PENANGANAN KERUSAKAN JALAN")
    pdf.alias_nb_pages()
    pdf.add_page()

    # Info Filter & Ringkasan KPI
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(70, 70, 75)
    pdf.cell(0, 5, f"Filter Status Aktif: {_safe_text(filter_status)} | Total Data Ditampilkan: {len(tiket_list)} tiket", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    kpi_items = [
        ("Total Laporan", stats.get("total", 0)),
        ("Menunggu Audit", stats.get("pending", 0)),
        ("Dalam Pengerjaan", stats.get("pengerjaan", 0)),
        ("Tuntas (Selesai)", stats.get("selesai", 0)),
        ("Terlambat SLA", stats.get("sla_terlambat", 0)),
    ]
    col_w = (pdf.w - 20) / len(kpi_items)
    y_kpi = pdf.get_y()
    for idx, (label, val) in enumerate(kpi_items):
        x = 10 + idx * col_w
        pdf.set_fill_color(245, 243, 238)
        pdf.rect(x, y_kpi, col_w - 2, 14, style="DF")
        pdf.set_xy(x, y_kpi + 1.5)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(90, 90, 95)
        pdf.cell(col_w - 2, 4, _safe_text(label), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(x)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(36, 36, 38)
        pdf.cell(col_w - 2, 7, str(val), align="C")

    pdf.set_y(y_kpi + 18)

    # Header Tabel
    headers = [
        ("Kode Tiket", 30),
        ("Waktu Lapor", 32),
        ("Pelapor", 34),
        ("Alamat Lokasi", 72),
        ("Prediksi AI", 30),
        ("Status", 34),
        ("Urgensi", 20),
        ("Target SLA", 25),
    ]

    def _cetak_header_tabel():
        pdf.set_fill_color(36, 36, 38)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8)
        for judul, lebar in headers:
            pdf.cell(lebar, 7, judul, border=1, align="C", fill=True)
        pdf.ln()

    _cetak_header_tabel()

    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(36, 36, 38)
    for idx, t in enumerate(tiket_list):
        if pdf.get_y() > 180:
            pdf.add_page()
            _cetak_header_tabel()
            pdf.set_font("Helvetica", "", 7.5)
            pdf.set_text_color(36, 36, 38)

        fill = (idx % 2 == 1)
        pdf.set_fill_color(249, 248, 245)

        alamat = _safe_text(t.get("alamat_lokasi"))
        if len(alamat) > 48:
            alamat = alamat[:45] + "..."

        pelapor = _safe_text(t.get("nama_pelapor"))
        if len(pelapor) > 22:
            pelapor = pelapor[:19] + "..."

        row_vals = [
            (_safe_text(t.get("kode_tiket")), headers[0][1], "L"),
            (_safe_text(str(t.get("waktu_lapor", ""))[:16]), headers[1][1], "C"),
            (pelapor, headers[2][1], "L"),
            (alamat, headers[3][1], "L"),
            (f"{_safe_text(t.get('prediksi_ai'))} ({t.get('confidence_ai', 0)}%)", headers[4][1], "C"),
            (_safe_text(t.get("status")), headers[5][1], "C"),
            (_safe_text(t.get("severity") or "-"), headers[6][1], "C"),
            (_safe_text(t.get("target_sla") or "-"), headers[7][1], "C"),
        ]
        for val, lebar, align in row_vals:
            pdf.cell(lebar, 6.5, val, border=1, align=align, fill=fill)
        pdf.ln()

    return bytes(pdf.output())
