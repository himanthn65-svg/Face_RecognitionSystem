function initDashboardNav() {
  const links = document.querySelectorAll(".sidebar-link[data-section]");
  const sections = document.querySelectorAll(".dashboard-section");
  const title = document.getElementById("section-title");
  const menuToggle = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebar-overlay");

  links.forEach((link) => {
    link.addEventListener("click", () => {
      const target = link.getAttribute("data-section");

      links.forEach((l) => l.classList.remove("active"));
      link.classList.add("active");

      sections.forEach((s) => s.classList.remove("active"));
      const targetSection = document.getElementById(`section-${target}`);
      if (targetSection) targetSection.classList.add("active");

      if (title) title.textContent = link.textContent.trim();

      if (sidebar) sidebar.classList.remove("open");
      if (overlay) overlay.classList.remove("open");

      if (typeof onSectionChange === "function") {
        onSectionChange(target);
      }
    });
  });

  if (menuToggle && sidebar && overlay) {
    menuToggle.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    overlay.addEventListener("click", () => {
      sidebar.classList.remove("open");
      overlay.classList.remove("open");
    });
  }
}