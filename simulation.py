"""Scientific model for the three-neuron LIF network.

Time is measured in ms, voltage in mV, external current in nA and
synaptic weights in mV. These are effective, simplified connections.
"""
import csv
import io
import math
from dataclasses import dataclass
from statistics import mean

RESTING = -70.0
THRESHOLD = -55.0
RESET = -70.0
TAU = 10.0
RESISTANCE = 1.0
DT = 1.0
NEURONS = ("A", "B", "C")
COLORS = {"A": "#a78bfa", "B": "#38bdf8", "C": "#fb923c"}

# (minimum, maximum, default, label, unit)
PARAMETERS = {
    "current": (0, 60, 30, "External current to A", "nA"),
    "weight_ab": (0, 25, 18, "A to B · Excitatory", "mV"),
    "weight_bc": (0, 25, 18, "B to C · Excitatory", "mV"),
    "weight_ac": (-25, 0, 0, "A to C · Inhibitory", "mV"),
    "duration": (100, 2000, 500, "Simulation duration", "ms"),
}

PRESETS = {
    "excitation": {"current": 30, "weight_ab": 18, "weight_bc": 18, "weight_ac": 0, "duration": 500},
    "inhibition": {"current": 30, "weight_ab": 18, "weight_bc": 18, "weight_ac": -25, "duration": 500},
    "combined": {"current": 30, "weight_ab": 18, "weight_bc": 18, "weight_ac": -10, "duration": 500},
    "disconnected": {"current": 30, "weight_ab": 0, "weight_bc": 0, "weight_ac": 0, "duration": 500},
}


@dataclass(frozen=True)
class Settings:
    current: float = 30
    weight_ab: float = 18
    weight_bc: float = 18
    weight_ac: float = 0
    duration: int = 500

    def __post_init__(self):
        for key, (low, high, _, label, unit) in PARAMETERS.items():
            value = getattr(self, key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{label} must be a number.")
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{label} must be between {low} and {high} {unit}.")
            if int(value) != value:
                raise ValueError(f"{label} must be a whole number.")


def parse_settings(values):
    """Parse all controls from a request; reject missing/invalid values."""
    parsed = {}
    for key, (_, _, _, label, _) in PARAMETERS.items():
        try:
            parsed[key] = float(values[key])
        except (KeyError, TypeError, ValueError, OverflowError) as error:
            raise ValueError(f"Enter a valid number for {label}.") from error
    return Settings(**parsed)


def update_voltage(voltage, current=0.0, synaptic_input=0.0):
    """Perform one Euler step, then add the effective synaptic voltage jump."""
    return voltage + DT / TAU * (RESTING - voltage + RESISTANCE * current) + synaptic_input


def simulate_network(settings=None):
    """Return sample times, post-reset voltages and spike times for A, B, C.

    At t=0 each neuron is at rest. Each recorded sample is the state at
    the end of a 1 ms interval, so time runs from 1 to duration inclusive.
    A spike in interval t reaches its targets at t+1. All inputs depend
    only on the previous step, not on processing order.
    """
    if settings is None:
        settings = Settings()
    if not isinstance(settings, Settings):
        raise ValueError("Simulation settings must be a Settings object.")

    voltage = dict.fromkeys(NEURONS, RESTING)
    previous_spikes = dict.fromkeys(NEURONS, False)
    times = list(range(1, int(settings.duration) + 1))
    voltages = {name: [] for name in NEURONS}
    spikes = {name: [] for name in NEURONS}

    for time in times:
        synaptic_inputs = {
            "A": 0.0,
            "B": settings.weight_ab * previous_spikes["A"],
            "C": settings.weight_ac * previous_spikes["A"] + settings.weight_bc * previous_spikes["B"],
        }
        fired = {}
        next_voltage = {}
        for name in NEURONS:
            external_current = settings.current if name == "A" else 0.0
            candidate = update_voltage(voltage[name], external_current, synaptic_inputs[name])
            fired[name] = candidate >= THRESHOLD
            if fired[name]:
                spikes[name].append(time)
            next_voltage[name] = RESET if fired[name] else candidate
            voltages[name].append(next_voltage[name])
        voltage = next_voltage
        previous_spikes = fired

    return {"times": times, "voltages": voltages, "spikes": spikes}


def calculate_statistics(voltages, spikes, duration_ms):
    """Calculate spike count/rate and means from recorded samples."""
    intervals = [later - earlier for earlier, later in zip(spikes, spikes[1:])]
    return {
        "spike_count": len(spikes),
        "firing_rate": len(spikes) / (duration_ms / 1000) if duration_ms > 0 else 0.0,
        "mean_voltage": mean(voltages) if voltages else None,
        "mean_isi": mean(intervals) if intervals else None,
    }


def network_statistics(result):
    """Return statistics for every neuron, using the full simulation."""
    duration_ms = len(result["times"]) * DT
    return {
        name: calculate_statistics(result["voltages"][name], result["spikes"][name], duration_ms)
        for name in NEURONS
    }


def export_csv(result):
    """Export one row per simulated millisecond, with voltages and spike flags."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["time_ms"] + [f"voltage_{n}_mv" for n in NEURONS] + [f"spike_{n}" for n in NEURONS])
    spike_sets = {n: set(result["spikes"][n]) for n in NEURONS}
    for index, time in enumerate(result["times"]):
        writer.writerow([time] + [round(result["voltages"][n][index], 6) for n in NEURONS]
                        + [int(time in spike_sets[n]) for n in NEURONS])
    return output.getvalue()
