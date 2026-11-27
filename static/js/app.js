document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("sidebar");
  if (toggle && sidebar) {
    toggle.addEventListener("click", () => sidebar.classList.toggle("show"));
    document.addEventListener("click", (e) => {
      if (sidebar.classList.contains("show") && !sidebar.contains(e.target) && e.target !== toggle) {
        sidebar.classList.remove("show");
      }
    });
  }

  document.body.addEventListener("change", (e) => {
    const form = e.target.closest("form[data-auto-submit]");
    if (form) form.submit();
  });
});
