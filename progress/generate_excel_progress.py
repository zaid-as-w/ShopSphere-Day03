"""
Generates ShopSphere_Daily_Progress_23-12-2026.xlsx with:
  1. Worksheet 'Daily Progress' (exact 20 columns A-T, 5 team member rows)
  2. Worksheet 'Member Contribution Summary'
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/zaid-as-w/ShopSphere-Day03"
HACKATHON_DATE = "23/12/2026"
TOPIC = "ShopSphere – E-Commerce Data Integration Platform"
TEAM_PLACEHOLDER = "[ENTER_TEAM_NAME]"

DAILY_COLUMNS = [
    "Date",
    "Team Name",
    "Student Name",
    "HCL ID",
    "College ID",
    "Hackathon Topic",
    "Work Completed",
    "Technical Implementation (Python / SQL / PySpark / Cloud)",
    "Contribution to the Team",
    "Challenges Faced",
    "How Challenges Were Resolved",
    "What I Learned Today",
    "GitHub Repository Link",
    "Project Folder Link",
    "Project Report Link",
    "Demo Video Link",
    "Architecture Diagram Link",
    "Output Screenshots Link",
    "Testing Report Link",
    "Submission Time",
]

ROWS_DAILY = [
    [
        HACKATHON_DATE, TEAM_PLACEHOLDER, "[MEMBER_1_NAME]", "[MEMBER_1_HCL_ID]", "[MEMBER_1_COLLEGE_ID]", TOPIC,
        "Initialized repository, designed 10-table SQLite schema (shopsphere.db) with PK/FK/indexes, built incremental CDC UPSERT integration pipeline, DB validation checks, master runner, documentation, and integrated all team modules.",
        "Python 3, SQLite (sqlite3), DDL (schema.sql), SHA-256 CDC checksums, UPSERT (ON CONFLICT DO UPDATE), PRAGMA foreign_key_check, Git/GitHub.",
        "Member 1 – Project Lead, Architect, Database Designer & Integration Engineer (branch: main).",
        "Designing a portable schema replacing MySQL while keeping strict FK constraints, orphan payment/delivery visibility, and zero duplicate insertion across repeated runs.",
        "Used SQLite PRAGMA foreign_keys = ON with nullable FKs for unresolved references, UNIQUE(source_system, source_order_id), and Source_Record_Checksums for idempotent incremental loads.",
        "How to implement idempotent incremental ETL pipelines with CDC checksums, relational integrity in SQLite, and clean multi-branch team integration workflows.",
        REPO_URL, "Pending", "Pending", "Pending", "Pending", "Pending", "Pending", "Pending",
    ],
    [
        HACKATHON_DATE, TEAM_PLACEHOLDER, "[MEMBER_2_NAME]", "[MEMBER_2_HCL_ID]", "[MEMBER_2_COLLEGE_ID]", TOPIC,
        "Created 6 realistic synthetic source CSV datasets (274 raw records) with intentional anomalies and built Python profiling scripts generating CSV and TXT profiling reports.",
        "Python 3, Pandas, regex date format detection, cross-dataset reference auditing, CSV/TXT report generation.",
        "Member 2 – Source Data Discovery & Data Profiling (branch: feature/data-profiling).",
        "Realistic modeling of heterogeneous schemas (website customer_id/product_id vs mobile customer_mobile/item_code) and embedding traceable test anomalies.",
        "Documented every intentional complication (duplicates, mixed dates, negative prices, orphan refs, missing deliveries) and verified detection via profile_data.py.",
        "Systematic data profiling before ETL reveals hidden schema mismatches, format inconsistencies, and referential gaps early in the pipeline.",
        REPO_URL, "Pending", "Pending", "Pending", "Pending", "Pending", "Pending", "Pending",
    ],
    [
        HACKATHON_DATE, TEAM_PLACEHOLDER, "[MEMBER_3_NAME]", "[MEMBER_3_HCL_ID]", "[MEMBER_3_COLLEGE_ID]", TOPIC,
        "Implemented order/product/customer mapping (ITEM501->PROD101), Indian mobile & date standardization, duplicate removal, negative-amount fixing, unified_orders.csv generation, and data quality report.",
        "Python 3, Pandas, regex standardization, deterministic customer matching (ID/mobile/email), CSV mapping tables.",
        "Member 3 – Data Mapping, Cleaning & Transformation (branch: feature/data-cleaning-mapping).",
        "Preventing false customer merges when two distinct people share the exact same name (e.g., two Priya Nairs in different cities).",
        "Restricted automated matching strictly to canonical customer_id, standardized 10-digit mobile number, and normalized email—never name alone.",
        "Why rule-based master data matching, source_system lineage, and non-destructive quality flagging are critical for reliable downstream analytics.",
        REPO_URL, "Pending", "Pending", "Pending", "Pending", "Pending", "Pending", "Pending",
    ],
    [
        HACKATHON_DATE, TEAM_PLACEHOLDER, "[MEMBER_4_NAME]", "[MEMBER_4_HCL_ID]", "[MEMBER_4_COLLEGE_ID]", TOPIC,
        "Authored all 18 SQLite-compatible BI SQL queries in sql_queries.sql and automated Python reporting generating business_analysis_report.csv, revenue_report.csv, top_products.csv, and top_customers.csv.",
        "SQL (SQLite CTE/aggregations, JOINs, substr date grouping, HAVING), Python 3, Pandas, CSV export.",
        "Member 4 – Business Analysis & Reporting (branch: feature/business-analysis).",
        "Ensuring revenue calculations exclude cancelled orders consistently while preserving visibility into cancelled orders, failed payments, and low-stock high-demand SKUs.",
        "Separated net sales queries from gross/exception queries and cross-checked query totals against unified Orders and Payments tables.",
        "Translating business KPIs (repeat customers, channel split, payment mismatches, city sales) into accurate, reproducible SQLite SQL reports.",
        REPO_URL, "Pending", "Pending", "Pending", "Pending", "Pending", "Pending", "Pending",
    ],
    [
        HACKATHON_DATE, TEAM_PLACEHOLDER, "[MEMBER_5_NAME]", "[MEMBER_5_HCL_ID]", "[MEMBER_5_COLLEGE_ID]", TOPIC,
        "Built the automated 6-rule Order Reconciliation Engine generating reconciliation_report.csv (17 real exceptions detected) and the interactive Streamlit + Matplotlib management dashboard with 5 filters.",
        "Python 3, SQLite, Pandas, Matplotlib, Streamlit (KPI cards, charts, interactive sidebar filters).",
        "Member 5 – Order Reconciliation & Management Dashboard (branch: feature/reconciliation-dashboard).",
        "Handling orders with missing customer/product/payment/delivery links cleanly without dropping exceptions from KPI or reconciliation tables.",
        "Used LEFT JOINs in SQLite, explicit NO_RECORD labels, and built reusable chart functions in dashboard/charts.py shared by Streamlit and static screenshots.",
        "Building actionable exception-driven reconciliation systems and executive dashboards that surface revenue risk alongside sales performance.",
        REPO_URL, "Pending", "Pending", "Pending", "Pending", "Pending", "Pending", "Pending",
    ],
]

SUMMARY_HEADERS = [
    "Member #",
    "Assigned Role",
    "Assigned Tasks",
    "Files Created",
    "Work Completed",
    "GitHub Branch",
    "Pull Request Status",
]

ROWS_SUMMARY = [
    [
        "Member 1",
        "Architecture, Database & Integration",
        "Repo setup, SQLite schema, PK/FK/indexes, incremental ETL, DB validation, docs, final integration",
        "database/schema.sql, database/db_connection.py, database/init_db.py, integration/integrate_data.py, integration/validation.py, run_pipeline.py, README.md, requirements.txt, tests/, documentation/",
        "Completed & Pushed to main (verified locally)",
        "main",
        "N/A (Base Branch)",
    ],
    [
        "Member 2",
        "Source Data Discovery & Data Profiling",
        "Create 6 source CSVs with realistic anomalies; profile counts, types, nulls, duplicates, keys & schema diff",
        "data/source/*.csv (6 files), profiling/profile_data.py, profiling/generate_profile_report.py, reports/source_data_profiling.csv, reports/source_data_profiling.txt, member_contributions/member2/README.md",
        "Completed & Packaged (ShopSphere_Member2.zip)",
        "feature/data-profiling",
        "Pending PR Submission",
    ],
    [
        "Member 3",
        "Data Mapping, Cleaning & Transformation",
        "ID/product/customer mapping, mobile/date/status standardization, deduplication, quality audit, unified orders",
        "mapping/data_mapping.py, mapping/product_mapping.csv, mapping/customer_mapping.py, cleaning/clean_data.py, cleaning/transform_data.py, data/processed/unified_orders.csv, reports/data_quality_report.csv, member_contributions/member3/README.md",
        "Completed & Packaged (ShopSphere_Member3.zip)",
        "feature/data-cleaning-mapping",
        "Pending PR Submission",
    ],
    [
        "Member 4",
        "Business Analysis & Reporting",
        "Implement 18 SQLite BI SQL queries & export consolidated sales, revenue, product & customer CSV reports",
        "analysis/sql_queries.sql, analysis/business_analysis.py, reports/business_analysis_report.csv, reports/revenue_report.csv, reports/top_products.csv, reports/top_customers.csv, member_contributions/member4/README.md",
        "Completed & Packaged (ShopSphere_Member4.zip)",
        "feature/business-analysis",
        "Pending PR Submission",
    ],
    [
        "Member 5",
        "Order Reconciliation & Management Dashboard",
        "Implement 6-rule reconciliation engine & interactive Streamlit dashboard with 12 visuals and 5 filters",
        "reconciliation/reconciliation_engine.py, reconciliation/generate_reconciliation_report.py, dashboard/app.py, dashboard/charts.py, reports/reconciliation_report.csv, reports/dashboard_screenshots/, member_contributions/member5/README.md",
        "Completed & Packaged (ShopSphere_Member5.zip)",
        "feature/reconciliation-dashboard",
        "Pending PR Submission",
    ],
]

HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
ALT_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
THIN_SIDE = Side(style="thin", color="CBD5E1")
BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)


def _style_sheet(ws, headers: list[str], rows: list[list[str]], col_widths: list[int]) -> None:
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[1].height = 34

    for r_idx, row_data in enumerate(rows, start=2):
        ws.append(row_data)
        fill = ALT_FILL if r_idx % 2 == 1 else WHITE_FILL
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.fill = fill
            cell.font = BODY_FONT
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.row_dimensions[r_idx].height = 84

    for idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"


def generate_workbook() -> list[Path]:
    wb = Workbook()
    ws_daily = wb.active
    ws_daily.title = "Daily Progress"
    daily_widths = [13, 19, 17, 16, 16, 30, 42, 34, 28, 34, 34, 34, 36, 16, 16, 16, 16, 16, 16, 16]
    _style_sheet(ws_daily, DAILY_COLUMNS, ROWS_DAILY, daily_widths)

    ws_sum = wb.create_sheet(title="Member Contribution Summary")
    sum_widths = [12, 30, 38, 48, 30, 26, 22]
    _style_sheet(ws_sum, SUMMARY_HEADERS, ROWS_SUMMARY, sum_widths)

    targets = [
        PROJECT_ROOT / "progress" / "ShopSphere_Daily_Progress_23-12-2026.xlsx",
        PROJECT_ROOT / "ShopSphere_Daily_Progress_23-12-2026.xlsx",
    ]
    for path in targets:
        path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(path)
        print(f"[OK] Saved Excel workbook: {path}")
    return targets


if __name__ == "__main__":
    generate_workbook()
