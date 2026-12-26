import streamlit as st
from src.tests_electrical import FAULTS, duval1

st.title("Transformer dissolved gas analysis")
st.caption("Duval Triangle 1, for mineral-oil transformers. Use it only when gas levels are abnormal or rising.")
with st.form("dga"):
    tag = st.text_input("Transformer tag", "TR-01")
    a, b, c = st.columns(3)
    ch4 = a.number_input("Methane CH4 (ppm)", min_value=0.0, value=None)
    c2h4 = b.number_input("Ethylene C2H4 (ppm)", min_value=0.0, value=None)
    c2h2 = c.number_input("Acetylene C2H2 (ppm)", min_value=0.0, value=None)
    abnormal = st.checkbox("Gas levels are above typical values or rising")
    go = st.form_submit_button("Analyse", type="primary")
if go:
    if None in (ch4, c2h4, c2h2) or ch4 + c2h4 + c2h2 == 0:
        st.error("Enter all three gas values. Use 0 only if the lab reports the gas as not detected.")
    elif not abnormal:
        st.info("Not classified. The triangle always names a fault, even for a healthy transformer. "
                "Compare with your lab or OEM limits and the previous sample first.")
    else:
        code = duval1(ch4, c2h4, c2h2)
        name, action = FAULTS[code]
        total = ch4 + c2h4 + c2h2
        (st.error if code in ("D2", "T3") else st.warning)(f"{tag}: {code}, {name}")
        st.write(action)
        st.write(f"CH4 {100*ch4/total:.1f}% · C2H4 {100*c2h4/total:.1f}% · C2H2 {100*c2h2/total:.1f}%")
