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

  // Initialize Bootstrap 5 Toast notifications for Django messages
  const toastElements = document.querySelectorAll(".toast");
  toastElements.forEach((toastEl) => {
    if (window.bootstrap && window.bootstrap.Toast) {
      const toast = new window.bootstrap.Toast(toastEl, { delay: 5000 });
      toast.show();
    }
  });
});
