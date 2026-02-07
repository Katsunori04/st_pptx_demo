import streamlit as st

home = st.Page("pages/home.py", title="ホーム", icon=":material/home:", default=True)
generate = st.Page(
    "pages/generate_slides.py",
    title="スライド生成",
    icon=":material/slideshow:",
)

pg = st.navigation([home, generate])
pg.run()
