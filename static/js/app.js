/* Cotizador · interacciones generales */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    /* ------------------------- Menú lateral móvil ------------------------- */
    var sidebar = document.getElementById("sidebar");
    var backdrop = document.getElementById("sidebar-backdrop");
    var toggle = document.getElementById("menu-toggle");

    function closeSidebar() {
      if (!sidebar) return;
      sidebar.classList.remove("open");
      if (backdrop) backdrop.classList.remove("visible");
    }

    if (toggle && sidebar) {
      toggle.addEventListener("click", function () {
        sidebar.classList.toggle("open");
        if (backdrop) backdrop.classList.toggle("visible", sidebar.classList.contains("open"));
      });
    }
    if (backdrop) backdrop.addEventListener("click", closeSidebar);
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeSidebar();
    });
    if (sidebar) {
      sidebar.querySelectorAll(".nav-item").forEach(function (link) {
        link.addEventListener("click", closeSidebar);
      });
    }

    /* ------------------------------ Mensajes ------------------------------ */
    document.querySelectorAll(".flash-close").forEach(function (button) {
      button.addEventListener("click", function () {
        var flash = button.closest(".flash");
        if (flash) flash.remove();
      });
    });
    document.querySelectorAll(".flash-success").forEach(function (flash) {
      window.setTimeout(function () {
        flash.style.transition = "opacity .4s ease, transform .4s ease";
        flash.style.opacity = "0";
        flash.style.transform = "translateY(-6px)";
        window.setTimeout(function () {
          flash.remove();
        }, 420);
      }, 6500);
    });

    /* --------------------------- Confirmaciones --------------------------- */
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        var message = form.getAttribute("data-confirm") || "¿Confirmas esta acción?";
        if (!window.confirm(message)) {
          event.preventDefault();
        }
      });
    });

    /* ------------------------ Vista previa de archivos -------------------- */
    document.querySelectorAll(".js-file-preview").forEach(function (input) {
      input.addEventListener("change", function () {
        var targetSelector = input.getAttribute("data-preview");
        var target = targetSelector ? document.querySelector(targetSelector) : null;
        var file = input.files && input.files[0];
        if (!target || !file) return;
        target.src = URL.createObjectURL(file);
        target.hidden = false;
        var tile = input.closest(".upload-tile");
        var placeholder = tile ? tile.querySelector(".upload-placeholder") : null;
        if (placeholder) placeholder.style.display = "none";
      });
    });

    /* --------------------- Restaurar textos sugeridos -------------------- */
    var restore = document.getElementById("restore-defaults");
    if (restore) {
      restore.addEventListener("click", function () {
        var raw = restore.getAttribute("data-defaults");
        if (!raw) return;
        var defaults;
        try {
          defaults = JSON.parse(raw);
        } catch (error) {
          return;
        }
        var mapping = {
          "default-terms": defaults.terms,
          "default-payment": defaults.payment_terms,
          "default-delivery": defaults.delivery_time,
          "footer-note": defaults.footer_note
        };
        Object.keys(mapping).forEach(function (id) {
          var field = document.getElementById(id);
          if (field && typeof mapping[id] === "string") field.value = mapping[id];
        });
      });
    }

    /* -------------------------- Color en vivo ---------------------------- */
    document.querySelectorAll(".color-field input[type='color']").forEach(function (input) {
      input.addEventListener("input", function () {
        var label = input.closest(".color-field").querySelector("span");
        if (label) label.textContent = input.value.toUpperCase();
      });
    });
  });
})();
