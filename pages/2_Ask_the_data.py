import streamlit as st
from askdata import connect, ask, explain, run_sql

# ---- Fixed settings (not shown in the app) ----
BASE_URL = "https://api.groq.com/openai/v1"
MODEL = "openai/gpt-oss-120b"

try:
    from config import API_KEY            # local file, not on GitHub
except ImportError:
    API_KEY = st.secrets.get("GROQ_API_KEY", "")   # used when deployed on Streamlit Cloud

cfg = {"base_url": BASE_URL, "api_key": API_KEY, "model": MODEL}

st.title("Ask the data")
st.caption("Type a question. The answer, the table and the SQL used are shown below.")

examples = [
    "Net GMV by city since launch, ranked",
    "Night vs day on-time % since launch",
    "Margin per night order by store, worst first",
    "Weekly night orders per experiment group since launch",
]
choice = st.selectbox("Examples", [""] + examples)
question = st.text_input("Or ask your own question", value=choice)

if question and not API_KEY:
    st.error("API key is not set. Add it to config.py.")
elif question:
    try:
        with st.spinner("Thinking..."):
            sql = ask(cfg, question)
            df = run_sql(connect(), sql)
            summary = explain(cfg, question, sql, df)
    except Exception as e:
        st.error("Could not answer this question. Try rephrasing it.")
        st.stop()
    st.write(summary)
    st.dataframe(df, hide_index=True)
    with st.expander("SQL used"):
        st.code(sql, language="sql")