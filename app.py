import streamlit as st

st.set_page_config(page_title="ElectroMind AI", page_icon="⚡", layout="wide")
page = st.navigation([
    st.Page("views/motor.py", title="Motor diagnosis", icon="⚙️", default=True),
    st.Page("views/transformer.py", title="Transformer gas analysis", icon="🛢️"),
    st.Page("views/insulation.py", title="Insulation test (IR / PI)", icon="🧪"),
])
st.sidebar.caption("Decision support only. A qualified engineer must verify every result.")
page.run()
