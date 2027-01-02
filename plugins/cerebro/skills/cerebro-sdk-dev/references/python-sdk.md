# Python SDK (`cerebro-sdk`) Reference

## 1. Installation (Cloudflare R2 Flat Index)

`cerebro-sdk` (`>=3.11`) is distributed from R2 (`https://resources.cerebro.crafthomelab.com/python/index.html`, latest metadata at `https://resources.cerebro.crafthomelab.com/python/latest.json`). Base package has zero runtime dependencies; install DataFrame backends via extras (`arrow`, `pandas`, `polars`, `all`).

```bash
# Minimal or with Polars/PyArrow/Pandas
uv pip install --find-links https://resources.cerebro.crafthomelab.com/python/index.html "cerebro-sdk[all]"

# pip equivalent
pip install --find-links https://resources.cerebro.crafthomelab.com/python/index.html "cerebro-sdk[polars]"
```

Pin safely in `pyproject.toml` (`explicit = true` prevents PyPI dependency confusion):

```toml
[project]
dependencies = ["cerebro-sdk[polars]>=0.2.0"]

[[tool.uv.index]]
name = "cerebro"
url = "https://resources.cerebro.crafthomelab.com/python/index.html"
format = "flat"
explicit = true

[tool.uv.sources]
cerebro-sdk = { index = "cerebro" }
```

## 2. Session Options & Standard Workflow

```python
from cerebro import connect

with connect(
    profile=None,          # Default active profile in ~/.cerebro/config.toml
    domains=["<domain>"],  # Session X-Cerebro-Domains pin
    offline=False,
    remote=False,
    lockfile=None,         # Defaults to ./cerebro.lock if present
    no_lock=False,
    memory_limit=None,     # e.g. "4GB"
    timeout_secs=300,
) as session:
    guide = session.guide(with_datasets=True)
    datasets = session.list_datasets(tier="gold")
    doc = session.read_document("<domain>/<slug>")
    tables = session.find_tables(datasets=["<ds>"])
    schema = session.get_table_schema("<ds>.<table>")

    # Small inline check (respects max_rows default 1,000 / max 10,000)
    preview = session.query("SELECT * FROM <ds>.<table> LIMIT 20")
    if preview.unread_docs:
        for ds_name, doc_ids in preview.unread_docs.items():
            for doc_id in doc_ids:
                session.read_document(doc_id)

    # Zero-JSON Parquet handoff for analytics & ML
    polars_df = session.query_polars("SELECT * FROM <ds>.<table>")
    arrow_tbl = session.query_arrow("SELECT * FROM <ds>.<table>")
    pandas_df = session.query_pandas("SELECT * FROM <ds>.<table>")
    meta = session.query_parquet("SELECT * FROM <ds>.<table>", "./out.parquet")
```

## 3. Pre-Loading, Cache Hygiene, Source & Insight Calls

```python
with connect() as session:
    # Pre-warm and pin snapshots for offline/batch jobs
    session.pull(datasets=["<ds>"], pin=True, concurrency=4)

    # Inspect or prune persistent cache
    status = session.cache_status()
    session.cache_prune(older_than="30d", revoked=True, dry_run=True)

    # Symmetric source-gateway calls (legacy *_service* aliases remain compatible)
    sources = session.list_sources()
    source_guide = session.get_source_guide("<source>")
    endpoints = session.search_endpoints(sources=["<source>"], query="<keyword>")
    ep_schema = session.get_endpoint_schema("<source>.<operation>")
    resp = session.call_source("<source>.<operation>", args={"query": {"limit": 10}})
    batch = session.multi_call_sources([
        {"endpoint": "<source>.<op1>", "args": {"path": {"id": "1"}}},
        {"endpoint": "<source>.<op2>", "args": {"query": {"q": "test"}}},
    ])

    # Symmetric insight-gateway calls (Query-only GraphQL & immutable revisions)
    insights = session.list_insights(domain="real_estate")
    guide_md = session.get_insight_guide("estate-valuation")
    sdl_slice = session.get_insight_schema(
        "estate-valuation",
        fields=["explainComplexValuation"],
    )
    revs = session.list_insight_revisions("estate-valuation")
    valuation = session.query_insight(
        "estate-valuation",
        """
        query Explain($id: String!) {
          explainComplexValuation(complexId: $id) {
            revision
            quadrant
            priceBridge { observed84eqManwon estimated84eqManwon }
          }
        }
        """,
        variables={"id": "cpx_41135_001"},
        revision=None,  # Optional explicit pin; otherwise honors cerebro.lock -> defaultRevision
    )
```
