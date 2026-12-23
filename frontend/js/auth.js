async function loginUser(expectedRole, redirectPath) {
  const errorEl = document.getElementById("error-message");
  errorEl.textContent = "";

  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value;

  try {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      body: { username, password },
      auth: false,
    });

    if (data.role !== expectedRole) {
      errorEl.textContent = `This account is not a ${expectedRole} account.`;
      return;
    }

    localStorage.setItem("frs_token", data.access_token);
    localStorage.setItem("frs_role", data.role);
    localStorage.setItem("frs_user_id", data.user_id);

    window.location.href = redirectPath;
  } catch (err) {
    errorEl.textContent = err.message;
  }
}

async function registerFace(redirectPath) {
  const pendingId = sessionStorage.getItem("frs_pending_user_id");
  const errorEl = document.getElementById("error-message");
  errorEl.textContent = "";

  const front = document.getElementById("face-front").files[0];
  const left = document.getElementById("face-left").files[0];
  const right = document.getElementById("face-right").files[0];

  if (!front || !left || !right) {
    errorEl.textContent = "Please select all 3 photos.";
    return;
  }

  const formData = new FormData();
  formData.append("front", front);
  formData.append("left", left);
  formData.append("right", right);

  try {
    await apiRequest(`/auth/register/face?user_id=${encodeURIComponent(pendingId)}`, {
      method: "POST",
      body: formData,
      isFormData: true,
      auth: false,
    });
    sessionStorage.removeItem("frs_pending_user_id");
    window.location.href = redirectPath;
  } catch (err) {
    errorEl.textContent = err.message;
  }
}

function requireAuth(expectedRole) {
  const token = getToken();
  const role = getRole();
  if (!token || role !== expectedRole) {
    window.location.href = "login.html";
  }
}

function logout() {
  localStorage.removeItem("frs_token");
  localStorage.removeItem("frs_role");
  localStorage.removeItem("frs_user_id");
  window.location.href = "../index.html";
}
/* ===== Show / hide password toggle (auto-attaches to every password field) ===== */
function initPasswordToggles() {
  const svgStart =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
  const eyeIcon =
    svgStart + '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  const eyeOffIcon =
    svgStart +
    '<path d="M17.94 17.94A10.9 10.9 0 0 1 12 19c-6.5 0-10-7-10-7a18.5 18.5 0 0 1 5.06-5.94"/>' +
    '<path d="M9.9 4.24A9.1 9.1 0 0 1 12 4c6.5 0 10 7 10 7a18.5 18.5 0 0 1-2.16 3.19"/>' +
    '<path d="M14.12 14.12A3 3 0 1 1 9.88 9.88"/><line x1="2" y1="2" x2="22" y2="22"/></svg>';

  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    if (input.dataset.pwToggle) return;
    input.dataset.pwToggle = "1";

    const wrap = document.createElement("div");
    wrap.className = "pw-wrap";
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pw-toggle";
    btn.setAttribute("aria-label", "Show password");
    btn.innerHTML = eyeIcon;

    btn.addEventListener("click", function () {
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.innerHTML = show ? eyeOffIcon : eyeIcon;
      btn.classList.toggle("active", show);
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });

    wrap.appendChild(btn);
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initPasswordToggles);
} else {
  initPasswordToggles();
}

function initGoogleSignIn(expectedRole, redirectPath, buttonId) {
    if (!window.google || !google.accounts || !google.accounts.id) {
        console.error("Google Identity Services failed to load.");
        return;
    }

    google.accounts.id.initialize({
        client_id: "919294764040-cevvdaucd59ahdbq6de2n3epki9v5le8.apps.googleusercontent.com",

        callback: async function (response) {
            const errorEl = document.getElementById("error-message");

            if (errorEl) {
                errorEl.textContent = "";
            }

            try {
                const data = await apiRequest("/auth/google/login", {
                    method: "POST",
                    body: {
                        credential: response.credential
                    },
                    auth: false
                });

                if (data.role !== expectedRole) {
                    errorEl.textContent =
                        `This account is not a ${expectedRole} account.`;
                    return;
                }

                localStorage.setItem("frs_token", data.access_token);
                localStorage.setItem("frs_role", data.role);
                localStorage.setItem("frs_user_id", data.user_id);

                window.location.href = redirectPath;

            } catch (err) {
                if (errorEl) {
                    errorEl.textContent = err.message;
                }
            }
        }
    });

   const buttonElement = document.getElementById(buttonId);

const screenWidth = window.innerWidth;

const buttonWidth =
    screenWidth <= 320 ? 200 :
    screenWidth <= 360 ? 220 :
    screenWidth <= 480 ? 250 :
    screenWidth <= 768 ? 280 :
    320;

google.accounts.id.renderButton(buttonElement, {
    theme: "outline",
    size: "large",
    shape: "rectangular",
    text: "continue_with",
    width: Math.min(buttonWidth, buttonElement.clientWidth)
});
}
