(function () {
  "use strict";

  var cards = Array.prototype.slice.call(document.querySelectorAll(".card"));
  var pills = Array.prototype.slice.call(document.querySelectorAll(".pill"));
  var note = document.getElementById("statusNote");
  var dialog = document.getElementById("lightbox");
  var lbImg = document.getElementById("lbImg");
  var lbName = document.getElementById("lbName");

  /* ---- category counts (kept in sync with the cards) ---- */
  pills.forEach(function (pill) {
    var key = pill.getAttribute("data-filter");
    var n = key === "all" ? cards.length : cards.filter(function (c) {
      return c.getAttribute("data-cat") === key;
    }).length;
    var slot = pill.querySelector(".count");
    if (slot) slot.textContent = String(n);
  });

  /* ---- filters ---- */
  function applyFilter(key) {
    pills.forEach(function (p) {
      var on = p.getAttribute("data-filter") === key;
      p.classList.toggle("is-active", on);
      p.setAttribute("aria-pressed", on ? "true" : "false");
    });
    cards.forEach(function (card) {
      var show = key === "all" || card.getAttribute("data-cat") === key;
      card.classList.toggle("is-hidden", !show);
    });
    if (note) note.hidden = key !== "all";
  }

  pills.forEach(function (pill) {
    pill.addEventListener("click", function () {
      applyFilter(pill.getAttribute("data-filter"));
    });
  });

  /* ---- screenshot lightbox ---- */
  var PLACEHOLDER = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";

  function openShot(src, name) {
    if (!dialog || !lbImg || !lbName) return;
    lbImg.src = src;
    lbImg.alt = name + " 앱 화면";
    lbName.textContent = name;
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    document.body.style.overflow = "hidden";
  }

  function closeShot() {
    if (!dialog) return;
    if (typeof dialog.close === "function" && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
    lbImg.src = PLACEHOLDER;
    document.body.style.overflow = "";
  }

  document.querySelectorAll(".shot").forEach(function (btn) {
    btn.addEventListener("click", function () {
      openShot(btn.getAttribute("data-shot"), btn.getAttribute("data-name") || "앱");
    });
  });

  if (dialog) {
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) closeShot();
    });
    dialog.addEventListener("close", function () {
      document.body.style.overflow = "";
      lbImg.src = PLACEHOLDER;
    });
    var closeBtn = dialog.querySelector("[data-close]");
    if (closeBtn) closeBtn.addEventListener("click", closeShot);
  }

  /* ---- marquee runs on CSS only ---- */
})();
