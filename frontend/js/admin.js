/* ============================================================
   admin.js : Admin dashboard logic (matched to the real backend)
   Depends on: api.js (apiRequest, escapeHtml, formatCurrency,
               photoSrc, makeEnumSelect, getToken)
               auth.js (requireAuth, logout)
   ============================================================ */

requireAuth("admin");

const EP = {
  me: "/admin/me",
  photo: "/profile/photo",
  analytics: "/admin/analytics/overview",
  hodList: "/admin/hods",
  hod: "/admin/hod",
  staff: "/admin/staff",
  students: "/admin/students",
  audit: "/admin/audit-logs",
  overviewPdf: "/admin/reports/overview-pdf",
};

/* ---------- Helpers ---------- */
const $ = (id) => document.getElementById(id);

function rowId(item) {
  return item.hod_id || item.staff_id || item.student_id || item.audit_id || item.id;
}

function asList(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.items)) return data.items;
  if (data && Array.isArray(data.data)) return data.data;
  return [];
}

function emptyRow(cols, text) {
  return `<tr><td colspan="${cols}" class="empty-state">${text}</td></tr>`;
}

function cell(v) {
  return escapeHtml(v === null || v === undefined || v === "" ? "-" : v);
}

/* ============================================================
   SIDEBAR / SECTION NAVIGATION
   ============================================================ */
const SECTION_TITLES = {
  overview: "Overview",
  profile: "Profile",
  hods: "HODs",
  staff: "Staff",
  students: "Students",
  audit: "Audit Logs",
  holidays: "Holidays",
  salary: "Salary",
};

function showSection(name) {
  document.querySelectorAll(".dashboard-section").forEach((s) => s.classList.remove("active"));
  document.querySelectorAll(".sidebar-link[data-section]").forEach((b) => {
    b.classList.toggle("active", b.dataset.section === name);
  });
  $("section-" + name).classList.add("active");
  $("topbar-title").textContent = SECTION_TITLES[name];
  closeSidebar();

  if (name === "overview") loadOverview();
  if (name === "overview") loadCharts();
  if (name === "overview") loadLowAttendance();
  if (name === "profile") loadProfile();
  if (name === "hods") loadHods();
  if (name === "staff") loadStaff();
  if (name === "students") loadStudents();
  if (name === "audit") loadAudit();
  if (name === "holidays") loadHolidays();
  if (name === "salary") loadSalary();
}

function openSidebar() {
  $("sidebar").classList.add("open");
  $("sidebar-overlay").classList.add("open");
}
function closeSidebar() {
  $("sidebar").classList.remove("open");
  $("sidebar-overlay").classList.remove("open");
}

document.querySelectorAll(".sidebar-link[data-section]").forEach((btn) => {
  btn.addEventListener("click", () => showSection(btn.dataset.section));
});
$("menu-toggle").addEventListener("click", openSidebar);
$("sidebar-overlay").addEventListener("click", closeSidebar);

/* ============================================================
   OVERVIEW
   ============================================================ */
async function loadOverview() {
  try {
    const [hods, staff, students, stats] = await Promise.all([
      apiRequest(EP.hodList),
      apiRequest(EP.staff),
      apiRequest(EP.students),
      apiRequest(EP.analytics).catch(() => null),
    ]);
    const hodList = asList(hods);
    const staffList = asList(staff);
    const studentList = asList(students);

    $("stat-hods").textContent = hodList.length;
    $("stat-staff").textContent = staffList.length;
    $("stat-students").textContent = studentList.length;
    $("stat-today").textContent =
      stats && stats.present_today !== undefined ? stats.present_today : "-";

    $("overview-hods-tbody").innerHTML = hodList.length
      ? hodList.map((h) => `<tr>
          <td>${cell(h.username)}</td>
          <td>${cell(h.email)}</td>
          <td>${cell(h.department)}</td></tr>`).join("")
      : emptyRow(3, "No HODs yet.");

    $("overview-staff-tbody").innerHTML = staffList.length
      ? staffList.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${cell(s.email)}</td>
          <td>${cell(s.department)}</td>
          <td>${cell(s.designation)}</td></tr>`).join("")
      : emptyRow(4, "No staff yet.");

    $("overview-students-tbody").innerHTML = studentList.length
      ? studentList.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${cell(s.email)}</td>
          <td>${cell(s.department)}</td></tr>`).join("")
      : emptyRow(3, "No students yet.");
  } catch (err) {
    console.error(err);
  }
}

$("export-pdf-btn").addEventListener("click", async () => {
  const btn = $("export-pdf-btn");
  btn.disabled = true;
  btn.textContent = "Preparing...";
  try {
    const res = await fetch(`${API_BASE_URL}${EP.overviewPdf}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "admin_overview.pdf";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Export Overview PDF";
  }
});

/* ============================================================
   PROFILE
   ============================================================ */
function renderPhoto(path) {
  const img = $("profile-photo");
  const initial = $("profile-initial");
  if (path) {
    img.src = photoSrc(path) + "?t=" + Date.now();
    img.style.display = "block";
    initial.style.display = "none";
    $("change-photo-btn").textContent = "Change Photo";
  } else {
    img.removeAttribute("src");
    img.style.display = "none";
    initial.style.display = "block";
    $("change-photo-btn").textContent = "Add Photo";
  }
}

async function loadProfile() {
  try {
    const me = await apiRequest(EP.me);
    $("profile-username").value = me.username || "";
    $("profile-email").value = me.email || "";
    $("profile-bio").value = me.bio || "";
    $("profile-initial").textContent = (me.username || "A").charAt(0).toUpperCase();
    renderPhoto(me.profile_photo_path);
  } catch (err) {
    $("profile-message").textContent = err.message;
  }
}

$("profile-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = $("profile-message");
  msg.style.color = "";
  msg.textContent = "";
  try {
    await apiRequest(EP.me, {
      method: "PUT",
      body: {
        username: $("profile-username").value.trim(),
        bio: $("profile-bio").value.trim(),
      },
    });
    msg.style.color = "var(--success)";
    msg.textContent = "Profile saved.";
  } catch (err) {
    msg.textContent = err.message;
  }
});

$("change-photo-btn").addEventListener("click", () => $("photo-input").click());

$("photo-input").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const msg = $("profile-message");
  msg.style.color = "";
  msg.textContent = "";
  const fd = new FormData();
  fd.append("file", file);
  try {
    const res = await apiRequest(EP.photo, { method: "POST", body: fd, isFormData: true });
    renderPhoto(res.profile_photo_path);
    msg.style.color = "var(--success)";
    msg.textContent = "Photo updated.";
  } catch (err) {
    msg.textContent = err.message;
  }
  e.target.value = "";
});

$("remove-photo-btn").addEventListener("click", async () => {
  const msg = $("profile-message");
  msg.style.color = "";
  msg.textContent = "";
  try {
    await apiRequest(EP.photo, { method: "DELETE" });
    renderPhoto("");
  } catch (err) {
    msg.textContent = err.message;
  }
});

/* ============================================================
   LIST TABLES: HODs / STAFF / STUDENTS
   ============================================================ */
function deleteBtn(kind, id, name) {
  return `<button class="btn-secondary" data-delete="${kind}" data-id="${escapeHtml(id)}" data-name="${escapeHtml(name)}">Delete</button>`;
}

async function loadHods() {
  const tbody = $("hods-tbody");
  try {
    const list = asList(await apiRequest(EP.hodList));
    tbody.innerHTML = list.length
      ? list.map((h) => `<tr>
          <td>${cell(h.username)}</td>
          <td>${cell(h.email)}</td>
          <td>${cell(h.department)}</td>
          <td>${formatCurrency(h.base_salary)}</td>
          <td>${deleteBtn("hod", rowId(h), h.username)}</td></tr>`).join("")
      : emptyRow(5, "No HODs yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(5, escapeHtml(err.message));
  }
}

async function loadStaff() {
  const tbody = $("staff-tbody");
  try {
    const list = asList(await apiRequest(EP.staff));
    tbody.innerHTML = list.length
      ? list.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${cell(s.email)}</td>
          <td>${cell(s.department)}</td>
          <td>${cell(s.designation)}</td>
          <td>${formatCurrency(s.base_salary)}</td>
          <td>${deleteBtn("staff", rowId(s), s.username)}</td></tr>`).join("")
      : emptyRow(6, "No staff yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(6, escapeHtml(err.message));
  }
}

async function loadStudents() {
  const tbody = $("students-tbody");
  try {
    const list = asList(await apiRequest(EP.students));
    tbody.innerHTML = list.length
      ? list.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${cell(s.email)}</td>
          <td>${cell(s.department)}</td>
          <td>${deleteBtn("students", rowId(s), s.username)}</td></tr>`).join("")
      : emptyRow(4, "No students yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(4, escapeHtml(err.message));
  }
}

/* ============================================================
   ADD USER (2 steps: details -> face photos)
   ============================================================ */
const ADD_CONFIG = {
  hod:      { title: "Add HOD",     path: EP.hod,      department: true, designation: false, salary: true,  reload: loadHods },
  staff:    { title: "Add Staff",   path: EP.staff,    department: true, designation: true,  salary: true,  reload: loadStaff },
  students: { title: "Add Student", path: EP.students, department: true, designation: false, salary: false, reload: loadStudents },
};

let addKind = null;
let createdUserId = null;

function openAddModal(kind) {
  addKind = kind;
  createdUserId = null;
  const cfg = ADD_CONFIG[kind];

  $("add-modal-title").textContent = cfg.title;
  $("group-department").style.display = cfg.department ? "" : "none";
  $("group-designation").style.display = cfg.designation ? "" : "none";
  $("group-salary").style.display = cfg.salary ? "" : "none";

  $("add-form").reset();
  ["admin-face-front", "admin-face-left", "admin-face-right"].forEach((id) => ($(id).value = ""));
  $("add-error").textContent = "";
  $("face-error").textContent = "";
  $("add-step-details").style.display = "";
  $("add-step-face").style.display = "none";
  $("add-modal").classList.add("open");
}

function closeAddModal() {
  $("add-modal").classList.remove("open");
  if (addKind) ADD_CONFIG[addKind].reload();
  addKind = null;
  createdUserId = null;
}

$("add-hod-btn").addEventListener("click", () => openAddModal("hod"));
$("add-staff-btn").addEventListener("click", () => openAddModal("staff"));
$("add-student-btn").addEventListener("click", () => openAddModal("students"));
$("add-cancel-btn").addEventListener("click", closeAddModal);

$("add-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const cfg = ADD_CONFIG[addKind];
  const errEl = $("add-error");
  errEl.textContent = "";

  const password = $("add-password").value;
  const body = {
    username: $("add-username").value.trim(),
    email: $("add-email").value.trim(),
    password,
    confirm_password: password,
  };
  if (!body.username || !body.email || !password) {
    errEl.textContent = "Username, email and password are required.";
    return;
  }
  if (password.length < 7) {
    errEl.textContent = "Password must be at least 7 characters.";
    return;
  }
  if (cfg.department) {
    body.department = $("add-department").value.trim();
    if (!body.department) { errEl.textContent = "Please select a department."; return; }
  }
  if (cfg.designation) {
    body.designation = $("add-designation").value.trim();
    if (!body.designation) { errEl.textContent = "Please select a designation."; return; }
  }
  if (cfg.salary) {
    const salary = parseFloat($("add-salary").value);
    if (isNaN(salary) || salary < 1000 || salary > 100000) {
      errEl.textContent = "Base salary must be between 1,000 and 1,00,000.";
      return;
    }
    body.base_salary = salary;
  }

  const btn = $("add-submit-btn");
  btn.disabled = true;
  btn.textContent = "Creating...";
  try {
    const res = await apiRequest(cfg.path, { method: "POST", body });
    createdUserId = res.user_id;
    if (!createdUserId) throw new Error("Account created, but no user id was returned.");
    $("add-step-details").style.display = "none";
    $("add-step-face").style.display = "";
  } catch (err) {
    errEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Next: Face Photos";
  }
});

$("face-skip-btn").addEventListener("click", closeAddModal);

$("face-submit-btn").addEventListener("click", async () => {
  const errEl = $("face-error");
  errEl.textContent = "";

  const front = $("admin-face-front").files[0];
  const left = $("admin-face-left").files[0];
  const right = $("admin-face-right").files[0];
  if (!front || !left || !right) {
    errEl.textContent = "Please select all 3 photos.";
    return;
  }

  const fd = new FormData();
  fd.append("front", front);
  fd.append("left", left);
  fd.append("right", right);

  const btn = $("face-submit-btn");
  btn.disabled = true;
  btn.textContent = "Uploading...";
  try {
    await apiRequest(`/auth/register/face?user_id=${encodeURIComponent(createdUserId)}`, {
      method: "POST",
      body: fd,
      isFormData: true,
      auth: false,
    });
    closeAddModal();
  } catch (err) {
    errEl.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = "Upload & Finish";
  }
});

/* ============================================================
   DELETE (HOD / Staff / Student / single audit log / all logs)
   ============================================================ */
let pendingDelete = null; // { kind, id }

document.addEventListener("click", (e) => {
  const btn = e.target.closest("[data-delete]");
  if (!btn) return;
  const kind = btn.dataset.delete;
  const id = btn.dataset.id;
  const name = btn.dataset.name;
  pendingDelete = { kind, id };
  $("delete-error").textContent = "";
  $("delete-message").textContent =
    kind === "audit"
      ? "Delete this audit log entry?"
      : `Delete "${name}"? Their attendance${kind === "staff" ? " and salary" : ""} records will also be removed. This cannot be undone.`;
  $("delete-modal").classList.add("open");
});

$("delete-cancel-btn").addEventListener("click", () => {
  pendingDelete = null;
  $("delete-modal").classList.remove("open");
});

$("delete-confirm-btn").addEventListener("click", async () => {
  if (!pendingDelete) return;
  const { kind, id } = pendingDelete;
  const pathMap = { hod: EP.hod, staff: EP.staff, students: EP.students, audit: EP.audit };
  const reloadMap = { hod: loadHods, staff: loadStaff, students: loadStudents, audit: loadAudit };

  const btn = $("delete-confirm-btn");
  btn.disabled = true;
  try {
    if (kind === "audit-all") {
      // Backend has no "delete all" route, so delete each entry in turn
      const logs = asList(await apiRequest(EP.audit));
      for (const l of logs) {
        await apiRequest(`${EP.audit}/${encodeURIComponent(l.audit_id)}`, { method: "DELETE" });
      }
      await loadAudit();
    } else {
      await apiRequest(`${pathMap[kind]}/${encodeURIComponent(id)}`, { method: "DELETE" });
      await reloadMap[kind]();
    }
    pendingDelete = null;
    $("delete-modal").classList.remove("open");
  } catch (err) {
    $("delete-error").textContent = err.message;
  } finally {
    btn.disabled = false;
  }
});

/* ============================================================
   AUDIT LOGS
   ============================================================ */
async function loadAudit() {
  const tbody = $("audit-tbody");
  try {
    const list = asList(await apiRequest(EP.audit));
    tbody.innerHTML = list.length
      ? list.map((l) => {
          const time = l.created_at ? new Date(l.created_at).toLocaleString() : "-";
          const details = [l.target_table, l.reason].filter(Boolean).join(": ");
          return `<tr>
            <td>${escapeHtml(time)}</td>
            <td>${cell(l.action)}</td>
            <td>${cell(details)}</td>
            <td>${deleteBtn("audit", rowId(l), "")}</td></tr>`;
        }).join("")
      : emptyRow(4, "No audit logs.");
  } catch (err) {
    tbody.innerHTML = emptyRow(4, escapeHtml(err.message));
  }
}

$("clear-audit-btn").addEventListener("click", () => {
  pendingDelete = { kind: "audit-all", id: null };
  $("delete-error").textContent = "";
  $("delete-message").textContent = "Delete ALL audit logs? This cannot be undone.";
  $("delete-modal").classList.add("open");
});

/* ============================================================
   INIT
   ============================================================ */
/* ============================================================
   HOLIDAYS
   ============================================================ */
const holMap = {};
let holEditId = null;
let holPendingConfirm = null;

function fmtDate(d) {
  if (!d) return "-";
  const [y, m, day] = String(d).split("-");
  return `${day}-${m}-${y}`;
}

function holDays(h) {
  return Math.round((new Date(h.end_date) - new Date(h.start_date)) / 86400000) + 1;
}

function holRange(h) {
  if (!h) return "-";
  return h.start_date === h.end_date
    ? fmtDate(h.start_date)
    : `${fmtDate(h.start_date)} to ${fmtDate(h.end_date)}`;
}

function holConfirm(title, message, fn) {
  $("hol-confirm-title").textContent = title;
  $("hol-confirm-message").textContent = message;
  holPendingConfirm = fn;
  $("hol-confirm-modal").classList.add("open");
}

$("hol-confirm-cancel").addEventListener("click", () => {
  holPendingConfirm = null;
  $("hol-confirm-modal").classList.remove("open");
});

$("hol-confirm-ok").addEventListener("click", async () => {
  const fn = holPendingConfirm;
  holPendingConfirm = null;
  $("hol-confirm-modal").classList.remove("open");
  if (fn) await fn();
});

function showHolTab(tab) {
  const audit = tab === "audit";
  $("hol-view-list").style.display = audit ? "none" : "";
  $("hol-view-audit").style.display = audit ? "" : "none";
  $("hol-tab-list").style.borderColor = audit ? "" : "var(--accent)";
  $("hol-tab-audit").style.borderColor = audit ? "var(--accent)" : "";
  $("holiday-year").style.display = audit ? "none" : "";
  if (audit) loadHolAudit();
}

$("hol-tab-list").addEventListener("click", () => showHolTab("list"));
$("hol-tab-audit").addEventListener("click", () => showHolTab("audit"));
$("holiday-year").value = new Date().getFullYear();
$("holiday-year").addEventListener("change", loadHolidays);

async function loadHolidays() {
  showHolTab("list");
  const tbody = $("holidays-tbody");
  const year = $("holiday-year").value;
  try {
    const list = asList(await apiRequest("/holidays" + (year ? `?year=${encodeURIComponent(year)}` : "")));
    list.forEach((h) => (holMap[h.holiday_id] = h));
    tbody.innerHTML = list.length
      ? list.map((h) => `<tr>
          <td>${cell(h.name)}</td>
          <td><span class="badge badge-pending">${escapeHtml(h.holiday_type)}</span></td>
          <td>${escapeHtml(fmtDate(h.start_date))}</td>
          <td>${escapeHtml(fmtDate(h.end_date))}</td>
          <td>${holDays(h)}</td>
          <td>${cell(h.notes)}</td>
          <td>
            <button class="btn-secondary" data-hol-edit="${escapeHtml(h.holiday_id)}">Edit</button>
            <button class="btn-secondary" data-hol-del="${escapeHtml(h.holiday_id)}">Delete</button>
          </td></tr>`).join("")
      : emptyRow(7, "No holidays added for this period.");
  } catch (err) {
    tbody.innerHTML = emptyRow(7, escapeHtml(err.message));
  }
}

async function loadHolAudit() {
  const tbody = $("hol-audit-tbody");
  try {
    const list = asList(await apiRequest("/holidays/audit/history"));
    const labels = { holiday_added: "Added", holiday_edited: "Edited", holiday_deleted: "Deleted" };
    tbody.innerHTML = list.length
      ? list.map((l) => {
          let details = "-";
          if (l.action === "holiday_added" && l.new_value) {
            details = `${l.new_value.holiday_type}: ${holRange(l.new_value)}`;
          } else if (l.action === "holiday_edited" && l.old_value && l.new_value) {
            details = `${holRange(l.old_value)} (${l.old_value.holiday_type}) → ${holRange(l.new_value)} (${l.new_value.holiday_type})`;
          } else if (l.action === "holiday_deleted" && l.old_value) {
            details = `${l.old_value.holiday_type}: ${holRange(l.old_value)}`;
          }
          return `<tr>
            <td>${escapeHtml(l.created_at ? new Date(l.created_at).toLocaleString() : "-")}</td>
            <td>${escapeHtml(labels[l.action] || l.action)}</td>
            <td>${cell(l.performed_by)}</td>
            <td>${cell(l.holiday_name)}</td>
            <td>${escapeHtml(details)}</td></tr>`;
        }).join("")
      : emptyRow(5, "No holiday activity yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(5, escapeHtml(err.message));
  }
}

function openHolModal(h) {
  holEditId = h ? h.holiday_id : null;
  $("hol-modal-title").textContent = h ? "Edit Holiday" : "Add Holiday";
  $("hol-name").value = h ? h.name : "";
  $("hol-type").value = h ? h.holiday_type : "Festival";
  $("hol-start").value = h ? h.start_date : "";
  $("hol-end").value = h ? h.end_date : "";
  $("hol-notes").value = h && h.notes ? h.notes : "";
  $("hol-error").textContent = "";
  $("hol-modal").classList.add("open");
}

function closeHolModal() {
  $("hol-modal").classList.remove("open");
  holEditId = null;
}

$("add-holiday-btn").addEventListener("click", () => openHolModal(null));
$("hol-cancel-btn").addEventListener("click", closeHolModal);

async function saveHoliday(confirmed) {
  const errEl = $("hol-error");
  errEl.textContent = "";
  const start = $("hol-start").value;
  const end = $("hol-end").value || start;
  const name = $("hol-name").value.trim();
  if (!name) { errEl.textContent = "Holiday name is required."; return; }
  if (!start) { errEl.textContent = "Please choose a start date."; return; }
  if (end < start) { errEl.textContent = "End date cannot be before start date."; return; }

  const body = {
    name,
    holiday_type: $("hol-type").value,
    start_date: start,
    end_date: end,
    notes: $("hol-notes").value.trim() || null,
    confirm_finalized: !!confirmed,
  };

  const btn = $("hol-save-btn");
  btn.disabled = true;
  try {
    await apiRequest(holEditId ? `/holidays/${holEditId}` : "/holidays", {
      method: holEditId ? "PUT" : "POST",
      body,
    });
    closeHolModal();
    loadHolidays();
  } catch (err) {
    if (err.message.startsWith("FINALIZED_MONTH")) {
      holConfirm(
        "Finalized salary month",
        err.message.replace(/^FINALIZED_MONTH:\s*/, ""),
        () => saveHoliday(true)
      );
    } else {
      errEl.textContent = err.message;
    }
  } finally {
    btn.disabled = false;
  }
}

$("hol-form").addEventListener("submit", (e) => {
  e.preventDefault();
  saveHoliday(false);
});

async function deleteHoliday(id, confirmed) {
  try {
    await apiRequest(`/holidays/${encodeURIComponent(id)}?confirm_finalized=${confirmed ? "true" : "false"}`, { method: "DELETE" });
    loadHolidays();
  } catch (err) {
    if (err.message.startsWith("FINALIZED_MONTH")) {
      holConfirm(
        "Finalized salary month",
        err.message.replace(/^FINALIZED_MONTH:\s*/, ""),
        () => deleteHoliday(id, true)
      );
    } else {
      alert(err.message);
    }
  }
}

document.addEventListener("click", (e) => {
  const editBtn = e.target.closest("[data-hol-edit]");
  if (editBtn) {
    const h = holMap[editBtn.dataset.holEdit];
    if (h) openHolModal(h);
    return;
  }
  const delBtn = e.target.closest("[data-hol-del]");
  if (delBtn) {
    const id = delBtn.dataset.holDel;
    const h = holMap[id];
    holConfirm("Delete holiday", `Delete "${h ? h.name : "this holiday"}"? Attendance and salary calculations for those days will change.`, () => deleteHoliday(id, false));
  }
});
/* ============================================================
   SALARY (calculate + finalize a month for all staff)
   ============================================================ */
function localMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

let salaryState = { month_over: false, all_finalized: false };

function salaryMsg(text, type) {
  const el = $("salary-msg");
  el.textContent = text || "";
  el.className = "attendance-status" + (type ? " " + type : "");
}

function renderSalary(data) {
  salaryState = { month_over: data.month_over, all_finalized: data.all_finalized };
  const rows = data.rows || [];
  $("salary-tbody").innerHTML = rows.length
    ? rows.map((r) => `
        <tr>
          <td>${cell(r.username)}</td>
          <td>${cell(r.department)}</td>
          <td>${formatCurrency(r.base_salary)}</td>
          <td>${cell(r.working_days)}</td>
          <td>${cell(r.days_present)}</td>
          <td>${cell(r.leave_days)}</td>
          <td>${cell(r.attendance_percentage)}%</td>
          <td>${formatCurrency(r.calculated_salary)}</td>
          <td><span class="badge ${r.is_finalized ? "badge-success" : "badge-pending"}">${r.is_finalized ? "Finalized" : "Provisional"}</span></td>
        </tr>`).join("")
    : emptyRow(9, "No staff found for this month.");

  const total = rows.reduce((sum, r) => sum + Number(r.calculated_salary || 0), 0);
  $("salary-total").textContent = rows.length ? `Total payout: ${formatCurrency(total)}` : "";

  $("salary-finalize-btn").disabled = data.all_finalized || !rows.length;
  $("salary-calc-btn").disabled = data.all_finalized || !rows.length;
  if (data.all_finalized) salaryMsg("This month is finalized and locked.", "success");
}

async function loadSalary() {
  const month = $("salary-month").value || localMonth();
  $("salary-month").value = month;
  salaryMsg("", "");
  try {
    renderSalary(await apiRequest(`/admin/salary/month?month=${encodeURIComponent(month)}`));
  } catch (err) {
    $("salary-tbody").innerHTML = emptyRow(9, escapeHtml(err.message));
  }
}

$("salary-month").value = localMonth();
$("salary-month").addEventListener("change", loadSalary);

$("salary-calc-btn").addEventListener("click", async () => {
  const month = $("salary-month").value;
  if (!month) return salaryMsg("Pick a month first.", "error");
  try {
    renderSalary(await apiRequest(`/admin/salary/calculate?month=${encodeURIComponent(month)}`, { method: "POST" }));
    salaryMsg("Salaries calculated and saved (not locked yet).", "success");
  } catch (err) {
    salaryMsg(err.message, "error");
  }
});

async function finalizeSalary(month, early) {
  try {
    const data = await apiRequest(
      `/admin/salary/finalize?month=${encodeURIComponent(month)}&allow_early=${early ? "true" : "false"}`,
      { method: "POST" }
    );
    renderSalary(data);
    salaryMsg(`Finalized ${data.records_finalized} salary record(s). They are now locked.`, "success");
  } catch (err) {
    salaryMsg(err.message, "error");
  }
}

$("salary-finalize-btn").addEventListener("click", () => {
  const month = $("salary-month").value;
  if (!month) return salaryMsg("Pick a month first.", "error");
  const early = !salaryState.month_over;
  holConfirm(
    "Finalize salary month",
    early
      ? `${month} is not over yet. Finalizing now locks the numbers as they are today, and they can never be changed. Continue?`
      : `Finalize ${month}? Every staff salary for this month will be locked permanently.`,
    () => finalizeSalary(month, early)
  );
});

/* ============================================================
   OVERVIEW CHARTS (Chart.js) - styled to match the FRS dark theme
   ============================================================ */
const chartInstances = {};
const CH = {
  amber: "#FFB100", amberHover: "#FFC233", green: "#2BB673",
  text: "#F5F7FA", muted: "#8A93A3",
  grid: "rgba(255,255,255,0.07)", surface: "#161F2E",
  tipBg: "#1B2636", tipBorder: "rgba(255,255,255,0.14)",
};

function drawChart(id, config) {
  if (chartInstances[id]) chartInstances[id].destroy();
  chartInstances[id] = new Chart($(id), config);
}

function fmtMoney(v) {
  return "₹" + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 });
}
function fmtMoneyShort(v) {
  const n = Number(v);
  if (n >= 100000) return "₹" + +(n / 100000).toFixed(1) + "L";
  if (n >= 1000) return "₹" + +(n / 1000).toFixed(1) + "K";
  return "₹" + n;
}

/* ---- tooltip: one small dark panel, built with textContent (safe) ---- */
function chartTip() {
  let el = document.getElementById("chart-tip");
  if (!el) {
    el = document.createElement("div");
    el.id = "chart-tip";
    el.style.cssText =
      "position:fixed;pointer-events:none;z-index:60;opacity:0;transition:opacity .12s;" +
      `background:${CH.tipBg};border:1px solid ${CH.tipBorder};padding:10px 14px;` +
      "font-size:0.8rem;min-width:130px;border-radius:6px;";
    document.body.appendChild(el);
  }
  return el;
}

function makeTooltip(formatValue) {
  return (context) => {
    const tip = chartTip();
    const t = context.tooltip;
    if (t.opacity === 0) { tip.style.opacity = 0; return; }

    tip.textContent = "";
    const head = document.createElement("div");
    head.textContent = (t.title || [])[0] || "";
    head.style.cssText = `color:${CH.muted};margin-bottom:6px;`;
    tip.appendChild(head);

    t.dataPoints.forEach((dp) => {
      const row = document.createElement("div");
      row.style.cssText = "display:flex;align-items:center;gap:8px;";
      const key = document.createElement("span");
      key.style.cssText = `width:12px;height:2px;background:${CH.amber};display:inline-block;`;
      const val = document.createElement("strong");
      val.textContent = formatValue(dp.parsed.y);
      val.style.cssText = `color:${CH.text};font-size:0.95rem;`;
      const name = document.createElement("span");
      name.textContent = dp.dataset.label;
      name.style.color = CH.muted;
      row.append(key, val, name);
      tip.appendChild(row);
    });

    const rect = context.chart.canvas.getBoundingClientRect();
    tip.style.opacity = 1;
    let left = rect.left + t.caretX + 14;
    const top = rect.top + t.caretY - tip.offsetHeight / 2;
    if (left + tip.offsetWidth > window.innerWidth - 8) left = rect.left + t.caretX - tip.offsetWidth - 14;
    tip.style.left = left + "px";
    tip.style.top = top + "px";
  };
}

/* ---- small plugins ---- */
const crosshairPlugin = {
  id: "crosshair",
  beforeDatasetsDraw(chart) {
    const active = chart.tooltip && chart.tooltip._active;
    if (!active || !active.length) return;
    const x = active[0].element.x;
    const { top, bottom } = chart.chartArea;
    const ctx = chart.ctx;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(x, top);
    ctx.lineTo(x, bottom);
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(255,255,255,0.22)";
    ctx.stroke();
    ctx.restore();
  },
};

const endLabelPlugin = {            // value above the last point of the line
  id: "endLabel",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(0);
    const last = meta.data[meta.data.length - 1];
    if (!last) return;
    const v = chart.data.datasets[0].data[meta.data.length - 1];
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = CH.text;
    ctx.font = "600 13px 'IBM Plex Sans', sans-serif";
    ctx.textAlign = "right";
    ctx.fillText(String(v), last.x - 2, last.y - 14);
    ctx.restore();
  },
};

const barValuePlugin = {            // value above every bar
  id: "barValue",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(0);
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = CH.text;
    ctx.font = "600 12px 'IBM Plex Sans', sans-serif";
    ctx.textAlign = "center";
    meta.data.forEach((bar, i) => {
      ctx.fillText(fmtMoney(chart.data.datasets[0].data[i]), bar.x, bar.y - 8);
    });
    ctx.restore();
  },
};

async function loadCharts() {
  if (typeof Chart === "undefined") return;
  try {
    const d = await apiRequest("/admin/analytics/charts");

    Chart.defaults.color = CH.muted;
    Chart.defaults.font.family = "'IBM Plex Sans', sans-serif";
    Chart.defaults.font.size = 12;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) Chart.defaults.animation = false;

    /* ---------- 1) attendance trend: line ---------- */
    const trend = d.attendance_trend;
    const lastIdx = trend.length - 1;
    $("chart-trend").setAttribute("role", "img");
    $("chart-trend").setAttribute(
      "aria-label",
      "People present per day, last 14 days. Latest: " + trend[lastIdx].present + " on " + trend[lastIdx].date
    );

    drawChart("chart-trend", {
      type: "line",
      plugins: [crosshairPlugin, endLabelPlugin],
      data: {
        labels: trend.map((p) => p.date),
        datasets: [{
          label: "People present",
          data: trend.map((p) => p.present),
          borderColor: CH.amber,
          borderWidth: 2,
          borderJoinStyle: "round",
          tension: 0.35,
          fill: true,
          backgroundColor: (c) => {
            const { ctx, chartArea } = c.chart;
            if (!chartArea) return "rgba(255,177,0,0.10)";
            const g = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
            g.addColorStop(0, "rgba(255,177,0,0.20)");
            g.addColorStop(1, "rgba(255,177,0,0)");
            return g;
          },
          pointRadius: trend.map((_, i) => (i === lastIdx ? 5 : 0)),
          pointHoverRadius: 5,
          pointBackgroundColor: CH.amber,
          pointBorderColor: CH.surface,
          pointBorderWidth: 2,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        layout: { padding: { top: 22, right: 10 } },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: { enabled: false, external: makeTooltip((v) => String(v)) },
        },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: CH.muted, maxTicksLimit: 7, maxRotation: 0 } },
          y: {
            beginAtZero: true, suggestedMax: 3,
            grid: { color: CH.grid }, border: { display: false },
            ticks: { color: CH.muted, precision: 0, maxTicksLimit: 5, padding: 8 },
          },
        },
      },
    });

    /* ---------- 2) salary by department: bars ---------- */
    const sal = d.salary_by_department;
    $("chart-salary").setAttribute("role", "img");
    $("chart-salary").setAttribute(
      "aria-label",
      "Salary this month by department: " + sal.map((r) => r.department + " " + fmtMoney(r.amount)).join(", ")
    );

    drawChart("chart-salary", {
      type: "bar",
      plugins: [barValuePlugin],
      data: {
        labels: sal.map((r) => r.department),
        datasets: [{
          label: "Salary payout",
          data: sal.map((r) => r.amount),
          backgroundColor: CH.amber,
          hoverBackgroundColor: CH.amberHover,
          maxBarThickness: 24,
          borderRadius: { topLeft: 4, topRight: 4, bottomLeft: 0, bottomRight: 0 },
          borderSkipped: false,
        }],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        layout: { padding: { top: 22 } },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: { enabled: false, external: makeTooltip(fmtMoney) },
        },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: CH.muted } },
          y: {
            beginAtZero: true, grace: "12%",
            grid: { color: CH.grid }, border: { display: false },
            ticks: { color: CH.muted, maxTicksLimit: 5, padding: 8, callback: (v) => fmtMoneyShort(v) },
          },
        },
      },
    });

    /* ---------- 3) today: big number + thin bar ---------- */
    const present = d.today.present;
    const absent = d.today.absent;
    const total = present + absent;
    const pct = total ? Math.round((present / total) * 100) : 0;

    $("today-pct").textContent = pct + "%";
    $("today-sub").textContent = `${present} of ${total} present today`;
    $("today-present").textContent = present;
    $("today-absent").textContent = absent;
    $("today-fill").style.width = pct + "%";
    $("today-track").setAttribute("aria-label", `${present} of ${total} people present today (${pct}%)`);
    $("chart-today-note").textContent = d.today.off_day
      ? `Today is an off day (${d.today.off_day}), so attendance is not needed.`
      : "";
  } catch (err) {
    console.error(err);
  }
}
/* ---- yearly salary report (Excel download) ---- */
$("salary-year").value = new Date().getFullYear();

$("salary-yearly-btn").addEventListener("click", async () => {
  const year = $("salary-year").value;
  const btn = $("salary-yearly-btn");
  if (!year) return salaryMsg("Enter a year first.", "error");

  btn.disabled = true;
  btn.textContent = "Preparing...";
  salaryMsg("", "");
  try {
    const res = await fetch(`${API_BASE_URL}/admin/salary/yearly-export?year=${encodeURIComponent(year)}`, {
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!res.ok) {
      let m = `Download failed (${res.status})`;
      try {
        const data = await res.json();
        if (data.detail && typeof data.detail === "string") m = data.detail;
      } catch (e) { /* keep default */ }
      throw new Error(m);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `salary_yearly_${year}.xlsx`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    salaryMsg(`Yearly report for ${year} downloaded.`, "success");
  } catch (err) {
    salaryMsg(err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Download Yearly Report (Excel)";
  }
});
/* ============================================================
   LOW ATTENDANCE LIST (overview)
   ============================================================ */
async function loadLowAttendance() {
  const body = $("low-attendance-tbody");
  if (!body) return;
  try {
    const data = await apiRequest("/admin/low-attendance");
    const rows = data.rows || [];
    body.innerHTML = rows.length
      ? rows.map((r) => `<tr>
          <td>${cell(r.username)}</td>
          <td>${cell(r.role)}</td>
          <td>${cell(r.department)}</td>
          <td style="color:var(--danger,#E5484D);font-weight:600;">${cell(r.attendance_percentage)}%</td>
          <td>${cell(r.missed_days)}</td></tr>`).join("")
      : emptyRow(5, "Nobody is below the limit this month.");
  } catch (err) {
    body.innerHTML = emptyRow(5, escapeHtml(err.message));
  }
}
$("profile-email").readOnly = true; // backend only allows username + bio updates
makeEnumSelect("add-department", "DepartmentEnum", "Select department");
makeEnumSelect("add-designation", "DesignationEnum", "Select designation");
showSection("overview");