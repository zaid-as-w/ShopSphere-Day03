# Member 1 — Project Architecture, Database & Integration

- **Role:** Project Lead, Database Designer & Integration Engineer
- **GitHub Branch:** `main`
- **Repository:** `https://github.com/zaid-as-w/ShopSphere-Day03`

## Responsibilities
1. Initialize the GitHub repository and overall project structure.
2. Design the 10-table SQLite database (`database/shopsphere.db`) with PKs, FKs, constraints, and 19 indexes.
3. Build incremental CDC UPSERT integration pipeline (`integration/integrate_data.py`).
4. Implement database validation (`integration/validation.py`).
5. Implement acceptance test suite (`tests/`), master runner (`run_pipeline.py`), documentation, and Excel progress workbook.
6. Review and merge Pull Requests from Members 2–5.

## Owned Files
- `database/schema.sql`
- `database/db_connection.py`
- `database/init_db.py`
- `integration/integrate_data.py`
- `integration/validation.py`
- `run_pipeline.py`
- `README.md`, `requirements.txt`, `.gitignore`
- `tests/`, `documentation/`, `progress/`, `member_contributions/member1/README.md`

## Execution
```bash
pip install -r requirements.txt
python database/init_db.py
python integration/integrate_data.py
python integration/validation.py
python -m unittest discover -s tests -v
```
