/* Nexgile – FactoryIQ shared frontend helpers */
(function () {
  "use strict";

  // Read Django CSRF cookie for future AJAX/fetch calls
  window.getCookie = function (name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.startsWith(name + "=")) {
        return decodeURIComponent(cookie.substring(name.length + 1));
      }
    }
    return null;
  };

  // Auto-dismiss non-danger alert banners after 5 seconds
  document.addEventListener("DOMContentLoaded", function () {
    const alerts = document.querySelectorAll(".alert.alert-dismissible:not(.alert-danger)");
    alerts.forEach(function (alertEl) {
      setTimeout(function () {
        const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
        instance.close();
      }, 5000);
    });

    // Populate shared delete confirmation modal
    const deleteModal = document.getElementById("deleteModal");
    if (deleteModal) {
      deleteModal.addEventListener("show.bs.modal", function (event) {
        const trigger = event.relatedTarget;
        if (!trigger) return;
        const form = document.getElementById("deleteModalForm");
        const target = document.getElementById("deleteModalTarget");
        form.action = trigger.getAttribute("data-delete-url") || "";
        target.textContent = trigger.getAttribute("data-delete-label") || "this record";
      });
    }
  });
})();
