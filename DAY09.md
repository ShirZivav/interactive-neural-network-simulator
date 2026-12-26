# Day 09 — Inhibition Experiment

## Project extension

I extended the Interactive Neural Network Simulator from Day 08 with a
controlled parameter-sweep experiment. The original LIF model, simulation
controls, animation, plots, statistics, and CSV export remain available.

**Research question:** How does inhibitory synaptic strength influence the
firing rate of a downstream neuron?

## Run the experiment

From the existing project directory, activate the virtual environment if
necessary and run:

```powershell
python app.py
```

Open <http://127.0.0.1:5000>, then choose **Research lab** or **Open inhibition
experiment**. The latter copies the four fixed settings from the last
displayed simulator run. Unsaved slider changes do not affect the experiment.

The laboratory page runs an experiment with its default conditions on the
first visit. Edit the fixed conditions and click **Run Inhibition Experiment**
to repeat the sweep. View the plots and scroll the results table. Click
**Download Experiment CSV** to obtain the full summary data. Use **Simulator**
in the navigation to return to the original interface.

There are no additional required libraries or input files.

## Scientific design

The original feedforward network contains three LIF neurons: A excites B,
B excites C, and A has an abstract effective inhibitory pathway to C.
The independent variable is the signed A→C synaptic weight. The experiment
runs 26 independent simulations with weights 0, −1, −2, ..., −25 mV.

The external current to A, the A→B and B→C excitatory weights, and trial
duration are kept constant across all 26 runs. Each simulation begins at
the same resting potential and uses the existing 1 ms model time step.
The weight is signed because an inhibitory arrival subtracts a voltage
jump. The graphs use its positive magnitude on the horizontal axis.

The dependent variables plotted are Neuron C's firing rate and mean recorded
membrane voltage. The results table also shows upstream firing rates, C's
spike count and mean interspike interval (ISI). With no connections from C
back to A or B, changing A→C cannot affect their activity.

The firing rate is the number of spikes divided by trial duration in seconds.
The mean voltage includes immediate resets, so it need not change
monotonically with inhibition. A missing ISI (fewer than two spikes) is shown
as N/A and exported as an empty CSV field. The endpoint reduction is computed
as 100 × (baseline rate − final rate) / baseline rate, and is undefined when
the baseline rate is zero.

## Example results

For the default fixed conditions (30 nA, A→B = 18 mV, B→C = 18 mV,
500 ms per trial), computed results include:

| A→C weight (mV) | A firing rate (Hz) | B firing rate (Hz) | C spikes | C firing rate (Hz) |
|---:|---:|---:|---:|---:|
| 0 | 142 | 142 | 71 | 142 |
| −4 | 142 | 142 | 35 | 70 |
| −10 | 142 | 142 | 23 | 46 |
| −11 | 142 | 142 | 14 | 28 |
| −12 | 142 | 142 | 0 | 0 |
| −25 | 142 | 142 | 0 | 0 |

At these fixed settings, C does not fire at any tested weight from −12 to
−25 mV, while A and B retain their original firing rates. This is a result
of the simplified deterministic model, not a universal biological threshold
or a result from measured neural activity. Other fixed conditions can yield
different results. Points on the graphs represent independent trials; lines
connect the observed points as a visual guide.

Try setting external current to 0 nA: all three neurons remain silent,
and the relative reduction in C's firing rate is undefined because the
baseline rate is zero.

## Project files

- `experiment.py`: validates the fixed settings, creates a new Settings
  object for each inhibitory weight, calls the existing `simulate_network()`
  and `network_statistics()` functions, summarizes the endpoints, and
  exports trial-level CSV data.
- `app.py`: adds the `/experiment` and `/experiment/download` GET routes,
  using the same validated settings to reproduce the plotted and downloaded
  results. Matplotlib generates the two research plots.
- `templates/experiment.html`: research lab page with fixed conditions,
  plots, endpoint summary, results table, CSV link, and scientific guide.
- `templates/index.html`: adds links from the original simulator.
- `static/style.css`: adds responsive research lab styling.
- `test_experiment.py`: additional unit and Flask tests.

`simulation.py`, `static/script.js`, `static/playback.js`,
`test_simulation.py` and `requirements.txt` were not modified.

## Automated testing

Run the complete test suite from the project root:

```powershell
python -m pytest -v
```

This runs the 41 existing simulator tests and 20 new experiment test cases.
New coverage includes all signed weights, reuse of the existing numerical
model, unchanged upstream neurons, inhibition, zero input and baseline,
disabled excitation, validation, CSV contents, navigation and Flask routes.

The previous version passed 41 tests in 3.46 seconds on the author's Windows
computer (Python 3.14.0, pytest 9.2.0). The updated test suite passed all 61 tests in 8.05 seconds using Python
3.12 in the AI execution environment. The rendered graph was inspected;
local browser verification of the new feature is still required.

## AI assistance

After completing the Day 08 simulator, I worked with ChatGPT to plan a
controlled parameter sweep for Day 09. We chose to vary only the effective
inhibitory A→C connection, while keeping the original numerical model and
all other parameters constant. ChatGPT assisted with implementing the sweep,
the research lab interface, Matplotlib plots, CSV export, automated tests
and scientific documentation.

## Peer feedback

Day 09 requires two additional peer reviewers. Reviewers can run the project
using the root README and open GitHub Issues with feedback or questions.
Actual reviewer names, issues and changes can be recorded after review.
