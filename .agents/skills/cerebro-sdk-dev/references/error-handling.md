# SDK Exception Hierarchy & Recovery Reference

Both `cerebro-sdk` (Python) and `@cerebro/sdk` (TypeScript) map CLI Exit Codes `2..8` to 7 typed subclasses of `CerebroError`. Never branch on human message prose; inspect the exception class, `.code`, `.hint`, and recovery attributes.

| Exit Code | Exception Class | Common `code` Values | Relevant Metadata Attributes | Standard Recovery |
|---:|---|---|---|---|
| `2` | `ValidationError` | `INVALID_ARGUMENTS`, `SQL_SYNTAX_ERROR`, `INVALID_GRAPHQL`, `MUTATION_NOT_ALLOWED`, `LOCK_DRIFT`, `WRONG_TOOL` | `pointer`, `endpoint` | Do not retry; fix arguments, SQL/GraphQL SDL fields, `cerebro.lock --upgrade`, or read-only endpoint choice |
| `3` | `AuthError` | `UNAUTHENTICATED`, `SERVICE_ACCOUNT_REQUIRED`, `FORBIDDEN`, `NEEDS_CONNECTION` | `connect_url` / `connectUrl`, `status` | Verify SA credentials (`cerebro login` / `CEREBRO_API_KEY`); if `NEEDS_CONNECTION`, prompt user to visit `connect_url` |
| `4` | `ScopeError` | `UNKNOWN_DATASET`, `NOT_FOUND`, `SNAPSHOT_EXPIRED`, `UNKNOWN_ENDPOINT`, `REVISION_NOT_FOUND` | `dataset`, `endpoint` | Do not retry; inspect SA permissions/domains or check `insight revisions` / unpin expired snapshot |
| `5` | `UpstreamError` | `RATE_LIMITED`, `IAM_UNAVAILABLE`, `UPSTREAM_ERROR`, `UPSTREAM_UNAVAILABLE`, `GRAPHQL_EXECUTION_ERROR`, `DATASET_PREPARING` | `retry_after_seconds` / `retryAfterSeconds` | SDK already retried 3x with jittered backoff; wait `retry_after_seconds` before resuming |
| `6` | `StorageCacheError` | `CACHE_MISS_OFFLINE`, `DISK_FULL`, `KEYCHAIN_UNAVAILABLE`, `OFFLINE_MODE` | `hint`, `detail` | Run `pull` while online, drop `--offline` for `service`/`insight`, or `cache_prune(older_than="30d", revoked=True)` |
| `7` | `ClientCompatError` | `BINARY_NOT_FOUND`, `CLIENT_UPGRADE_REQUIRED`, `EXTENSION_LOAD_FAILED`, `OPTIONAL_DEPENDENCY_MISSING` | `min_client_version` / `minClientVersion`, `hint` | Install/upgrade `cerebro` CLI or optional Python/Arrow extras (`cerebro doctor`) |
| `8` | `EngineLimitError` | `QUERY_TIMEOUT`, `MEMORY_EXCEEDED`, `LIMIT_EXCEEDED`, `QUERY_TOO_DEEP` | `hint`, `detail` | Narrow filters/selection depth, raise `memory_limit` locally, or switch from `remote=True` to local DuckDB |

## Python Example

```python
import time
from cerebro import (
    AuthError,
    ClientCompatError,
    EngineLimitError,
    StorageCacheError,
    UpstreamError,
    connect,
)

try:
    with connect(domains=["<domain>"]) as session:
        df = session.query_polars("SELECT * FROM <ds>.<table>")
except AuthError as err:
    if err.code == "NEEDS_CONNECTION" and err.connect_url:
        print(f"Connect external service in browser: {err.connect_url}")
    raise
except UpstreamError as err:
    if err.retry_after_seconds:
        time.sleep(err.retry_after_seconds)
    raise
except StorageCacheError as err:
    print(f"Cache issue [{err.code}]: {err.hint}")
    raise
except (ClientCompatError, EngineLimitError) as err:
    print(f"Runtime issue [{err.code}]: {err.hint}")
    raise
```

## TypeScript Example

```ts
import {
  AuthError,
  ClientCompatError,
  EngineLimitError,
  StorageCacheError,
  UpstreamError,
  connect,
} from '@cerebro/sdk';

try {
  const session = await connect({ domains: ['<domain>'] });
  try {
    await session.queryParquet('SELECT * FROM <ds>.<table>', './out.parquet');
  } finally {
    await session.close();
  }
} catch (err) {
  if (err instanceof AuthError && err.code === 'NEEDS_CONNECTION' && err.connectUrl) {
    console.error(`Authorize connection first: ${err.connectUrl}`);
  } else if (err instanceof UpstreamError && err.retryAfterSeconds) {
    console.error(`Rate limited; retry after ${err.retryAfterSeconds}s`);
  } else if (
    err instanceof StorageCacheError ||
    err instanceof ClientCompatError ||
    err instanceof EngineLimitError
  ) {
    console.error(`[${err.code}] ${err.message} (${err.hint ?? ''})`);
  }
  throw err;
}
```
