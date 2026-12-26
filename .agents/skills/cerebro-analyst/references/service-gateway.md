# External API Proxy (`service-gateway`) Workflow

Cerebro's `cerebro service` commands proxy read-only calls to external APIs governed by the active Service Account's policies and user Connections—sharing the exact same JSON envelope and Exit Codes (`0~8`) as `cerebro dataset`.

*(Note: `service` commands require online gateway connectivity and return `OFFLINE_MODE` Exit `6` if `--offline` is set.)*

## 1. Discover Permitted Services & Endpoints

```bash
# List all permitted services for the active SA & domains
cerebro service list --format json

# Semantic search across services
cerebro service search "<keyword>" --limit 10 --format json

# Search endpoints across services or OpenAPI tags
cerebro service endpoints "<query>" --service <service1,service2> --format json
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

- **`WRONG_TOOL` (`ValidationError`, Exit `2`)**: Endpoint is write/mutating or incompatible with `call_read`; follow `error.hint` and do not retry as a read call.
- **`NEEDS_CONNECTION` (`AuthError`, Exit `3`)**: The owning user has not authorized an external Connection for this service/SA. Surface `error.connectUrl` directly to the user so they can connect it in the Cerebro web UI, then retry.
- **`UNKNOWN_ENDPOINT` (`ScopeError`, Exit `4`)**: Either the endpoint name is wrong or excluded from `(SA policy ∩ owner policy)`. Verify via `cerebro service endpoints`.
- **`RATE_LIMITED` (`UpstreamError`, Exit `5`)**: Respect `retryAfterSeconds` before retrying manually if internal jittered backoff already exhausted retries.
