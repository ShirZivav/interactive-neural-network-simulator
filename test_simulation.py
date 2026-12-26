"""Automated tests for the numerical model and the local Flask interface."""
import csv
import io
import json
from dataclasses import asdict

import pytest

from simulation import (
    NEURONS, PRESETS, RESTING, RESET, Settings, calculate_statistics,
    export_csv, network_statistics, parse_settings, simulate_network, update_voltage,
)
from app import app


def test_resting_potential():
    assert update_voltage(RESTING) == pytest.approx(RESTING)


@pytest.mark.parametrize("voltage,expected", [(-60, -61), (-80, -79)])
def test_membrane_leak(voltage, expected):
    assert update_voltage(voltage) == pytest.approx(expected)


@pytest.mark.parametrize("current,expected", [(10, -69), (-10, -71)])
def test_external_current(current, expected):
    assert update_voltage(RESTING, current) == pytest.approx(expected)


def test_synaptic_voltage_jump():
    assert update_voltage(RESTING, 0, 10) == pytest.approx(-60)
    assert update_voltage(RESTING, 0, -10) == pytest.approx(-80)


def test_no_stimulation():
    result = simulate_network(Settings(current=0, duration=100))
    assert all(result["spikes"][n] == [] for n in NEURONS)
    assert all(result["voltages"][n] == [RESTING] * 100 for n in NEURONS)


def test_threshold_spike_and_reset():
    result = simulate_network(Settings(current=30, duration=100))
    assert result["spikes"]["A"][0] == 7
    # Time 7 ms is sample index 6.
    assert result["voltages"]["A"][6] == RESET
    assert result["voltages"]["A"][5] < -55


def test_one_step_synaptic_delay():
    result = simulate_network(Settings(duration=100))
    assert result["spikes"]["A"][0] == 7
    assert result["spikes"]["B"][0] == 8
    assert result["spikes"]["C"][0] == 9
    assert result["voltages"]["B"][:7] == [RESTING] * 7
    assert result["spikes"]["B"] == [t + 1 for t in result["spikes"]["A"] if t + 1 <= 100]


def test_excitatory_connections_promote_firing():
    connected = simulate_network(Settings(**PRESETS["excitation"]))
    disconnected = simulate_network(Settings(**PRESETS["disconnected"]))
    assert len(connected["spikes"]["B"]) > len(disconnected["spikes"]["B"])
    assert len(connected["spikes"]["C"]) > len(disconnected["spikes"]["C"])


def test_inhibitory_connection_suppresses_output():
    excited = simulate_network(Settings(**PRESETS["excitation"]))
    inhibited = simulate_network(Settings(**PRESETS["inhibition"]))
    assert excited["spikes"]["A"] == inhibited["spikes"]["A"]
    assert excited["spikes"]["B"] == inhibited["spikes"]["B"]
    assert len(excited["spikes"]["C"]) > 0
    assert inhibited["spikes"]["C"] == []


def test_combined_preset_has_intermediate_activity():
    excited = simulate_network(Settings(**PRESETS["excitation"]))
    combined = simulate_network(Settings(**PRESETS["combined"]))
    inhibited = simulate_network(Settings(**PRESETS["inhibition"]))
    assert len(inhibited["spikes"]["C"]) < len(combined["spikes"]["C"]) < len(excited["spikes"]["C"])


def test_disabled_connections():
    result = simulate_network(Settings(**PRESETS["disconnected"]))
    assert result["spikes"]["A"]
    for name in ("B", "C"):
        assert result["spikes"][name] == []
        assert all(v == RESTING for v in result["voltages"][name])


def test_disabled_b_to_c_only():
    result = simulate_network(Settings(weight_bc=0, weight_ac=0, duration=100))
    assert result["spikes"]["B"]
    assert result["spikes"]["C"] == []


def test_output_consistency():
    result = simulate_network(Settings(duration=100))
    assert result["times"] == list(range(1, 101))
    for name in NEURONS:
        assert len(result["voltages"][name]) == 100
        assert all(time in result["times"] for time in result["spikes"][name])
        assert all(result["voltages"][name][time - 1] == RESET
                   for time in result["spikes"][name])


def test_activity_statistics():
    stats = calculate_statistics([-70, -60, -65], [100, 200, 400], 1000)
    assert stats["spike_count"] == 3
    assert stats["firing_rate"] == pytest.approx(3)
    assert stats["mean_voltage"] == pytest.approx(-65)
    assert stats["mean_isi"] == pytest.approx(150)


@pytest.mark.parametrize("spikes", [[], [1]])
def test_undefined_isi(spikes):
    stats = calculate_statistics([-70], spikes, 100)
    assert stats["mean_isi"] is None
    assert stats["firing_rate"] == pytest.approx(len(spikes) * 10)


def test_network_statistics_from_real_result():
    stats = network_statistics(simulate_network(Settings()))
    assert stats["A"]["spike_count"] == 71
    assert stats["A"]["firing_rate"] == pytest.approx(142)
    assert stats["A"]["mean_isi"] == pytest.approx(7)


@pytest.mark.parametrize("overrides", [
    {"current": -1}, {"current": 61}, {"current": float("nan")},
    {"weight_ab": -1}, {"weight_bc": 26}, {"weight_ac": 1},
    {"duration": 2001}, {"duration": 99}, {"duration": 100.5},
])
def test_invalid_settings(overrides):
    with pytest.raises(ValueError):
        Settings(**overrides)


@pytest.mark.parametrize("values", [{}, {**asdict(Settings()), "current": "hello"},
                                    {**asdict(Settings()), "duration": "inf"}])
def test_invalid_request_values(values):
    with pytest.raises(ValueError):
        parse_settings(values)


def test_csv_exports_actual_spikes_and_voltage():
    result = simulate_network(Settings(duration=100))
    rows = list(csv.DictReader(io.StringIO(export_csv(result))))
    assert len(rows) == 100
    assert set(rows[0]) == {"time_ms", "voltage_A_mv", "voltage_B_mv", "voltage_C_mv",
                            "spike_A", "spike_B", "spike_C"}
    for name in NEURONS:
        assert [int(r["time_ms"]) for r in rows if int(r[f"spike_{name}"])] == result["spikes"][name]
        assert [float(r[f"voltage_{name}_mv"]) for r in rows] == pytest.approx(result["voltages"][name], abs=1e-6)


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    return app.test_client()


def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Simulation results" in response.data
    assert response.data.count(b"data:image/png;base64,") == 2


def test_web_preset(client):
    response = client.post("/", data=PRESETS["inhibition"])
    assert response.status_code == 200
    # The output neuron's rendered card actually shows zero recorded spikes.
    card_c = response.data.split(b'data-neuron="C"')[1].split(b"</article>")[0]
    assert b'data-field="spike_count">0<' in card_c
    assert b"N/A" in card_c


def test_web_rejects_invalid_input(client):
    response = client.post("/", data={**PRESETS["excitation"], "duration": "99999"})
    assert response.status_code == 400
    assert b"Check your parameters" in response.data


def test_download_route(client):
    response = client.get("/download", query_string=PRESETS["combined"])
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    result = simulate_network(Settings(**PRESETS["combined"]))
    assert response.get_data(as_text=True) == export_csv(result)


def test_download_rejects_invalid_settings(client):
    assert client.get("/download").status_code == 400

def get_playback_data(response):
    """Extract the JSON that will be consumed by the browser animation."""
    html = response.get_data(as_text=True)
    payload = html.split('<script id="playback-data" type="application/json">', 1)[1].split("</script>", 1)[0]
    return json.loads(payload)


@pytest.mark.parametrize("preset", ["excitation", "inhibition", "disconnected"])
def test_playback_matches_simulation(client, preset):
    settings = Settings(**PRESETS[preset])
    response = client.post("/", data=asdict(settings))
    assert response.status_code == 200
    assert get_playback_data(response) == {
        **simulate_network(settings), "resting_voltage": RESTING
    }
    assert b'id="play-toggle"' in response.data
    assert b'id="play-time"' in response.data
    assert b'/static/playback.js' in response.data


def test_playback_unavailable_for_invalid_input(client):
    response = client.post("/", data={**PRESETS["excitation"], "duration": 5})
    assert response.status_code == 400
    assert b'id="playback-data"' not in response.data
    assert b'id="play-toggle"' not in response.data
