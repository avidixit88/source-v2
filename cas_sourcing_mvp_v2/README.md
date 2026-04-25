# CAS Sourcing & Procurement Intelligence MVP v2

A modular Streamlit prototype for CAS-number-based sourcing.

## What v2 adds

- Preserves v1 stable mock mode
- Adds optional live supplier discovery mode
- Builds CAS supplier search queries
- Supports optional SerpAPI discovery via `SERPAPI_KEY`
- Adds direct supplier search links for major chemical suppliers
- Attempts conservative page extraction for CAS match, purity, pack size, visible price, stock/quote language, and source URL
- Labels extraction confidence and keeps source URLs for auditability

## Important procurement rule

Visible catalog pricing is evidence. Bulk pricing is an estimate. RFQ pricing is confirmed truth.

Live extraction is intentionally conservative. Many supplier sites hide prices behind login, JavaScript, account-specific catalogs, or quote gates. Use source URLs for verification.

## How to run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Mac/Linux
# .venv\Scripts\activate   # Windows
pip install -r requirements.txt
streamlit run app.py
```

## Recommended Python

Use Python 3.12 for stable deployment.

## Optional Streamlit secret

For broader live discovery, add this in Streamlit Cloud secrets:

```toml
SERPAPI_KEY = "your_key_here"
```

The app still runs without this key, using direct supplier links and extraction attempts.

## First test CAS

Use:

```text
103-90-2
```

Start in `Stable mock data` mode to confirm the baseline, then switch to `Live supplier discovery`.
