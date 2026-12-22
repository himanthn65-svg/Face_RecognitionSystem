/* ============================================================
   attendance-warning.js : shows a red banner when this month's
   attendance is below 80%. Shared by staff, HOD and student pages.
   Depends on: api.js (apiRequest, getRole, escapeHtml)
   ============================================================ */
(function () {
  const LIMIT = 75;
  const role = getRole();
  if (!["staff", "hod", "student"].includes(role)) return;

  const topbar = document.querySelector(".topbar");
  if (!topbar) return;

  const banner = document.createElement("div");
  banner.id = "low-attendance-banner";
  banner.setAttribute("role", "alert");
  banner.style.cssText =
    "display:none;margin:0 0 var(--space-4, 16px);padding:14px 18px;" +
    "border:1px solid var(--danger, #E5484D);background:rgba(229,72,77,0.12);" +
    "color:var(--danger, #E5484D);font-size:0.9rem;";
  topbar.insertAdjacentElement("afterend", banner);

  async function check() {
    try {
      const s = await apiRequest(`/${role}/attendance-summary`);
      const pct = Number(s.attendance_percentage || 0);
      const missed = Number(s.days_absent ?? s.leave_days ?? 0);

      // only warn once at least one working day has really been missed
      if (pct < LIMIT && missed > 0) {
        banner.textContent =
          `Low attendance warning: your attendance this month is ${pct.toFixed(1)}%, ` +
          `below the required ${LIMIT}%. You have missed ${missed} working day(s).`;
        banner.style.display = "block";
      } else {
        banner.style.display = "none";
      }
    } catch (e) {
      banner.style.display = "none";
    }
  }

  check();
  // re-check whenever the person moves between sections (e.g. after marking attendance)
  document.addEventListener("click", (e) => {
    if (e.target.closest(".sidebar-link[data-section]")) setTimeout(check, 400);
  });
})();/* ============================================================
   attendance-warning.js : shows a red banner when this month's
   attendance is below 80%. Shared by staff, HOD and student pages.
   Depends on: api.js (apiRequest, getRole, escapeHtml)
   ============================================================ */
(function () {
  const LIMIT = 80;
  const role = getRole();
  if (!["staff", "hod", "student"].includes(role)) return;

  const topbar = document.querySelector(".topbar");
  if (!topbar) return;

  const banner = document.createElement("div");
  banner.id = "low-attendance-banner";
  banner.setAttribute("role", "alert");
  banner.style.cssText =
    "display:none;margin:0 0 var(--space-4, 16px);padding:14px 18px;" +
    "border:1px solid var(--danger, #E5484D);background:rgba(229,72,77,0.12);" +
    "color:var(--danger, #E5484D);font-size:0.9rem;";
  topbar.insertAdjacentElement("afterend", banner);

  async function check() {
    try {
      const s = await apiRequest(`/${role}/attendance-summary`);
      const pct = Number(s.attendance_percentage || 0);
      const missed = Number(s.days_absent ?? s.leave_days ?? 0);

      // only warn once at least one working day has really been missed
      if (pct < LIMIT && missed > 0) {
        banner.textContent =
          `Low attendance warning: your attendance this month is ${pct.toFixed(1)}%, ` +
          `below the required ${LIMIT}%. You have missed ${missed} working day(s).`;
        banner.style.display = "block";
      } else {
        banner.style.display = "none";
      }
    } catch (e) {
      banner.style.display = "none";
    }
  }

  check();
  // re-check whenever the person moves between sections (e.g. after marking attendance)
  document.addEventListener("click", (e) => {
    if (e.target.closest(".sidebar-link[data-section]")) setTimeout(check, 400);
  });
})();