import duckdb, re, pathlib
con = duckdb.connect()
con.execute(pathlib.Path('sql/01_clean.sql').read_text())
md = ['# Answer table', '']
for block in re.split(r'(?m)^-- (?=Q\d)', pathlib.Path('sql/02_questions.sql').read_text())[1:]:
    title, sql = block.split('\n', 1)
    df = con.execute(sql).df()
    print(title); print(df.to_string(index=False))
    head = '|' + '|'.join(df.columns) + '|\n|' + '---|' * len(df.columns)
    rows = '\n'.join('|' + '|'.join(map(str, r)) + '|' for r in df.astype(object).values.tolist())
    md += [f'## {title}', head, rows, '', '```sql', sql.strip(), '```', '']
pathlib.Path('report/answers.md').write_text('\n'.join(md))
con.execute("COPY orders TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY store_nights TO 'data/store_nights.parquet' (FORMAT parquet)")
