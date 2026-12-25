import re
import duckdb

SCHEMA = """Tables (DuckDB). Cleaned data: delivered orders only, IST timestamps, test orders and duplicates removed.
orders(order_id, customer_id, store_id, rider_id, city, ts TIMESTAMP, hr INT, is_night BOOL, since_launch BOOL,
  week DATE, grp VARCHAR ('free_delivery'|'control'), gmv, discount, delivery_fee, refund (>=0, linked to the order),
  on_time BOOL, net_revenue, rider_cost, packaging)
store_nights(store_id, city, night DATE, week DATE, store_cost, n_orders)  -- night-enabled stores x nights since launch
Definitions: night = hr < 4; launch = 2026-09-28 (use since_launch). Net GMV = gmv - refund. Refund rate = sum(refund)/sum(gmv).
Contribution per order before store cost = net_revenue - rider_cost - packaging. Night margin per order = (sum of that over night
orders - sum(store_cost)) / number of night orders. Day orders carry no store cost."""

SYSTEM = ("You translate business questions about Zippto's night delivery into ONE read-only DuckDB SQL query.\n" + SCHEMA +
          "\nReturn only the SQL, no prose, no markdown fences. Round money to 2 decimals. Answer only from these tables.")

BAD = re.compile(r'\b(insert|update|delete|drop|create|alter|attach|copy|pragma|install|load|export|call|set)\b|read_|glob\(', re.I)


def connect():
    con = duckdb.connect()
    con.execute("CREATE VIEW orders AS SELECT * FROM 'data/orders_clean.parquet'")
    con.execute("CREATE VIEW store_nights AS SELECT * FROM 'data/store_nights.parquet'")
    return con


def check_sql(sql):
    s = sql.strip().rstrip(';').strip()
    if ';' in s or not re.match(r'(?is)^(select|with)\b', s) or BAD.search(s):
        raise ValueError('Only a single read-only SELECT query is allowed.')
    return s


def run_sql(con, sql, limit=200):
    return con.execute(f'SELECT * FROM ({check_sql(sql)}) LIMIT {limit}').df()


def complete(cfg, system, user, max_tokens=2000):
    """One function for every provider that offers an OpenAI-compatible API."""
    from openai import OpenAI
    client = OpenAI(base_url=cfg['base_url'], api_key=cfg['api_key'])
    r = client.chat.completions.create(
        model=cfg['model'], max_tokens=max_tokens, temperature=0,
        messages=[{'role': 'system', 'content': system}, {'role': 'user', 'content': user}])
    return r.choices[0].message.content


def ask(cfg, question):
    text = complete(cfg, SYSTEM, question)
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.S)       # some models print their reasoning
    return re.sub(r'^(?:sql)?|$', '', text.strip(), flags=re.M).strip()


def explain(cfg, question, sql, df):
    msg = (f'Question: {question}\nSQL: {sql}\nResult:\n{df.head(30).to_string(index=False)}\n'
           'Answer in 1-2 plain sentences using only these numbers.')
    return complete(cfg, 'You summarise query results.', msg, 300)