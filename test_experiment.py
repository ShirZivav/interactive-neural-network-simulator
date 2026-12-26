"""Test the controlled parameter sweep and its Flask interface."""
import csv
import io
from dataclasses import replace

import pytest

from app import app
from experiment import (
    FIXED_FIELDS, MAX_INHIBITION, METRICS, export_sweep_csv,
    fixed_settings, parse_experiment_settings, run_inhibition_sweep, summarize_sweep,
)
from simulation import NEURONS, RESTING, Settings, network_statistics, simulate_network


@pytest.fixture(scope="module")
def default_sweep():
    return run_inhibition_sweep(Settings())


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    return app.test_client()


def test_sweep_covers_all_inhibitory_weights(default_sweep):
    assert len(default_sweep) == 26
    assert [r["weight_ac"] for r in default_sweep] == list(range(0, -26, -1))
    assert [r["magnitude"] for r in default_sweep] == list(range(26))


def test_each_trial_matches_original_simulation():
    settings = Settings(current=44, weight_ab=10, weight_bc=11, weight_ac=-16, duration=100)
    rows = run_inhibition_sweep(settings)
    for row in rows:
        expected = network_statistics(simulate_network(replace(settings, weight_ac=row["weight_ac"])))
        assert row["stats"] == expected
    assert settings.weight_ac == -16  # The input settings were not mutated.


def test_upstream_neurons_stay_constant(default_sweep):
    for name in ("A", "B"):
        assert all(r["stats"][name] == default_sweep[0]["stats"][name] for r in default_sweep)


def test_default_inhibition_suppresses_neuron_c(default_sweep):
    assert default_sweep[0]["stats"]["C"]["spike_count"] == 71
    assert default_sweep[0]["stats"]["C"]["firing_rate"] == pytest.approx(142)
    assert default_sweep[10]["stats"]["C"]["spike_count"] == 23
    assert default_sweep[-1]["stats"]["C"]["spike_count"] == 0
    assert default_sweep[-1]["stats"]["C"]["mean_isi"] is None


def test_summary_endpoint_comparison(default_sweep):
    summary = summarize_sweep(default_sweep)
    assert summary["baseline"] == 142
    assert summary["strongest"] == 0
    assert summary["change_hz"] == -142
    assert summary["reduction_pct"] == 100


def test_zero_current_has_no_spikes():
    rows = run_inhibition_sweep(Settings(current=0, duration=100))
    for row in rows:
        for name in NEURONS:
            assert row["stats"][name]["spike_count"] == 0
            assert row["stats"][name]["mean_voltage"] == pytest.approx(RESTING)
            assert row["stats"][name]["mean_isi"] is None
    assert summarize_sweep(rows)["reduction_pct"] is None


def test_disabled_excitation_keeps_output_silent():
    rows = run_inhibition_sweep(Settings(weight_bc=0, duration=100))
    assert all(r["stats"]["C"]["spike_count"] == 0 for r in rows)
    assert summarize_sweep(rows)["reduction_pct"] is None


def test_experiment_settings_validate_fixed_fields():
    config = fixed_settings(Settings(current=44, weight_ab=10, weight_bc=11, duration=100))
    parsed = parse_experiment_settings({**config, "weight_ac": -19})
    assert fixed_settings(parsed) == config
    assert parsed.weight_ac == 0
    assert set(config) == set(FIXED_FIELDS)


@pytest.mark.parametrize("values", [
    {},
    {**fixed_settings(Settings()), "current": 61},
    {**fixed_settings(Settings()), "weight_ab": -1},
    {**fixed_settings(Settings()), "weight_bc": "nan"},
    {**fixed_settings(Settings()), "duration": 100.5},
])
def test_experiment_rejects_invalid_settings(values):
    with pytest.raises(ValueError):
        parse_experiment_settings(values)


def test_experiment_csv_preserves_all_trial_results(default_sweep):
    csv_rows = list(csv.DictReader(io.StringIO(export_sweep_csv(Settings(), default_sweep))))
    assert len(csv_rows) == 26
    for csv_row, row in zip(csv_rows, default_sweep):
        assert int(csv_row["inhibition_magnitude_mv"]) == row["magnitude"]
        assert int(csv_row["weight_ac_mv"]) == row["weight_ac"]
        assert float(csv_row["current_na"]) == 30
        assert float(csv_row["weight_ab_mv"]) == 18
        assert float(csv_row["weight_bc_mv"]) == 18
        assert float(csv_row["duration_ms"]) == 500
        for name in NEURONS:
            for metric, column in METRICS:
                value = row["stats"][name][metric]
                exported = csv_row[f"{column}_{name}"]
                if value is None:
                    assert exported == ""
                else:
                    assert float(exported) == pytest.approx(value)


def test_experiment_is_linked_from_simulator(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b'href="/experiment"' in response.data
    assert b"Open inhibition experiment" in response.data


def test_experiment_homepage(client):
    response = client.get("/experiment")
    assert response.status_code == 200
    assert b"Inhibition experiment" in response.data
    assert response.data.count(b"data-weight=") == 26
    assert b"142.00" in response.data
    assert b"100.0% reduction" in response.data
    assert b"data:image/png;base64," in response.data


def test_experiment_zero_baseline_page(client):
    config = fixed_settings(Settings(current=0, duration=100))
    response = client.get("/experiment", query_string=config)
    assert response.status_code == 200
    assert b"Relative change N/A: baseline is zero" in response.data
    assert response.data.count(b'data-weight=') == 26


def test_invalid_experiment_page_has_no_data(client):
    response = client.get("/experiment", query_string={**fixed_settings(Settings()), "duration": 99})
    assert response.status_code == 400
    assert b"Check your parameters" in response.data
    assert b"data-weight=" not in response.data
    assert b"Download Experiment CSV" not in response.data


def test_experiment_download_matches_custom_run(client):
    settings = Settings(current=44, weight_ab=10, weight_bc=11, duration=100)
    response = client.get("/experiment/download", query_string=fixed_settings(settings))
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment" in response.headers["Content-Disposition"]
    assert response.get_data(as_text=True) == export_sweep_csv(settings, run_inhibition_sweep(settings))


def test_experiment_download_requires_valid_settings(client):
    assert client.get("/experiment/download").status_code == 400
