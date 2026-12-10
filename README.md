# Quick-Commerce & Urban Grocery Delivery Analytics Pipeline

An end-to-end financial and operational analytics pipeline built with **Python, Microsoft Excel, and Power BI**. This project models dark store unit economics, contribution margin sensitivity, and SLA delivery performance across four major Indian metro markets (**Bengaluru**, **Mumbai**, **Delhi NCR**, and **Hyderabad**).

---

## Business Problem & Objectives
Quick-commerce platforms operate on thin per-order margins while carrying heavy fixed dark store lease and operational overheads. This pipeline answers three core executive questions:
1. **Unit Economics & Profitability:** Which cities and product categories generate positive Contribution Margin (CM2), and how does fixed dark store rent impact net store-level EBITDA?
2. **Pricing & Cost Sensitivity:** What combinations of Average Order Value (AOV) and last-mile delivery cost per order are required for a dark store to break even?
3. **Operational Bottlenecks (SLA):** How do seasonal order spikes impact 10-to-15-minute delivery SLA breach rates across individual dark stores?

---

## Architecture & Tech Stack
```text
[Python ETL & Data Generation] ──► [Excel P&L & Sensitivity Model] ──► [Power BI Executive Dashboard]
 (scripts/01–03_*.py)               (excel_models/*.xlsx)               (Dashboards/*.pbix & .pdf)

## Repository Structure

```text
Quick_Commerce-Analytics-Pipeline/
├── scripts/
│   ├── 01_generate_raw_data.py                # Generates synthetic dark store master, order logs, and cost tables
│   ├── 02_audit_raw_data.py                   # Runs schema, null, duplicate, and anomaly quality checks
│   └── 03_clean_and_engineer.py               # Cleans records and exports rolled-up finance pack
├── data_clean/
│   └── excel_finance_pack.xlsx                # Cleaned store-category monthly rollup & fixed cost tables
├── excel_models/
│   └── QuickCommerce_PnL_Model.xlsx           # Executive P&L, unit economics waterfall, and 2-way sensitivity model
├── Dashboards/
│   ├── QuickCommerce_Executive_Dashboard.pbix # Interactive 2-page Power BI Desktop report
│   └── QuickCommerce_Executive_Dashboard.pdf  # Static 2-page executive export snapshot
└── README.md
