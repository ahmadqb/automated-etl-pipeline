# Automated E-Commerce Analytics Pipeline

An end-to-end data pipeline on the public **Olist Brazilian e-commerce dataset** (~113k order items across 7 relational tables). Python loads and transforms the data into PostgreSQL, Jenkins verifies it with automated data-quality tests, Power BI visualizes it, and n8n sends daily KPI summaries and anomaly alerts to Slack. The whole backend runs in Docker.

**Stack:** Python (Pandas, SQLAlchemy) · PostgreSQL · Jenkins · pytest · n8n · Slack · Power BI · Docker Compose

---

## Architecture

```mermaid
flowchart LR
    CSV[Olist CSV files] --> L[load_data.py]
    L --> RAW[(Raw tables<br/>PostgreSQL)]
    RAW --> T[transform_data.py]
    T --> S[(sales table<br/>curated)]
    S --> PBI[Power BI dashboard]
    S --> N8N[n8n daily workflow]
    N8N --> SL[Slack: KPI summary / anomaly alert]

    GH[GitHub] --> J[Jenkins pipeline]
    J -->|runs| L
    J -->|runs| T
    J -->|pytest gate| S
    J -->|pass / fail| SL
```

| Layer             | Tool             | Role                                                                     |
| ----------------- | ---------------- | ------------------------------------------------------------------------ |
| Extract + Load    | Python / Pandas  | Loads 7 CSVs into raw PostgreSQL tables, unchanged                       |
| Transform         | Python / Pandas  | Joins the raw tables into one analytics-ready `sales` table              |
| CI / quality gate | Jenkins + pytest | Runs the pipeline and 9 data-quality checks; fails the build on bad data |
| Orchestration     | n8n              | Daily schedule, KPI query, anomaly rule, Slack message                   |
| Visualization     | Power BI         | Sales and delivery dashboards on the `sales` table                       |
| Infrastructure    | Docker Compose   | PostgreSQL, Jenkins and n8n start with one command                       |

---

## Dashboard

![Dashboard overview](docs/dashboard.png)

### What the data shows

- **Revenue:** R$ 13.59M across 112,650 order items. Top categories: health & beauty, watches & gifts, bed/bath/table.
- **Late deliveries hurt satisfaction:** average review score is **4.2 for on-time orders vs 2.5 for late ones**.
- **Regional gap:** the Northeast has the highest late-delivery rate (**~14%**), against ~7% in the Southeast and South.
- **Remote states wait longest:** RR, AP and AM average roughly 26-28 days to deliver.
- **Seasonality:** a sharp revenue spike in late November 2017 (about R$ 153K in one day, consistent with Black Friday).

---

## Automation

### Jenkins pipeline (`Jenkinsfile`)

`Fetch data → Load raw tables → Transform to sales → Data quality tests`

After every build Jenkins posts a ✅ or ❌ message to Slack and publishes the pytest report.

![Jenkins pipeline stages](docs/jenkins-pipeline.png)

### Data-quality tests (`test_data_quality.py`)

| Test                                   | What it protects against         |
| -------------------------------------- | -------------------------------- |
| Row count matches raw `order_items`    | Lost or duplicated rows in joins |
| No null keys                           | Broken joins                     |
| No duplicate (order_id, order_item_id) | Double-counted revenue           |
| Prices > 0 / freight ≥ 0               | Corrupt amounts                  |
| Revenue reconciles with raw data       | Silent drift between layers      |
| Review scores between 1 and 5          | Invalid survey data              |
| Delivery time never negative           | Bad timestamps                   |
| Every state maps to a region           | Incomplete region mapping        |

I verified the gate works by deliberately breaking a test: the build turned red, the failure was reported in Jenkins and Slack, and reverting it turned the build green again.

![Failed build](docs/jenkins-red.png)

### n8n workflow (daily, 08:00)

1. **Schedule trigger**
2. **Postgres query** - revenue, orders, average review and top category for the report day, plus the average revenue of the previous 7 days
3. **Code node** - if revenue is 20% or more below the 7-day average, the message becomes an anomaly alert
4. **Slack webhook** - posts the summary

![Slack messages](docs/slack.png)

> The dataset is historical (2016-2018), so the report date is set in the query and the demo replays a past day. With live data it would use `CURRENT_DATE - 1`.

---

## Design decisions

- **Raw vs curated layers.** Raw tables are a faithful copy of the CSVs and are never modified. `sales` is derived and rebuilt from raw on every run, so the pipeline can be re-run safely and new columns only require changing the transform script.
- **One wide `sales` table** at order-item grain, so Power BI needs no relationships to be modelled.
- **Jenkins vs n8n.** Jenkins checks _code and data quality_ when something changes; n8n handles _scheduled business notifications_. Different jobs, different tools.
- **Credentials in `.env`**, not in code. A shared `db.py` builds the database connection, so only one place knows how to connect. `.env.example` documents the variables.
- **Docker Compose** so Postgres, Jenkins and n8n run identically on any machine. Containers reach each other by service name (`postgres:5432`), while the host uses `localhost:5433`.

---

## Run it yourself

**Requirements:** Docker, Python 3.10+, the [Olist dataset from Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Power BI Desktop needs Windows.

```bash
git clone https://github.com/ahmadqb/automated-etl-pipeline.git
cd automated-etl-pipeline

# 1. Put these 7 CSVs in ./dataset/
#    olist_orders, olist_order_items, olist_order_payments, olist_customers,
#    olist_products, olist_order_reviews, product_category_name_translation

# 2. Configure credentials
cp .env.example .env          # edit the values (and add your Slack webhook URL)

# 3. Start PostgreSQL, Jenkins and n8n
docker compose up -d --build

# 4. Run the pipeline locally
python -m venv .venv && source .venv/bin/activate
pip install pandas sqlalchemy psycopg2-binary python-dotenv pytest
python load_data.py
python transform_data.py
pytest -v
```

| Service    | URL / address                              |
| ---------- | ------------------------------------------ |
| Jenkins    | http://localhost:18080                     |
| n8n        | http://localhost:15678                     |
| PostgreSQL | `localhost:5433` (database `ecommerce_db`) |

**Jenkins:** create a _Pipeline_ job using "Pipeline script from SCM" with this repo. The Jenkinsfile copies the CSVs from the mounted project folder, because the dataset is not stored in git.

**Power BI:** connect to PostgreSQL (`<host>:5433`, database `ecommerce_db`), import the `sales` table, and open `powerbi/dashboard.pbix`.

---

## Project structure

```
├── load_data.py            # Extract + Load: CSVs -> raw tables
├── transform_data.py       # Transform: raw tables -> sales
├── db.py                   # Shared database connection
├── test_data_quality.py    # pytest data-quality gate
├── Jenkinsfile             # CI pipeline definition
├── docker-compose.yml      # PostgreSQL + Jenkins + n8n
├── jenkins/Dockerfile      # Jenkins image with Python
├── powerbi/dashboard.pbix  # Power BI report
├── docs/                   # Screenshots
├── .env.example            # Required environment variables
└── README.md
```

---

## Limitations and future work

- **Full refresh, not incremental.** Every run rebuilds all tables. Incremental loads would scale better.
- **Tests run after the `sales` rebuild**, so they flag bad data but do not prevent it from landing. A staging table swapped in only on a pass would make it a true gate.
- **Flat table instead of a star schema.** Simple for a single dashboard, less flexible for many.
- **Jenkins is triggered manually** (Build Now). Polling the repository or a webhook would trigger it on every push.
- **Ideas:** sentiment analysis on review comments, seller-level performance, sales forecasting.

---

## Notes

- Built with AI-assisted guidance (Claude). I ran, debugged and and wrote some of the code myself, including the Docker networking, Jenkins build failures, and the design of the transform and tests.
- Dataset: _Brazilian E-Commerce Public Dataset by Olist_ on Kaggle. It is not included in this repo.
- The passwords in `.env.example` are placeholders; the values used locally are throwaway development credentials.
