# External API Proxy (`service-gateway`) Workflow

Cerebro's `cerebro service` commands proxy read-only calls to external APIs governed by the active Service Account's policies and user Connections—sharing the exact same JSON envelope and Exit Codes (`0~8`) as `cerebro dataset`.

*(Note: `service` commands require online gateway connectivity and return `OFFLINE_MODE` Exit `6` if `--offline` is set.)*

## 1. Discover Permitted Services & Endpoints

Prefer deterministic listing / local keyword filtering (`--format table`, `--keyword`, `--all`, or `--offset 50`) so you do not miss page 2+ services (`total > 50`) or fail when the semantic embedding node is asleep:

```bash
# List permitted services cleanly (if total > 50, pass --all or --offset 50)
cerebro service list --format table
cerebro service list --keyword "<keyword>" --format table

# List endpoints for target service(s) or filter locally by keyword / OpenAPI tag
cerebro service endpoints --service <service1,service2> --format table
cerebro service endpoints --service <service1> --keyword "<keyword>" --format table

# Optional semantic search (falls back to list/--keyword if EMBEDDING_UNAVAILABLE occurs)
cerebro service search "<natural_language_query>" --limit 10 --format table
```

## 2. Read Service Guide & Endpoint Schema First

Never guess path/query/body shapes or side-effect rules before calling:

```bash
cerebro service guide <service>
cerebro service schema <service>.<operation> --response-depth 4 --format json
```

## 3. Execute Read-Only Calls

Pass the full `endpoint` string returned by `cerebro service endpoints` verbatim (already prefixed with `<service>.`), and nest location keys (`path`, `query`, `headers`, `cookies`, `body`) when using combined `--args`:

```bash
# Single call (granular --path/--query/--header/--cookie/--body or combined --args)
cerebro service call <service>.<operation> \
  --path '{"id":"123"}' \
  --query '{"limit":20}' \
  --format json

# Combined --args (requires top-level location wrapper, e.g. {"path":{...},"query":{...}})
cerebro service call ecos.listStatisticTables \
  --args '{"path":{"startCount":1,"endCount":5}}' \
  --format json

# Save large API responses directly to file
cerebro service call <service>.<operation> --args @args.json -o ./api_out.json

# Batch up to 10 read-only calls in parallel
cerebro service multi-call --calls '[{"endpoint":"svc.op1","args":{"query":{"a":1}}}]'
```

`--args`, `--path`, `--query`, `--header`, `--cookie`, `--body`, and `multi-call --calls` all accept inline JSON, `@path/to/file.json`, or `-` (stdin).

## 4. Handling Common `service-gateway` Errors

- **`EMBEDDING_UNAVAILABLE` (`UpstreamError`, Exit `5`)**: The semantic embedding backend is temporarily offline. Do **not** assume the service or endpoint is missing—re-run `cerebro service list` or `cerebro service endpoints --service <svc>` **without** a positional search query (using `--keyword <kw>`, `--all`, or `--offset 50` pagination).
- **`WRONG_TOOL` (`ValidationError`, Exit `2`)**: Endpoint is write/mutating or incompatible with `call_read`; follow `error.hint` and do not retry as a read call.
- **`NEEDS_CONNECTION` (`AuthError`, Exit `3`)**: The owning user has not authorized an external Connection for this service/SA. Surface `error.connectUrl` directly to the user so they can connect it in the Cerebro web UI, then retry.
- **`UNKNOWN_ENDPOINT` (`ScopeError`, Exit `4`)**: Either the endpoint name is wrong or excluded from `(SA policy ∩ owner policy)`. Verify via `cerebro service endpoints --service <svc>`.
- **`RATE_LIMITED` (`UpstreamError`, Exit `5`)**: Respect `retryAfterSeconds` before retrying manually if internal jittered backoff already exhausted retries.
