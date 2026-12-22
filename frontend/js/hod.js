/* ============================================================
   hod.js : HOD dashboard logic (matched to the real backend)
   Depends on: api.js (apiRequest, escapeHtml, formatCurrency,
               photoSrc, getToken)  |  auth.js (requireAuth, logout)
   ============================================================ */

requireAuth("hod");

const EP = {
  me: "/hod/me",
  photo: "/profile/photo",
  markAttendance: "/attendance/mark",
  history: "/hod/attendance-history",
  salary: "/hod/salary-summary",
  staff: "/hod/department-staff",
  students: "/hod/department-students",
  deptSalaryExcel: "/hod/department-salary-report/export-excel",
};

/* ---------- Helpers ---------- */
const $ = (id) => document.getElementById(id);

function asList(data) {
  if (Array.isArray(data)) return data;
  if (data && Array.isArray(data.items)) return data.items;
  return [];
}

function emptyRow(cols, text) {
  return `<tr><td colspan="${cols}" class="empty-state">${text}</td></tr>`;
}

function cell(v) {
  return escapeHtml(v === null || v === undefined || v === "" ? "-" : v);
}

function currentMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

function saveBlob(blob, filename) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
}

async function downloadFile(path, filename) {
  const res = await fetch(`${API_BASE_URL}${path}`, {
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
  saveBlob(await res.blob(), filename);
}

function downloadCsv(filename, headers, rows) {
  const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [headers.map(esc).join(",")].concat(rows.map((r) => r.map(esc).join(",")));
  saveBlob(new Blob(["\ufeff" + lines.join("\n")], { type: "text/csv;charset=utf-8" }), filename);
}

/* ============================================================
   SIDEBAR / SECTION NAVIGATION
   ============================================================ */
const SECTION_TITLES = {
  profile: "Profile",
  attendance: "Attendance",
  salary: "My Salary",
  staff: "Department Staff",
  students: "Department Students",
  lowattendance: "Low Attendance",
  reports: "Reports",
};

function showSection(name) {
  document.querySelectorAll(".dashboard-section").forEach((s) => s.classList.remove("active"));
  document.querySelectorAll(".sidebar-link[data-section]").forEach((b) => {
    b.classList.toggle("active", b.dataset.section === name);
  });
  $("section-" + name).classList.add("active");
  $("topbar-title").textContent = SECTION_TITLES[name];
  closeSidebar();

  if (name !== "attendance") stopCamera();

  if (name === "profile") loadProfile();
  if (name === "attendance") { loadAttendanceHistory(); checkOffDay(); }
  if (name === "salary") loadSalary();
  if (name === "staff") loadStaff();
  if (name === "students") loadStudents();
  if (name === "lowattendance") loadLowAttendance();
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
    $("profile-initial").textContent = (me.username || "H").charAt(0).toUpperCase();
    $("profile-department").textContent = me.department || "-";
    $("profile-salary").textContent =
      me.base_salary !== undefined && me.base_salary !== null ? formatCurrency(me.base_salary) : "-";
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
    await loadProfile(); // may fall back to the face-registration photo
  } catch (err) {
    msg.textContent = err.message;
  }
});

/* ============================================================
   ATTENDANCE (circular camera)
   ============================================================ */
let cameraStream = null;

function setStatus(text, type) {
  const el = $("attendance-status");
  el.textContent = text;
  el.className = "attendance-status" + (type ? " " + type : "");
}

async function startCamera() {
  if (cameraStream || window.__offDay) return;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    setStatus("Camera is not supported in this browser.", "error");
    return;
  }
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 640 } },
      audio: false,
    });
    $("camera-video").srcObject = cameraStream;
    $("mark-attendance-btn").disabled = false;
    setStatus("Camera ready. Look straight at the camera.", "");
  } catch (err) {
    setStatus("Could not access the camera. Please allow camera permission.", "error");
  }
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach((t) => t.stop());
    cameraStream = null;
  }
  const video = $("camera-video");
  if (video) video.srcObject = null;
  const markBtn = $("mark-attendance-btn");
  if (markBtn) markBtn.disabled = true;
}

async function checkOffDay() {
  try {
    const t = await apiRequest("/holidays/today");
    if (t.is_off_day) {
      const text = t.reason === "Sunday"
        ? "Today is Sunday. Attendance is not needed."
        : `Today is a holiday (${t.reason}). Attendance is not needed.`;
      setStatus(text, "error");
      $("start-camera-btn").disabled = true;
      $("mark-attendance-btn").disabled = true;
      stopCamera();
      window.__offDay = true;
    } else {
      window.__offDay = false;
      $("start-camera-btn").disabled = false;
    }
  } catch (e) { /* if the check fails, the backend still blocks marking */ }
}

$("start-camera-btn").addEventListener("click", startCamera);
$("stop-camera-btn").addEventListener("click", () => {
  stopCamera();
  setStatus("Camera stopped.", "");
});

$("mark-attendance-btn").addEventListener("click", async () => {
  if (!cameraStream) {
    setStatus("Start the camera first.", "error");
    return;
  }
  const video = $("camera-video");
  const canvas = $("camera-canvas");
  if (!video.videoWidth) {
    setStatus("Camera is still warming up. Try again in a moment.", "error");
    return;
  }

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

  const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.92));
  if (!blob) {
    setStatus("Could not capture the image. Please try again.", "error");
    return;
  }

  const fd = new FormData();
  fd.append("photo", blob, "capture.jpg"); // backend field name is "photo"

  const btn = $("mark-attendance-btn");
  btn.disabled = true;
  setStatus("Verifying your face...", "");
  try {
    const res = await apiRequest(EP.markAttendance, { method: "POST", body: fd, isFormData: true });
    setStatus((res && res.message) || "Attendance marked successfully.", "success");
    loadAttendanceHistory();
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    if (cameraStream) btn.disabled = false;
  }
});

let allHistory = [];

function renderHistory() {
  const tbody = $("attendance-tbody");
  const month = $("attendance-month").value || currentMonth();
  const list = allHistory.filter((a) => String(a.attendance_date).startsWith(month));
  tbody.innerHTML = list.length
    ? list.map((a) => {
        let time = "-";
        if (a.check_in_time) {
          const dt = new Date(String(a.check_in_time).replace(" ", "T"));
          time = isNaN(dt) ? a.check_in_time : dt.toLocaleTimeString();
        }
        const status = String(a.status || "present");
        const ok = status.toLowerCase() === "present";
        return `<tr>
          <td>${cell(a.attendance_date)}</td>
          <td>${escapeHtml(time)}</td>
          <td><span class="badge ${ok ? "badge-success" : "badge-pending"}">${escapeHtml(status)}</span></td></tr>`;
      }).join("")
    : emptyRow(3, "No attendance records for this month.");
}

async function loadAttendanceHistory() {
  try {
    allHistory = asList(await apiRequest(EP.history));
    renderHistory();
  } catch (err) {
    $("attendance-tbody").innerHTML = emptyRow(3, escapeHtml(err.message));
  }
}

$("attendance-month").value = currentMonth();
$("attendance-month").addEventListener("change", renderHistory);

/* ============================================================
   MY SALARY (backend returns the current month only)
   ============================================================ */
async function loadSalary() {
  const msg = $("salary-message");
  msg.textContent = "";
  try {
    const s = await apiRequest(EP.salary);
    $("salary-base").textContent = formatCurrency(s.base_salary);
    $("salary-present").textContent = s.days_present ?? 0;
    $("salary-working").textContent = s.working_days ?? 0;
    $("salary-amount").textContent = formatCurrency(s.calculated_salary);
    let note = `Leave days: ${s.leave_days}. Per-day rate: ${formatCurrency(s.per_day_rate)}.`;
    if (Number(s.extra_day_pay) > 0) note += " Includes 1 extra day for zero leave.";
    else note += " Extra day is added after the month ends if you take no leave.";
    msg.style.color = "var(--text-muted)";
    msg.textContent = note;
  } catch (err) {
    ["salary-base", "salary-present", "salary-working", "salary-amount"].forEach((id) => ($(id).textContent = "-"));
    msg.textContent = err.message;
  }
}

/* ============================================================
   DEPARTMENT STAFF / STUDENTS
   ============================================================ */
let staffRows = [];
let studentRows = [];

async function loadStaff() {
  const tbody = $("staff-tbody");
  try {
    staffRows = asList(await apiRequest(EP.staff));
    tbody.innerHTML = staffRows.length
      ? staffRows.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${formatCurrency(s.base_salary)}</td>
          <td>${cell(s.days_present)}</td>
          <td>${cell(s.attendance_percentage)}%</td>
          <td>${formatCurrency(s.calculated_salary)}</td></tr>`).join("")
      : emptyRow(5, "No staff in your department yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(5, escapeHtml(err.message));
  }
}

async function loadStudents() {
  const tbody = $("students-tbody");
  try {
    studentRows = asList(await apiRequest(EP.students));
    tbody.innerHTML = studentRows.length
      ? studentRows.map((s) => `<tr>
          <td>${cell(s.username)}</td>
          <td>${cell(s.days_present)}</td>
          <td>${cell(s.attendance_percentage)}%</td></tr>`).join("")
      : emptyRow(3, "No students in your department yet.");
  } catch (err) {
    tbody.innerHTML = emptyRow(3, escapeHtml(err.message));
  }
}

/* ============================================================
   REPORTS
   - Department salary: Excel file from the backend
   - Everything else: CSV built in the browser (opens in Excel)
   ============================================================ */
$("report-scope").innerHTML = `
  <option value="dept-salary">Department salary (Excel)</option>
  <option value="my-attendance">My attendance (CSV)</option>
  <option value="staff">Department staff (CSV)</option>
  <option value="students">Department students (CSV)</option>`;
$("report-month").style.display = "none";
$("report-pdf-btn").style.display = "none";
$("report-excel-btn").textContent = "Download Report";

$("report-excel-btn").addEventListener("click", async () => {
  const scope = $("report-scope").value;
  const msg = $("report-message");
  const btn = $("report-excel-btn");
  const label = btn.textContent;

  msg.textContent = "";
  btn.disabled = true;
  btn.textContent = "Preparing...";
  try {
    if (scope === "dept-salary") {
      await downloadFile(EP.deptSalaryExcel, `department_salary_${currentMonth()}.xlsx`);
    } else if (scope === "my-attendance") {
      const list = asList(await apiRequest(EP.history));
      downloadCsv("my_attendance.csv", ["Date", "Check-in", "Status"],
        list.map((a) => [a.attendance_date, a.check_in_time || "", a.status]));
    } else if (scope === "staff") {
      const list = asList(await apiRequest(EP.staff));
      downloadCsv("department_staff.csv",
        ["Username", "Base Salary", "Days Present", "Attendance %", "Calculated Salary"],
        list.map((s) => [s.username, s.base_salary, s.days_present, s.attendance_percentage, s.calculated_salary]));
    } else {
      const list = asList(await apiRequest(EP.students));
      downloadCsv("department_students.csv",
        ["Username", "Days Present", "Working Days", "Attendance %"],
        list.map((s) => [s.username, s.days_present, s.working_days, s.attendance_percentage]));
    }
  } catch (err) {
    msg.textContent = err.message;
  } finally {
    btn.disabled = false;
    btn.textContent = label;
  }
});

/* ============================================================
   INIT
   ============================================================ */
$("profile-email").readOnly = true; // backend only allows username + bio updates
$("salary-month").closest(".month-picker").style.display = "none"; // current month only

document.querySelector("#staff-tbody").closest("table").querySelector("thead").innerHTML =
  "<tr><th>Username</th><th>Base Salary</th><th>Days Present</th><th>Attendance</th><th>Calculated Salary</th></tr>";
document.querySelector("#students-tbody").closest("table").querySelector("thead").innerHTML =
  "<tr><th>Username</th><th>Days Present</th><th>Attendance</th></tr>";
/* ============================================================
   LOW ATTENDANCE (this HOD's department)
   ============================================================ */
async function loadLowAttendance() {
  const body = $("low-attendance-tbody");
  try {
    const data = await apiRequest("/hod/low-attendance");
    const rows = data.rows || [];
    body.innerHTML = rows.length
      ? rows.map((r) => `<tr>
          <td>${cell(r.username)}</td>
          <td>${cell(r.role)}</td>
          <td>${cell(r.department)}</td>
          <td style="color:var(--danger,#E5484D);font-weight:600;">${cell(r.attendance_percentage)}%</td>
          <td>${cell(r.missed_days)}</td></tr>`).join("")
      : emptyRow(5, "Nobody in your department is below the limit this month.");
  } catch (err) {
    body.innerHTML = emptyRow(5, escapeHtml(err.message));
  }
}
window.addEventListener("beforeunload", stopCamera);
showSection("profile");