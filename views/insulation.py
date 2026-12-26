import streamlit as st
from src.tests_electrical import insulation

st.title("Motor and generator insulation test")
st.caption("IEEE 43 based screening of winding insulation. Test only after isolation, and discharge the winding afterwards.")
kinds = {"Random-wound, below 1 kV": 5.0, "Form-wound, made after about 1970": 100.0, "Older windings (rated kV + 1)": None}
kind = st.selectbox("Winding type", list(kinds))
kv = st.number_input("Rated voltage (kV)", min_value=0.1, value=0.415)
r1 = st.number_input("IR at 1 minute (MΩ)", min_value=0.0, value=None)
r10 = st.number_input("IR at 10 minutes (MΩ, optional)", min_value=0.0, value=None)
temp = st.number_input("Winding temperature (°C)", min_value=0.0, max_value=120.0, value=30.0)
if st.button("Analyse", type="primary"):
    if r1 is None:
        st.error("Enter the 1-minute reading.")
    else:
        res = insulation(r1, temp, kinds[kind] or kv + 1, r10)
        st.metric("IR corrected to 40 °C (approx.)", f"{res['r40']:.1f} MΩ")
        if res["pi"] is not None:
            st.metric("Polarisation index", f"{res['pi']:.2f}")
        for p in res["problems"]:
            st.error(p)
        if not res["problems"]:
            st.success("No problem found in the values entered. Compare with earlier tests for a trend.")
