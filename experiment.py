"""Controlled parameter sweep using the original LIF simulation.

Only the signed A-to-C inhibitory weight changes between trials.
All trials start from rest and use the same external current,
excitatory weights, duration and numerical model.
"""
import csv
import io
from dataclasses import replace

from simulation import NEURONS, PARAMETERS, Settings, network_statistics, parse_settings, simulate_network

FIXED_FIELDS = tuple(key for key in PARAMETERS if key != "weight_ac")
MAX_INHIBITION = abs(PARAMETERS["weight_ac"][0])
METRICS = (
    ("spike_count", "spike_count"),
    ("firing_rate", "firing_rate_hz"),
    ("mean_voltage", "mean_voltage_mv"),
    ("mean_isi", "mean_isi_ms"),
)


def parse_experiment_settings(values):
    """Validate the four fixed inputs; the inhibitory weight is swept."""
    return parse_settings({**{key: values.get(key) for key in FIXED_FIELDS}, "weight_ac": 0})


def fixed_settings(settings):
    """Return only the settings which remain constant in the sweep."""
    return {key: getattr(settings, key) for key in FIXED_FIELDS}


def run_inhibition_sweep(settings):
    """Run weights 0, -1, ..., -25 mV and return one summary per trial."""
    if not isinstance(settings, Settings):
        raise ValueError("Experiment settings must be a Settings object.")

    rows = []
    for magnitude in range(MAX_INHIBITION + 1):
        trial = replace(settings, weight_ac=-magnitude)
        result = simulate_network(trial)
        rows.append({
            "magnitude": magnitude,
            "weight_ac": -magnitude,
            "stats": network_statistics(result),
        })
    return rows


def summarize_sweep(rows):
    """Compare endpoints; do not assume the curve is monotonic."""
    baseline = rows[0]["stats"]["C"]["firing_rate"]
    strongest = rows[-1]["stats"]["C"]["firing_rate"]
    return {
        "baseline": baseline,
        "strongest": strongest,
        "change_hz": strongest - baseline,
        "reduction_pct": (baseline - strongest) / baseline * 100 if baseline > 0 else None,
        "a_rate": rows[0]["stats"]["A"]["firing_rate"],
        "b_rate": rows[0]["stats"]["B"]["firing_rate"],
    }


def export_sweep_csv(settings, rows):
    """Export fixed settings and all measured statistics, one row per trial.

    Missing mean ISI values are empty CSV fields, not zeros.
    """
    output = io.StringIO(newline="")
    headers = [
        "current_na", "weight_ab_mv", "weight_bc_mv", "duration_ms",
        "weight_ac_mv", "inhibition_magnitude_mv",
    ]
    headers += [f"{column}_{name}" for name in NEURONS for _, column in METRICS]
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([
            int(settings.current), int(settings.weight_ab), int(settings.weight_bc), int(settings.duration),
            row["weight_ac"], row["magnitude"],
            *(row["stats"][name][metric] for name in NEURONS for metric, _ in METRICS),
        ])
    return output.getvalue()
