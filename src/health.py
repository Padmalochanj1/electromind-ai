"""Motor health screening. Limits are general guides: replace with OEM / site limits."""
import pandas as pd
from src.diagnosis import diagnose_motor

COLUMNS = ["asset_tag", "rated_current_a", "rated_voltage_v", "v_r", "v_y", "v_b", "i_r", "i_y", "i_b",
           "temperature_c", "bearing_temp_c", "vibration_mm_s", "ir_mohm", "winding_temp_c"]
TOTAL = 8


def _num(v):
    return None if v is None or pd.isna(v) or v == "" else float(v)


def assess(x):
    m = diagnose_motor(x)["metrics"]
    checks = []

    def check(name, value, warn, crit, unit, low_is_bad=False):
        if value is None:
            return
        bad = (lambda lim: value < lim) if low_is_bad else (lambda lim: value > lim)
        status = "Critical" if bad(crit) else "Watch" if bad(warn) else "OK"
        checks.append({"check": name, "value": f"{value:.1f} {unit}", "status": status,
                       "limits": f"watch {'<' if low_is_bad else '>'}{warn}, critical {'<' if low_is_bad else '>'}{crit}"})

    check("Highest phase current / FLA", m["current_loading_pct"], 100, 110, "%")
    check("Current imbalance", m["current_imbalance_pct"], 5, 10, "%")
    check("Voltage imbalance", m["voltage_imbalance_pct"], 1, 5, "%")
    volts = [v for v in x.get("voltages_v", []) if v is not None]
    rated_v = x.get("rated_voltage_v")
    if len(volts) == 3 and rated_v:
        check("Voltage deviation", abs(sum(volts) / 3 - rated_v) / rated_v * 100, 5, 10, "%")
    check("Surface temperature", x.get("temperature_c"), 90, 105, "°C")
    check("Bearing temperature", x.get("bearing_temp_c"), 80, 95, "°C")
    # ISO 10816-3 group 2 (15-300 kW), rigid foundation
    check("Vibration velocity RMS", x.get("vibration_mm_s"), 2.8, 4.5, "mm/s")
    ir = x.get("ir_mohm")
    if ir is not None:
        t = x.get("winding_temp_c")
        t = 30 if t is None else t
        # IEEE 43: correct to 40 °C; 5 MΩ minimum for random-wound LV windings
        check("Insulation resistance at 40 °C", ir * 0.5 ** ((40 - t) / 10), 100, 5, "MΩ", low_is_bad=True)

    for amps in (x.get("currents_a", []), x.get("voltages_v", [])):
        a = [v for v in amps if v is not None]
        if len(a) == 3 and max(a) > 0 and min(a) < 0.1 * max(a):
            checks.append({"check": "Phase presence", "value": str(a), "status": "Critical", "limits": "all phases live"})
    if "Burning smell" in x.get("symptoms", []):
        checks.append({"check": "Burning smell", "value": "reported", "status": "Critical", "limits": "none"})

    crit = sum(c["status"] == "Critical" for c in checks)
    watch = sum(c["status"] == "Watch" for c in checks)
    score = max(0, 100 - 35 * crit - 10 * watch)
    core = m["current_loading_pct"] is not None and m["voltage_imbalance_pct"] is not None
    if crit:
        condition, score = "Critical", min(score, 40)
    elif watch:
        condition, score = "Watch", min(score, 80)
    elif not core:
        condition, score = "Insufficient data", None
    else:
        condition = "Healthy"
    done = len({c["check"] for c in checks} - {"Phase presence", "Burning smell"})
    return {"condition": condition, "score": score, "checks": checks, "coverage": f"{done} of {TOTAL}"}


def assess_table(df):
    missing = [c for c in COLUMNS[:9] if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    rows = []
    for _, r in df.iterrows():
        x = {k: _num(r.get(k)) for k in COLUMNS[1:]}
        x["voltages_v"] = [x["v_r"], x["v_y"], x["v_b"]]
        x["currents_a"] = [x["i_r"], x["i_y"], x["i_b"]]
        a = assess(x)
        issues = "; ".join(f"{c['check']} {c['value']}" for c in a["checks"] if c["status"] != "OK")
        rows.append({"asset_tag": r["asset_tag"], "condition": a["condition"], "health_score": a["score"],
                     "checks_done": a["coverage"], "issues": issues})
    order = {"Critical": 0, "Watch": 1, "Insufficient data": 2, "Healthy": 3}
    return pd.DataFrame(rows).sort_values("condition", key=lambda s: s.map(order), kind="stable")
