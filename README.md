# Interactive Neural Network Simulator

An educational Flask application for exploring how three interconnected
Leaky Integrate-and-Fire (LIF) neurons respond to external stimulation and
adjustable excitatory and inhibitory connections.

**Author:** Shir Zivav — Python Programming Course, Day 08.

## Quick start

Clone the repository, open its root directory in VS Code, and open a terminal.
The project is designed for Python 3.14 on Windows; Python 3.12 was used for the
initial automated verification. Install a supported Python version before
creating the virtual environment.

Windows PowerShell (run each command separately):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> while the Flask server is running. Stop the server
with Ctrl+C. If PowerShell blocks activation, use the virtual environment's
Python directly instead of changing your security settings:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On macOS/Linux, use `source .venv/bin/activate` instead of the Windows activation
command. The application runs locally, with no API, account, database, input
data file, or internet connection required after dependency installation.

## Using the simulator

1. Choose an experiment preset or move the sliders to create custom settings.
2. The network diagram previews the current control values; line width
   indicates connection strength and zero-weight connections appear faded.
3. Click **Run Simulation** to calculate and display new results.
4. Compare the three neurons' spike counts, firing rates, recorded mean
   voltages and interspike intervals.
5. In **Watch the network fire**, use Play, Pause, Step +1 ms, Restart,
   the time slider and playback speed to inspect the last run.
6. Explore the membrane-potential graphs and the spike raster plot.
7. Click **Download CSV** to export the last displayed run's full results.
   Changing sliders without running does not change the downloaded results.
8. **Reset Parameters** restores the default controls; click Run Simulation
   again to restore the corresponding results.

### Animated network playback

The animation visualizes the actual simulation output, not a separate or
randomly generated model. It has its own network diagram showing the
parameters from the last completed run.

- A yellow neuron indicates a recorded spike in the current 1 ms step.
- A green moving dot represents an excitatory signal, and a pink dot
  represents an inhibitory signal. A spike at time t on a nonzero connection
  travels during the interval from t to t+1 ms and contributes its synaptic
  voltage jump at t+1 ms. Disabled connections do not transmit signals.
- The live voltage is the recorded post-reset membrane potential; the spike
  counter shows the cumulative number of events up to the displayed step.
  The readouts identify the synaptic input delivered in that step.
- Play/Pause and the speed selector control slow-motion playback (2, 5 or 8
  simulated milliseconds per nominal real second). Use the timeline or
  **Step +1 ms** to inspect exact samples, especially for long simulations.
  **Restart** returns to the initial resting state at time zero.
- The animation stops at the end of the selected simulation. A spike at the
  final sample cannot produce a displayed arrival beyond the simulation.
  Sliders in the experiment panel do not affect playback until a new run.

For example, with the default strong excitation preset, advance to t = 7 ms:
A fires and sends a signal to B. At t = 8 ms, B receives +18 mV, fires and
sends a signal to C. C receives +18 mV and fires at t = 9 ms. With strong
inhibition, at t = 8 ms C also receives -25 mV directly from A through the
effective inhibitory pathway. It does not fire in that preset.

JavaScript interpolates the displayed positions of signal markers between
recorded time steps; the physical model still uses its original 1 ms steps.
The flashes and traveling markers are schematic, not detailed action
potential waveforms or measurements of biological propagation speed.

### Example experiments

Each preset simulates 500 ms with external input 30 nA.
These are deterministic synthetic results from the initial implementation:

| Preset | A→B (mV) | B→C (mV) | A→C (mV) | A spikes | B spikes | C spikes |
|---|---:|---:|---:|---:|---:|---:|
| Strong excitation | 18 | 18 | 0 | 71 | 71 | 71 |
| Strong inhibition | 18 | 18 | -25 | 71 | 71 | 0 |
| Combined | 18 | 18 | -10 | 71 | 71 | 23 |
| Disconnected | 0 | 0 | 0 | 71 | 0 | 0 |

Try setting external current to zero: all neurons should remain at rest.
Compare the strong excitation and inhibition presets: the activity of A and B
remains the same, but activity in C is suppressed by the inhibitory pathway.

## Scientific model

The network consists of:

- **Neuron A:** receives the constant external current.
- **Neuron B:** receives an excitatory connection from A.
- **Neuron C:** receives excitatory input from B and an effective inhibitory
  input from A.

The inhibitory connection is an abstract teaching pathway, not a detailed
description of one biological neuron releasing both types of neurotransmitter.

For each neuron, the membrane potential is updated in 1 ms steps using
Euler integration and a synaptic voltage jump:

```text
V_next = V + (dt / tau) * (V_rest - V + R * I_external) + J
```

Here J is the sum of the synaptic weights from connected neurons that fired
one step earlier. The external current I is supplied only to Neuron A.

| Parameter | Value |
|---|---:|
| Resting and reset potentials | -70 mV |
| Firing threshold | -55 mV |
| Time constant | 10 ms |
| Resistance | 1 MΩ |
| Time step | 1 ms |
| External current range | 0–60 nA |
| Excitatory weight range | 0–25 mV |
| Inhibitory weight range | -25–0 mV |
| Duration range | 100–2,000 ms |

Controls use whole-number values. All neurons start at rest at time zero.
At each step all new inputs are calculated using the **previous step's**
spikes, then all neurons are updated synchronously. When the candidate
voltage reaches or exceeds -55 mV, the simulator records a spike and resets
the voltage to -70 mV. This means a presynaptic spike at time t can affect
its target at t+1 ms, not in the same time step.

The returned time series contains one post-update sample at each millisecond
from 1 to the selected duration, inclusive. The voltage plots also display
the initial resting voltage at time zero. The plotted red dashed line
marks the threshold and yellow markers indicate spike times. The actual
recorded voltages include the reset; a strong synaptic jump can cause firing
and reset in the same step, even if the plotted trace stays flat at rest. The model does not simulate the complete
action-potential waveform, refractory period, ion channels or synaptic kinetics.

## Statistics and exported data

- Spike count: the total number of spike events.
- Firing rate (Hz): spike count / simulation duration in seconds.
- Mean voltage (mV): arithmetic mean of all recorded post-update voltages.
- Mean interspike interval (ms): average difference between successive spike
  times; undefined for fewer than two spikes (displayed as N/A).

The CSV export includes `time_ms`, the three `voltage_*_mv` columns, and
three `spike_*` columns (1 = spike, 0 = no spike), one row per simulated
millisecond. These are simulated data, not experimental neural recordings.

## Project structure

```text
interactive-neural-network-simulator/
├── README.md
├── .gitignore
├── requirements.txt
├── simulation.py
├── app.py
├── test_simulation.py
├── templates/
│   └── index.html
└── static/
    ├── style.css
    ├── script.js
    └── playback.js
```

- `simulation.py`: numerical business logic, input validation, presets,
  statistics and CSV export; independent of Flask and Matplotlib.
- `app.py`: receives parameters from the browser, calls the simulation,
  generates Matplotlib plots and returns the HTML or CSV response.
- `templates/index.html`: Jinja HTML template for controls, graphs, stats,
  the network diagram, and scientific explanations.
- `static/style.css`: responsive dark-themed styling.
- `static/script.js`: updates slider labels, connection previews, presets and
  reset controls.
- `static/playback.js`: uses the last run's JSON data to animate spike events,
  synaptic transmission, voltages and cumulative spike counts in the browser.
  The actual numerical simulation always runs in Python.
- `test_simulation.py`: automated unit and Flask test-client tests.
- `requirements.txt`: required Python libraries.
- `.gitignore`: excludes virtual environments and generated cache files.

## Automated tests

Run from the project directory with the virtual environment active:

```powershell
python -m pytest test_simulation.py -v
```

The tests cover rest, leak, positive/negative current, synaptic voltage
changes, firing/reset, synchronous one-step transmission, excitation,
inhibition, disabled connections, output lengths, statistics, invalid inputs,
CSV data, and Flask page/download routes. The Flask test client runs without
starting a separate web server.

### Verification results
- Final local verification: All 41 automated tests passed in 3.46 seconds using Python 3.14.0 and pytest 9.2.0 on Windows. The new interactive animation was also inspected in the browser.
- Initial implementation: 37 automated tests passed using Python 3.12 in
  the AI execution environment.
- Local Windows verification by the author: **37 tests passed in 2.47
  seconds** using the project's Python 3.14 virtual environment. The Flask
  application was opened in the browser and the controls, plots, statistics
  and educational content were inspected.
- Playback iteration: four additional Flask test cases verify that the
  embedded playback data exactly matches the numerical simulation for
  excitation, inhibition and disconnected presets, and that invalid input
  does not expose a playback panel. All **41 tests passed** in the AI
  execution environment (Python 3.12). JavaScript syntax and a simulated DOM
  smoke test also passed. The author should repeat the tests and check the
  new interactive playback in a real browser on Windows.

The automated Python tests verify the data and routes, not every aspect of
browser animation or layout.

## Troubleshooting

- `ModuleNotFoundError`: activate the correct virtual environment and install
  the listed requirements with that environment's Python.
- If the localhost page is unavailable, check that `python app.py` is still
  running and open the address printed in the terminal.
- If port 5000 is already occupied, stop the older Flask server or start
  this application with
  `python -m flask --app app run --port 5001`.
- If changing a slider does not change the results, click Run Simulation.
- Playback is intentionally slow. Use Step +1 ms or drag the playback time
  slider to explore long runs. If the animation controls are missing after
  an update, restart Flask and refresh the browser.
- If Git shows cache files or a virtual environment, verify that .gitignore
  excludes them; do not commit those generated directories.

This application uses Flask's development server bound to localhost and is
not intended for public production deployment.

## AI-assisted development

This project follows the README-driven approach required for Day 08. Before
generating code, the initial README describing the project was committed
and pushed (commit `d60aa31`).

The main implementation prompt asked ChatGPT to generate the complete
Interactive Neural Network Simulator based on the README, following its
scientific, functional, technical and user interface requirements, including
the simulation, Flask app, HTML/CSS/JavaScript, dependencies and tests.

ChatGPT helped implement the code, define adjustable parameter ranges and
presets, validate the mathematical model, design the interface, write and
execute the initial tests, and prepare installation and maintenance guidance.

After successfully running the original application and its 37 tests locally,
the author agreed to add an animated visualization of network activity.
ChatGPT assisted in implementing Play/Pause, step-by-step and timeline
controls, signal movement with a 1 ms synaptic delay, and additional tests.
No numerical simulation equations or preset values were changed in this
iteration.

The remaining steps are to verify the animation locally, request independent
peer feedback, and update the project and documentation based on that
feedback.

## Peer review

Please try running the application using the instructions in this repository.
If something is unclear, fails, or could be improved, open a GitHub Issue.
Feedback, responses and subsequent improvements will be documented here
after review.


## Day 09 - Controlled Inhibition Experiment

The project was extended with an interactive research lab for investigating
the effect of inhibitory synaptic strength on neuronal activity.

The new feature includes:

- 26 independent simulations with inhibitory weights from 0 to -25 mV.
- Controlled experimental conditions.
- Firing rate and mean membrane voltage graphs.
- A quantitative results table.
- CSV export of experimental results.
- 20 additional automated tests.

All 61 automated tests passed successfully on Windows using Python 3.14.

The original simulator and animation were preserved.

For the full scientific explanation, implementation details, and AI-assisted
development documentation, see [Day 09 documentation](DAY09.md).