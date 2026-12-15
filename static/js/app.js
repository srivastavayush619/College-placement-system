document.addEventListener("DOMContentLoaded", () => {
  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const toggleBtn = document.getElementById("sidebarToggleBtn");

  function closeSidebar() {
    if (sidebar) sidebar.classList.remove("show");
    if (backdrop) backdrop.classList.remove("show");
  }

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => {
      sidebar.classList.toggle("show");
      if (backdrop) backdrop.classList.toggle("show");
    });
  }

  if (backdrop) {
    backdrop.addEventListener("click", closeSidebar);
  }

  if (sidebar) {
    sidebar.querySelectorAll(".sidebar-link").forEach((link) => {
      link.addEventListener("click", () => {
        if (window.innerWidth < 992) closeSidebar();
      });
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") closeSidebar();
    });
  }

  // Dark / Light Theme Toggle
  const themeToggleBtn = document.getElementById("themeToggleBtn");
  const themeIcon = document.getElementById("themeToggleIcon");
  const themeLabel = document.getElementById("themeToggleLabel");

  function syncThemeUI(theme) {
    const isDark = theme === "dark";
    document.documentElement.setAttribute("data-bs-theme", theme);
    if (themeIcon) {
      themeIcon.className = isDark ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
    }
    if (themeLabel) {
      themeLabel.textContent = isDark ? "Light" : "Dark";
    }
    if (themeToggleBtn) {
      themeToggleBtn.setAttribute(
        "aria-label",
        isDark ? "Switch to Light Mode" : "Switch to Dark Mode"
      );
      themeToggleBtn.setAttribute(
        "title",
        isDark ? "Switch to Light Mode" : "Switch to Dark Mode"
      );
    }
  }

  const initialTheme =
    document.documentElement.getAttribute("data-bs-theme") ||
    localStorage.getItem("placementPortalTheme") ||
    "light";
  syncThemeUI(initialTheme);

  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-bs-theme") || "light";
      const next = current === "dark" ? "light" : "dark";
      localStorage.setItem("placementPortalTheme", next);
      syncThemeUI(next);
      window.dispatchEvent(new CustomEvent("themechange", { detail: { theme: next } }));
    });
  }

  // Staggered entrance animation for cards & alerts
  const animatedTargets = document.querySelectorAll(
    ".kpi-card, .card-modern, .auth-card, .alert"
  );
  animatedTargets.forEach((el, idx) => {
    el.classList.add("animate-enter");
    el.style.animationDelay = `${Math.min(idx * 55, 360)}ms`;
  });

  // Interactive button ripple effect
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn");
    if (!btn || btn.disabled) return;
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const ripple = document.createElement("span");
    ripple.className = "btn-ripple";
    ripple.style.width = ripple.style.height = `${size}px`;
    ripple.style.left = `${e.clientX - rect.left - size / 2}px`;
    ripple.style.top = `${e.clientY - rect.top - size / 2}px`;
    btn.appendChild(ripple);
    setTimeout(() => ripple.remove(), 560);
  });

  // Interactive mouse parallax for translucent glass shapes
  const glassShapes = document.querySelectorAll(".glass-shape[data-depth]");
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (glassShapes.length && !prefersReducedMotion) {
    let rafPending = false;
    let targetX = 0;
    let targetY = 0;

    window.addEventListener(
      "mousemove",
      (e) => {
        targetX = e.clientX / window.innerWidth - 0.5;
        targetY = e.clientY / window.innerHeight - 0.5;
        if (rafPending) return;
        rafPending = true;
        window.requestAnimationFrame(() => {
          glassShapes.forEach((shape) => {
            const depth = parseFloat(shape.getAttribute("data-depth") || "20");
            shape.style.setProperty("--px", `${(targetX * depth).toFixed(1)}px`);
            shape.style.setProperty("--py", `${(targetY * depth).toFixed(1)}px`);
          });
          rafPending = false;
        });
      },
      { passive: true }
    );
  }

  // Initialize Bootstrap 5 Toast notifications for Django messages
  const toastElements = document.querySelectorAll(".toast");
  toastElements.forEach((toastEl) => {
    if (window.bootstrap && window.bootstrap.Toast) {
      const toast = new window.bootstrap.Toast(toastEl, { delay: 5000 });
      toast.show();
    }
  });

  // Register PWA Service Worker & handle Install App prompt
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  }

  let deferredInstallPrompt = null;
  const installBtn = document.getElementById("installAppBtn");
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    if (installBtn) {
      installBtn.classList.remove("d-none");
    }
  });

  if (installBtn) {
    installBtn.addEventListener("click", async () => {
      if (!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      await deferredInstallPrompt.userChoice;
      deferredInstallPrompt = null;
      installBtn.classList.add("d-none");
    });
  }
});
