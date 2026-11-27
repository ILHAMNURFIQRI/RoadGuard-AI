// static/js/icons.js - RoadGuard SVG Icon Animators (DESIGN.md Section 6)
window.initRoadIcons = function () {
  if (typeof gsap === "undefined") return;

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) return;

  // Kerucut: jatuh lalu goyang
  gsap.utils.toArray('[data-icon="cone"]').forEach((svg) => {
    const body = svg.querySelector(".cone-body") || svg;
    gsap.timeline({ scrollTrigger: { trigger: svg, start: "top 90%", once: true } })
      .from(body, { y: -120, opacity: 0, duration: 0.8, ease: "bounce.out" })
      .to(body, { rotate: 2.5, transformOrigin: "50% 100%", duration: 2.5,
                  ease: "sine.inOut", yoyo: true, repeat: -1 }, "-=0.2");
  });

  // Rambu: goyang (sway)
  gsap.utils.toArray('[data-icon="sign"]').forEach((svg) => {
    gsap.to(svg, { rotate: 4, transformOrigin: "50% 0%", duration: 3,
                   ease: "sine.inOut", yoyo: true, repeat: -1 });
  });

  // Retakan: tergambar mengikuti scroll
  gsap.utils.toArray("[data-crack] path").forEach((p) => {
    if (!p.getTotalLength) return;
    const len = p.getTotalLength();
    gsap.set(p, { strokeDasharray: len, strokeDashoffset: len });
    gsap.to(p, { strokeDashoffset: 0, ease: "none",
      scrollTrigger: { trigger: p, start: "top 85%", end: "bottom 45%", scrub: 1 } });
  });
};
