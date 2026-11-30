// Turn a tap on a wall photo <svg> into 0-1 photo coordinates (ADR 008).
window.spotterPhotoPoint = function (svg, event) {
  const point = svg.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  const local = point.matrixTransform(svg.getScreenCTM().inverse());
  const box = svg.viewBox.baseVal;
  const clamp = (value) => Math.min(1, Math.max(0, value));
  return { x: clamp(local.x / box.width), y: clamp(local.y / box.height) };
};
