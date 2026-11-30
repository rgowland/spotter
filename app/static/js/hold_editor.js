// Hold editor: taps add, remove or mark holds; the server redraws the editor (ADR 008).
(function () {
  function currentMode() {
    const checked = document.querySelector('input[name="mode"]:checked');
    return checked ? checked.value : "edit";
  }

  document.addEventListener("click", function (event) {
    const svg = event.target.closest("svg.hold-editor");
    if (!svg) return;
    const mode = currentMode();
    const hold = event.target.closest("[data-hold-id]");
    let values;
    if (hold) {
      values = { action: mode === "edit" ? "toggle" : mode, hold_id: hold.dataset.holdId };
    } else if (mode === "edit") {
      const point = window.spotterPhotoPoint(svg, event);
      values = { action: "add", x: point.x.toFixed(4), y: point.y.toFixed(4) };
    } else {
      return; // start/top need an existing hold
    }
    htmx.ajax("POST", svg.dataset.editUrl, { target: "#editor", swap: "outerHTML", values: values });
  });
})();
