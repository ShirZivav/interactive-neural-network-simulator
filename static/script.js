"use strict";

const form = document.getElementById("simulation-form");
const preset = document.getElementById("preset");
const statusText = document.getElementById("control-status");
const presets = JSON.parse(document.getElementById("presets-data").textContent);
const lastRun = JSON.parse(document.getElementById("settings-data").textContent);
const keys = Object.keys(lastRun);
const controls = Object.fromEntries(keys.map(key => [key, document.getElementById(key)]));

function currentSettings() {
  return Object.fromEntries(keys.map(key => [key, Number(controls[key].value)]));
}

function sameSettings(a, b) {
  return keys.every(key => Number(a[key]) === Number(b[key]));
}

function updateEdge(edgeId, labelId, value, unit, sign = false) {
  const edge = document.getElementById(edgeId);
  edge.style.strokeWidth = (1.5 + Math.abs(value) * (unit === "nA" ? 0.065 : 0.22)) + "px";
  edge.style.opacity = value === 0 ? "0.24" : "1";
  document.getElementById(labelId).textContent =
    value === 0 ? "Off (0 " + unit + ")" : (sign && value > 0 ? "+" : "") + value + " " + unit;
}

function refreshControls() {
  const values = currentSettings();
  for (const key of keys) {
    const control = controls[key];
    document.getElementById(key + "-value").textContent = values[key] + " " + control.dataset.unit;
  }
  updateEdge("edge-current", "label-current", values.current, "nA");
  updateEdge("edge-ab", "label-ab", values.weight_ab, "mV", true);
  updateEdge("edge-bc", "label-bc", values.weight_bc, "mV", true);
  updateEdge("edge-ac", "label-ac", values.weight_ac, "mV");
  const selected = Object.entries(presets).find(([, config]) => sameSettings(values, config));
  preset.value = selected ? selected[0] : "custom";
  const dirty = !sameSettings(values, lastRun);
  statusText.classList.toggle("pending", dirty);
  statusText.textContent = dirty
    ? "Parameters changed. Run Simulation to update the results."
    : "Adjust the parameters, then run the simulation.";
}

function applySettings(values) {
  for (const key of keys) controls[key].value = values[key];
  refreshControls();
}

for (const control of Object.values(controls)) {
  control.addEventListener("input", refreshControls);
}
preset.addEventListener("change", () => {
  if (presets[preset.value]) applySettings(presets[preset.value]);
});
document.getElementById("reset-parameters").addEventListener("click", () => {
  applySettings(presets.excitation);
});
form.addEventListener("submit", () => {
  statusText.textContent = "Running simulation…";
});
refreshControls();
