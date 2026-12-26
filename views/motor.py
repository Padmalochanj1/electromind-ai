import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from src.diagnosis import diagnose_motor, analyze_timeseries, build_report
from src.health import assess, assess_table, COLUMNS

st.set_page_config(page_title="ElectroMind AI", page_icon="⚡", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1250px;}
.hero {padding: 1.3rem 1.5rem; border-radius: 16px; background: linear-gradient(120deg,#10243a,#174b63); color: white;}
.hero h1 {color:white; margin-bottom:.25rem;}
.hero p {color:#d7e7ef; margin-bottom:0;}
.small-muted {color: #778899; font-size: .85rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>⚡ ElectroMind AI</h1>
  <p>Industrial Electrical Fault Intelligence & Predictive Maintenance — Research Prototype 0.1</p>
</div>
""", unsafe_allow_html=True)

st.warning(
    "Research prototype only. This version uses transparent engineering heuristics, not a trained "
    "public-dataset ML model. Verify all findings using approved procedures and qualified personnel. "
    "Never use this application to bypass protection, interlocks or safe isolation."
)

tab1, tab5, tab2, tab3, tab4 = st.tabs([
    "🔎 Motor diagnosis", "📋 Bulk health check", "📈 Trend analysis", "🗂️ Case history", "🧪 Research & datasets"
])

with tab1:
    st.subheader("Three-phase induction motor diagnosis")
    st.caption("Enter nameplate information and measurements. The pre-filled values are examples; replace them with your readings.")

    with st.form("motor_diagnosis"):
        c1, c2, c3 = st.columns(3)
        with c1:
            asset_tag = st.text_input("Asset tag", "MTR-001")
            rated_kw = st.number_input("Rated power (kW)", min_value=0.1, value=55.0, step=1.0)
            rated_voltage = st.number_input("Rated line voltage (V)", min_value=1.0, value=415.0, step=5.0)
            rated_current = st.number_input("Rated current (A)", min_value=0.1, value=102.0, step=1.0)
        with c2:
            vr = st.number_input("Voltage R (V)", min_value=0.0, value=415.0, step=1.0)
            vy = st.number_input("Voltage Y (V)", min_value=0.0, value=412.0, step=1.0)
            vb = st.number_input("Voltage B (V)", min_value=0.0, value=408.0, step=1.0)
            temperature = st.number_input("Motor surface temperature (°C)", min_value=0.0, value=88.0, step=1.0)
        with c3:
            ir = st.number_input("Current R (A)", min_value=0.0, value=108.0, step=1.0)
            iy = st.number_input("Current Y (A)", min_value=0.0, value=105.0, step=1.0)
            ib = st.number_input("Current B (A)", min_value=0.0, value=111.0, step=1.0)
            load_pct = st.number_input("Estimated load (%)", min_value=0.0, max_value=200.0, value=90.0, step=5.0)
        c4, c5, c6 = st.columns(3)
        with c4:
            symptom = st.multiselect(
                "Observed symptoms",
                ["Overheating", "High current", "Motor trips", "Low torque",
                 "Excessive vibration", "Abnormal noise", "Slow acceleration",
                 "Burning smell", "No-start / phase loss suspected"],
                default=["Overheating", "High current"]
            )
        with c5:
            pf = st.number_input("Power factor (optional)", min_value=0.0, max_value=1.0, value=0.86, step=0.01)
            frequency = st.number_input("Supply frequency (Hz)", min_value=1.0, value=50.0, step=1.0)
        with c6:
            operating_hours = st.number_input("Operating hours (optional)", min_value=0.0, value=0.0, step=100.0)
            ambient = st.number_input("Ambient temperature (°C)", min_value=-10.0, max_value=80.0, value=35.0, step=1.0)

        st.markdown("**Condition readings** (leave blank if not measured)")
        h1, h2, h3 = st.columns(3)
        bearing_t = h1.number_input("Bearing temperature (°C)", min_value=0.0, value=None)
        vib = h2.number_input("Vibration (mm/s RMS)", min_value=0.0, value=None)
        ir_m = h3.number_input("Insulation resistance (MΩ)", min_value=0.0, value=None,
                               help="Measure only after isolation. Temperature correction uses ambient, so test a cold motor.")

        submitted = st.form_submit_button("Analyse motor", type="primary", width="stretch")

    if submitted:
        readings = {
            "asset_tag": asset_tag, "rated_kw": rated_kw,
            "rated_voltage_v": rated_voltage, "rated_current_a": rated_current,
            "voltages_v": [vr, vy, vb], "currents_a": [ir, iy, ib],
            "temperature_c": temperature, "load_pct": load_pct,
            "symptoms": symptom, "power_factor": pf,
            "frequency_hz": frequency, "operating_hours": operating_hours,
            "ambient_c": ambient, "bearing_temp_c": bearing_t,
            "vibration_mm_s": vib, "ir_mohm": ir_m, "winding_temp_c": ambient
        }
        result = diagnose_motor(readings)
        st.session_state["last_result"] = result
        st.session_state["last_readings"] = readings
        st.session_state.setdefault("cases", [])
        st.session_state["cases"].append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "asset_tag": asset_tag,
            "symptoms": ", ".join(symptom),
            "top_hypothesis": result["ranked_faults"][0]["fault"] if result["ranked_faults"] else "Insufficient evidence",
            "status": "Unverified"
        })

    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        readings = st.session_state["last_readings"]
        st.divider()
        health = assess(readings)
        st.subheader(f"Motor health: {readings['asset_tag']}")
        banner = {"Critical": st.error, "Watch": st.warning, "Healthy": st.success}.get(health["condition"], st.info)
        score = "" if health["score"] is None else f" · score {health['score']}/100"
        banner(f"{health['condition']}{score} · {health['coverage']} checks done")
        st.dataframe(pd.DataFrame(health["checks"]), hide_index=True, width="stretch")
        st.caption("Screening against general limits. Unmeasured items are not checked.")
        st.subheader("Diagnostic assessment")
        st.info("The ranking below is a heuristic prioritisation score, not a calibrated probability or confirmed diagnosis.")
        m1, m2, m3 = st.columns(3)
        m1.metric("Voltage imbalance", f'{result["metrics"]["voltage_imbalance_pct"]:.2f}%' if result["metrics"]["voltage_imbalance_pct"] is not None else "N/A")
        m2.metric("Current imbalance", f'{result["metrics"]["current_imbalance_pct"]:.2f}%' if result["metrics"]["current_imbalance_pct"] is not None else "N/A")
        m3.metric("Highest phase current / FLA", f'{result["metrics"]["current_loading_pct"]:.1f}%' if result["metrics"]["current_loading_pct"] is not None else "N/A")

        st.markdown("#### Ranked fault hypotheses")
        if not result["ranked_faults"]:
            st.warning("Insufficient information to rank a fault. Obtain additional measurements.")
        for idx, item in enumerate(result["ranked_faults"], start=1):
            with st.container(border=True):
                left, right = st.columns([4,1])
                left.markdown(f"**{idx}. {item['fault']}**")
                left.write(item["reason"])
                right.metric("Priority score", f'{item["score"]}/100')
                st.caption("Score is an internal rule-based ranking, not fault probability.")

        st.markdown("#### Recommended diagnostic sequence")
        for i, step in enumerate(result["tests"], 1):
            st.write(f"{i}. {step}")
        st.markdown("#### Corrective guidance")
        for action in result["actions"]:
            st.write(f"• {action}")
        st.markdown("#### Missing / useful evidence")
        for item in result["missing_data"]:
            st.write(f"• {item}")

        report = build_report(readings, result)
        report += f"\n\n## Health screening\n{health['condition']} ({health['coverage']} checks done)\n"
        report += "\n".join(f"- {c['check']}: {c['value']} - {c['status']}" for c in health["checks"])
        st.download_button(
            "⬇️ Download diagnostic report (Markdown)",
            data=report,
            file_name="electromind_" + "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in readings["asset_tag"]) + "_report.md",
            mime="text/markdown"
        )

with tab5:
    st.subheader("Check many motors from one file")
    st.write("Download the template, fill one row per motor in Excel, save as CSV and upload it.")
    example = "MTR-001,102,415,415,412,408,108,105,111,88,70,2.1,200,35"
    st.download_button("Download template", ",".join(COLUMNS) + "\n" + example + "\n",
                       "motor_readings_template.csv", "text/csv")
    bulk = st.file_uploader("Upload motor readings CSV", type=["csv"], key="bulk_csv")
    if bulk:
        try:
            out = assess_table(pd.read_csv(bulk))
            st.dataframe(out, hide_index=True, width="stretch")
            st.download_button("Download results", out.to_csv(index=False), "motor_health.csv", "text/csv")
        except Exception as exc:
            st.error(f"Could not process file: {exc}")

with tab2:
    st.subheader("Time-series trend and anomaly screening")
    st.write("Upload a CSV containing a timestamp column and one or more numeric measurement columns, such as current, temperature or vibration.")
    uploaded = st.file_uploader("Upload trend CSV", type=["csv"], key="trend_csv")
    if uploaded:
        try:
            df = pd.read_csv(uploaded)
            st.write("Data preview", df.head(10))
            numeric_cols = df.select_dtypes(include="number").columns.tolist()
            if not numeric_cols:
                st.error("No numeric measurement columns found.")
            else:
                selected = st.selectbox("Measurement to analyse", numeric_cols)
                window = st.slider("Rolling window (samples)", 5, 100, 20)
                trend = analyze_timeseries(df, selected, window)
                a, b, c = st.columns(3)
                a.metric("Samples", len(df))
                b.metric("Latest value", f'{trend["latest"]:.3f}')
                c.metric("Flagged points", trend["flagged_count"])
                st.line_chart(df[selected])
                st.metric("Drift, last vs first window", f'{trend["drift_pct"]:+.1f}%')
                st.markdown("#### Screening result")
                st.write(trend["message"])
                st.caption("This is basic statistical screening, not a validated remaining-useful-life or failure forecast.")
        except Exception as exc:
            st.error(f"Could not process CSV: {exc}")
    else:
        st.info("No CSV uploaded. A sample template is available in the repository at data/sample_motor_trend.csv.")

with tab3:
    st.subheader("Session case history")
    cases = st.session_state.get("cases", [])
    if cases:
        case_df = pd.DataFrame(cases)
        st.dataframe(case_df, width="stretch", hide_index=True)
        st.download_button("Export session cases CSV", case_df.to_csv(index=False), "electromind_cases.csv", "text/csv")
    else:
        st.info("No cases in this session yet. Run a motor diagnosis to create a case.")
    st.caption("Prototype limitation: session history is temporary and is cleared when the app session resets. Persistent database storage is planned for a later version.")

with tab4:
    st.subheader("Research status and public-data training")
    st.markdown("""
    **Current status**
    - Diagnostic UI: implemented
    - Engineering heuristic engine: implemented
    - CSV trend screening: implemented
    - Public dataset ingestion: scaffold / pending dataset-specific adapters
    - Trained ML model: not yet included
    - Plant data integration: future phase

    **Recommended first benchmark datasets**
    - CWRU bearing dataset
    - Paderborn University bearing dataset
    - Public three-phase motor fault datasets with documented voltage/current channels

    **Research rule:** keep each source dataset's licence, original labels, sampling rate, equipment identity,
    operating condition and train/test grouping. Do not randomly split adjacent signal windows from the same
    physical run across training and testing.
    """)
    st.markdown("#### Training data contract")
    st.code("dataset_id, asset_id, run_id, timestamp, operating_condition, feature_1, feature_2, ..., fault_label", language="text")
    st.info("The training script and dataset adapter interface will be added as the next research milestone. No synthetic or placeholder records are presented as measured public data.")
