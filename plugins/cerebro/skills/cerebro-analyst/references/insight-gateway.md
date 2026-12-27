# Domain Insights & What-if Simulation (`insight-gateway`) Workflow

Cerebro's `cerebro insight` commands query read-only (`Query`-only), revision-immutable domain estimation and interpretability models (such as 2-stage real-estate valuation, feature attribution, comparable discovery, and pure functional What-if simulations) through `insight-gateway`, using the same 5-field JSON envelope and Exit Codes (`0~8`) as `cerebro dataset` and `cerebro service`.

*(Note: `insight` commands execute on Knative Serving revisions behind `insight-gateway`; they require online gateway connectivity and return `OFFLINE_MODE` Exit `6` if `--offline` is set.)*

## 1. Discover Permitted Insights & Immutable Revisions

```bash
# List all permitted insights for the active SA & domains
cerebro insight list --format json
cerebro insight list --domain real_estate --keyword "valuation" --format json

# Inspect active defaultRevision, pinned historical revisions, modelVersion, and dataSnapshots
cerebro insight revisions <insight_id> --format json
```

## 2. Read Insight Guide & Slice GraphQL SDL First

Never guess GraphQL root fields, units, additive price-bridge identities, or `null` masking rules (e.g., missing administrative outcomes preserved as `null` rather than `0`) before querying:

```bash
# Read methodology, interpretation rules, and domain caveats
cerebro insight guide <insight_id>

# Slice only the needed Query fields or types to keep agent context lean
cerebro insight schema <insight_id> --field explainDongValuation,explainComplexValuation
cerebro insight schema <insight_id> --type DongValuation,ComplexSimulationInput --format json
```

Pass `--field` / `--type` whenever an insight exposes a large SDL; omit them only when you need the full schema overview.

## 3. Pin & Verify Immutable Revisions (`cerebro.lock`)

`insight-gateway` resolves target revisions in strict 3-tier precedence:
1. Explicit `-r / --revision <rev>` (sent via `X-Cerebro-Revision`)
2. `./cerebro.lock` `[insights]` pin (unless `--no-lock` is passed)
3. Server `defaultRevision`

```bash
# Safe merge: keeps existing pins, adds <insight_id> at current server defaultRevision
cerebro insight lock <insight_id>

# Pin an explicit historical revision for reproducible comparisons
cerebro insight lock --revision <insight_id>=<revision>

# Advance locked insights to latest defaultRevision or check for drift (Exit 2 LOCK_DRIFT)
cerebro insight lock --upgrade [<insight_id>...]
cerebro insight lock --check
cerebro insight lock --remove <insight_id>
```

Always record the resolved `revision` (returned in `body.revision` and response header `x-cerebro-revision`) in analytical reports.

## 4. Execute Read-Only (`Query`-only) GraphQL & Simulations

`insight-gateway` enforces strict `Query`-only GraphQL execution (mutations and subscriptions are rejected at validation time). What-if simulations are exposed as pure functional `Query` fields that compute counterfactual deltas without mutating database state.

```bash
# Inline read-only GraphQL query (uses cerebro.lock [insights] or server defaultRevision)
cerebro insight query <insight_id> \
  '{ explainDongValuation(hjd10: "4113554500") { revision primaryModelId estimated84eqManwon } }' \
  --format json

# Parameterized query from file + explicit historical revision comparison
cerebro insight query <insight_id> \
  -r <pinned_revision> \
  -f ./query.graphql \
  --variables '{"complexId":"cpx_41135_001"}' \
  --operation-name ExplainComplex \
  -o ./insight_out.json
```

`query` (positional or `--query`) and `--variables` accept inline strings, `@path/to/file`, or `-` (stdin).

### Caller SA Token Delegation (`requires`)

Some insight queries cross-check immutable baseline valuations against live tables or APIs in `data-gateway` / `service-gateway` (listed under `requires.datasets` and `requires.services` in `cerebro insight list`). `insight-gateway` delegates the caller's Service Account token downstream, so the active SA must also hold read permission on those required datasets/services.

## 5. Handling Common `insight-gateway` Errors

- **`INVALID_GRAPHQL` / `MUTATION_NOT_ALLOWED` (`ValidationError`, Exit `2`)**: Query syntax/field mismatch or attempted `mutation`/`subscription`. Re-check `cerebro insight schema <id> --field ...` before retrying.
- **`QUERY_TOO_DEEP` (`EngineLimitError`, Exit `8`)**: Query selection nesting exceeded the insight's configured `maxDepth`. Flatten nested selections or split wide multi-alias queries into focused requests.
- **`NOT_FOUND` / `REVISION_NOT_FOUND` (`ScopeError`, Exit `4`)**: Insight is outside `(SA policy ∩ owner policy) ∩ X-Cerebro-Domains`, or the pinned revision is no longer served. Verify with `cerebro insight list` and `cerebro insight revisions <id>`.
- **`GRAPHQL_EXECUTION_ERROR` / `UPSTREAM_ERROR` / `UPSTREAM_UNAVAILABLE` (`UpstreamError`, Exit `5`)**: Knative Serving cold start (`0 → 1`) timeout or upstream GraphQL resolver failure (`502/503/504`); the CLI/SDK retries transient upstream errors automatically.
