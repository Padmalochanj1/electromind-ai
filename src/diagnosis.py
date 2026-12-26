from statistics import mean
from typing import Any, Dict, List, Optional
import pandas as pd

def _imbalance(values: List[float]) -> Optional[float]:
    vals = [float(v) for v in values if v is not None]
    if len(vals) != 3:
        return None
    avg = mean(vals)
    if avg == 0:
        return None
    return max(abs(v - avg) for v in vals) / avg * 100.0

def diagnose_motor(x: Dict[str, Any]) -> Dict[str, Any]:
    volts = x.get("voltages_v", [])
    amps = x.get("currents_a", [])
    v_imb = _imbalance(volts)
    i_imb = _imbalance(amps)
    valid_amps = [float(a) for a in amps if a is not None]
    avg_i = mean(valid_amps) if len(valid_amps) == 3 else None
    fla = float(x.get("rated_current_a") or 0)
    # Overload is judged on the highest phase: an average can hide one hot winding.
    loading = (max(valid_amps) / fla * 100) if avg_i is not None and fla > 0 else None
    symptoms = set(x.get("symptoms", []))
    temp = float(x.get("temperature_c") or 0)
    load = float(x.get("load_pct") or 0)

    candidates = {}

    def add(name, score, reason):
        if name not in candidates:
            candidates[name] = {"fault": name, "score": 0, "reasons": []}
        candidates[name]["score"] = min(100, candidates[name]["score"] + score)
        candidates[name]["reasons"].append(reason)

    def lost(vals):
        v = [float(a) for a in vals if a is not None]
        return len(v) == 3 and max(v) > 0 and min(v) < 0.1 * max(v)

    if lost(volts) or lost(amps):
        add("Possible phase loss / open circuit", 95,
            "One or two phases read near zero while another is live. Stop and isolate as per site procedure; "
            "check fuses, breaker and contactor poles, cable and terminations. Rule out an instrument error.")

    rated_v = float(x.get("rated_voltage_v") or 0)
    live_v = [float(v) for v in volts if v is not None and float(v) > 0]
    if rated_v > 0 and len(live_v) == 3:
        dev = (mean(live_v) - rated_v) / rated_v * 100
        if abs(dev) > 5:
            add("Undervoltage at supply" if dev < 0 else "Overvoltage at supply",
                min(70, int(30 + abs(dev) * 3)),
                f"Average voltage is {dev:+.1f}% from rated voltage.")

    freq = float(x.get("frequency_hz") or 0)
    rated_f = float(x.get("rated_frequency_hz") or 50)
    if freq and abs(freq - rated_f) / rated_f > 0.02:
        add("Supply frequency deviation", 35,
            f"Measured {freq:.1f} Hz against {rated_f:.0f} Hz rated. On a VFD this may be intentional.")

    if v_imb is not None and v_imb >= 1.0:
        add("Supply voltage imbalance", min(65, int(25 + v_imb * 8)),
            f"Calculated phase-voltage deviation is {v_imb:.2f}% of average voltage. Verify at motor terminals under load.")
    if i_imb is not None and i_imb >= 10:
        add("Unequal phase current / possible electrical asymmetry", min(60, int(20 + i_imb)),
            f"Calculated phase-current deviation is {i_imb:.2f}% of average current. Check supply, connections and winding condition.")
    if loading is not None and loading > 100:
        add("Motor overload / excessive loading", min(75, int(30 + (loading - 100) * 1.2)),
            f"Highest phase current is {loading:.1f}% of entered nameplate full-load current.")
    if temp >= 90 or "Overheating" in symptoms:
        add("Thermal stress / inadequate cooling", 30 if temp < 90 else min(65, int(35 + (temp-90)*1.2)),
            f"Overheating is reported or surface temperature is {temp:.1f} °C. Compare with OEM limits and ambient conditions.")
    if "Excessive vibration" in symptoms or "Abnormal noise" in symptoms:
        add("Bearing or mechanical condition issue", 45,
            "Vibration/noise symptoms can be associated with bearing damage, misalignment, looseness or driven-equipment faults.")
    if "Low torque" in symptoms or "Slow acceleration" in symptoms:
        add("Low supply voltage / load or drive issue", 35,
            "Low torque or slow acceleration can result from voltage, load, connection or drive/control problems.")
    if "Motor trips" in symptoms:
        add("Protection operation requiring trip investigation", 35,
            "Retrieve the exact relay/overload/VFD trip code and event data before resetting or changing settings.")
    if "No-start / phase loss suspected" in symptoms:
        add("Possible phase loss / open circuit", 55,
            "No-start or phase-loss suspicion requires safe verification of all phases, fuses, contactor poles and connections.")
    if "Burning smell" in symptoms:
        add("Possible insulation or connection overheating", 55,
            "Burning smell is a warning condition. Stop and isolate according to site procedures; inspect only when safe.")

    ranked = sorted(candidates.values(), key=lambda z: z["score"], reverse=True)
    ranked = [{"fault": z["fault"], "score": z["score"], "reason": " ".join(z["reasons"])} for z in ranked]

    tests = [
        "Confirm the exact equipment nameplate, connection, duty, cooling method and OEM temperature/current limits.",
        "Check protection relay/VFD event history and preserve trip data before resetting.",
        "Measure all three phase-to-phase voltages and phase currents at the appropriate test point using approved procedures.",
        "Verify load, driven equipment condition, ventilation, cooling fan and air passages.",
        "If electrical asymmetry remains suspected, perform approved winding resistance, insulation and connection checks after isolation.",
        "If vibration/noise is present, perform a structured vibration and mechanical inspection."
    ]
    actions = [
        "Do not change overload, relay or VFD protection settings merely to stop repeated trips.",
        "Correct the verified cause: load, supply imbalance, loose/high-resistance connection, cooling restriction or mechanical defect as applicable.",
        "After corrective work, test under controlled conditions and record before/after measurements."
    ]
    missing = []
    if v_imb is None:
        missing.append("Three valid phase-to-phase voltage measurements.")
    if i_imb is None:
        missing.append("Three valid phase-current measurements.")
    if not x.get("symptoms"):
        missing.append("Specific symptoms, trip code and when the problem occurs.")
    if not x.get("operating_hours"):
        missing.append("Operating hours and recent maintenance / failure history.")
    if not x.get("load_pct"):
        missing.append("Actual load or driven-equipment operating condition.")

    return {
        "metrics": {
            "voltage_imbalance_pct": v_imb,
            "current_imbalance_pct": i_imb,
            "current_loading_pct": loading
        },
        "ranked_faults": ranked,
        "tests": tests,
        "actions": actions,
        "missing_data": missing
    }

def analyze_timeseries(df: pd.DataFrame, column: str, window: int = 20) -> Dict[str, Any]:
    series = pd.to_numeric(df[column], errors="coerce").dropna()
    if len(series) < max(5, window):
        raise ValueError(f"Need at least {max(5, window)} valid samples.")
    rolling_mean = series.shift(1).rolling(window, min_periods=window).mean()
    rolling_std = series.shift(1).rolling(window, min_periods=window).std().clip(lower=max(abs(series.mean()) * 0.005, 1e-9))
    z = ((series - rolling_mean) / rolling_std).abs()
    flagged = int((z > 3).sum())
    msg = (
        f"{flagged} point(s) exceeded a rolling 3-standard-deviation screening threshold. "
        "Review the time context, operating state and sensor quality; this is not a fault diagnosis."
        if flagged else
        "No points exceeded the selected rolling statistical threshold. This does not prove the equipment is healthy."
    )
    base = series.iloc[:window].mean()
    drift = float((series.iloc[-window:].mean() - base) / abs(base) * 100) if base else 0.0
    if abs(drift) >= 3:
        msg += (f" Drift: the last {window} samples average {drift:+.1f}% against the first {window}. "
                "Compare with load and ambient changes.")
    return {"latest": float(series.iloc[-1]), "flagged_count": flagged, "drift_pct": drift, "message": msg}

def build_report(readings: Dict[str, Any], result: Dict[str, Any]) -> str:
    lines = [
        "# ElectroMind AI — Diagnostic report",
        "",
        f"- Asset: {readings.get('asset_tag')}",
        f"- Generated (UTC): {__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()}",
        "- Status: Preliminary, unverified engineering assessment",
        "",
        "## Input summary",
        f"- Rated power: {readings.get('rated_kw')} kW",
        f"- Rated voltage: {readings.get('rated_voltage_v')} V",
        f"- Rated current: {readings.get('rated_current_a')} A",
        f"- Voltages: {readings.get('voltages_v')} V",
        f"- Currents: {readings.get('currents_a')} A",
        f"- Temperature: {readings.get('temperature_c')} °C",
        f"- Symptoms: {', '.join(readings.get('symptoms', []))}",
        "",
        f"- Frequency: {readings.get('frequency_hz')} Hz",
        f"- Load: {readings.get('load_pct')} %",
        f"- Ambient: {readings.get('ambient_c')} °C",
        "",
        "## Ranked hypotheses"
    ]
    for i, item in enumerate(result["ranked_faults"], 1):
        lines.append(f"{i}. **{item['fault']}** — heuristic score {item['score']}/100. {item['reason']}")
    lines += ["", "## Recommended checks"]
    lines += [f"{i}. {step}" for i, step in enumerate(result["tests"], 1)]
    lines += ["", "## Corrective guidance"]
    lines += [f"- {a}" for a in result["actions"]]
    lines += ["", "## Missing evidence"] + [f"- {m}" for m in result["missing_data"]]
    lines += ["", "## Safety and limitations",
              "This is a research prototype, not a protection system or substitute for OEM instructions, site procedures, qualified personnel or safe isolation.",
              "Scores are heuristic priorities, not calibrated probabilities. Verify every suspected fault before corrective action."]
    return "\n".join(lines)
