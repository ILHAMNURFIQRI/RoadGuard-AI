/**
 * RoadGuard - Landing Page Script
 * Animasi GSAP, ScrollTrigger, Smooth Scroll Lenis, Splash Intro, & Modul Coba AI
 * Mematuhi DESIGN.md dan Master Prompt (tanpa library baru, progressive enhancement, reduced motion support)
 */

document.addEventListener("DOMContentLoaded", () => {
    const isReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hasSeenSplash = sessionStorage.getItem("roadguard_splash_seen") === "1";

    // =========================================================================
    // 1. INISIALISASI LENIS SMOOTH SCROLL
    // =========================================================================
    let lenis = null;
    if (!isReducedMotion && typeof Lenis !== "undefined") {
        try {
            lenis = new Lenis({
                duration: 1.1,
                easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
                orientation: "vertical",
                gestureOrientation: "vertical",
                smoothWheel: true,
                smoothTouch: false,
                wheelMultiplier: 0.95
            });

            // Sinkronisasi dengan GSAP ScrollTrigger
            lenis.on("scroll", ScrollTrigger.update);
            gsap.ticker.add((time) => {
                lenis.raf(time * 1000);
            });
            gsap.ticker.lagSmoothing(0);
        } catch (e) {
            console.warn("Lenis init warning:", e);
        }
    }

    // Navigasi Anchor dengan Lenis / Native Fallback
    document.querySelectorAll('a[href^="#"]').forEach((anchor) => {
        anchor.addEventListener("click", (e) => {
            const targetId = anchor.getAttribute("href");
            if (!targetId || targetId === "#") return;
            const targetEl = document.querySelector(targetId);
            if (targetEl) {
                e.preventDefault();
                // Tutup menu mobile jika terbuka
                closeMobileMenu();
                if (lenis) {
                    lenis.scrollTo(targetEl, { offset: -68, duration: 1.2 });
                } else {
                    targetEl.scrollIntoView({ behavior: isReducedMotion ? "auto" : "smooth" });
                }
            }
        });
    });

    // =========================================================================
    // 2. SPLASH INTRO (PRELOADER <= 2.6 DETIK)
    // =========================================================================
    const splashScreen = document.getElementById("splash-screen");
    const skipBtn = document.getElementById("btn-skip-splash");

    function finishSplash() {
        if (!splashScreen) return;
        sessionStorage.setItem("roadguard_splash_seen", "1");
        splashScreen.classList.add("pointer-events-none");
        gsap.to(splashScreen, {
            opacity: 0,
            duration: 0.45,
            ease: "power2.out",
            onComplete: () => {
                splashScreen.style.display = "none";
                if (lenis) lenis.start();
                initHeroAnimations();
            }
        });
    }

    if (splashScreen) {
        if (isReducedMotion || hasSeenSplash) {
            splashScreen.style.display = "none";
            initHeroAnimations();
        } else {
            // Kunci scroll saat splash aktif
            if (lenis) lenis.stop();
            document.body.style.overflow = "hidden";

            skipBtn?.addEventListener("click", () => {
                document.body.style.overflow = "";
                finishSplash();
            });

            const splashTl = gsap.timeline({
                onComplete: () => {
                    document.body.style.overflow = "";
                    finishSplash();
                }
            });

            // 0.0s: Jalur sketsa logo digambar
            splashTl.set("#splash-logo-path", { strokeDasharray: 200, strokeDashoffset: 200 })
                .to("#splash-logo-path", { strokeDashoffset: 0, duration: 0.5, ease: "power1.inOut" }, 0.0);

            // 0.2 - 0.9s: Kata "Road" naik huruf per huruf
            splashTl.fromTo(".splash-letter-road",
                { y: 35, opacity: 0 },
                { y: 0, opacity: 1, stagger: 0.08, duration: 0.4, ease: "back.out(1.5)" },
                0.2
            );

            // 0.5 - 1.3s: Kerucut jatuh dan memantul di sebelah kata "Guard"
            splashTl.fromTo("#splash-cone",
                { y: -70, opacity: 0, rotate: -15 },
                { y: 0, opacity: 1, rotate: 0, duration: 0.7, ease: "bounce.out" },
                0.5
            );

            // 1.0 - 1.5s: Kata "Guard" muncul + 1 kali kilatan kamera lembut
            splashTl.fromTo("#splash-word-guard",
                { scale: 0.7, opacity: 0 },
                { scale: 1, opacity: 1, duration: 0.4, ease: "power2.out" },
                1.0
            );
            splashTl.fromTo("#splash-camera-flash",
                { opacity: 0 },
                { opacity: 0.45, duration: 0.15, yoyo: true, repeat: 1, ease: "power2.inOut" },
                1.15
            );

            // 1.7 - 2.0s: Tagline fade up
            splashTl.fromTo("#splash-tagline",
                { y: 15, opacity: 0 },
                { y: 0, opacity: 1, duration: 0.35, ease: "power2.out" },
                1.65
            );

            // 2.0 - 2.5s: Tirai marka jalan menyapu layar dari kiri ke kanan
            splashTl.to("#splash-curtain",
                { xPercent: 100, duration: 0.55, ease: "power3.inOut" },
                2.05
            );
        }
    } else {
        initHeroAnimations();
    }

    // =========================================================================
    // 3. NAVBAR STICKY (Hide on Scroll Down, Show on Scroll Up) & MOBILE MENU
    // =========================================================================
    const landingNav = document.getElementById("landing-nav");
    if (landingNav && !isReducedMotion) {
        let lastScroll = 0;
        window.addEventListener("scroll", () => {
            const currentScroll = window.scrollY;
            if (currentScroll > 120 && currentScroll > lastScroll) {
                // Scroll down
                landingNav.classList.add("-translate-y-full");
            } else {
                // Scroll up
                landingNav.classList.remove("-translate-y-full");
            }
            lastScroll = Math.max(0, currentScroll);
        }, { passive: true });
    }

    const mobileMenuBtn = document.getElementById("mobile-menu-btn");
    const mobileMenu = document.getElementById("mobile-menu");
    const mobileMenuClose = document.getElementById("mobile-menu-close");

    function openMobileMenu() {
        if (!mobileMenu) return;
        mobileMenu.classList.remove("hidden");
        mobileMenu.setAttribute("aria-hidden", "false");
        document.body.style.overflow = "hidden";
        if (lenis) lenis.stop();
        if (!isReducedMotion) {
            gsap.fromTo(mobileMenu.querySelector(".mobile-menu-panel"),
                { y: -30, opacity: 0 },
                { y: 0, opacity: 1, duration: 0.25, ease: "power2.out" }
            );
        }
    }

    function closeMobileMenu() {
        if (!mobileMenu || mobileMenu.classList.contains("hidden")) return;
        document.body.style.overflow = "";
        if (lenis) lenis.start();
        if (!isReducedMotion) {
            gsap.to(mobileMenu.querySelector(".mobile-menu-panel"), {
                y: -20,
                opacity: 0,
                duration: 0.2,
                ease: "power2.in",
                onComplete: () => {
                    mobileMenu.classList.add("hidden");
                    mobileMenu.setAttribute("aria-hidden", "true");
                }
            });
        } else {
            mobileMenu.classList.add("hidden");
            mobileMenu.setAttribute("aria-hidden", "true");
        }
    }

    mobileMenuBtn?.addEventListener("click", openMobileMenu);
    mobileMenuClose?.addEventListener("click", closeMobileMenu);
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") closeMobileMenu();
    });

    // =========================================================================
    // 4. ANIMASI HERO
    // =========================================================================
    function initHeroAnimations() {
        if (isReducedMotion) return;

        const heroTl = gsap.timeline({ defaults: { ease: "power2.out" } });

        // Headline dua baris bertahap
        heroTl.fromTo(".hero-line-1",
            { y: 30, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.55 },
            0.1
        );
        heroTl.fromTo(".hero-line-2",
            { y: 30, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.55 },
            0.25
        );

        // Sketsa garis bawah kata "tuntas" tergambar
        heroTl.fromTo("#hero-underline-path",
            { strokeDashoffset: 160 },
            { strokeDashoffset: 0, duration: 0.6, ease: "power1.inOut" },
            0.5
        );

        // Subjudul & CTA buttons
        heroTl.fromTo("#hero-subtitle",
            { y: 20, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.45 },
            0.6
        );
        heroTl.fromTo(".hero-cta-btn",
            { y: 15, opacity: 0 },
            { y: 0, opacity: 1, stagger: 0.12, duration: 0.4 },
            0.75
        );

        // Komposisi Ilustrasi Hero (Kanan)
        heroTl.fromTo("#hero-barrier",
            { x: 50, opacity: 0 },
            { x: 0, opacity: 1, duration: 0.6, ease: "back.out(1.2)" },
            0.4
        );
        heroTl.fromTo("#hero-cone",
            { y: -40, opacity: 0 },
            { y: 0, opacity: 1, duration: 0.65, ease: "bounce.out" },
            0.6
        );
        heroTl.fromTo("#hero-sign",
            { rotate: -12, transformOrigin: "bottom center", opacity: 0 },
            { rotate: 0, opacity: 1, duration: 0.5, ease: "elastic.out(1, 0.5)" },
            0.7
        );
        heroTl.fromTo("#hero-camera",
            { scale: 0.8, opacity: 0 },
            { scale: 1, opacity: 1, duration: 0.4 },
            0.8
        );

        // Parallax mouse halus di hero ilustrasi (Desktop saja)
        const heroWrapper = document.getElementById("hero-illustration-wrapper");
        if (heroWrapper && window.innerWidth >= 1024) {
            heroWrapper.addEventListener("mousemove", (e) => {
                const rect = heroWrapper.getBoundingClientRect();
                const x = (e.clientX - rect.left) / rect.width - 0.5;
                const y = (e.clientY - rect.top) / rect.height - 0.5;

                gsap.to("#hero-cone", { x: x * 15, y: y * 12, duration: 0.4 });
                gsap.to("#hero-sign", { x: -x * 12, y: -y * 10, duration: 0.4 });
                gsap.to("#hero-barrier", { x: x * 8, y: y * 6, duration: 0.4 });
            });
            heroWrapper.addEventListener("mouseleave", () => {
                gsap.to(["#hero-cone", "#hero-sign", "#hero-barrier"], { x: 0, y: 0, duration: 0.5 });
            });
        }
    }

    // =========================================================================
    // 5. MOTIF PERJALANAN JALAN (Desktop Left Edge Track)
    // =========================================================================
    if (!isReducedMotion && typeof ScrollTrigger !== "undefined") {
        ScrollTrigger.matchMedia({
            "(min-width: 1024px)": function () {
                const trackCone = document.getElementById("scroll-track-cone");
                const trackLine = document.getElementById("scroll-track-line");

                if (trackCone && trackLine) {
                    gsap.to(trackCone, {
                        top: "95%",
                        ease: "none",
                        scrollTrigger: {
                            trigger: "#landing-main-wrapper",
                            start: "top 20%",
                            end: "bottom 85%",
                            scrub: 1
                        }
                    });
                }
            }
        });
    }

    // =========================================================================
    // 6. SECTION MASALAH (#masalah)
    // =========================================================================
    if (!isReducedMotion && typeof ScrollTrigger !== "undefined") {
        // Garis retakan aspal scrub
        const crackPath = document.getElementById("masalah-crack-path");
        if (crackPath) {
            gsap.fromTo(crackPath,
                { strokeDashoffset: 500 },
                {
                    strokeDashoffset: 0,
                    ease: "none",
                    scrollTrigger: {
                        trigger: "#masalah",
                        start: "top 75%",
                        end: "center center",
                        scrub: 0.8
                    }
                }
            );
        }

        // Pothole & Barrier slide masuk
        gsap.fromTo("#masalah-barrier-visual",
            { x: 40, opacity: 0 },
            {
                x: 0,
                opacity: 1,
                duration: 0.6,
                ease: "power2.out",
                scrollTrigger: {
                    trigger: "#masalah",
                    start: "top 65%"
                }
            }
        );

        // 3 Kartu Poin Masalah (Stagger Reveal)
        gsap.fromTo(".masalah-card",
            { y: 30, opacity: 0 },
            {
                y: 0,
                opacity: 1,
                stagger: 0.15,
                duration: 0.5,
                ease: "power2.out",
                scrollTrigger: {
                    trigger: "#masalah-cards-container",
                    start: "top 80%"
                }
            }
        );
    }

    // =========================================================================
    // 7. SECTION CARA KERJA (#cara-kerja) - PINNED STORYTELLING DI DESKTOP
    // =========================================================================
    if (!isReducedMotion && typeof ScrollTrigger !== "undefined") {
        ScrollTrigger.matchMedia({
            "(min-width: 1024px)": function () {
                const steps = [
                    { id: "step-1", ill: "#ill-step-1" },
                    { id: "step-2", ill: "#ill-step-2" },
                    { id: "step-3", ill: "#ill-step-3" },
                    { id: "step-4", ill: "#ill-step-4" }
                ];

                const container = document.getElementById("cara-kerja-pinned-wrapper");
                if (!container) return;

                const stepTl = gsap.timeline({
                    scrollTrigger: {
                        trigger: container,
                        start: "top top",
                        end: "+=2400",
                        pin: true,
                        scrub: 0.6,
                        anticipatePin: 1
                    }
                });

                // Transisi 4 langkah
                // Step 1 aktif sejak awal
                stepTl.to("#cara-kerja-progress", { width: "25%", ease: "none" }, 0);

                // Step 1 -> 2
                stepTl.to("#text-step-1", { opacity: 0, y: -20, display: "none", duration: 0.3 }, 0.8)
                    .to("#ill-step-1", { opacity: 0, scale: 0.95, display: "none", duration: 0.3 }, 0.8)
                    .fromTo("#text-step-2", { opacity: 0, y: 20 }, { opacity: 1, y: 0, display: "block", duration: 0.3 }, 1.1)
                    .fromTo("#ill-step-2", { opacity: 0, scale: 0.95 }, { opacity: 1, scale: 1, display: "block", duration: 0.3 }, 1.1)
                    .to("#cara-kerja-progress", { width: "50%", ease: "none" }, 1.1);

                // Step 2 -> 3
                stepTl.to("#text-step-2", { opacity: 0, y: -20, display: "none", duration: 0.3 }, 2.0)
                    .to("#ill-step-2", { opacity: 0, scale: 0.95, display: "none", duration: 0.3 }, 2.0)
                    .fromTo("#text-step-3", { opacity: 0, y: 20 }, { opacity: 1, y: 0, display: "block", duration: 0.3 }, 2.3)
                    .fromTo("#ill-step-3", { opacity: 0, scale: 0.95 }, { opacity: 1, scale: 1, display: "block", duration: 0.3 }, 2.3)
                    .to("#cara-kerja-progress", { width: "75%", ease: "none" }, 2.3);

                // Step 3 -> 4
                stepTl.to("#text-step-3", { opacity: 0, y: -20, display: "none", duration: 0.3 }, 3.2)
                    .to("#ill-step-3", { opacity: 0, scale: 0.95, display: "none", duration: 0.3 }, 3.2)
                    .fromTo("#text-step-4", { opacity: 0, y: 20 }, { opacity: 1, y: 0, display: "block", duration: 0.3 }, 3.5)
                    .fromTo("#ill-step-4", { opacity: 0, scale: 1.05 }, { opacity: 1, scale: 1, display: "block", duration: 0.3 }, 3.5)
                    .to("#cara-kerja-progress", { width: "100%", ease: "none" }, 3.5);
            },
            "(max-width: 1023px)": function () {
                // Di mobile: reveal sederhana untuk 4 kartu vertikal
                gsap.fromTo(".cara-kerja-mobile-card",
                    { y: 30, opacity: 0 },
                    {
                        y: 0,
                        opacity: 1,
                        stagger: 0.2,
                        duration: 0.5,
                        ease: "power2.out",
                        scrollTrigger: {
                            trigger: "#cara-kerja-mobile-container",
                            start: "top 75%"
                        }
                    }
                );
            }
        });
    }

    // =========================================================================
    // 8. SECTION FITUR & PERAN (#fitur, #peran)
    // =========================================================================
    if (!isReducedMotion && typeof ScrollTrigger !== "undefined") {
        gsap.fromTo(".fitur-card",
            { y: 35, opacity: 0 },
            {
                y: 0,
                opacity: 1,
                stagger: 0.12,
                duration: 0.5,
                ease: "power2.out",
                scrollTrigger: {
                    trigger: "#fitur-container",
                    start: "top 75%"
                }
            }
        );

        gsap.fromTo(".peran-card",
            { y: 30, opacity: 0 },
            {
                y: 0,
                opacity: 1,
                stagger: 0.2,
                duration: 0.55,
                ease: "back.out(1.2)",
                scrollTrigger: {
                    trigger: "#peran-container",
                    start: "top 75%"
                }
            }
        );
    }

    // =========================================================================
    // 9. SECTION COBA AI (#coba-ai) - INTERAKTIF CLIENT & API PREDICT
    // =========================================================================
    const cobaDropzone = document.getElementById("coba-ai-dropzone");
    const cobaFileInput = document.getElementById("coba-ai-input");
    const cobaPreview = document.getElementById("coba-ai-preview");
    const cobaPlaceholder = document.getElementById("coba-ai-placeholder");
    const cobaBtnProses = document.getElementById("coba-ai-btn-proses");
    const cobaStatusBox = document.getElementById("coba-ai-status-box");
    const cobaResultText = document.getElementById("coba-ai-result-text");
    const cobaConfBar = document.getElementById("coba-ai-conf-bar");
    const cobaConfVal = document.getElementById("coba-ai-conf-val");
    const cobaSampleBtns = document.querySelectorAll(".coba-sample-btn");

    let fileCobaAktif = null;

    if (cobaDropzone && cobaFileInput) {
        cobaDropzone.addEventListener("click", () => cobaFileInput.click());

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

    function handleFileCoba(file) {
        if (!file.type.startsWith("image/")) {
            alert("Harap pilih berkas gambar (JPG / PNG).");
            return;
        }
        fileCobaAktif = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            cobaPreview.src = e.target.result;
            cobaPreview.classList.remove("hidden");
            cobaPlaceholder.classList.add("hidden");
            cobaBtnProses.disabled = false;
            cobaStatusBox.classList.add("hidden");
        };
        reader.readAsDataURL(file);
    }

    // Tombol Uji Gambar Sampel
    cobaSampleBtns.forEach(btn => {
        btn.addEventListener("click", async () => {
            const sampleUrl = btn.getAttribute("data-sample");
            if (!sampleUrl) return;

            try {
                btn.disabled = true;
                const origText = btn.innerHTML;
                btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';

                const response = await fetch(sampleUrl);
                const blob = await response.blob();
                const file = new File([blob], "sampel-jalan.jpg", { type: "image/jpeg" });
                handleFileCoba(file);

                btn.disabled = false;
                btn.innerHTML = origText;
            } catch (err) {
                console.error("Gagal memuat sampel:", err);
                btn.disabled = false;
            }
        });
    });

    // Kirim Prediksi AI ke /api/predict (atau /prediksi)
    cobaBtnProses?.addEventListener("click", async () => {
        if (!fileCobaAktif) return;

        cobaBtnProses.disabled = true;
        cobaBtnProses.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> <span>Menganalisis Citra AI...</span>';

        const formData = new FormData();
        formData.append("file", fileCobaAktif);
        formData.append("sumber", "landing_coba_ai");

        try {
            const res = await fetch("/api/predict", {
                method: "POST",
                body: formData
            });

            const data = await res.json();
            cobaBtnProses.disabled = false;
            cobaBtnProses.innerHTML = '<i class="fa-solid fa-microchip text-xs"></i> <span>Uji Citra AI Ulang</span>';

            if (res.ok && data.status === "success") {
                cobaStatusBox.classList.remove("hidden");
                const label = data.prediksi_label || "Tidak Diketahui";
                const conf = (parseFloat(data.confidence || 0) * 100).toFixed(1);

                cobaResultText.textContent = label;
                cobaConfVal.textContent = `${conf}%`;
                cobaConfBar.style.width = `${Math.min(100, Math.max(5, conf))}%`;

                // Badge styling sesuai kelas
                const isRusak = label.toLowerCase().includes("lubang") || label.toLowerCase().includes("retak") || label.toLowerCase().includes("rusak");
                const badgeEl = document.getElementById("coba-ai-badge");
                if (badgeEl) {
                    badgeEl.textContent = isRusak ? "JALAN RUSAK" : "JALAN BAIK";
                    badgeEl.className = isRusak
                        ? "badge-sketch bg-primary text-ink border-[2px] border-ink font-black"
                        : "badge-sketch bg-secondary text-ink border-[2px] border-ink font-black";
                }
            } else {
                alert(data.pesan || "Analisis AI gagal diproses.");
            }
        } catch (err) {
            cobaBtnProses.disabled = false;
            cobaBtnProses.innerHTML = '<i class="fa-solid fa-microchip text-xs"></i> <span>Uji Citra AI</span>';
            alert("Koneksi ke backend AI bermasalah: " + err.message);
        }
    });

    // =========================================================================
    // 10. SECTION CTA AKHIR (#cta) - ROAD SIGN TRANSITION METAPHOR
    // =========================================================================
    if (!isReducedMotion && typeof ScrollTrigger !== "undefined") {
        const ctaSign = document.getElementById("cta-road-sign");
        if (ctaSign) {
            ScrollTrigger.create({
                trigger: "#cta",
                start: "top 70%",
                onEnter: () => {
                    gsap.fromTo(ctaSign,
                        { scale: 0.9, rotate: -4 },
                        {
                            scale: 1,
                            rotate: 0,
                            duration: 0.6,
                            ease: "elastic.out(1.1, 0.4)",
                            onComplete: () => {
                                const signText = document.getElementById("cta-sign-text");
                                if (signText) {
                                    signText.textContent = "JALAN TERBUKA";
                                    signText.classList.remove("text-primary");
                                    signText.classList.add("text-ink");
                                }
                            }
                        }
                    );
                }
            });
        }
    }

    // =========================================================================
    // 11. EASTER EGG: Klik Kerucut Melompat
    // =========================================================================
    document.querySelectorAll('[data-icon="cone"], [data-cone-easteregg]').forEach(cone => {
        cone.style.cursor = "pointer";
        cone.addEventListener("click", () => {
            if (isReducedMotion) return;
            gsap.to(cone, {
                y: -22,
                duration: 0.28,
                yoyo: true,
                repeat: 1,
                ease: "power2.out"
            });
        });
    });
});
