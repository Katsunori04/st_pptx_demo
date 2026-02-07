import streamlit as st

home = st.Page("pages/home.py", title="ホーム", icon=":material/home:", default=True)

pg = st.navigation([home])
pg.run()
