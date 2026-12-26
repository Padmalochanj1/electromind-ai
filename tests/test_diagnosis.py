from src.diagnosis import diagnose_motor, analyze_timeseries
import pandas as pd

def test_voltage_imbalance_detected():
    x = {
        "rated_current_a": 100,
        "voltages_v": [415, 415, 390],
        "currents_a": [90, 91, 92],
        "temperature_c": 75,
        "load_pct": 80,
        "symptoms": []
    }
    result = diagnose_motor(x)
    assert result["metrics"]["voltage_imbalance_pct"] > 1
    assert any("voltage imbalance" in f["fault"].lower() for f in result["ranked_faults"])

def test_overload_hypothesis():
    x = {
        "rated_current_a": 100,
        "voltages_v": [415, 415, 415],
        "currents_a": [120, 122, 121],
        "temperature_c": 80,
        "load_pct": 120,
        "symptoms": ["High current"]
    }
    result = diagnose_motor(x)
    assert result["ranked_faults"][0]["fault"] == "Motor overload / excessive loading"

def test_timeseries_screening():
    df = pd.DataFrame({"current": [10, 10.1, 9.9, 10.0, 10.2, 10.1, 10.0, 10.1, 10.2, 50] * 3})
    result = analyze_timeseries(df, "current", 5)
    assert "flagged_count" in result

def test_phase_loss_detected():
    r = diagnose_motor({"rated_current_a": 102, "rated_voltage_v": 415,
                        "voltages_v": [415, 415, 415], "currents_a": [0, 150, 148]})
    assert r["ranked_faults"][0]["fault"].startswith("Possible phase loss")
    assert r["metrics"]["current_loading_pct"] > 140

def test_undervoltage_detected():
    r = diagnose_motor({"rated_voltage_v": 415, "voltages_v": [370, 371, 369]})
    assert any("Undervoltage" in f["fault"] for f in r["ranked_faults"])

def test_spike_flagged_with_small_window():
    df = pd.DataFrame({"a": [10, 10.1] * 30 + [500]})
    assert analyze_timeseries(df, "a", 5)["flagged_count"] == 1

def test_health_table():
    from src.health import assess_table, COLUMNS
    rows = [["ok", 100, 415, 415, 415, 415, 80, 81, 80, 60, 55, 1.0, 500, 40],
            ["bad", 100, 415, 415, 415, 415, 0, 120, 119, 60, 55, 1.0, 2, 40],
            ["blank", 100, 415] + [None] * 11]
    out = assess_table(pd.DataFrame(rows, columns=COLUMNS)).set_index("asset_tag")["condition"]
    assert out.to_dict() == {"ok": "Healthy", "bad": "Critical", "blank": "Insufficient data"}

def test_duval_and_insulation():
    from src.tests_electrical import duval1, insulation
    cases = [(99, 1, 0), (90, 10, 0), (60, 40, 0), (20, 80, 0), (80, 5, 15), (30, 30, 40), (50, 42, 8)]
    assert [duval1(*c) for c in cases] == ["PD", "T1", "T2", "T3", "D1", "D2", "DT"]
    assert insulation(2, 40, 5)["problems"]
    assert not insulation(500, 40, 5, 1500)["problems"]
