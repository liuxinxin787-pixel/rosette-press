"use strict";

const {patterns, palettes} = JSON.parse(document.getElementById("manifest").textContent);
const controls = document.getElementById("controls");
const ranges = [...controls.querySelectorAll('input[type="range"]')];
const paper = document.getElementById("paper");
const sheet = document.getElementById("sheet");
const exportLink = document.getElementById("export");
const errorMessage = document.getElementById("preview-error");
let generation = 0;
let timer;

function resetGeometry() {
  const preset = patterns[controls.elements.pattern.value];
  for (const slider of ranges) slider.value = preset[slider.name];
}

function update(redraw = true) {
  const settings = new URLSearchParams(new FormData(controls));
  const key = settings.get("pattern");
  const pattern = patterns[key];
  const palette = palettes[settings.get("palette")];
  for (const slider of ranges) {
    const {valueAsNumber: value, min, max} = slider;
    slider.style.setProperty("--progress", (100 * (value - min) / (max - min)) + "%");
    document.getElementById(slider.name + "-value").value = value + (slider.name === "twist" ? "°" : "");
  }
  const base = settings.toString();
  const address = base + (paper.checked ? "" : "&transparent=1");
  exportLink.href = "/plate.svg?" + address + "&download=1";
  history.replaceState(null, "", "?" + address);
  if (!redraw) return;

  const ticket = ++generation;
  clearTimeout(timer);
  timer = setTimeout(() => {
    const next = new Image();
    next.id = "drawing";
    next.alt = pattern.name + " rosette engraving in " + palette.name;
    next.onload = () => {
      if (ticket !== generation) return;
      document.getElementById("drawing").replaceWith(next);
      sheet.style.setProperty("--paper", palette.paper);
      sheet.style.setProperty("--ink", palette.ink_b);
      document.getElementById("plate-number").textContent = String(Object.keys(patterns).indexOf(key) + 1).padStart(2, "0");
      document.getElementById("plate-title").textContent = pattern.name;
      errorMessage.hidden = true;
    };
    next.onerror = () => {
      if (ticket === generation) errorMessage.hidden = false;
    };
    next.src = "/plate.svg?" + base + "&transparent=1";
  }, 65);
}

controls.addEventListener("input", event => {
  if (event.target.name === "pattern") resetGeometry();
  update(event.target !== paper);
});
document.getElementById("reset").addEventListener("click", () => {
  resetGeometry();
  update();
});
const guide = document.getElementById("guide");
document.getElementById("guide-open").addEventListener("click", () => guide.showModal());
