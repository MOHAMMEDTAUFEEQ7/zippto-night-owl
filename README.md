# Zippto Night Owl dataset (v1.1)

India AI Open, Round 2, Data Analyst (Build).

- `orders.csv`: about 340,000 raw order rows over 16 weeks (from 3 August 2026), with promo codes, delivery fees, promised and delivered minutes, refunds (negative rows, status REFUNDED) and real-world mess: duplicates, city spellings, UTC and IST timestamps mixed (`source_system`), test orders.
- `customers.csv`, `stores.csv`, `riders.csv`: dimensions.
- `experiment_assignment.csv`: each customer's group (`free_delivery` or `control`) for the night free-delivery experiment.
- `cost_sheet.json`, `cost_rider_by_hour.csv`: margin, packaging, night store and rider costs.
- `questions.md`: the 12 business questions and the definitions to use.

v1.1 adds `questions.md` and this README. The data files are unchanged from v1.

- streamlit_app.py: the dashboard.
- requirements.txt: the libraries it needs.
- orders_clean.parquet: the dashboard's data.
- config.toml: keep it at .streamlit/config.toml, inside that folder.
- queries.sql: upload this, it has the cleaning and the 12 answers.
- analysis.py: upload this too, it has the experiment analysis.

- `queries.sql`: cleaning and the 12 questions (DuckDB). Answers in `answers.md`.
- `analysis.py`: margin, experiment, and the dashboard data file. Needs duckdb, pandas, pyarrow, scipy; run from the dataset folder with `queries.sql` beside it.
- `streamlit_app.py`: Streamlit dashboard (`pip install -r requirements.txt`, then `streamlit run streamlit_app.py`).
- `verify.py`: independent pandas recheck of the answers.
- The dashboard ends with a break-even simulator.
- `report.pdf`: CFO memo and full readout.
