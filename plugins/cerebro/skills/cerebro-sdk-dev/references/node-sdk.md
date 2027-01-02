# Node.js / TypeScript SDK (`@cerebro/sdk`) Reference

## 1. Installation (Cloudflare R2 Tarball)

`@cerebro/sdk` targets Node.js `>=22.0.0` (ESM + TypeScript `.d.ts`) with zero required dependencies. Check the latest tarball URL and SRI integrity hash at `https://resources.cerebro.crafthomelab.com/npm/latest.json`.

```bash
# Recommended with pnpm (version-pinned URL for reproducible lockfiles)
pnpm add https://resources.cerebro.crafthomelab.com/npm/cerebro-sdk-0.2.4.tgz

# Latest alias
pnpm add https://resources.cerebro.crafthomelab.com/npm/cerebro-sdk-latest.tgz

# npm v12+ blocks bare remote tarball URLs by default (EALLOWREMOTE) unless --allow-remote=all is passed
npm install --allow-remote=all https://resources.cerebro.crafthomelab.com/npm/cerebro-sdk-0.2.4.tgz

# Optional Apache Arrow adapter for QueryResult.toArrowTable()
pnpm add apache-arrow
```

## 2. Persistent Session & Standard Workflow

```ts
import { connect } from '@cerebro/sdk';

// Works across Node >= 22 (ESM). TypeScript or Node 24+ also supports `await using session = await connect(...)`.
const session = await connect({
  domains: ['<domain>'],
  memoryLimit: '4GB',
  timeoutSecs: 300,
});

try {
  const guide = await session.guide(true);
  const datasets = await session.listDatasets({ tier: 'gold' });
  const doc = await session.readDocument('<domain>/<slug>');
  const schema = await session.getTableSchema('<ds>.<table>');

  // Small inline query (check unreadDocs() governance hint)
  const preview = await session.query('SELECT * FROM <ds>.<table> LIMIT 20');
  const unread = preview.unreadDocs();
  for (const docIds of Object.values(unread)) {
    for (const id of docIds) {
      await session.readDocument(id);
    }
  }
  const records = preview.records();

  // Zero-JSON Parquet file export (returns metadata only; safe for large tables)
  const exportMeta = await session.queryParquet(
    'SELECT * FROM <ds>.<table>',
    './out.parquet',
  );
} finally {
  await session.close();
}
```

## 3. Optional Apache Arrow Conversion

```ts
import * as arrow from 'apache-arrow';

const smallResult = await session.query('SELECT col_a, col_b FROM <ds>.<table> LIMIT 500');
const arrowTable = smallResult.toArrowTable(arrow);
```

For datasets exceeding inline row limits (`default = 1,000`, `max = 10,000`), always prefer `await session.queryParquet(...)` instead of raising inline limits.

## 4. Cache, Source Gateway & Insight Gateway Methods

```ts
await session.pull({ datasets: ['<ds>'], pin: true, concurrency: 4 });
const cache = await session.cacheStatus();
await session.cachePrune({ olderThan: '30d', revoked: true, dryRun: true });

// Source Gateway (legacy *Service* aliases remain compatible)
const sources = await session.listSources({ limit: 20 });
const sourceGuide = await session.getSourceGuide('<source>');
const endpoints = await session.searchEndpoints({ query: '<keyword>', sources: ['<source>'] });
const epSchema = await session.getEndpointSchema('<source>.<operation>', 4);
const apiRes = await session.callSource('<source>.<operation>', {
  path: { id: '123' },
  query: { limit: 10 },
});

// Insight Gateway (Query-only GraphQL & immutable revision pinning)
const insights = await session.listInsights({ domain: 'real_estate' });
const insightGuide = await session.getInsightGuide('estate-valuation');
const insightSdl = await session.getInsightSchema('estate-valuation', {
  fields: ['explainComplexValuation'],
});
const revisions = await session.listInsightRevisions('estate-valuation');
const valuation = await session.queryInsight(
  'estate-valuation',
  `query Explain($id: String!) {
     explainComplexValuation(complexId: $id) {
       revision
       quadrant
       priceBridge { observed84eqManwon estimated84eqManwon }
     }
   }`,
  { variables: { id: 'cpx_41135_001' } }, // Optional `revision: '...'` or `noLock: true`
);
```
