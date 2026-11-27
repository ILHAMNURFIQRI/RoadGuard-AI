# Instruksi Proyek RoadGuard

- Sebelum membuat atau mengubah UI, SELALU baca `DESIGN.md` dan `src/tokens.css`.
- Stack: Flask + Jinja2 + SQLite + onnxruntime. Frontend: Tailwind (CLI) + GSAP/ScrollTrigger + Lenis + Leaflet. Tanpa React/Next.js.
- Deploy ke PythonAnywhere free tier: ringan, tanpa PyTorch, tanpa panggilan internet dari server, foto dikompresi.
- Warna hanya dari token. Jangan hardcode HEX. Teks di atas primary/secondary memakai warna ink.
- Gaya: hand-drawn sketch (border 3px ink, rounded 16px, bayangan offset 4px, arsiran oranye, latar krem).
- Ikon bertema jalan dibuat sebagai macro Jinja2 SVG di `templates/components/icons.html`.
- Akses dibatasi per peran lewat dekorator (Tamu, Warga, Pengawas).
- Status tiket: menunggu_verifikasi, disetujui, ditolak, sedang_dikerjakan, selesai. Ikuti mesin status di DESIGN.md bagian 11.
- Animasi hanya `transform` dan `opacity`, hormati `prefers-reduced-motion`.
- Teks UI berbahasa Indonesia.
- Kerjakan satu halaman per permintaan dan jelaskan file yang dibuat.
