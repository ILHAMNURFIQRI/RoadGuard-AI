document.addEventListener("DOMContentLoaded", () => {
    const tabBtnUpload = document.getElementById("tab-btn-upload");
    const tabBtnKamera = document.getElementById("tab-btn-kamera");
    const panelUpload = document.getElementById("panel-coba-upload");
    const panelKamera = document.getElementById("panel-coba-kamera");

    // Elemen Upload
    const cobaDropzone = document.getElementById("coba-ai-dropzone");
    const cobaFileInput = document.getElementById("coba-ai-input");
    const cobaPreviewWrap = document.getElementById("coba-ai-preview-wrap");
    const cobaPreview = document.getElementById("coba-ai-preview");
    const cobaFilename = document.getElementById("coba-ai-filename");
    const cobaResetBtn = document.getElementById("coba-ai-reset");
    const cobaPlaceholder = document.getElementById("coba-ai-placeholder");
    const cobaFokusAspal = document.getElementById("coba-ai-fokus-aspal");
    const cobaBtnProses = document.getElementById("coba-ai-btn-proses");
    const cobaSampleBtns = document.querySelectorAll(".coba-sample-btn");

    // Elemen Hasil Bersama
    const cobaStatusBox = document.getElementById("coba-ai-status-box");
    const cobaResultText = document.getElementById("coba-ai-result-text");
    const cobaBadgeEl = document.getElementById("coba-ai-badge");
    const cobaCatatanEl = document.getElementById("coba-ai-catatan");
    const cobaConfBar = document.getElementById("coba-ai-conf-bar");
    const cobaConfVal = document.getElementById("coba-ai-conf-val");
    const cobaProbRusak = document.getElementById("coba-ai-prob-rusak");
    const cobaProbMulus = document.getElementById("coba-ai-prob-mulus");
    const cobaLatency = document.getElementById("coba-ai-latency");

    // Elemen Kamera Real-Time
    const camVideo = document.getElementById("coba-cam-video");
    const camCanvas = document.getElementById("coba-cam-canvas");
    const camPlaceholder = document.getElementById("coba-cam-placeholder");
    const camOverlay = document.getElementById("coba-cam-overlay");
    const camControls = document.getElementById("coba-cam-controls");
    const camHudLabel = document.getElementById("coba-cam-hud-label");
    const camHudMeta = document.getElementById("coba-cam-hud-meta");
    const camHudHint = document.getElementById("coba-cam-hud-hint");
    const btnBukaKamera = document.getElementById("btn-buka-kamera");
    const btnTutupKamera = document.getElementById("btn-tutup-kamera");
    const btnGantiKamera = document.getElementById("btn-ganti-kamera");
    const btnSnapshotKamera = document.getElementById("btn-snapshot-kamera");
    const toggleAutoscan = document.getElementById("toggle-autoscan-kamera");
    const autoscanIndicator = document.getElementById("autoscan-indicator");

    let fileCobaAktif = null;
    let streamKamera = null;
    let facingMode = "environment";
    let sedangMemproses = false;
    let autoScanTimer = null;

    // --- Tab Switching ---
    function aktifkanTabUpload() {
        matikanKamera();
        panelUpload?.classList.remove("hidden");
        panelKamera?.classList.add("hidden");
        if (tabBtnUpload && tabBtnKamera) {
            tabBtnUpload.className = "flex-1 py-2.5 px-4 rounded-sketch font-bold text-xs sm:text-sm transition flex items-center justify-center gap-2 cursor-pointer bg-ink text-paper border-[2px] border-ink shadow-sm";
            tabBtnKamera.className = "flex-1 py-2.5 px-4 rounded-sketch font-bold text-xs sm:text-sm transition flex items-center justify-center gap-2 cursor-pointer text-ink hover:bg-secondary/30 border-[2px] border-transparent";
        }
    }

    function aktifkanTabKamera() {
        panelUpload?.classList.add("hidden");
        panelKamera?.classList.remove("hidden");
        if (tabBtnUpload && tabBtnKamera) {
            tabBtnKamera.className = "flex-1 py-2.5 px-4 rounded-sketch font-bold text-xs sm:text-sm transition flex items-center justify-center gap-2 cursor-pointer bg-ink text-paper border-[2px] border-ink shadow-sm";
            tabBtnUpload.className = "flex-1 py-2.5 px-4 rounded-sketch font-bold text-xs sm:text-sm transition flex items-center justify-center gap-2 cursor-pointer text-ink hover:bg-secondary/30 border-[2px] border-transparent";
        }
    }

    tabBtnUpload?.addEventListener("click", aktifkanTabUpload);
    tabBtnKamera?.addEventListener("click", aktifkanTabKamera);

    // --- Logika Upload Gambar ---
    if (cobaDropzone && cobaFileInput) {
        cobaDropzone.addEventListener("click", (e) => {
            if (e.target.closest("#coba-ai-reset")) return;
            cobaFileInput.value = "";
            cobaFileInput.click();
        });

        cobaDropzone.addEventListener("dragover", (e) => {
            e.preventDefault();
            cobaDropzone.classList.add("bg-secondary/20", "border-primary");
        });

        cobaDropzone.addEventListener("dragleave", () => {
            cobaDropzone.classList.remove("bg-secondary/20", "border-primary");
        });

        cobaDropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            cobaDropzone.classList.remove("bg-secondary/20", "border-primary");
            if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                handleFileCoba(e.dataTransfer.files[0]);
            }
        });

        cobaFileInput.addEventListener("change", (e) => {
            if (e.target.files && e.target.files[0]) {
                handleFileCoba(e.target.files[0]);
            }
        });
    }

    cobaResetBtn?.addEventListener("click", (e) => {
        e.stopPropagation();
        resetUploadCoba();
    });

    function resetUploadCoba() {
        fileCobaAktif = null;
        if (cobaFileInput) cobaFileInput.value = "";
        cobaPreviewWrap?.classList.add("hidden");
        cobaPlaceholder?.classList.remove("hidden");
        if (cobaBtnProses) {
            cobaBtnProses.disabled = true;
            cobaBtnProses.innerHTML = '<i class="fa-solid fa-microchip mr-2"></i><span>Analisis Citra dengan AI</span>';
        }
        cobaStatusBox?.classList.add("hidden");
    }

    function handleFileCoba(file) {
        if (!file.type.startsWith("image/")) {
            alert("Harap pilih berkas gambar yang valid (JPG / PNG / WEBP).");
            return;
        }
        fileCobaAktif = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            if (cobaPreview) cobaPreview.src = e.target.result;
            if (cobaFilename) cobaFilename.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
            cobaPreviewWrap?.classList.remove("hidden");
            cobaPlaceholder?.classList.add("hidden");
            if (cobaBtnProses) {
                cobaBtnProses.disabled = false;
                cobaBtnProses.innerHTML = '<i class="fa-solid fa-microchip mr-2"></i><span>Analisis Citra dengan AI</span>';
            }
            cobaStatusBox?.classList.add("hidden");
        };
        reader.readAsDataURL(file);
    }

    // Tombol Uji Gambar Sampel
    cobaSampleBtns.forEach(btn => {
        btn.addEventListener("click", async () => {
            const sampleUrl = btn.getAttribute("data-sample");
            if (!sampleUrl) return;

            const origText = btn.innerHTML;
            try {
                btn.disabled = true;
                btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-1"></i> Memuat...';

                const response = await fetch(sampleUrl);
                if (!response.ok) throw new Error("Sampel gagal dimuat");
                const blob = await response.blob();
                const namaSampel = sampleUrl.split("/").pop() || "sampel-jalan.jpg";
                const file = new File([blob], namaSampel, { type: blob.type || "image/jpeg" });
                handleFileCoba(file);
            } catch (err) {
                console.error("Gagal memuat sampel:", err);
                alert("Gagal memuat gambar sampel: " + err.message);
            } finally {
                btn.disabled = false;
                btn.innerHTML = origText;
            }
        });
    });

    // Kirim Prediksi AI dari Upload ke /api/predict
    cobaBtnProses?.addEventListener("click", async () => {
        if (!fileCobaAktif || sedangMemproses) return;

        cobaBtnProses.disabled = true;
        cobaBtnProses.innerHTML = '<i class="fa-solid fa-spinner fa-spin mr-2"></i><span>Menganalisis Citra AI...</span>';

        const fokusAspal = cobaFokusAspal ? cobaFokusAspal.checked : false;
        await kirimPrediksiAI(fileCobaAktif, fokusAspal, "upload");

        cobaBtnProses.disabled = false;
        cobaBtnProses.innerHTML = '<i class="fa-solid fa-microchip mr-2"></i><span>Analisis Citra Ulang</span>';
    });

    // --- Logika Kamera Real-Time ---
    btnBukaKamera?.addEventListener("click", () => nyalakanKamera());
    btnTutupKamera?.addEventListener("click", () => matikanKamera());
    btnGantiKamera?.addEventListener("click", () => {
        facingMode = (facingMode === "environment") ? "user" : "environment";
        nyalakanKamera();
    });
    btnSnapshotKamera?.addEventListener("click", () => {
        if (!sedangMemproses && streamKamera) {
            tangkapFrameKamera();
        }
    });

    toggleAutoscan?.addEventListener("change", () => {
        if (toggleAutoscan.checked) {
            autoscanIndicator?.classList.remove("hidden");
            mulaiAutoScanLoop();
        } else {
            autoscanIndicator?.classList.add("hidden");
            hentikanAutoScanLoop();
        }
    });

    async function nyalakanKamera() {
        matikanKamera();
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            alert("Browser Anda tidak mendukung akses kamera langsung (atau butuh koneksi HTTPS / localhost).");
            return;
        }

        try {
            const constraints = {
                video: {
                    facingMode: facingMode,
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                },
                audio: false
            };

            streamKamera = await navigator.mediaDevices.getUserMedia(constraints);
            if (camVideo) {
                camVideo.srcObject = streamKamera;
                await camVideo.play();
            }

            camPlaceholder?.classList.add("hidden");
            camOverlay?.classList.remove("hidden");
            camControls?.classList.remove("hidden");

            if (toggleAutoscan?.checked) {
                autoscanIndicator?.classList.remove("hidden");
                mulaiAutoScanLoop();
            }
        } catch (err) {
            console.error("Gagal membuka kamera:", err);
            alert("Tidak dapat mengakses kamera: " + err.message + "\nPastikan izin kamera diberikan pada browser.");
        }
    }

    function matikanKamera() {
        hentikanAutoScanLoop();
        if (streamKamera) {
            streamKamera.getTracks().forEach(track => track.stop());
            streamKamera = null;
        }
        if (camVideo) camVideo.srcObject = null;
        camPlaceholder?.classList.remove("hidden");
        camOverlay?.classList.add("hidden");
        camControls?.classList.add("hidden");
    }

    function mulaiAutoScanLoop() {
        hentikanAutoScanLoop();
        if (!streamKamera || !toggleAutoscan?.checked) return;

        autoScanTimer = setTimeout(async () => {
            if (streamKamera && toggleAutoscan?.checked) {
                if (!sedangMemproses) {
                    await tangkapFrameKamera();
                }
                mulaiAutoScanLoop();
            }
        }, 700);
    }

    function hentikanAutoScanLoop() {
        if (autoScanTimer) {
            clearTimeout(autoScanTimer);
            autoScanTimer = null;
        }
    }

    function tangkapFrameKamera() {
        return new Promise((resolve) => {
            if (!streamKamera || !camVideo || camVideo.videoWidth === 0 || !camCanvas) {
                resolve();
                return;
            }

            const vw = camVideo.videoWidth;
            const vh = camVideo.videoHeight;

            const cropW = Math.floor(vw * 0.75);
            const cropH = Math.floor(vh * 0.75);
            const cropX = Math.floor((vw - cropW) / 2);
            const cropY = Math.floor((vh - cropH) / 2);

            camCanvas.width = cropW;
            camCanvas.height = cropH;
            const ctx = camCanvas.getContext("2d");
            ctx.drawImage(camVideo, cropX, cropY, cropW, cropH, 0, 0, cropW, cropH);

            camCanvas.toBlob(async (blob) => {
                if (blob) {
                    await kirimPrediksiAI(blob, false, "kamera");
                }
                resolve();
            }, "image/jpeg", 0.85);
        });
    }

    // --- Komunikasi API /api/predict ---
    async function kirimPrediksiAI(fileAtauBlob, fokusAspal = false, sumber = "upload") {
        if (sedangMemproses) return;
        sedangMemproses = true;

        const formData = new FormData();
        const namaFile = fileAtauBlob.name || "frame_kamera.jpg";
        formData.append("file", fileAtauBlob, namaFile);
        formData.append("fokus_aspal", fokusAspal ? "true" : "false");
        formData.append("sumber", sumber);

        try {
            const res = await fetch("/api/predict", {
                method: "POST",
                body: formData
            });
            const data = await res.json();

            if (!res.ok || data.status === "error") {
                tampilkanErrorPrediksi(data.pesan || "Terjadi kesalahan saat menganalisis citra.", sumber);
            } else {
                tampilkanHasilPrediksi(data, sumber);
            }
        } catch (err) {
            tampilkanErrorPrediksi("Koneksi ke backend AI bermasalah: " + err.message, sumber);
        } finally {
            sedangMemproses = false;
        }
    }

    function tampilkanHasilPrediksi(data, sumber) {
        cobaStatusBox?.classList.remove("hidden");

        const status = data.status;
        const label = data.label || "Tidak Diketahui";
        const conf = parseFloat(data.confidence || 0).toFixed(1);
        const probRusak = parseFloat(data.prob_rusak || 0).toFixed(1);
        const probMulus = parseFloat(data.prob_mulus || 0).toFixed(1);
        const latency = data.waktu_inferensi_ms ?? "--";
        const catatan = data.catatan || "";

        if (cobaResultText) cobaResultText.textContent = label;
        if (cobaConfVal) cobaConfVal.textContent = `${conf}%`;
        if (cobaConfBar) cobaConfBar.style.width = `${status === "bukan_jalan" ? 0 : Math.min(100, Math.max(4, conf))}%`;
        if (cobaProbRusak) cobaProbRusak.textContent = `Rusak: ${probRusak}%`;
        if (cobaProbMulus) cobaProbMulus.textContent = `Mulus: ${probMulus}%`;
        if (cobaLatency) cobaLatency.textContent = `${latency} ms`;
        if (cobaCatatanEl) cobaCatatanEl.textContent = catatan;

        if (status === "rusak") {
            if (cobaBadgeEl) {
                cobaBadgeEl.textContent = "JALAN RUSAK";
                cobaBadgeEl.className = "badge-sketch bg-primary text-ink border-[2px] border-ink font-black";
            }
            if (cobaConfBar) cobaConfBar.className = "h-full bg-primary border-r-[2px] border-ink transition-all duration-300";

            if (sumber === "kamera" && camOverlay) {
                camOverlay.className = "absolute inset-6 sm:inset-10 pointer-events-none rounded-sketch border-[4px] border-primary shadow-[0_0_20px_rgba(217,119,36,0.55)] transition-all duration-300 flex flex-col justify-between p-3 z-20";
                if (camHudLabel) camHudLabel.textContent = `TERDETEKSI: JALAN RUSAK (${conf}%)`;
                if (camHudMeta) camHudMeta.textContent = `${latency} ms`;
                if (camHudHint) camHudHint.textContent = "Kerusakan permukaan jalan terdeteksi!";
            }
        } else if (status === "mulus") {
            if (cobaBadgeEl) {
                cobaBadgeEl.textContent = "JALAN BAIK";
                cobaBadgeEl.className = "badge-sketch bg-emerald-400 text-ink border-[2px] border-ink font-black";
            }
            if (cobaConfBar) cobaConfBar.className = "h-full bg-emerald-500 border-r-[2px] border-ink transition-all duration-300";

            if (sumber === "kamera" && camOverlay) {
                camOverlay.className = "absolute inset-6 sm:inset-10 pointer-events-none rounded-sketch border-[4px] border-emerald-400 shadow-[0_0_20px_rgba(52,211,153,0.45)] transition-all duration-300 flex flex-col justify-between p-3 z-20";
                if (camHudLabel) camHudLabel.textContent = `JALAN BAIK / MULUS (${conf}%)`;
                if (camHudMeta) camHudMeta.textContent = `${latency} ms`;
                if (camHudHint) camHudHint.textContent = "Permukaan aspal terpantau baik";
            }
        } else {
            if (cobaBadgeEl) {
                cobaBadgeEl.textContent = "BUKAN JALAN";
                cobaBadgeEl.className = "badge-sketch bg-paper text-shadow border-[2px] border-ink font-black";
            }
            if (cobaConfBar) cobaConfBar.className = "h-full bg-shadow border-r-[2px] border-ink transition-all duration-300";

            if (sumber === "kamera" && camOverlay) {
                camOverlay.className = "absolute inset-6 sm:inset-10 pointer-events-none rounded-sketch border-[3px] border-paper/70 transition-all duration-300 flex flex-col justify-between p-3 z-20";
                if (camHudLabel) camHudLabel.textContent = "Tidak Mendeteksi Jalan";
                if (camHudMeta) camHudMeta.textContent = `${latency} ms`;
                if (camHudHint) camHudHint.textContent = catatan || "Arahkan kamera ke permukaan aspal jalan";
            }
        }
    }

    function tampilkanErrorPrediksi(pesan, sumber) {
        cobaStatusBox?.classList.remove("hidden");
        if (cobaResultText) cobaResultText.textContent = "Gagal Menganalisis";
        if (cobaBadgeEl) {
            cobaBadgeEl.textContent = "ERROR";
            cobaBadgeEl.className = "badge-sketch bg-rose-200 text-rose-900 border-[2px] border-ink font-black";
        }
        if (cobaCatatanEl) cobaCatatanEl.textContent = pesan;
        if (sumber === "kamera" && camHudLabel) {
            camHudLabel.textContent = "Gangguan Koneksi AI";
        }
    }
});
