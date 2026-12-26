"""Local Flask web interface. The numerical model lives in simulation.py."""
import base64
from dataclasses import asdict
from io import BytesIO
from threading import Lock

from flask import Flask, Response, render_template, request
from matplotlib.figure import Figure

from simulation import (
    COLORS, NEURONS, PARAMETERS, PRESETS, RESTING, THRESHOLD,
    Settings, export_csv, network_statistics, parse_settings, simulate_network,
)

from experiment import (
    FIXED_FIELDS, MAX_INHIBITION, export_sweep_csv, fixed_settings,
    parse_experiment_settings, run_inhibition_sweep, summarize_sweep,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
PLOT_LOCK = Lock()


def style_axis(ax):
    ax.set_facecolor("#111b2c")
    ax.tick_params(colors="#a8b8cd", labelsize=9, length=3)
    for spine in ax.spines.values():
        spine.set_color("#34445a")
    ax.grid(axis="y", color="#34445a", alpha=0.45)
    ax.set_axisbelow(True)


def figure_data(fig):
    """Return an embedded PNG without creating files or opening GUI windows."""
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=135, facecolor=fig.get_facecolor())
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def make_plots(result):
    """Plot all recorded samples and all spike events, not a synthetic waveform."""
    times = result["times"]
    end = times[-1]
    # A lock protects Matplotlib during simultaneous local browser requests.
    with PLOT_LOCK:
        figure = Figure(figsize=(8.4, 5.5), facecolor="#111b2c", layout="constrained")
        axes = figure.subplots(3, 1, sharex=True)
        lowest_voltage = min(min(result["voltages"][n]) for n in NEURONS)
        for ax, name in zip(axes, NEURONS):
            style_axis(ax)
            ax.plot([0] + times, [RESTING] + result["voltages"][name],
                    color=COLORS[name], lw=1.55)
            ax.axhline(THRESHOLD, color="#f87171", linestyle="--", lw=1)
            spikes = result["spikes"][name]
            if spikes:
                ax.scatter(spikes, [THRESHOLD] * len(spikes), color="#facc15",
                           s=13, zorder=5, linewidths=0)
            ax.set_ylabel(f"{name} (mV)", color=COLORS[name], weight="bold")
            ax.set_ylim(min(-76, lowest_voltage - 3), -50)
            ax.set_xlim(0, end)
        axes[-1].set_xlabel("Time (ms)", color="#d4deeb")
        voltage_plot = figure_data(figure)

        raster = Figure(figsize=(8.4, 2.35), facecolor="#111b2c", layout="constrained")
        ax = raster.subplots()
        style_axis(ax)
        ax.eventplot([result["spikes"][n] for n in NEURONS],
                     lineoffsets=[3, 2, 1], linelengths=0.66,
                     colors=[COLORS[n] for n in NEURONS], linewidths=1.3)
        ax.set_yticks([3, 2, 1], ["Neuron A", "Neuron B", "Neuron C"])
        ax.set_ylim(0.4, 3.6)
        ax.set_xlim(0, end)
        ax.set_xlabel("Time (ms)", color="#d4deeb")
        return voltage_plot, figure_data(raster)


@app.route("/", methods=["GET", "POST"])
def index():
    try:
        settings = parse_settings(request.form) if request.method == "POST" else Settings()
    except ValueError as error:
        return render_template("index.html", settings=asdict(Settings()), parameters=PARAMETERS,
                               presets=PRESETS, neurons=NEURONS, colors=COLORS,
                               error=str(error), stats=None), 400
    result = simulate_network(settings)
    stats = network_statistics(result)
    voltage_plot, raster_plot = make_plots(result)
    return render_template("index.html", settings=asdict(settings), parameters=PARAMETERS,
                           presets=PRESETS, neurons=NEURONS, colors=COLORS,
                           stats=stats, error=None, voltage_plot=voltage_plot,
                           raster_plot=raster_plot,
                           playback_result={**result, "resting_voltage": RESTING})


@app.get("/download")
def download():
    """Export exactly the settings used for the most recent displayed run."""
    try:
        settings = parse_settings(request.args)
    except ValueError as error:
        return str(error), 400
    return Response(export_csv(simulate_network(settings)), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=neural-network-results.csv"})


def make_sweep_plot(rows):
    """Draw the measured firing rate and voltage of C for each trial."""
    magnitudes = [row["magnitude"] for row in rows]
    rates = [row["stats"]["C"]["firing_rate"] for row in rows]
    voltages = [row["stats"]["C"]["mean_voltage"] for row in rows]
    with PLOT_LOCK:
        figure = Figure(figsize=(9, 5.3), facecolor="#111b2c", layout="constrained")
        rate_ax, voltage_ax = figure.subplots(2, 1, sharex=True)
        for ax in (rate_ax, voltage_ax):
            style_axis(ax)
            ax.set_xlim(-0.5, MAX_INHIBITION + 0.5)
        rate_ax.plot(magnitudes, rates, color=COLORS["C"], lw=2, marker="o", ms=4)
        rate_ax.set_ylim(-max(0.05, max(rates) * 0.035), max(1, max(rates) * 1.13))
        rate_ax.set_ylabel("C firing rate (Hz)", color=COLORS["C"], weight="bold")
        voltage_ax.plot(magnitudes, voltages, color="#b7a3ff", lw=2, marker="o", ms=4)
        voltage_ax.axhline(RESTING, color="#a8b8cd", ls="--", lw=1)
        voltage_ax.set_ylabel("C mean voltage (mV)", color="#b7a3ff", weight="bold")
        voltage_ax.set_xlabel("Magnitude of inhibitory weight (mV)", color="#d4deeb")
        voltage_ax.set_xticks(range(0, MAX_INHIBITION + 1, 5))
        return figure_data(figure)


@app.get("/experiment")
def inhibition_experiment():
    """A reproducible, read-only experiment with validated URL parameters."""
    fields = {key: PARAMETERS[key] for key in FIXED_FIELDS}
    try:
        settings = parse_experiment_settings(request.args) if request.args else Settings()
    except ValueError as error:
        return render_template("experiment.html", fixed=fixed_settings(Settings()),
                               fields=fields, rows=None, error=str(error),
                               max_inhibition=MAX_INHIBITION), 400

    rows = run_inhibition_sweep(settings)
    return render_template("experiment.html", fixed=fixed_settings(settings),
                           fields=fields, rows=rows, summary=summarize_sweep(rows),
                           plot=make_sweep_plot(rows), error=None,
                           max_inhibition=MAX_INHIBITION)


@app.get("/experiment/download")
def download_experiment():
    """Regenerate the same deterministic parameter sweep as a summary CSV."""
    try:
        settings = parse_experiment_settings(request.args)
    except ValueError as error:
        return str(error), 400
    rows = run_inhibition_sweep(settings)
    return Response(export_sweep_csv(settings, rows), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=inhibition-experiment.csv"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
