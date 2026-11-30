// Scale tool: tap both ends of a reference line on the wall photo, then enter its length.
(function () {
  const svg = document.querySelector("svg.scale-tool");
  const form = document.getElementById("scale-form");
  if (!svg || !form) return;
  const status = document.getElementById("scale-status");
  const ns = "http://www.w3.org/2000/svg";
  let points = [];

  function field(name) {
    return form.querySelector('input[name="' + name + '"]');
  }

  function draw() {
    svg.querySelectorAll(".scale-draft").forEach((el) => el.remove());
    const box = svg.viewBox.baseVal;
    points.forEach((p) => {
      const dot = document.createElementNS(ns, "circle");
      dot.setAttribute("class", "scale-draft");
      dot.setAttribute("cx", p.x * box.width);
      dot.setAttribute("cy", p.y * box.height);
      dot.setAttribute("r", Math.max(box.width, box.height) * 0.008);
      svg.appendChild(dot);
    });
    if (points.length === 2) {
      const line = document.createElementNS(ns, "line");
      line.setAttribute("class", "scale-draft scale-line");
      line.setAttribute("x1", points[0].x * box.width);
      line.setAttribute("y1", points[0].y * box.height);
      line.setAttribute("x2", points[1].x * box.width);
      line.setAttribute("y2", points[1].y * box.height);
      svg.appendChild(line);
    }
  }

  function active() {
    const mode = document.querySelector('input[name="tap-mode"]:checked');
    return !mode || mode.value === "scale";
  }

  svg.addEventListener("click", function (event) {
    if (!active()) return;
    if (points.length === 2) points = [];
    points.push(window.spotterPhotoPoint(svg, event));
    ["x1", "y1", "x2", "y2"].forEach((name) => (field(name).value = ""));
    points.forEach((p, i) => {
      field("x" + (i + 1)).value = p.x.toFixed(4);
      field("y" + (i + 1)).value = p.y.toFixed(4);
    });
    status.textContent =
      points.length === 1 ? "Now tap the other end." : "Line drawn. Enter its real length below.";
    draw();
  });
})();
