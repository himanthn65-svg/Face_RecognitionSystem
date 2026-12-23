const API_BASE_URL = "https://frs-backend-efk9.onrender.com";

function getToken() {
  return localStorage.getItem("frs_token");
}

function getRole() {
  return localStorage.getItem("frs_role");
}

async function apiRequest(path, options = {}) {
  const { method = "GET", body = null, auth = true, isFormData = false } = options;

  const headers = {};
  if (!isFormData) {
    headers["Content-Type"] = "application/json";
  }
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const fetchOptions = { method, headers };
  if (body) {
    fetchOptions.body = isFormData ? body : JSON.stringify(body);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, fetchOptions);

  if (!response.ok) {
    let message = "Something went wrong.";
    try {
      const data = await response.json();
      if (data.detail) {
        message = Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg).join(", ")
          : data.detail;
      }
    } catch (e) {
      message = `Request failed (${response.status})`;
    }
    throw new Error(message);
  }

  if (response.status === 204) return null;
  return response.json();
}

function formatCurrency(value) {
  const num = Number(value) || 0;
  return `₹${num.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
function photoSrc(path) {
  if (!path) return "";
  if (/^https?:/i.test(path)) return path;
  const p = String(path).replace(/\\/g, "/");
  const i = p.indexOf("uploads/");
  const rel = i >= 0 ? p.slice(i) : "uploads/" + p.replace(/^\/+/, "");
  return `${API_BASE_URL}/${rel}`;
}

async function loadEnumValues(enumName) {
  try {
    const res = await fetch(`${API_BASE_URL}/openapi.json`);
    const spec = await res.json();
    const schema = spec.components.schemas[enumName];
    return schema && Array.isArray(schema.enum) ? schema.enum : null;
  } catch (e) {
    return null;
  }
}

async function makeEnumSelect(inputId, enumName, placeholder) {
  const el = document.getElementById(inputId);
  if (!el) return;
  let values = await loadEnumValues(enumName);
  if (values && enumName === "DesignationEnum") {
    values = values.filter((v) => !/hod|head/i.test(String(v)));
  }
  if (!values) return; // keep the text input as a fallback
  const select = document.createElement("select");
  select.className = el.className;
  select.id = inputId;
  select.innerHTML =
    `<option value="">${escapeHtml(placeholder)}</option>` +
    values.map((v) => `<option value="${escapeHtml(v)}">${escapeHtml(String(v).replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase()))}</option>`).join("");
  el.replaceWith(select);
}