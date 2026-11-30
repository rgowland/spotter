// Forms marked data-submit-once are sent only once: repeat clicks while a slow upload is
// still on its way would otherwise create duplicates.
(function () {
  "use strict";
  document.addEventListener("submit", function (event) {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.hasAttribute("data-submit-once")) return;
    if (form.dataset.sending) {
      event.preventDefault();
      return;
    }
    form.dataset.sending = "true";
    form.querySelectorAll('button[type="submit"], button:not([type])').forEach(function (button) {
      button.disabled = true;
      if (button.dataset.busyText) button.textContent = button.dataset.busyText;
    });
  });
  // Coming back with the browser's Back button can restore the page as it was left.
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-submit-once]").forEach(function (form) {
      delete form.dataset.sending;
      form.querySelectorAll("button[data-busy-text]").forEach(function (button) {
        button.disabled = false;
        button.textContent = button.dataset.idleText || button.textContent;
      });
    });
  });
})();
