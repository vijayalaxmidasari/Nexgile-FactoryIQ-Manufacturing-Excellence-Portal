/* Topbar notification bell dropdown & unread count loader */
(function () {
  "use strict";

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }

  function updateBadge(count) {
    const badge = document.getElementById("notifBadge");
    if (!badge) return;
    if (count > 0) {
      badge.textContent = count > 99 ? "99+" : String(count);
      badge.classList.remove("d-none");
    } else {
      badge.classList.add("d-none");
    }
  }

  function renderItems(items) {
    const container = document.getElementById("notifDropdownItems");
    if (!container) return;
    if (!items || items.length === 0) {
      container.innerHTML = '<div class="px-3 py-4 text-center text-muted small">No notifications yet.</div>';
      return;
    }
    container.innerHTML = items
      .map(function (item) {
        const bgClass = item.is_read ? "" : "bg-primary bg-opacity-10";
        return (
          '<a href="' +
          escapeHtml(item.link_url) +
          '" class="list-group-item list-group-item-action px-3 py-2 ' +
          bgClass +
          '">' +
          '<div class="d-flex justify-content-between align-items-start gap-2">' +
          '<div class="small fw-semibold text-truncate">' +
          '<i class="bi ' +
          escapeHtml(item.icon_class) +
          ' me-1 text-primary"></i>' +
          escapeHtml(item.title) +
          "</div>" +
          '<span class="text-muted x-small text-nowrap">' +
          escapeHtml(item.created_at) +
          "</span>" +
          "</div>" +
          '<div class="text-muted x-small text-truncate mt-1">' +
          escapeHtml(item.message) +
          "</div>" +
          "</a>"
        );
      })
      .join("");
  }

  function loadSummary(url) {
    fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } })
      .then(function (resp) {
        if (!resp.ok) throw new Error("Failed to load notifications");
        return resp.json();
      })
      .then(function (data) {
        updateBadge(data.unread_count);
        renderItems(data.items);
      })
      .catch(function () {
        const container = document.getElementById("notifDropdownItems");
        if (container) {
          container.innerHTML = '<div class="px-3 py-3 text-center text-muted small">Unable to load notifications.</div>';
        }
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    const btn = document.getElementById("notifDropdownBtn");
    if (!btn) return;
    const url = btn.getAttribute("data-summary-url");
    if (!url) return;

    btn.addEventListener("show.bs.dropdown", function () {
      loadSummary(url);
    });
  });
})();
