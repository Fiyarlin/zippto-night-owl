# Zippto Night Owl
Are late-night orders making or losing money? Today they lose ₹21.52 per order.

- Report: `report/Zippto_report.pdf` · CFO memo: `report/CFO_memo.pdf` · Answers and SQL: `report/answers.md`
- Live dashboard: ADD LINK

## Reproduce
Put the dataset files in `data/`, then:

    pip install -r requirements.txt reportlab
    python run.py          # cleaning + 12 answers
    python analysis.py     # economics, experiment, habit, forecast
    python build_docs.py   # PDFs (needs DejaVu fonts)
    streamlit run app.py

## Ask the data (bonus)
`pages/2_Ask_the_data.py` is the second page of the dashboard. It needs an Anthropic API key: set `ANTHROPIC_API_KEY` or paste it into the page's sidebar. Claude writes the SQL; `askdata.py` allows only one read-only SELECT, and the page shows the SQL used. On Streamlit Cloud, add `ANTHROPIC_API_KEY = "..."` under app Settings → Secrets (top-level secrets are also exposed as environment variables).
