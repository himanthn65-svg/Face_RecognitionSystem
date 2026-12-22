/* ============================================================
   theme.js : light / dark switch for FRS
   - Loaded in the <head> of every page so the saved theme is
     applied BEFORE the page draws (no dark flash).
   - Any element with the attribute data-theme-toggle becomes a
     switch button.
   ============================================================ */
(function () {
  var KEY = "frs_theme";

  function readSaved() {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function apply(theme) {
    document.documentElement.setAttribute("data-theme", theme);
  }
  function current() {
    return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  // dark is the default; light only if the user chose it before
  apply(readSaved() === "light" ? "light" : "dark");

  function set(theme) {
    apply(theme);
    try { localStorage.setItem(KEY, theme); } catch (e) { /* private mode: still works for this visit */ }
    refreshButtons();
    document.dispatchEvent(new CustomEvent("themechange", { detail: theme }));
  }

  function refreshButtons() {
    var light = current() === "light";
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.setAttribute("aria-pressed", light ? "true" : "false");
      btn.setAttribute("aria-label", light ? "Switch to dark mode" : "Switch to light mode");
      btn.setAttribute("title", light ? "Switch to dark mode" : "Switch to light mode");
    });
  }

  window.FRSTheme = {
    get: current,
    set: set,
    toggle: function () { set(current() === "light" ? "dark" : "light"); },
  };

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.addEventListener("click", window.FRSTheme.toggle);
    });
    refreshButtons();
  });
})();