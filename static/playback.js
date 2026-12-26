"use strict";

// Playback only visualizes the data calculated by Python. It never
// calculates new membrane potentials, spike times, or synaptic weights.
(() => {
  const dataElement = document.getElementById("playback-data");
  if (!dataElement) return; // No valid simulation yet.

  const result = JSON.parse(dataElement.textContent);
  const settings = JSON.parse(document.getElementById("settings-data").textContent);
  const neurons = ["A", "B", "C"];
  const duration = result.times.length;
  const get = id => document.getElementById(id);
  const timeline = get("play-time");
  const clock = get("play-clock");
  const toggle = get("play-toggle");
  const step = get("play-step");
  const restart = get("play-restart");
  const speed = get("play-speed");
  const status = get("play-status");
  const spikeSets = Object.fromEntries(neurons.map(n => [n, new Set(result.spikes[n])]));

  const readouts = Object.fromEntries(neurons.map(n => [n, {
    node: get("play-node-" + n),
    voltage: get("play-voltage-" + n),
    state: get("play-state-" + n),
    count: get("play-count-" + n),
    input: get("play-input-" + n)
  }]));

  // A spike at t travels along each nonzero connection and arrives at t+1.
  const connections = [
    { id: "ab", source: "A", target: "B", weight: settings.weight_ab },
    { id: "bc", source: "B", target: "C", weight: settings.weight_bc },
    { id: "ac", source: "A", target: "C", weight: settings.weight_ac }
  ].map(connection => {
    const path = get("play-edge-" + connection.id);
    return {
      ...connection, path, length: path.getTotalLength(),
      pulse: get("play-pulse-" + connection.id)
    };
  });

  // Include time zero, when all neurons are at rest and no spike has fired.
  const cumulative = Object.fromEntries(neurons.map(n => {
    const counts = [0];
    for (let t = 1; t <= duration; t++) {
      counts.push(counts[t - 1] + Number(spikeSets[n].has(t)));
    }
    return [n, counts];
  }));

  let position = 0; // Fractional simulated ms, used only for pulse movement.
  let playing = false;
  let frameId = null;
  let previousFrame = null;
  let displayedStep = -1;

  function render() {
    const t = Math.min(duration, Math.floor(position));
    const progress = position - t;
    // Move a marker between the source's recorded spike and next-step arrival.
    for (const connection of connections) {
      const enabled = connection.weight !== 0;
      const inTransit = enabled && t < duration && spikeSets[connection.source].has(t);
      const arrived = enabled && t > 0 && spikeSets[connection.source].has(t - 1);
      connection.pulse.setAttribute("visibility", inTransit ? "visible" : "hidden");
      if (inTransit) {
        const point = connection.path.getPointAtLength(connection.length * progress);
        connection.pulse.setAttribute("cx", point.x);
        connection.pulse.setAttribute("cy", point.y);
      }
      connection.path.classList.toggle("arriving", arrived);
    }

    // Text and sampled state only change at actual integer simulation steps.
    if (t === displayedStep) return;
    displayedStep = t;
    timeline.value = t;
    clock.textContent = t + " / " + duration + " ms";
    step.disabled = t >= duration;

    for (const n of neurons) {
      const fields = readouts[n];
      const voltage = t === 0 ? result.resting_voltage : result.voltages[n][t - 1];
      const fired = spikeSets[n].has(t);
      fields.node.classList.toggle("firing", fired);
      fields.voltage.textContent = voltage.toFixed(1) + " mV";
      fields.state.textContent = fired ? "SPIKE / RESET" :
        (Math.abs(voltage - result.resting_voltage) < 0.000001 ? "Resting" :
          (voltage < result.resting_voltage ? "Hyperpolarized" : "Depolarized"));
      fields.count.textContent = cumulative[n][t] + (cumulative[n][t] === 1 ? " spike" : " spikes");

      if (n === "A") {
        fields.input.textContent = "External current: " + settings.current + " nA";
      } else {
        const arrivals = connections.filter(c => c.target === n && c.weight !== 0 &&
          t > 0 && spikeSets[c.source].has(t - 1));
        fields.input.textContent = arrivals.length
          ? arrivals.map(c => (c.weight > 0 ? "+" : "") + c.weight + " mV from " + c.source).join(" · ")
          : "No synaptic input this step";
      }
    }
  }

  function pause(message = "Paused.") {
    playing = false;
    if (frameId !== null) cancelAnimationFrame(frameId);
    frameId = null;
    previousFrame = null;
    toggle.textContent = position >= duration ? "▶ Replay" : "▶ Play";
    status.textContent = message;
  }

  function tick(now) {
    if (!playing) return;
    if (previousFrame !== null) {
      // Limit elapsed time after a slow/background frame so individual
      // 1 ms simulation events are not skipped at the available speeds.
      const elapsed = Math.min(now - previousFrame, 40);
      position = Math.min(duration, position + elapsed * Number(speed.value) / 1000);
    }
    previousFrame = now;
    render();
    if (position >= duration) {
      pause("Playback complete. Replay or explore the timeline.");
    } else {
      frameId = requestAnimationFrame(tick);
    }
  }

  function play() {
    if (position >= duration) position = 0;
    playing = true;
    previousFrame = null;
    toggle.textContent = "Ⅱ Pause";
    status.textContent = "Playing the last simulation in slow motion.";
    render();
    frameId = requestAnimationFrame(tick);
  }

  toggle.addEventListener("click", () => playing ? pause() : play());
  timeline.addEventListener("input", () => {
    pause("Paused at the selected step.");
    position = Number(timeline.value);
    render();
    if (position >= duration) toggle.textContent = "▶ Replay";
    else toggle.textContent = "▶ Play";
  });
  step.addEventListener("click", () => {
    pause("Paused after advancing one simulation step.");
    position = Math.min(duration, Math.floor(position) + 1);
    render();
    if (position >= duration) toggle.textContent = "▶ Replay";
  });
  restart.addEventListener("click", () => {
    position = 0;
    pause("Paused at the initial resting state.");
    render();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) pause("Playback paused while the page was hidden.");
  });

  render();
})();
