// ==============================================================================
// ROADGUARD AI - JAVASCRIPT FRONTEND CONTROLLER
// Mendukung: Upload Berkas Citra, Sampel Cepat, & Pemindaian Kamera Langsung (Webcam/HP)
// ==============================================================================

// --- Elemen Tab Mode ---
const tabModeUnggah = document.getElementById("tab-mode-unggah");
const tabModeKamera = document.getElementById("tab-mode-kamera");
const kontenTabUnggah = document.getElementById("konten-tab-unggah");
const kontenTabKamera = document.getElementById("konten-tab-kamera");

// --- Elemen Unggah File ---
const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const placeholderView = document.getElementById("placeholder-view");
const previewContainer = document.getElementById("preview-container");
const imagePreview = document.getElementById("image-preview");
const namaFileText = document.getElementById("nama-file");
const btnHapusGambar = document.getElementById("btn-hapus-gambar");
const btnAnalisis = document.getElementById("btn-analisis");
const checkFokusAspal = document.getElementById("check-fokus-aspal");
const btnText = document.getElementById("btn-text");
const btnIcon = document.getElementById("btn-icon");
const btnSpinner = document.getElementById("btn-spinner");

// --- Elemen Kamera Langsung ---
const videoKamera = document.getElementById("video-kamera");
const canvasKamera = document.getElementById("canvas-kamera");
const kameraPlaceholder = document.getElementById("kamera-placeholder");
const overlayTargetKamera = document.getElementById("overlay-target-kamera");
const labelTargetBox = document.getElementById("label-target-box");
const pingTargetBox = document.getElementById("ping-target-box");
const subTargetBox = document.getElementById("sub-target-box");
const badgeLiveStream = document.getElementById("badge-live-stream");
const panelKontrolKamera = document.getElementById("panel-kontrol-kamera");
const btnBukaKamera = document.getElementById("btn-buka-kamera");
const btnJepretAnalisis = document.getElementById("btn-jepret-analisis");
const btnGantiKamera = document.getElementById("btn-ganti-kamera");
const btnTutupKamera = document.getElementById("btn-tutup-kamera");
const checkLiveScan = document.getElementById("check-live-scan");
const indicatorAutoScan = document.getElementById("indicator-auto-scan");

// --- Elemen Panel Hasil Prediksi ---
const stateIdle = document.getElementById("state-idle");
const stateResult = document.getElementById("state-result");
const badgeStatusContainer = document.getElementById("badge-status-container");
const iconStatus = document.getElementById("icon-status");
const labelPrediksi = document.getElementById("label-prediksi");
const subStatusTeks = document.getElementById("sub-status-teks");
const confidenceTeks = document.getElementById("confidence-teks");
const confidenceBar = document.getElementById("confidence-bar");
const probRusakTeks = document.getElementById("prob-rusak-teks");
const probMulusTeks = document.getElementById("prob-mulus-teks");
const catatanGatekeeper = document.getElementById("catatan-gatekeeper");
const durasiTeks = document.getElementById("durasi-teks");
const engineTeks = document.getElementById("engine-teks");

// --- Variabel Status Global ---
let berkasTerpilih = null;
let streamKamera = null;
let facingModeAktif = "environment"; // default kamera belakang jika di smartphone
let intervalLiveScan = null;
let sedangMemproses = false;

// ==============================================================================
// 1. MANAJEMEN TAB (UNGGAH CITRA vs KAMERA LANGSUNG)
// ==============================================================================
tabModeUnggah.addEventListener("click", () => {
    // Aktifkan tab Unggah
    tabModeUnggah.className = "px-4 py-2 text-xs sm:text-sm font-bold rounded-sketch bg-primary text-ink border-[3px] border-ink shadow-[2px_2px_0_var(--color-ink)] transition flex items-center gap-2 cursor-pointer";
    tabModeKamera.className = "px-4 py-2 text-xs sm:text-sm font-bold rounded-sketch bg-paper text-ink hover:bg-secondary/40 border-[3px] border-transparent transition flex items-center gap-2 cursor-pointer";
    
    kontenTabUnggah.classList.remove("hidden");
    kontenTabKamera.classList.add("hidden");

    // Matikan stream kamera untuk menghemat daya
    matikanKamera();
});

tabModeKamera.addEventListener("click", () => {
    // Aktifkan tab Kamera
    tabModeKamera.className = "px-4 py-2 text-xs sm:text-sm font-bold rounded-sketch bg-primary text-ink border-[3px] border-ink shadow-[2px_2px_0_var(--color-ink)] transition flex items-center gap-2 cursor-pointer";
    tabModeUnggah.className = "px-4 py-2 text-xs sm:text-sm font-bold rounded-sketch bg-paper text-ink hover:bg-secondary/40 border-[3px] border-transparent transition flex items-center gap-2 cursor-pointer";
    
    kontenTabKamera.classList.remove("hidden");
    kontenTabUnggah.classList.add("hidden");
});

// ==============================================================================
// 2. LOGIKA UNGGAH FILE & DRAG AND DROP
// ==============================================================================
["dragenter", "dragover"].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.add("border-rg-amber", "bg-[#FAF3EA]/40");
    });
});

["dragleave", "drop"].forEach(eventName => {
    dropZone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropZone.classList.remove("border-rg-amber", "bg-[#FAF3EA]/40");
    });
});

dropZone.addEventListener("drop", (e) => {
    const files = e.dataTransfer.files;
    if (files.length > 0 && files[0].type.startsWith("image/")) {
        setBerkas(files[0]);
    }
});

fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
        setBerkas(e.target.files[0]);
    }
});

btnHapusGambar.addEventListener("click", (e) => {
    e.stopPropagation();
    resetUpload();
});

function setBerkas(file) {
    berkasTerpilih = file;
    namaFileText.textContent = file.name;

    const reader = new FileReader();
    reader.onload = (e) => {
        imagePreview.src = e.target.result;
        placeholderView.classList.add("hidden");
        previewContainer.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
}

function resetUpload() {
    berkasTerpilih = null;
    fileInput.value = "";
    imagePreview.src = "#";
    placeholderView.classList.remove("hidden");
    previewContainer.classList.add("hidden");
    namaFileText.textContent = "";

    stateResult.classList.add("hidden");
    stateIdle.classList.remove("hidden");
}

async function muatSampel(url, namaFile) {
    try {
        setLoading(true);
        const response = await fetch(url);
        const blob = await response.blob();
        const file = new File([blob], namaFile, { type: blob.type || "image/jpeg" });
        setBerkas(file);
        setLoading(false);

        // Otomatis langsung analisis
        jalankanPrediksiBerkas();
    } catch (err) {
        setLoading(false);
        alert("Gagal memuat sampel gambar: " + err.message);
    }
}

btnAnalisis.addEventListener("click", () => {
    jalankanPrediksiBerkas();
});

function jalankanPrediksiBerkas() {
    if (!berkasTerpilih) {
        alert("Silakan pilih atau unggah gambar jalan terlebih dahulu!");
        return;
    }
    kirimDataPrediksi(berkasTerpilih, checkFokusAspal.checked, false, "upload");
}

// ==============================================================================
// 3. LOGIKA KAMERA LANGSUNG (WEBCAM / SMARTPHONE CAMERA)
// ==============================================================================
btnBukaKamera.addEventListener("click", () => {
    nyalakanKamera();
});

btnTutupKamera.addEventListener("click", () => {
    matikanKamera();
});

btnGantiKamera.addEventListener("click", () => {
    facingModeAktif = (facingModeAktif === "environment") ? "user" : "environment";
    nyalakanKamera();
});

btnJepretAnalisis.addEventListener("click", () => {
    tangkapFrameKamera(false);
});

checkLiveScan.addEventListener("change", (e) => {
    if (e.target.checked) {
        if (!streamKamera) {
            alert("Harap buka kamera terlebih dahulu sebelum mengaktifkan pemindaian otomatis!");
            e.target.checked = false;
            return;
        }
        indicatorAutoScan.classList.remove("hidden");
        // Mulai interval pemindaian otomatis setiap 1.5 detik
        intervalLiveScan = setInterval(() => {
            if (!sedangMemproses && streamKamera) {
                tangkapFrameKamera(true);
            }
        }, 1500);
    } else {
        hentikanLiveScan();
    }
});

function hentikanLiveScan() {
    if (intervalLiveScan) {
        clearInterval(intervalLiveScan);
        intervalLiveScan = null;
    }
    checkLiveScan.checked = false;
    indicatorAutoScan.classList.add("hidden");
}

async function nyalakanKamera() {
    try {
        matikanKamera(); // Bersihkan stream lama jika ada

        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            alert("Browser Anda tidak mendukung akses kamera secara langsung.");
            return;
        }

        const constraints = {
            video: {
                facingMode: facingModeAktif,
                width: { ideal: 1280 },
                height: { ideal: 720 }
            },
            audio: false
        };

        streamKamera = await navigator.mediaDevices.getUserMedia(constraints);
        videoKamera.srcObject = streamKamera;

        // Tampilkan viewport aktif & kontrol
        kameraPlaceholder.classList.add("hidden");
        overlayTargetKamera.classList.remove("hidden");
        badgeLiveStream.classList.remove("hidden");
        panelKontrolKamera.classList.remove("hidden");

    } catch (err) {
        console.error("Gagal membuka kamera:", err);
        alert("Tidak dapat mengakses kamera: " + err.message + "\nPastikan Anda memberikan izin akses kamera pada browser.");
    }
}

function matikanKamera() {
    hentikanLiveScan();

    if (streamKamera) {
        streamKamera.getTracks().forEach(track => track.stop());
        streamKamera = null;
    }
    videoKamera.srcObject = null;

    kameraPlaceholder.classList.remove("hidden");
    overlayTargetKamera.classList.add("hidden");
    badgeLiveStream.classList.add("hidden");
    panelKontrolKamera.classList.add("hidden");
}

function tangkapFrameKamera(isAutoScan = false) {
    if (!streamKamera || videoKamera.videoWidth === 0) {
        return;
    }

    const vw = videoKamera.videoWidth;
    const vh = videoKamera.videoHeight;

    // Kotak Target Aspal proporsional (area tengah)
    // Sesuai dengan overlay CSS: top: 25%, left: 20%, width: 60%, height: 50%
    const cropX = Math.floor(vw * 0.20);
    const cropY = Math.floor(vh * 0.25);
    const cropW = Math.floor(vw * 0.60);
    const cropH = Math.floor(vh * 0.50);

    canvasKamera.width = cropW;
    canvasKamera.height = cropH;
    const ctx = canvasKamera.getContext("2d");

    // Gambar area crop dari video ke canvas
    ctx.drawImage(videoKamera, cropX, cropY, cropW, cropH, 0, 0, cropW, cropH);

    canvasKamera.toBlob((blob) => {
        if (blob) {
            kirimDataPrediksi(blob, false, isAutoScan, "kamera");
        }
    }, "image/jpeg", 0.90);
}

// ==============================================================================
// 4. PENGIRIMAN DATA & KOMUNIKASI API BACKEND (/prediksi)
// ==============================================================================
async function kirimDataPrediksi(fileAtauBlob, fokusAspal = false, isSilentAutoScan = false, sumber = "upload") {
    if (!isSilentAutoScan) {
        setLoading(true);
    }
    sedangMemproses = true;

    const formData = new FormData();
    const namaFile = fileAtauBlob.name || "frame_kamera.jpg";
    formData.append("file", fileAtauBlob, namaFile);
    formData.append("fokus_aspal", fokusAspal ? "true" : "false");
    formData.append("sumber", sumber);

    try {
        const response = await fetch("/prediksi", {
            method: "POST",
            body: formData
        });

        const data = await response.json();
        sedangMemproses = false;

        if (!isSilentAutoScan) {
            setLoading(false);
        }

        if (!response.ok || data.status === "error") {
            if (!isSilentAutoScan) {
                alert("Error: " + (data.pesan || "Terjadi kesalahan inferensi."));
            }
            return;
        }

        tampilkanHasil(data);

    } catch (error) {
        sedangMemproses = false;
        if (!isSilentAutoScan) {
            setLoading(false);
            alert("Gagal menghubungi server: " + error.message);
        }
    }
}

function setLoading(isLoading) {
    if (isLoading) {
        btnAnalisis.disabled = true;
        btnText.textContent = "Menganalisis Citra...";
        btnIcon.classList.add("hidden");
        btnSpinner.classList.remove("hidden");
    } else {
        btnAnalisis.disabled = false;
        btnText.textContent = "Analisis Kondisi Jalan";
        btnIcon.classList.remove("hidden");
        btnSpinner.classList.add("hidden");
    }
}

// ==============================================================================
// 5. PENAMPILAN HASIL DIAGNOSIS AI KE UI
// ==============================================================================
function tampilkanHasil(data) {
    stateIdle.classList.add("hidden");
    stateResult.classList.remove("hidden");

    durasiTeks.textContent = data.waktu_inferensi_ms;
    if (engineTeks && data.engine) {
        engineTeks.textContent = data.engine.includes("ONNX") ? "ONNX Runtime" : "PyTorch";
    }
    labelPrediksi.textContent = data.label;
    confidenceTeks.textContent = data.confidence.toFixed(1) + "%";
    probRusakTeks.textContent = data.prob_rusak.toFixed(1) + "%";
    probMulusTeks.textContent = data.prob_mulus.toFixed(1) + "%";
    catatanGatekeeper.textContent = data.catatan;

    // Animasi Progress Bar
    setTimeout(() => {
        confidenceBar.style.width = data.confidence + "%";
    }, 50);

    // Styling Badge Sesuai Status (DESIGN.md Hand-Drawn Sketch)
    badgeStatusContainer.className = "rounded-sketch p-5 mb-5 flex items-center gap-4 border-[3px] border-ink shadow-sketch bg-paper transition";
    
    // Perbarui juga warna border overlay target pada kamera jika aktif
    overlayTargetKamera.className = "absolute pointer-events-none rounded-sketch transition-all duration-300 flex flex-col justify-between p-2";

    if (data.status === "rusak") {
        badgeStatusContainer.classList.add("bg-paper");
        iconStatus.className = "w-12 h-12 rounded-sketch border-[2px] border-ink flex items-center justify-center text-2xl shadow-[2px_2px_0_var(--color-ink)] bg-primary text-ink";
        iconStatus.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
        confidenceBar.className = "h-full rounded-full transition-all duration-700 ease-out bg-primary";
        confidenceTeks.className = "font-mono text-base font-black text-primary";
        subStatusTeks.textContent = "Peringatan Kerusakan";

        // Overlay Kamera Amber / Peringatan Bahaya
        overlayTargetKamera.classList.add("border-[3px]", "border-primary", "shadow-[0_0_15px_rgba(217,119,36,0.4)]");
        if (labelTargetBox) {
            labelTargetBox.className = "text-[10px] sm:text-xs font-mono font-bold bg-primary text-ink border-[2px] border-ink px-2 py-0.5 rounded-md flex items-center gap-1 shadow";
            labelTargetBox.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> JALAN RUSAK';
        }
        if (subTargetBox) subTargetBox.textContent = "Terdeteksi kerusakan pada permukaan jalan";

    } else if (data.status === "mulus") {
        badgeStatusContainer.classList.add("bg-paper");
        iconStatus.className = "w-12 h-12 rounded-sketch border-[2px] border-ink flex items-center justify-center text-2xl shadow-[2px_2px_0_var(--color-ink)] bg-secondary text-ink";
        iconStatus.innerHTML = '<i class="fa-solid fa-circle-check text-ink"></i>';
        confidenceBar.className = "h-full rounded-full transition-all duration-700 ease-out bg-secondary";
        confidenceTeks.className = "font-mono text-base font-black text-ink";
        subStatusTeks.textContent = "Kondisi Permukaan Baik";

        // Overlay Kamera Sekunder
        overlayTargetKamera.classList.add("border-[3px]", "border-secondary", "shadow-[0_0_15px_rgba(234,163,64,0.4)]");
        if (labelTargetBox) {
            labelTargetBox.className = "text-[10px] sm:text-xs font-mono font-bold bg-secondary text-ink border-[2px] border-ink px-2 py-0.5 rounded-md flex items-center gap-1 shadow";
            labelTargetBox.innerHTML = '<i class="fa-solid fa-circle-check"></i> JALAN TIDAK RUSAK';
        }
        if (subTargetBox) subTargetBox.textContent = "Permukaan jalan mulus dan rata";

    } else {
        // Bukan Permukaan Jalan / Smart Gatekeeper
        badgeStatusContainer.classList.add("bg-paper");
        iconStatus.className = "w-12 h-12 rounded-sketch border-[2px] border-ink flex items-center justify-center text-2xl shadow-[2px_2px_0_var(--color-ink)] bg-paper text-ink";
        iconStatus.innerHTML = '<i class="fa-solid fa-ban text-rose-600"></i>';
        confidenceBar.className = "h-full rounded-full transition-all duration-700 ease-out bg-shadow";
        confidenceTeks.className = "font-mono text-base font-bold text-shadow";
        confidenceTeks.textContent = "Non-Aspal";
        subStatusTeks.textContent = "Saringan Smart Gatekeeper";

        // Overlay Kamera Peringatan
        overlayTargetKamera.classList.add("border-[3px]", "border-shadow", "shadow-[0_0_15px_rgba(69,70,75,0.4)]");
        if (labelTargetBox) {
            labelTargetBox.className = "text-[10px] sm:text-xs font-mono font-bold bg-paper text-ink border-[2px] border-ink px-2 py-0.5 rounded-md flex items-center gap-1 shadow";
            labelTargetBox.innerHTML = '<i class="fa-solid fa-ban"></i> TIDAK MENDETEKSI JALAN';
        }
        if (subTargetBox) subTargetBox.textContent = "Arahkan kamera ke permukaan aspal jalan!";
    }

    // Scroll otomatis pada layar kecil jika bukan mode scan otomatis
    if (window.innerWidth < 1024 && !checkLiveScan.checked) {
        document.getElementById("panel-hasil").scrollIntoView({ behavior: "smooth" });
    }
}
