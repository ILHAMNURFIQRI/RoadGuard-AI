# DESIGN.md: RoadGuard UI/UX Master Guide (v2)

> **Untuk AI (Copilot / Cursor / dll):** Baca seluruh file ini sebelum menulis kode UI apa pun.
> Dokumen ini adalah **panduan UI/UX dan animasi**. Spesifikasi sistem (alur peran, RBAC, deployment) dirangkum di bagian 3, 9, 10, 13–15.
> Jangan mengarang warna, library, rute, atau gaya animasi di luar dokumen ini. Jika ada konflik, tanyakan dulu.

---

## 0. Perubahan dari Versi 1

| Hal | Versi 1 | Versi 2 (ini) | Alasan |
|---|---|---|---|
| Frontend | Next.js + React | **Flask + Jinja2 + Tailwind + JS biasa** | PythonAnywhere free tier tidak bisa menjalankan server Node.js |
| Library animasi | GSAP + Motion (React) + Lenis | **GSAP + ScrollTrigger + Lenis** (Motion opsional) | Tanpa React, GSAP + CSS sudah cukup dan lebih ringan |
| Library di server | Dari npm saat build | **File di-vendor ke `static/vendor/`** | Tanpa CDN runtime, stabil, cocok dengan free tier |
| Ikon | Komponen React | **Macro Jinja2 (SVG inline)** | Sesuai template Flask |
| Cakupan | Landing page | **Seluruh sistem**: Beranda, Auth, Warga, Pengawas, Peta | Mengikuti dokumen arsitektur |
| Kontras teks | Teks `paper` di atas `primary` | **Teks `ink` di atas `primary` dan `secondary`** | Kontras `paper` di atas `primary` hanya ±3:1 (di bawah WCAG AA untuk teks kecil) |

---

## 1. Ringkasan Proyek

| Atribut | Keterangan |
|---|---|
| Nama sistem | **RoadGuard** ("Road" = charcoal, "Guard" = amber) |
| Fungsi | Klasifikasi kerusakan jalan berbasis AI dan platform pelaporan kolaboratif warga + petugas |
| Model AI | MobileNetV2 transfer learning, diekspor ke ONNX (`model_roadguard.onnx`, ±9 MB) |
| Label model | `jalan_rusak`, `jalan_tidak_rusak` |
| Backend & DB | Flask (Python) + SQLite (`roadguard.db`) |
| Deployment | PythonAnywhere free tier (disk 512 MB, CPU bersama) |
| Peran | Tamu (publik), Pengguna (Warga), Pengawas (Petugas / Dinas PUPR) |
| Gaya visual | **Hand-drawn sketch**: outline charcoal 3px, arsiran oranye, bayangan offset tajam, latar kertas krem |
| Gaya gerak | Halus, mulus, bertenaga tapi tidak berlebihan, seperti elemen kertas yang hidup |
| Referensi gerak | Folder `reference/` (screenshot video landing page contoh) |

---

## 2. Tech Stack (WAJIB)

| Kebutuhan | Teknologi | Catatan |
|---|---|---|
| Backend | Flask + Jinja2 | Server-side rendering |
| Inferensi AI | `onnxruntime`, `numpy`, `pillow` | **Tanpa PyTorch/TensorFlow** |
| Database | SQLite | Satu file lokal |
| Styling | **Tailwind CSS v3.4 (CLI)** + CSS variables | Dikompilasi di komputer lokal, hasilnya (`output.css`) di-upload |
| Smooth scroll | **Lenis** | Satu instance global |
| Animasi scroll & timeline | **GSAP + ScrollTrigger** | Parallax, pin, scrub, drop-bounce |
| Micro-interaction | CSS transition + GSAP | Hover, tap, buka/tutup modal |
| Peta | **Leaflet.js** + tile OpenStreetMap | Client-side, tanpa API key |
| Heatmap | **Leaflet.heat** | Hanya di `/pengawas/analisis-peta` |
| Pencarian alamat | Nominatim (OpenStreetMap), dari **browser** | Server free tier tidak boleh akses internet bebas |
| Ekspor | `csv` (bawaan Python) + `fpdf2` (ringan) | PDF opsional, konfirmasi sebelum menambah dependensi |
| Font | Google Fonts (di-self-host jika memungkinkan) | Maksimal 2 keluarga |

### Aturan library

- **Dilarang** menambah library lain (React, Alpine, Bootstrap, AOS, anime.js, Chart.js, jQuery, dll) tanpa izin.
- Grafik di dashboard dibuat dengan **SVG/CSS buatan sendiri** (gaya sketsa), bukan library chart.
- Motion (`motion`) hanya boleh dipakai bila ada kebutuhan yang tidak tercakup GSAP + CSS.

### Cara menyiapkan file vendor (dilakukan di komputer lokal, bukan di server)

```bash
npm init -y
npm i gsap lenis leaflet leaflet.heat

# Salin file hasil build ke static/vendor/
# gsap:        node_modules/gsap/dist/gsap.min.js, ScrollTrigger.min.js
# lenis:       node_modules/lenis/dist/lenis.min.js
# leaflet:     node_modules/leaflet/dist/leaflet.js, leaflet.css, folder images/
# leaflet.heat node_modules/leaflet.heat/dist/leaflet-heat.js
```

Catatan: periksa nama file persis di folder `dist/` masing-masing paket karena bisa berbeda antarversi. Kunci versi di `package.json` dan jangan upgrade tanpa menguji.

### Tailwind CLI (tanpa Node di server)

```bash
# Unduh Tailwind standalone CLI v3.4.x ke root project, lalu:
./tailwindcss -i app/static/css/input.css -o app/static/css/output.css --minify --watch
```

---

## 3. Struktur Folder

```
roadguard/
├── .github/
│   └── copilot-instructions.md
├── docs/
│   └── DESIGN.md                    ← file ini
├── reference/                       ← screenshot video + mockup
├── model/
│   └── model_roadguard.onnx
├── app/
│   ├── __init__.py                  ← create_app(), register blueprint
│   ├── auth.py                      ← /login, /register, /logout
│   ├── public.py                    ← /, /peta-publik
│   ├── pengguna.py                  ← /pengguna/*
│   ├── pengawas.py                  ← /pengawas/*
│   ├── api.py                       ← /api/*
│   ├── ai.py                        ← muat ONNX sekali, fungsi predict()
│   ├── db.py                        ← koneksi SQLite, helper query
│   ├── decorators.py                ← kontrol akses peran (RBAC)
│   ├── utils.py                     ← kompres gambar, validasi upload
│   ├── templates/
│   │   ├── base.html                ← layout, navbar, footer, script
│   │   ├── components/
│   │   │   ├── icons.html           ← macro SVG: traffic_cone(), road_barrier(), dst.
│   │   │   ├── ui.html              ← macro: button, card, badge, modal
│   │   │   └── map.html             ← macro bingkai peta
│   │   ├── public/                  ← beranda.html, peta_publik.html
│   │   ├── auth/                    ← login.html, register.html
│   │   ├── pengguna/                ← lapor.html, riwayat.html, tiket.html
│   │   ├── pengawas/                ← dashboard.html, triage.html, verifikasi.html, analisis_peta.html, ekspor.html
│   │   └── errors/                  ← 403.html, 404.html, 500.html
│   └── static/
│       ├── css/ (input.css, output.css)
│       ├── js/  (main.js, icons.js, lapor.js, peta.js, pengawas.js)
│       ├── vendor/                  ← gsap, lenis, leaflet, leaflet-heat
│       ├── img/
│       └── uploads/                 ← foto warga & bukti perbaikan (terkompresi)
├── src/tokens.css                   ← sumber token (di-import ke input.css)
├── tailwind.config.js
├── requirements.txt                 ← flask, onnxruntime, numpy, pillow, (fpdf2)
├── wsgi.py
└── roadguard.db                     ← JANGAN di-commit
```

---

## 4. Design System

### 4.1 Token Warna

Satu-satunya sumber warna adalah `src/tokens.css`. **Dilarang menulis HEX atau warna Tailwind bawaan di template.**

| Peran | Nama | HEX | Penggunaan |
|---|---|---|---|
| Primer / Aksen | Safety Amber Orange | `#D97724` | Tombol aksi, kata "Guard", kerucut, kilatan kamera |
| Sekunder | Warm Ochre / Marigold | `#EAA340` | Highlight, hover tombol, arsiran terang |
| Teks & outline | Charcoal / Off-Black | `#242426` | Teks utama, border sketsa 3px, aspal |
| Bayangan | Slate Charcoal | `#45464B` | Arsiran bayangan, teks sekunder, detail |
| Dasar | Paper Cream | `#F9F7F2` | Background, pita kerucut, marka jalan |

```css
/* src/tokens.css */
:root {
  --color-primary: #D97724;
  --color-secondary: #EAA340;
  --color-ink: #242426;
  --color-shadow: #45464B;
  --color-paper: #F9F7F2;

  --color-primary-hover: color-mix(in srgb, var(--color-primary) 85%, black);
  --color-primary-soft: color-mix(in srgb, var(--color-primary) 12%, var(--color-paper));

  --font-display: "Caveat Brush", "Patrick Hand SC", Georgia, serif;
  --font-body: "Nunito", "DM Sans", system-ui, sans-serif;

  --radius: 16px;
  --stroke: 3px;
  --shadow-sketch: 4px 4px 0 var(--color-ink);

  --ease-out: cubic-bezier(0.22, 1, 0.36, 1);
  --dur-fast: 0.25s;
  --dur-base: 0.6s;
  --dur-slow: 0.9s;
}
```

```js
// tailwind.config.js
module.exports = {
  content: ["./app/templates/**/*.html", "./app/static/js/**/*.js"],
  theme: {
    extend: {
      colors: {
        primary: "var(--color-primary)",
        secondary: "var(--color-secondary)",
        ink: "var(--color-ink)",
        shadow: "var(--color-shadow)",
        paper: "var(--color-paper)",
      },
      fontFamily: { display: "var(--font-display)", body: "var(--font-body)" },
      boxShadow: { sketch: "var(--shadow-sketch)" },
      borderRadius: { sketch: "var(--radius)" },
    },
  },
};
```

### 4.2 Aturan Kontras (WCAG AA)

| Kombinasi | Boleh dipakai untuk |
|---|---|
| `ink` di atas `paper` | Semua teks |
| `ink` di atas `secondary` | Semua teks |
| `ink` di atas `primary` | Semua teks (kontras ±4,9:1) |
| `paper` di atas `ink` | Semua teks |
| `shadow` di atas `paper` | Teks sekunder |
| `paper` di atas `primary` | **Hanya teks besar ≥ 18px bold** (kontras ±3:1) |

### 4.3 Tipografi

| Peran | Font | Dipakai untuk |
|---|---|---|
| Display / heading | **Caveat Brush** atau **Patrick Hand SC** | Logo, H1, H2, angka KPI |
| Body | **Nunito** atau **DM Sans** | Paragraf, form, tabel, tombol |

| Elemen | Ukuran |
|---|---|
| H1 | `clamp(2.75rem, 7vw, 6rem)` |
| H2 | `clamp(2rem, 4.5vw, 3.75rem)` |
| H3 | `clamp(1.25rem, 2vw, 1.75rem)` |
| Body | `1rem`–`1.125rem`, line-height 1.65 |

### 4.4 Aturan Komponen Hand-Drawn

- Semua kartu, input, modal, dan tombol: **`border-[3px] border-ink rounded-[16px]`**.
- Bayangan: **`box-shadow: 4px 4px 0 var(--color-ink)`** (tajam, tanpa blur).
- Ilustrasi: outline `ink` setebal `--stroke`, `stroke-linecap: round`, isi dengan arsiran `primary`/`secondary`.
- Dilarang: glassmorphism, neon, blur besar, gradasi mencolok, warna di luar palet.
- Tekstur kertas (opsional): noise halus dengan opacity ≤ 4%.

### 4.5 Kelas Komponen (`input.css`)

```css
@import "../../../src/tokens.css";
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer components {
  .btn-sketch {
    @apply inline-flex items-center justify-center gap-2 rounded-sketch border-[3px] border-ink
           bg-primary px-6 py-3 font-bold text-ink shadow-sketch
           transition-all duration-200 hover:-translate-y-0.5 hover:bg-secondary
           active:translate-y-0.5 active:shadow-none
           focus-visible:outline focus-visible:outline-4 focus-visible:outline-offset-4 focus-visible:outline-secondary
           disabled:cursor-not-allowed disabled:opacity-60;
  }
  .btn-sketch-outline { @apply btn-sketch bg-paper hover:bg-secondary; }
  .card-sketch  { @apply rounded-sketch border-[3px] border-ink bg-paper p-6 shadow-sketch; }
  .input-sketch {
    @apply w-full rounded-sketch border-[3px] border-ink bg-paper px-4 py-3 text-ink
           placeholder:text-shadow focus:outline focus:outline-4 focus:outline-offset-2 focus:outline-secondary;
  }
  .badge-sketch { @apply inline-flex items-center gap-1.5 rounded-full border-[3px] border-ink px-3 py-1 text-sm font-bold; }
}

html.lenis, html.lenis body { height: auto; }
.lenis.lenis-smooth { scroll-behavior: auto !important; }
.lenis.lenis-stopped { overflow: hidden; }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

### 4.6 Status Tiket & Prioritas (hanya pakai warna palet)

Status **tidak boleh dibedakan hanya dengan warna**. Selalu sertakan ikon + label teks.

| Status (nilai DB) | Label | Gaya badge | Ikon |
|---|---|---|---|
| `menunggu_verifikasi` | Menunggu Verifikasi | `bg-paper`, border putus-putus | Lampu kedip |
| `disetujui` | Disetujui | `bg-secondary text-ink` | Centang kecil |
| `sedang_dikerjakan` | Sedang Dikerjakan | `bg-primary text-ink` + arsiran diagonal bergerak pelan | Kunci pas |
| `selesai` | Selesai | `bg-ink text-paper` | Centang tergambar |
| `ditolak` | Ditolak | `bg-paper text-shadow`, border `shadow` | Tanda silang |

| Prioritas | Visual |
|---|---|
| Rendah | 1 ikon kerucut |
| Sedang | 2 ikon kerucut |
| Darurat | 3 ikon kerucut + lampu kedip |

---

## 5. Smooth Scroll & Animasi (JS biasa, tanpa React)

### 5.1 Urutan script di `base.html` (sebelum `</body>`)

```html
<script>document.documentElement.classList.add("js");</script>
<script src="{{ url_for('static', filename='vendor/gsap.min.js') }}"></script>
<script src="{{ url_for('static', filename='vendor/ScrollTrigger.min.js') }}"></script>
<script src="{{ url_for('static', filename='vendor/lenis.min.js') }}"></script>
<script src="{{ url_for('static', filename='js/main.js') }}" defer></script>
{% block page_scripts %}{% endblock %}
```

### 5.2 `static/js/main.js`

```js
document.addEventListener("DOMContentLoaded", () => {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) return; // hormati preferensi pengguna: tanpa Lenis & animasi

  gsap.registerPlugin(ScrollTrigger);

  // Smooth scroll global (satu instance)
  const lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
  lenis.on("scroll", ScrollTrigger.update);
  gsap.ticker.add((t) => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
  window.__lenis = lenis; // dipakai modal: lenis.stop() / lenis.start()

  initReveal();
  if (window.initRoadIcons) window.initRoadIcons(); // dari icons.js
});

// Elemen dengan atribut data-reveal muncul fade-up saat masuk viewport
function initReveal() {
  gsap.utils.toArray("[data-reveal]").forEach((el) => {
    gsap.from(el, {
      y: 32, opacity: 0, duration: 0.7, ease: "power3.out",
      delay: parseFloat(el.dataset.revealDelay || 0),
      scrollTrigger: { trigger: el, start: "top 88%", once: true },
    });
  });
  gsap.utils.toArray("[data-reveal-group]").forEach((group) => {
    gsap.from(group.children, {
      y: 32, opacity: 0, duration: 0.6, ease: "power3.out", stagger: 0.08,
      scrollTrigger: { trigger: group, start: "top 85%", once: true },
    });
  });
}
```

Pemakaian di template:

```html
<h2 data-reveal>Lapor Jalan Rusak</h2>
<div class="grid md:grid-cols-3 gap-6" data-reveal-group> ...kartu... </div>
```

### 5.3 Modal dan Lenis

Saat modal terbuka panggil `window.__lenis?.stop()`, saat tutup `window.__lenis?.start()`. Area yang boleh scroll sendiri (daftar panjang di modal, dropdown peta) diberi atribut `data-lenis-prevent`.

### 5.4 Preset animasi standar

| Nama | Efek | Durasi | Easing |
|---|---|---|---|
| `fade-up` | opacity 0→1, y 32→0 | 0.7s | `power3.out` |
| `stagger-list` | anak muncul bergantian | 0.6s, jeda 0.08s | `power3.out` |
| `scale-pop` | scale 0.8→1 dengan overshoot | 0.5s | `back.out(1.7)` |
| `parallax-slow` | y ±10% mengikuti scroll | scrub 1 | `none` |
| `line-draw` | stroke SVG tergambar | 1.2s | `power2.inOut` |
| `drop-bounce` | jatuh dan memantul | 1s | `bounce.out` |
| `sway` | goyang ringan berulang | 3s loop | `sine.inOut` |
| `blink` | kedip lampu | 0.8s loop | `steps(1)` |

### 5.5 Pedoman "mulus"

1. Animasikan hanya `transform` dan `opacity`.
2. Durasi: 0.25s (mikro), 0.6–0.9s (masuk section), maksimal 1.2s kecuali storytelling.
3. Maksimal **1 animasi mencolok per layar**, dan maksimal 3 animasi loop aktif sekaligus.
4. `scrub: 1`, bukan `true`.
5. Pin dan parallax berat hanya di desktop; gunakan `gsap.matchMedia()`:

```js
const mm = gsap.matchMedia();
mm.add("(min-width: 1024px)", () => { /* pin + parallax penuh */ });
mm.add("(max-width: 1023px)", () => { /* versi statis ringan */ });
```

6. Halaman **dashboard Pengawas dan form Warga bersifat fungsional**: animasi dibuat minimal (reveal ringan, hover, transisi status). Animasi besar hanya untuk Beranda, Login, dan halaman error.

---

## 6. Ikon & Ilustrasi Bergerak Bertema Jalan

Dibuat sebagai **macro Jinja2 berisi SVG inline** di `templates/components/icons.html`. Setiap bagian bergerak diberi `class`, dan elemen akar diberi `data-icon="nama"` agar `icons.js` bisa menganimasikannya.

| Macro | Deskripsi | Animasi | Dipakai di |
|---|---|---|---|
| `traffic_cone()` | Kerucut oranye, 2 pita krem | Jatuh + memantul, lalu goyang kecil; hover miring | Hero, loading AI, status Darurat |
| `road_barrier()` | Pagar penghalang garis oranye-krem | Slide dari samping | Beranda (masalah), 403 |
| `warning_sign()` | Rambu segitiga hati-hati | `sway` | Hero, dialog peringatan AI |
| `blinking_lamp()` | Lampu kuning peringatan | `blink` | Status menunggu, prioritas Darurat |
| `camera_flash()` | Kamera + kilatan amber | Kilat sesaat | Area upload foto |
| `map_pin()` | Pin lokasi | Melompat kecil saat diletakkan | Peta lapor, peta publik |
| `pothole()` | Lubang jalan di aspal | Retakan `line-draw`, lalu "terisi" saat scroll | Beranda, halaman 404 |
| `road_crack()` | Garis retakan aspal | `line-draw` mengikuti scroll | Divider section |
| `wrench()` | Kunci pas | Berputar ±20° saat hover | Status Sedang Dikerjakan |
| `checkmark()` | Centang | Tergambar | Status Selesai, sukses kirim |
| `cross_mark()` | Tanda silang | Tergambar | Status Ditolak |
| `road_marking()` | Marka putus-putus krem | Berjalan terus (loop CSS) | Footer, timeline tiket |
| `road_roller()` | Alat berat sederhana | Melintas saat scroll | Beranda (proses perbaikan) |

### Contoh macro: kerucut

```html
{# templates/components/icons.html #}
{% macro traffic_cone(cls="w-40") %}
<svg data-icon="cone" viewBox="0 0 120 160" class="{{ cls }}" fill="none"
     stroke="var(--color-ink)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
     role="img" aria-label="Kerucut lalu lintas">
  <g class="cone-body">
    <rect x="8" y="136" width="104" height="16" rx="3" fill="var(--color-ink)"/>
    <path d="M60 10 L100 136 H20 Z" fill="var(--color-primary)"/>
    <path d="M49 50 H71 L77 72 H43 Z" fill="var(--color-paper)"/>
    <path d="M36 92 H84 L90 114 H30 Z" fill="var(--color-paper)"/>
    <path d="M58 20 L40 130 M66 22 L56 128" stroke="var(--color-secondary)" stroke-width="4"/>
  </g>
</svg>
{% endmacro %}
```

Pemakaian: `{% from "components/icons.html" import traffic_cone %}` lalu `{{ traffic_cone("w-32") }}`.

### `static/js/icons.js`

```js
window.initRoadIcons = function () {
  // Kerucut: jatuh lalu goyang
  gsap.utils.toArray('[data-icon="cone"]').forEach((svg) => {
    const body = svg.querySelector(".cone-body");
    gsap.timeline({ scrollTrigger: { trigger: svg, start: "top 90%", once: true } })
      .from(body, { y: -300, opacity: 0, duration: 1, ease: "bounce.out" })
      .to(body, { rotate: 3, transformOrigin: "50% 100%", duration: 2.5,
                  ease: "sine.inOut", yoyo: true, repeat: -1 }, "-=0.2");
  });

  // Rambu: goyang
  gsap.utils.toArray('[data-icon="sign"]').forEach((svg) => {
    gsap.to(svg, { rotate: 4, transformOrigin: "50% 0%", duration: 3,
                   ease: "sine.inOut", yoyo: true, repeat: -1 });
  });

  // Retakan: tergambar mengikuti scroll
  gsap.utils.toArray("[data-crack] path").forEach((p) => {
    const len = p.getTotalLength();
    gsap.set(p, { strokeDasharray: len, strokeDashoffset: len });
    gsap.to(p, { strokeDashoffset: 0, ease: "none",
      scrollTrigger: { trigger: p, start: "top 85%", end: "bottom 45%", scrub: 1 } });
  });
};
```

Lampu kedip dan marka jalan memakai CSS murni (lebih ringan):

```css
.lamp-blink { animation: blink 0.8s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0.25; } }

.road-marking {
  background: repeating-linear-gradient(90deg, var(--color-paper) 0 48px, transparent 48px 96px);
  height: 8px; animation: road-move 2s linear infinite;
}
@keyframes road-move { to { background-position-x: 96px; } }
```

> **Tugas AI:** Buat macro ikon lain pada tabel dengan pola yang sama (SVG inline, class per bagian, `aria-label` untuk ikon bermakna dan `aria-hidden="true"` untuk dekoratif).

---

## 7. Peta Halaman dan Akses (RBAC)

Rute dalam Flask memakai `<int:id>` (bukan `[id]`).

| Rute | Tamu | Pengguna (Warga) | Pengawas |
|---|---|---|---|
| `/` Beranda & edukasi | Baca + uji coba AI | Baca | Baca |
| `/login`, `/register` | Akses | Akses | Akses (portal Pengawas) |
| `/peta-publik` | Baca sebaran | Baca sebaran | Baca + filter data |
| `/pengguna/lapor` | Redirect ke login | Buat laporan | Redirect ke dashboard |
| `/pengguna/riwayat` | Redirect ke login* | Baca (milik sendiri) | Redirect ke dashboard |
| `/pengguna/tiket/<int:id>` | Redirect ke login* | Lacak status (milik sendiri) | Akses penuh |
| `/pengawas/dashboard` | 403 | 403 | KPI & metrik |
| `/pengawas/triage` | 403 | 403 | Audit, terima/tolak |
| `/pengawas/verifikasi/<int:id>` | 403 | 403 | Ubah status + upload bukti |
| `/pengawas/analisis-peta` | 403 | 403 | Heatmap wilayah |
| `/pengawas/ekspor` | 403 | 403 | Unduh CSV/PDF |

\* Dokumen asli menulis "Akses Ditolak" untuk tamu di dua rute ini. Disarankan **redirect ke login** agar konsisten dengan `/pengguna/lapor`. Ubah ke 403 jika memang diinginkan.

### Dekorator akses (`decorators.py`)

```python
from functools import wraps
from flask import session, redirect, url_for, abort, request

def warga_only(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.path))
        if session.get("role") == "pengawas":
            return redirect(url_for("pengawas.dashboard"))
        return fn(*a, **kw)
    return wrapper

def pengawas_only(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if session.get("role") != "pengawas":
            abort(403)          # tamu dan warga sama-sama 403
        return fn(*a, **kw)
    return wrapper
```

Tiket milik warga lain: kembalikan **404** (jangan bocorkan keberadaan tiket).

---

## 8. Spesifikasi UI Per Halaman

### 8.1 Navbar (semua halaman)

- Logo teks "Road" (`ink`) + "Guard" (`primary`) dengan ikon kerucut kecil.
- Menu menyesuaikan peran:
  - Tamu: Beranda, Peta Publik, Masuk, Daftar.
  - Warga: Beranda, Peta Publik, Lapor, Riwayat, Keluar.
  - Pengawas: Dashboard, Triage, Analisis Peta, Ekspor, Peta Publik, Keluar.
- Sticky, border bawah 3px; sembunyi saat scroll turun, muncul saat scroll naik.
- Mobile: menu buka dari atas dengan animasi `fade-up`, fokus terkunci di dalam menu.

### 8.2 `/` Beranda & Edukasi (halaman paling "hidup")

| Bagian | Isi | Animasi |
|---|---|---|
| Hero | Judul besar, subjudul, tombol "Laporkan Jalan Rusak" dan "Coba Deteksi AI", ilustrasi kerucut + rambu + kamera | Teks muncul per baris, kerucut `drop-bounce`, rambu `sway`, parallax latar |
| Masalah | Fakta kerusakan jalan, ilustrasi lubang dan barikade | Retakan `line-draw`, angka counter naik |
| Cara kerja | 4 langkah: Foto → Cek AI → Tandai Lokasi → Pantau | Pinned scroll di desktop, ikon berganti per langkah; statis di mobile |
| **Uji Coba AI** (untuk tamu) | Upload foto, hasil klasifikasi, **tidak disimpan ke database** | Lihat bagian 9.1 |
| Edukasi | Jenis kerusakan jalan, tips aman berkendara | `stagger-list` |
| Ringkasan peta | Cuplikan sebaran laporan + tombol ke `/peta-publik` | Pin melompat |
| CTA akhir | Ajakan daftar/lapor | `scale-pop` |
| Footer | Tautan, marka jalan berjalan | Loop `road-marking` |

### 8.3 `/login` dan `/register`

- **Dua tab: "Pengguna (Warga)" dan "Pengawas (Petugas)"**. Indikator tab berbentuk marka jalan yang bergeser (GSAP, 0.3s).
- Kartu form `card-sketch`, ilustrasi barikade di samping (desktop).
- `/register` hanya membuat akun **Warga**. Akun Pengawas dibuat oleh admin (seed/skrip), bukan lewat form publik.
- Pesan error di bawah field dengan ikon rambu, bukan hanya warna.
- Tombol submit menampilkan kerucut berputar saat memproses.

### 8.4 `/pengguna/lapor` (form pelaporan)

Wizard 4 langkah dengan indikator berupa marka jalan:

1. **Foto**: unggah/ambil foto. Pada HP gunakan `<input type="file" accept="image/*" capture="environment">`. Pratinjau di bingkai sketsa.
2. **Cek AI**: hasil klasifikasi (bagian 9.1).
3. **Lokasi**: peta Leaflet (bagian 9.2).
4. **Detail & kirim**: keterangan tambahan, ringkasan, tombol "Kirim Laporan".

Setelah sukses: centang tergambar + kerucut jatuh, tombol "Lihat Tiket".

### 8.5 `/pengguna/riwayat`

- Daftar kartu tiket (foto kecil, alamat, tanggal, badge status, ikon prioritas bila sudah disetujui).
- Filter berdasarkan status (tombol pil bergaya sketsa).
- Keadaan kosong: ilustrasi jalan mulus + ajakan membuat laporan pertama.
- Muncul dengan `stagger-list`.

### 8.6 `/pengguna/tiket/<id>` (pelacakan)

- **Linimasa bergaya marka jalan** (bagian 9.4).
- Foto laporan; setelah selesai tampil **slider sebelum/sesudah** (foto laporan vs foto bukti perbaikan).
- Catatan Pengawas, prioritas, jadwal perbaikan.
- Pengawas melihat halaman yang sama dengan tombol ke `/pengawas/verifikasi/<id>`.

### 8.7 `/peta-publik`

- Peta Leaflet penuh dengan bingkai sketsa 3px.
- Marker memakai ikon `map_pin` (gaya sesuai status: bentuk/ikon berbeda, bukan hanya warna).
- Filter status dan wilayah. Popup berisi foto kecil, status, tanggal.
- **Jangan tampilkan data pribadi pelapor** di peta publik.
- Pengawas mendapat filter tambahan (prioritas, rentang tanggal).

### 8.8 `/pengawas/dashboard`

- Kartu KPI (angka memakai font display): Total laporan, Menunggu, Disetujui, Sedang Dikerjakan, Selesai, Ditolak, Rata-rata hari penyelesaian.
- Grafik batang per status dan tren mingguan (SVG/CSS gaya sketsa dengan arsiran).
- Daftar 5 laporan terbaru dan pintasan ke Triage.
- Counter angka naik saat pertama muncul; selebihnya statis.

### 8.9 `/pengawas/triage`

- Daftar antrean (tabel di desktop, kartu di mobile): thumbnail, skor AI, alamat, tanggal, badge status.
- Pengurutan: skor AI, tanggal, prioritas. Filter: status, rentang skor.
- Tombol "Periksa" menuju `/pengawas/verifikasi/<id>`.
- Pada layar kecil tabel dibungkus `overflow-x-auto`.

### 8.10 `/pengawas/verifikasi/<id>`

- Tata letak dua kolom: foto + mini peta (kiri), panel keputusan (kanan).
- Panel menyesuaikan status saat ini (bagian 11): tombol Tolak, Setujui, Mulai Dikerjakan, Tandai Selesai.
- **Tolak**: catatan alasan wajib diisi.
- **Setujui**: pilih prioritas (Rendah/Sedang/Darurat) + jadwal perbaikan.
- **Tandai Selesai**: unggah foto bukti wajib; pratinjau sebelum kirim.
- Riwayat audit di bawah panel (siapa, kapan, perubahan status).
- Dialog konfirmasi sebelum aksi yang tidak bisa dibatalkan.

### 8.11 `/pengawas/analisis-peta`

- Heatmap (Leaflet.heat) dengan gradasi hanya dari palet: `secondary` → `primary` → `ink`.
- Toggle "Heatmap / Titik", filter wilayah, status, periode.
- Panel samping: jumlah laporan dalam area yang terlihat.

### 8.12 `/pengawas/ekspor`

- Form: rentang tanggal, status, format (CSV / PDF), tombol "Unduh Rekap".
- Pratinjau jumlah baris sebelum unduh.
- Nama berkas: `roadguard-rekap-YYYYMMDD.csv`.

### 8.13 Halaman Error

| Kode | Ilustrasi | Teks |
|---|---|---|
| 403 | Barikade + rambu "Dilarang Masuk" | "Area ini hanya untuk petugas." + tombol kembali |
| 404 | Lubang jalan besar + kerucut | "Jalan ini buntu." + tombol ke Beranda |
| 500 | Rambu rusak + kunci pas | "Sedang kami perbaiki." + tombol muat ulang |

---

## 9. Komponen Khusus

### 9.1 Alur AI Screening (`/api/predict`)

State di sisi klien (`lapor.js`):

| State | Tampilan |
|---|---|
| `idle` | Area unggah dengan ikon kamera |
| `preview` | Foto tampil, tombol "Periksa dengan AI" |
| `analyzing` | Kerucut berputar + teks "Menganalisis foto..." (inferensi di free tier bisa beberapa detik) |
| `rusak` | Badge sketsa oranye "Jalan Rusak" + skor keyakinan (misal 93%) + lanjut ke langkah peta |
| `tidak_rusak` | **Dialog peringatan**: "AI menilai jalan ini tidak rusak." Pilihan "Tetap Lapor" atau "Ganti Foto" |
| `error` | Rambu peringatan + tombol coba lagi |

Aturan:
- Tombol dikunci selama `analyzing` (cegah klik ganda).
- Batas ukuran unggah (misalnya 10 MB) dan tipe berkas JPG/PNG/WebP; pesan jelas bila ditolak.
- Skor ditampilkan sebagai persen + bar arsiran, bukan hanya angka.
- Server **menjalankan ulang prediksi saat laporan dikirim**, jangan percaya nilai dari klien.
- Beranda (tamu): hasil hanya ditampilkan, tidak disimpan, dengan ajakan masuk untuk membuat laporan.

### 9.2 Peta Leaflet (Hybrid Map)

1. Minta GPS browser (`navigator.geolocation`). Bila ditolak atau gagal, pusatkan di wilayah default dan tampilkan pesan ramah.
2. Pin `map_pin` dapat **diseret** (`draggable: true`) ke titik aspal yang tepat; koordinat disimpan di input tersembunyi saat `dragend`.
3. Kotak pencarian alamat memakai Nominatim **dari browser**, dengan debounce ≥ 600 ms dan maksimal 1 permintaan per detik. Hasil mengisi kolom "Patokan alamat".
4. Bingkai peta: `border-[3px] border-ink rounded-[16px]` + `shadow-sketch`. Kontrol zoom dibuat selaras gaya sketsa lewat CSS.
5. Pin menggunakan `L.divIcon` berisi SVG `map_pin`; animasi lompat kecil saat diletakkan.
6. Wajib pantulkan atribusi OpenStreetMap yang tampil di sudut peta.

### 9.3 Badge AI

```
[ ikon kamera ]  Jalan Rusak · 93%
```
Gaya: `badge-sketch bg-primary text-ink`. Untuk `tidak_rusak`: `badge-sketch bg-paper text-ink` dengan ikon rambu.

### 9.4 Linimasa Marka Jalan

- Garis horizontal (desktop) / vertikal (mobile) berupa aspal `ink` dengan marka `paper` putus-putus.
- Titik langkah: **Dikirim → Disetujui → Sedang Dikerjakan → Selesai**. Jika ditolak, cabang berakhir di titik **Ditolak** dengan ikon silang.
- Penanda posisi saat ini: ikon kerucut kecil yang bergeser ke langkah aktif (GSAP, 0.8s, `power3.out`).
- Setiap titik menampilkan tanggal + nama aktor dari audit log.

### 9.5 Slider Sebelum/Sesudah

Dua foto bertumpuk, pegangan geser berupa garis `ink` 3px dengan ikon kunci pas. Dapat dioperasikan dengan sentuhan dan **keyboard** (panah kiri/kanan), `role="slider"` dengan `aria-valuenow`.

### 9.6 Dialog / Modal

`card-sketch`, muncul dengan `scale-pop`, latar `ink` opacity 60%, fokus terkunci, `Esc` menutup, kembalikan fokus ke pemicu, panggil `lenis.stop()/start()`.

---

## 10. Alur Kerja (ringkas, untuk konteks AI)

### 10.1 Pengguna (Warga)

```mermaid
flowchart TD
  A[Buka RoadGuard] --> B[Login / Daftar]
  B --> C[Form Lapor: ambil / unggah foto]
  C --> D[Inferensi ONNX]
  D -->|jalan_rusak| F[Peta Leaflet: pin lokasi presisi]
  D -->|jalan_tidak_rusak| E[Peringatan: tetap lapor?]
  E -->|Tetap lapor| F
  E -->|Batal| C
  F --> G[Isi keterangan + kirim]
  G --> H[Simpan DB: MENUNGGU VERIFIKASI]
  H --> I[Pantau progres di Riwayat / Tiket]
```

### 10.2 Pengawas (Petugas)

```mermaid
flowchart TD
  A[Login Pengawas] --> B[Antrean Triage]
  B --> C{Foto dan koordinat sesuai?}
  C -->|Spam / duplikat / bukan jalan| D[DITOLAK + catatan]
  C -->|Valid| E[DISETUJUI + prioritas + jadwal]
  E --> F[SEDANG DIKERJAKAN]
  F --> G[Unggah foto bukti perbaikan]
  G --> H[SELESAI]
```

---

## 11. Mesin Status Tiket

| Dari | Ke | Aktor | Syarat |
|---|---|---|---|
| (baru) | `menunggu_verifikasi` | Warga | Foto + koordinat valid |
| `menunggu_verifikasi` | `disetujui` | Pengawas | Prioritas + jadwal diisi |
| `menunggu_verifikasi` | `ditolak` | Pengawas | Catatan alasan wajib |
| `disetujui` | `sedang_dikerjakan` | Pengawas | none |
| `sedang_dikerjakan` | `selesai` | Pengawas | Foto bukti wajib |

`ditolak` dan `selesai` adalah status akhir. Setiap perubahan **wajib** menulis baris `audit_logs`. Validasi transisi dilakukan di server; UI hanya menampilkan tombol yang sah untuk status saat ini.

---

## 12. Kontrak Backend untuk Frontend

| Method | Rute | Fungsi | Respons |
|---|---|---|---|
| POST | `/api/predict` | Klasifikasi gambar (multipart, field `foto`) | `{"label": "jalan_rusak", "confidence": 0.93}` |
| POST | `/pengguna/lapor` | Simpan laporan (multipart: `foto`, `latitude`, `longitude`, `alamat`, `keterangan`) | Redirect ke `/pengguna/tiket/<id>` |
| GET | `/api/laporan/publik` | Data titik untuk peta publik (tanpa data pribadi) | `[{"id","lat","lng","status","tanggal"}]` |
| GET | `/api/pengawas/laporan` | Data untuk triage/peta analisis (filter via query) | Daftar laporan |
| POST | `/pengawas/verifikasi/<id>/tolak` | Ubah ke ditolak | Redirect + flash |
| POST | `/pengawas/verifikasi/<id>/setujui` | Ubah ke disetujui | Redirect + flash |
| POST | `/pengawas/verifikasi/<id>/mulai` | Ubah ke sedang dikerjakan | Redirect + flash |
| POST | `/pengawas/verifikasi/<id>/selesai` | Ubah ke selesai (+ foto bukti) | Redirect + flash |
| GET | `/pengawas/ekspor/csv` dan `/pengawas/ekspor/pdf` | Unduh rekap | Berkas |

### Skema database (usulan)

```sql
users(id, nama, email UNIQUE, password_hash, role CHECK(role IN ('warga','pengawas')), created_at)

reports(id, user_id, foto_path, foto_selesai_path, latitude, longitude, alamat, keterangan,
        ai_label, ai_confidence, status, prioritas, jadwal_perbaikan, catatan_pengawas,
        created_at, updated_at)

audit_logs(id, report_id, actor_id, aksi, status_lama, status_baru, catatan, created_at)
```

---

## 13. Penyesuaian PythonAnywhere (Free Tier)

| Hal | Aturan |
|---|---|
| Model ONNX | Muat **sekali** saat aplikasi start (bukan per permintaan) |
| Dependensi | `flask`, `onnxruntime`, `numpy`, `pillow` (+ `fpdf2` bila perlu). Tanpa PyTorch |
| Disk | Foto dikompresi sebelum disimpan (lihat kode). Pantau folder `uploads/` |
| Internet dari server | Dibatasi daftar putih. **Jangan** panggil Nominatim/API luar dari server |
| Peta | Semua dari browser (Leaflet + tile OSM) |
| File statis | Atur di tab Web: URL `/static/` → folder `app/static` |
| Frontend build | Tailwind dikompilasi **di lokal**; unggah `output.css` |
| Beban CPU | Batasi `/api/predict` (misal maksimal 10 permintaan/menit per IP, hitung sederhana di memori) |
| Database | Gunakan path absolut ke `roadguard.db`; jangan di-commit |

```python
# ai.py: muat sekali
import onnxruntime as ort
ort_session = ort.InferenceSession("model/model_roadguard.onnx", providers=["CPUExecutionProvider"])
# TODO: isi praproses sesuai saat training (ukuran input, normalisasi, urutan label)
```

```python
# utils.py: kompres foto warga (maks lebar 800 px, JPEG 75%)
from PIL import Image, ImageOps

def save_compressed(file_storage, dest_path):
    img = Image.open(file_storage.stream)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > 800:
        img = img.resize((800, int(img.height * 800 / img.width)), Image.LANCZOS)
    img.save(dest_path, "JPEG", quality=75, optimize=True)
```

---

## 14. Keamanan Dasar

- Kata sandi disimpan dengan `werkzeug.security.generate_password_hash`.
- `SECRET_KEY` dari variabel lingkungan, bukan di kode.
- Lindungi semua form POST dengan token CSRF.
- Validasi unggahan: ekstensi, tipe MIME, ukuran; simpan dengan nama acak (bukan nama asli).
- Query SQLite selalu berparameter (`?`), tidak pernah f-string.
- Periksa **kepemilikan** tiket di server, bukan hanya menyembunyikan tombol di UI.
- Jinja2 autoescape tetap aktif; jangan gunakan `|safe` untuk input pengguna.
- Peta publik tidak membocorkan nama, email, atau foto pelapor yang tidak perlu.

---

## 15. Performa dan Aksesibilitas

**Performa**
- Gambar `loading="lazy"` kecuali hero; berikan `width`/`height` agar tidak terjadi pergeseran tata letak.
- SVG ikon dioptimasi, ±15 KB atau kurang per ikon.
- Muat `leaflet` hanya di halaman yang memakai peta (lewat `{% block page_scripts %}`).
- Target Lighthouse: Performance ≥ 90, Accessibility ≥ 95, CLS < 0.1.

**Aksesibilitas**
- `<html lang="id">`, satu `<h1>` per halaman, heading berurutan.
- Ikon dekoratif `aria-hidden="true"`, ikon bermakna `role="img"` + `aria-label`.
- Fokus keyboard terlihat jelas (outline `secondary` 4px); semua fungsi dapat dioperasikan dengan keyboard, termasuk pin peta (sediakan input koordinat/alamat sebagai alternatif).
- Target sentuh minimal 44×44 px.
- Status dan prioritas tidak mengandalkan warna saja.
- Hormati `prefers-reduced-motion`.
- Pesan dinamis (hasil AI, error) diumumkan dengan `aria-live="polite"`.

---

## 16. Aturan Kode untuk AI

**WAJIB**
- Warna hanya dari token (kelas Tailwind `primary`, `secondary`, `ink`, `shadow`, `paper`).
- Template Jinja2 yang memakai macro dan `{% extends "base.html" %}`; tidak ada duplikasi navbar/footer.
- JS biasa (ES6), tanpa framework; bersihkan listener dan instance GSAP bila elemen dihapus.
- Mobile-first; uji di 360, 768, 1280 px.
- Semua teks antarmuka **Bahasa Indonesia**.
- Cek akses peran di **server** (dekorator), bukan hanya di UI.
- Kerjakan satu halaman/komponen per permintaan dan sebutkan file yang dibuat/diubah.

**DILARANG**
- Menambah library/framework tanpa izin.
- Hardcode HEX atau kelas warna Tailwind bawaan (`bg-blue-500`, dll).
- Memanggil API luar dari server Flask.
- Menyimpan foto tanpa kompresi.
- Memuat ulang model ONNX pada setiap permintaan.
- Menganimasikan properti selain `transform` dan `opacity` pada animasi berulang.
- Mengubah `tokens.css` atau skema database tanpa diminta.

---

## 17. Isi `.github/copilot-instructions.md` (salin ke file tersebut)

```markdown
# Instruksi Proyek RoadGuard

- Sebelum membuat atau mengubah UI, SELALU baca `docs/DESIGN.md` dan `src/tokens.css`.
- Stack: Flask + Jinja2 + SQLite + onnxruntime. Frontend: Tailwind (CLI) + GSAP/ScrollTrigger + Lenis + Leaflet. Tanpa React/Next.js.
- Deploy ke PythonAnywhere free tier: ringan, tanpa PyTorch, tanpa panggilan internet dari server, foto dikompresi.
- Warna hanya dari token. Jangan hardcode HEX. Teks di atas primary/secondary memakai warna ink.
- Gaya: hand-drawn sketch (border 3px ink, rounded 16px, bayangan offset 4px, arsiran oranye, latar krem).
- Ikon bertema jalan dibuat sebagai macro Jinja2 SVG di `templates/components/icons.html`.
- Akses dibatasi per peran lewat dekorator di `decorators.py` (Tamu, Warga, Pengawas).
- Status tiket: menunggu_verifikasi, disetujui, ditolak, sedang_dikerjakan, selesai. Ikuti mesin status di DESIGN.md bagian 11.
- Animasi hanya `transform` dan `opacity`, hormati `prefers-reduced-motion`.
- Teks UI berbahasa Indonesia.
- Kerjakan satu halaman per permintaan dan jelaskan file yang dibuat.
```

---

## 18. Contoh Prompt per Tahap (Copilot Chat)

**Tahap 0: Fondasi**
> Baca #file:docs/DESIGN.md. Buat kerangka project Flask sesuai bagian 3: struktur folder, `create_app`, blueprint kosong, `base.html` (navbar sesuai peran + footer), `tokens.css`, `tailwind.config.js`, `input.css`, `main.js` dengan Lenis + GSAP. Belum ada halaman lain.

**Tahap 1: Database & akses**
> Baca #file:docs/DESIGN.md bagian 7, 11, 12. Buat `db.py` (skema SQLite), `decorators.py`, login/register/logout dengan hash kata sandi, dan seed akun Pengawas lewat skrip terpisah.

**Tahap 2: Ikon**
> Baca #file:docs/DESIGN.md bagian 6. Buat macro ikon di `components/icons.html` dan `static/js/icons.js` (kerucut, barikade, rambu, lampu, kamera, pin, lubang, centang, silang).

**Tahap 3: Beranda**
> Buat halaman `/` sesuai bagian 8.2 termasuk "Uji Coba AI" yang memanggil `/api/predict`. Ikuti #file:docs/DESIGN.md dan bandingkan dengan #file:reference/hero.png.

**Tahap 4: AI & form lapor**
> Buat `ai.py` (muat ONNX sekali), `/api/predict`, kompresi gambar, dan halaman `/pengguna/lapor` (wizard 4 langkah, dialog `tidak_rusak`, peta Leaflet draggable, pencarian Nominatim dari browser) sesuai bagian 8.4, 9.1, 9.2, 13.

**Tahap 5: Warga**
> Buat `/pengguna/riwayat` dan `/pengguna/tiket/<id>` dengan linimasa marka jalan dan slider sebelum/sesudah (bagian 9.4, 9.5).

**Tahap 6: Pengawas**
> Buat `/pengawas/dashboard`, `/triage`, `/verifikasi/<id>` dengan mesin status dan audit log (bagian 8.8–8.10, 11).

**Tahap 7: Peta & ekspor**
> Buat `/peta-publik`, `/pengawas/analisis-peta` (heatmap palet), dan `/pengawas/ekspor` (CSV, PDF).

**Tahap 8: Polesan**
> Periksa seluruh project terhadap bagian 4.2, 5.5, 14, 15, 16: warna hardcode, kontras, animasi non-transform, akses peran, aksesibilitas, ukuran gambar. Perbaiki pelanggaran.

---

## 19. Checklist Sebelum Rilis

- [ ] Tidak ada warna di luar token; kontras lolos WCAG AA
- [ ] Setiap rute sesuai matriks akses bagian 7 (uji sebagai tamu, warga, pengawas)
- [ ] Transisi status hanya yang sah; setiap perubahan tercatat di `audit_logs`
- [ ] `/api/predict` jalan di PythonAnywhere dan tidak memuat ulang model
- [ ] Foto tersimpan terkompresi (±100–250 KB)
- [ ] Peta bekerja tanpa API key; pin bisa diseret dan ada alternatif keyboard
- [ ] Scroll mulus di Chrome, Safari, Firefox; animasi tidak patah di HP menengah
- [ ] `prefers-reduced-motion` berfungsi
- [ ] Tampilan benar di 360, 768, 1280, 1920 px
- [ ] Lighthouse Performance ≥ 90, Accessibility ≥ 95
- [ ] Tidak ada error di konsol; halaman 403/404/500 tampil benar
- [ ] `roadguard.db`, `SECRET_KEY`, dan `uploads/` tidak ikut di-commit

---

## 20. Catatan Referensi Video

Isi setelah menonton video contoh agar AI meniru gerakannya:

| Waktu | Yang terjadi di video | Halaman / ikon terkait |
|---|---|---|
| 0:00 | *(isi, misal: logo muncul dari bawah)* | Beranda: Hero |
| 0:03 | *(isi)* | |
| 0:07 | *(isi)* | |

Simpan screenshot penting di `reference/` dengan nama jelas (`hero.png`, `scroll-1.png`, dst.).
