# 🛒 Retail Sales ETL Pipeline

## 🎯 Project Objective

Build a **production-style batch ETL pipeline** that ingests raw retail sales data, cleans and enriches it, and loads it into a relational database using modern data engineering tools and best practices.

---

## 📌 Overview

This project implements a **containerized ETL (Extract, Transform, Load) pipeline** that processes raw retail sales data and loads cleaned, analytics-ready records into a PostgreSQL database.

The pipeline simulates a **real-world batch data engineering workflow**, emphasizing data quality, reproducibility, and clear separation of ETL stages, using **Python, Pandas, Docker, and PostgreSQL**.

---

## 📦 Data Source

* **Dataset:** Global Superstore
* **Source:** Kaggle
* **Format:** Tab-separated text file (TSV)
* **Type:** Structured transactional retail data

---

## 🏗️ System Architecture (High-Level)

```text
Raw Data (TXT / TSV)
        ↓
Extract (Python)
        ↓
Transform (Pandas)
        ↓
Load (PostgreSQL)
        ↓
Containerized Execution (Docker)
```

---

## 🔄 Pipeline Stages

### 1️⃣ Extract

**Goal:** Reliable ingestion of raw data

* Read tab-separated text files
* Handle delimiter and encoding inconsistencies
* Validate presence of required columns
* Output raw data as a Pandas DataFrame

**Why this matters:**
In real-world systems, incoming data is often inconsistent and requires validation before processing.

---

### 2️⃣ Transform

**Goal:** Clean, validate, enrich, and standardize data

Key operations:

* Validate required IDs (`Row ID`, `Order ID`, `Product ID`, `Customer ID`), positive quantities (`Quantity > 0`), and parseable dates (`Order Date`, `Ship Date`)
* Quarantine rejected rows to `data/quarantine/rejected_orders.csv` with a `rejection_reason` column and log counts per reason
* Guard `Sales == 0` when calculating `profit_margin`
* Normalize column names (including `row_id`) and add `ingested_at` timestamp
* Select final analytics-ready schema

**Why this matters:**
This stage enforces **data quality, consistency, and business logic**, which are critical for downstream analytics.

---

### 3️⃣ Load

**Goal:** Idempotently persist clean data into analytics-ready storage

* Enforce `row_id INT PRIMARY KEY`, `NOT NULL` on key/date fields, and `CHECK (quantity > 0)` in `sql/schema.sql`
* Upsert batches into PostgreSQL via `INSERT ... ON CONFLICT (row_id) DO UPDATE` so re-running the pipeline updates existing rows in place without creating duplicates

**Why this matters:**
Databases act as the foundation for reporting, dashboards, and further analysis.

---

### 4️⃣ Execution & Automation

**Goal:** Enable reproducible and repeatable batch execution

* Execute the full ETL pipeline with a single command
* Containerized using Docker and Docker Compose
* Log ETL execution status for observability

**Why this matters:**
Reproducibility and environment consistency are essential in production data workflows.

---

## 🐳 Infrastructure & Tooling

| Layer            | Tool       | Purpose                 |
| ---------------- | ---------- | ----------------------- |
| Language         | Python     | ETL logic               |
| Data Processing  | Pandas     | Data transformation     |
| Database         | PostgreSQL | Analytics-ready storage |
| Containerization | Docker     | Reproducible execution  |
| Version Control  | Git        | Code management         |

---

## ▶️ How to Run

```bash
docker-compose up --build
```

Once completed successfully, the pipeline logs:

```
ETL completed successfully
```

---

## 📊 Observed Pipeline Metrics

Measured on `data/Global_Superstore.csv` (Extract + Transform):

| Metric | Value |
| --- | --- |
| Rows read | `51,290` |
| Rows valid / ready to load | `51,290` |
| Rows rejected by validation | `0` |
| Extract + Transform runtime | `0.308s` |
| Second-run idempotency | Row count unchanged; changed values update in place via `ON CONFLICT (row_id) DO UPDATE` (verified by `tests/test_integration_postgres.py` against PostgreSQL 15 in CI) |

---

## 🧪 Testing & CI

Run the unit test suite locally:

```bash
pytest -v
```

To also run the PostgreSQL idempotency integration test locally, set `DATABASE_URL`:

```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres pytest -v
```

GitHub Actions (`.github/workflows/ci.yml`) runs `pytest -v` on every push and pull request with a PostgreSQL 15 service container.

---

## 🧪 Example Query

```sql
SELECT
  category,
  SUM(sales) AS total_sales,
  SUM(profit) AS total_profit
FROM orders
GROUP BY category;
```

---

## 🚀 Future Improvements

* Add Apache Airflow for scheduling and monitoring
* Implement incremental data loading
* Introduce automated data quality checks
* Add basic analytics or dashboard layer

---
