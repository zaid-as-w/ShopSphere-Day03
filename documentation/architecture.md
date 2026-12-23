# ShopSphere — System Architecture & Data Flow

## 1. High-Level System Architecture

```mermaid
flowchart LR
    subgraph S["Six Source CSV Systems (data/source/)"]
        S1["website_orders.csv\n(43 rows)"]
        S2["mobile_orders.csv\n(38 rows)"]
        S3["customers.csv\n(25 rows)"]
        S4["products.csv\n(21 rows)"]
        S5["payments.csv\n(79 rows)"]
        S6["deliveries.csv\n(68 rows)"]
    end

    subgraph P["Stage 01: Profiling (Member 2)"]
        PR["profile_data.py\ngenerate_profile_report.py"]
    end

    subgraph C["Stage 02-03: Mapping & Cleaning (Member 3)"]
        MP["data_mapping.py\ncustomer_mapping.py\nproduct_mapping.csv"]
        CL["clean_data.py\ntransform_data.py"]
        UO["data/processed/\nunified_orders.csv"]
    end

    subgraph DB["Stage 04: Central Database (Member 1)"]
        ET["integrate_data.py\n(UPSERT + SHA-256 CDC)"]
        SQ[("shopsphere.db\n(SQLite, 10 Tables)")]
        VA["validation.py"]
    end

    subgraph A["Stage 05-06: Analytics & Reconciliation"]
        BI["business_analysis.py\nsql_queries.sql\n(Member 4)"]
        RC["reconciliation_engine.py\n(Member 5)"]
    end

    subgraph D["Stage 07: Presentation (Member 5)"]
        ST["Streamlit Dashboard\ndashboard/app.py\n+ charts.py"]
    end

    S --> PR
    S --> MP --> CL --> UO --> ET --> SQ --> VA
    SQ --> BI
    SQ --> RC
    SQ --> ST
    RC --> ST
```

## 2. End-to-End Data Flow

```mermaid
flowchart TD
    A["Raw CSV Ingestion\n(274 records, 6 sources)"] --> B["Schema Discovery & Quality Audit\nsource_data_profiling.csv / .txt"]
    B --> C["Standardization & Mapping\nMobile E.164->10d, Dates->ISO, ITEM5xx->PROD1xx"]
    C --> D["Deduplication & Anomaly Handling\nRemove exact/key dupes, fix negative price, flag nulls"]
    D --> E["Unified Orders Dataset\nunified_orders.csv (79 unique orders, source_system lineage)"]
    E --> F["Incremental CDC UPSERT into shopsphere.db\nInsert new | Update changed | Skip unchanged"]
    F --> G1["18 SQLite BI Queries\n4 CSV Reports"]
    F --> G2["6-Rule Reconciliation Engine\n17 Open Exceptions"]
    G1 --> H["Streamlit Executive Dashboard\nKPIs, Charts, 5 Interactive Filters"]
    G2 --> H
```

## 3. Technology Stack Choice

| Layer | PDF Baseline | Implemented Technology | Reason |
|---|---|---|---|
| Processing | Python | Python 3.13 + Pandas | Fast, readable, zero external infrastructure |
| Central DB | MySQL (`ShopSphere_Ecommerce_DB`) | SQLite 3 (`database/shopsphere.db`) | Zero-server portability on Windows/Linux with full PK/FK/INDEX/UPSERT support |
| BI & Reporting | SQL Queries | SQLite SQL + CSV Exports | Directly executable via `sqlite3` / Pandas |
| Dashboard | Power BI / Excel | Streamlit + Matplotlib | Cross-platform, version-controlled Python code |
| Progress Tracking | Excel | OpenPyXL (`.xlsx`) | Automated, formatted 20-column workbook |
| Testing | Acceptance Tests 1–7 | Python `unittest` | Real isolated execution with TXT + CSV reports |
