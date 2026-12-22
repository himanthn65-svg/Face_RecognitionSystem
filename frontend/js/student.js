/* ============================================================
   student.js : Student dashboard logic (matched to the real backend)
   Depends on: api.js (apiRequest, escapeHtml, photoSrc, getToken)
               auth.js (requireAuth, logout)
   ============================================================ */

requireAuth("student");

const EP = {
  me: "/student/me",
  photo: "/profile/photo",
  markAttendance: "/attendance/mark",
  history: "/student/attendance-history",
  reportPdf: "/student/attendance/export-pdf",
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
  const blob = await res.blob();
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
}

/* ============================================================
   SIDEBAR / SECTION NAVIGATION
   ============================================================ */
const SECTION_TITLES = {
  profile: "Profile",
  attendance: "Attendance",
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
    $("profile-initial").textContent = (me.username || "S").charAt(0).toUpperCase();
    $("profile-department").textContent = me.department || "-";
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
  if (cameraStream) return;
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
   REPORTS (backend gives one PDF with all attendance records)
   ============================================================ */
$("report-month").style.display = "none";
$("report-month").closest(".filter-bar").style.display = "none";

$("report-pdf-btn").addEventListener("click", async () => {
  const msg = $("report-message");
  const btn = $("report-pdf-btn");
  const label = btn.textContent;

  msg.textContent = "";
  btn.disabled = true;
  btn.textContent = "Preparing...";
  try {
    await downloadFile(EP.reportPdf, "student_attendance.pdf");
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

window.addEventListener("beforeunload", stopCamera);
showSection("profile");