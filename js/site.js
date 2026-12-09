/* Small interactions: menu, dismissible announcement, FAQ deep links.
   The document lists are in docs.js. */
(function () {
  var button = document.querySelector(".menu");
  var panel = document.getElementById("site-nav");

  function setOpen(open) {
    if (!button || !panel) return;
    panel.classList.toggle("is-open", open);
    button.setAttribute("aria-expanded", open ? "true" : "false");
    button.textContent = open ? "Close" : "Menu";
  }

  if (button && panel) {
    setOpen(false);
    button.addEventListener("click", function () {
      setOpen(button.getAttribute("aria-expanded") !== "true");
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
        setOpen(false);
        button.focus();
      }
    });
    panel.addEventListener("click", function (event) {
      if (event.target.closest("a") && window.matchMedia("(max-width: 1019px)").matches) {
        setOpen(false);
      }
    });
  }

  var announce = document.getElementById("announce");
  var dismiss = document.querySelector(".announce-dismiss");
  if (announce && dismiss && window.sessionStorage.getItem("auxair-announce-dismissed") === "1") {
    announce.hidden = true;
  }
  if (dismiss && announce) {
    dismiss.addEventListener("click", function () {
      announce.hidden = true;
      try {
        window.sessionStorage.setItem("auxair-announce-dismissed", "1");
      } catch (err) {
        /* Storage can be blocked. Hiding the bar for this view is enough. */
      }
    });
  }

  function openFromHash() {
    var id = window.location.hash.replace(/^#/, "");
    if (!id) return;
    var el = document.getElementById(id);
    if (el && el.tagName === "DETAILS") el.open = true;
  }

  openFromHash();
  window.addEventListener("hashchange", openFromHash);
})();
