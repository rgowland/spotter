// Tap four corners on a photo or video frame (ADR 009, ADR 010). Works on every
// svg.section-tool; each names its form with data-section-form (default "section-form").
// On the wall page it only listens while "Mark a wall section" is chosen.
(function () {
  "use strict";
  const ns = "http://www.w3.org/2000/svg";
  const names = ["x1", "y1", "x2", "y2", "x3", "y3", "x4", "y4"];

  document.querySelectorAll("svg.section-tool").forEach(function (svg) {
    const form = document.getElementById(svg.dataset.sectionForm || "section-form");
    if (!form) return;
    const status = document.getElementById(form.dataset.status || "section-status");
    let points = [];

    function active() {
      const mode = document.querySelector('input[name="tap-mode"]:checked');
      return !mode || mode.value === "section";
    }

    function draw() {
      svg.querySelectorAll(".section-draft, .section-draft-shape").forEach((el) => el.remove());
      const box = svg.viewBox.baseVal;
      if (points.length >= 2) {
        const shape = document.createElementNS(ns, "polygon");
        shape.setAttribute("class", "section-draft-shape");
        shape.setAttribute("points", points.map((p) => p.x * box.width + "," + p.y * box.height).join(" "));
        svg.appendChild(shape);
      }
      points.forEach(function (p) {
        const dot = document.createElementNS(ns, "circle");
        dot.setAttribute("class", "section-draft");
        dot.setAttribute("cx", p.x * box.width);
        dot.setAttribute("cy", p.y * box.height);
        dot.setAttribute("r", Math.max(box.width, box.height) * 0.008);
        svg.appendChild(dot);
      });
    }

    svg.addEventListener("click", function (event) {
      if (!active()) return;
      if (points.length === 4) points = [];
      points.push(window.spotterPhotoPoint(svg, event));
      names.forEach((name) => (form.querySelector('input[name="' + name + '"]').value = ""));
      points.forEach(function (p, i) {
        form.querySelector('input[name="x' + (i + 1) + '"]').value = p.x.toFixed(4);
        form.querySelector('input[name="y' + (i + 1) + '"]').value = p.y.toFixed(4);
      });
      if (status) {
        status.textContent =
          points.length < 4
            ? "Corner " + points.length + " of 4. Tap the next corner."
            : "Four corners marked. Save them below, or tap again to start over.";
      }
      draw();
    });

    document.querySelectorAll('input[name="tap-mode"]').forEach(function (radio) {
      radio.addEventListener("change", function () {
        if (status && active()) status.textContent = "Tap the four corners of a flat part of the wall.";
      });
    });
  });
})();
