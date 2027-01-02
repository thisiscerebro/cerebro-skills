# External Data Source Proxy (`source-gateway`) Workflow

Cerebro's `cerebro source` commands (legacy alias: `cerebro service`) proxy read-only calls to external Data Sources governed by the active Agent (Service Account)'s policies and owner Provider Keys / Connections—sharing the exact same JSON envelope and Exit Codes (`0~8`) as `cerebro dataset`.

*(Note: `source` commands require online gateway connectivity and return `OFFLINE_MODE` Exit `6` if `--offline` is set.)*

## 1. Discover Permitted Sources & Endpoints

Prefer deterministic listing / local keyword filtering (`--format table`, `--keyword`, `--all`, or `--offset 50`) so you do not miss page 2+ sources (`total > 50`) or fail when the semantic embedding node is asleep:

```bash
# List permitted sources cleanly (if total > 50, pass --all or --offset 50)
cerebro source list --format table
cerebro source list --keyword "<keyword>" --format table

# List endpoints for target source(s) or filter locally by keyword / OpenAPI tag
cerebro source endpoints --source <source1,source2> --format table
cerebro source endpoints --source <source1> --keyword "<keyword>" --format table

# Optional semantic search (falls back to list/--keyword if EMBEDDING_UNAVAILABLE occurs)
cerebro source search "<natural_language_query>" --limit 10 --format table
```

## 2. Read Source Guide & Endpoint Schema First

Never guess path/query/body shapes or side-effect rules before calling:

```bash
cerebro source guide <source>
cerebro source schema <source>.<operation> --response-depth 4 --format json
```

## 3. Execute Read-Only Calls

Pass the full `endpoint` string returned by `cerebro source endpoints` verbatim (already prefixed with `<source>.`), and nest location keys (`path`, `query`, `headers`, `cookies`, `body`) when using combined `--args`:

```bash
# Single call (granular --path/--query/--header/--cookie/--body or combined --args)
cerebro source call <source>.<operation> \
  --path '{"id":"123"}' \
  --query '{"limit":20}' \
  --format json

# Combined --args (requires top-level location wrapper, e.g. {"path":{...},"query":{...}})
cerebro source call ecos.listStatisticTables \
  --args '{"path":{"startCount":1,"endCount":5}}' \
  --format json

# Save large API responses directly to file
cerebro source call <source>.<operation> --args @args.json -o ./api_out.json

# Batch up to 10 read-only calls in parallel
cerebro source multi-call --calls '[{"endpoint":"src.op1","args":{"query":{"a":1}}}]'
```

`--args`, `--path`, `--query`, `--header`, `--cookie`, `--body`, and `multi-call --calls` all accept inline JSON, `@path/to/file.json`, or `-` (stdin).

## 4. Handling Common `source-gateway` Errors

- **`EMBEDDING_UNAVAILABLE` (`UpstreamError`, Exit `5`)**: The semantic embedding backend is temporarily offline. Do **not** assume the source or endpoint is missing—re-run `cerebro source list` or `cerebro source endpoints --source <src>` **without** a positional search query (using `--keyword <kw>`, `--all`, or `--offset 50` pagination).
- **`WRONG_TOOL` (`ValidationError`, Exit `2`)**: Endpoint is write/mutating or incompatible with `call_read`; follow `error.hint` and do not retry as a read call.
- **`NEEDS_CONNECTION` (`AuthError`, Exit `3`)**: The owning user has not configured a Provider Key or Connection for this source/SA in `https://console.cerebro.crafthomelab.com` (`Agents & Keys > Provider Keys`). Surface `error.connectUrl` directly to the user so they can connect it, then retry.
- **`UNKNOWN_ENDPOINT` (`ScopeError`, Exit `4`)**: Either the endpoint name is wrong or excluded from `(SA policy ∩ owner policy)`. Verify via `cerebro source endpoints --source <src>`.
- **`RATE_LIMITED` (`UpstreamError`, Exit `5`)**: Respect `retryAfterSeconds` before retrying manually if internal jittered backoff already exhausted retries.
