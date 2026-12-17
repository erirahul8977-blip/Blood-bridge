const navToggle = document.querySelector(".nav-toggle");
const mainNav = document.querySelector(".main-nav");

if (navToggle && mainNav) {
  navToggle.addEventListener("click", () => {
    const expanded = navToggle.getAttribute("aria-expanded") === "true";
    navToggle.setAttribute("aria-expanded", String(!expanded));
    mainNav.classList.toggle("is-open", !expanded);
  });
}

(function initEntranceAndReveal() {
  const overlay = document.getElementById("entrance-overlay");
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const finishEntrance = (animateExit) => {
    document.body.classList.remove("is-entering");
    document.body.classList.add("is-entered");
    try {
      sessionStorage.setItem("bloodbridge_entered", "1");
    } catch {
      // Ignore storage errors in restricted contexts.
    }
    if (!overlay) return;
    if (animateExit) {
      overlay.classList.add("is-leaving");
      setTimeout(() => overlay.remove(), 600);
    } else {
      overlay.remove();
    }
  };

  if (reducedMotion || !overlay || !document.body.classList.contains("is-entering")) {
    finishEntrance(false);
  } else {
    setTimeout(() => finishEntrance(true), 1350);
  }

  const targets = document.querySelectorAll(".feature-card, .step, .cta-band, .trust-strip, .panel");
  targets.forEach((el, idx) => {
    el.classList.add("reveal-item");
    el.style.transitionDelay = `${(idx % 3) * 80}ms`;
  });

  if (!("IntersectionObserver" in window)) {
    targets.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.14 }
  );

  targets.forEach((el) => observer.observe(el));
})();
