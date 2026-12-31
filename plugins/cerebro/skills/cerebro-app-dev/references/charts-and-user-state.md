# Time-Series Charts, What-if Insights, User State & BYOK (`@cerebro/vis`)

Reference recipes for TradingView charting, `insight-gateway` What-if controls, writable `.cerebro/local_user.sqlite` persistence, governance status bars, and BYOK deployment.

## 1. TradingView Charts with `NULL` Whitespace & Epistemic Styling

Financial, macro, and real-estate series frequently contain months/days without observed trades (`NULL`) alongside model estimates (`synthetic_estimate`). Never replace `NULL` with `0`:

```ts
import {
  buildConfidenceBandSeries,
  buildPolicyRegimeBands,
  buildTimeSeriesWithGaps,
  EPISTEMIC_SERIES_STYLES,
} from '@cerebro/vis';

interface MonthlyValuationRow {
  ym: string;                 // e.g. '202503' or '2025-03' -> normalized to '2025-03-01'
  observed_median: number | null;
  fair_estimate: number | null;
  fair_p10: number | null;
  fair_p90: number | null;
}

export function prepareValuationChartData(rows: readonly MonthlyValuationRow[]) {
  // 1) Observed trades: solid line, NULL months emitted as TradingView Whitespace ({ time })
  const observedPoints = buildTimeSeriesWithGaps(rows, {
    getTime: (r) => r.ym,
    getValue: (r) => r.observed_median,
  });
  const observedStyle = EPISTEMIC_SERIES_STYLES.observed_fact; // lineStyle: 'solid', lineWidth: 2

  // 2) Model fair-value estimate: dashed line + p10..p90 uncertainty band
  const estimateBands = buildConfidenceBandSeries(rows, {
    getTime: (r) => r.ym,
    getEstimate: (r) => r.fair_estimate,
    getLower: (r) => r.fair_p10,
    getUpper: (r) => r.fair_p90,
  });
  const estimateStyle = EPISTEMIC_SERIES_STYLES.synthetic_estimate; // lineStyle: 'dashed'

  // 3) Policy regime markers (e.g. DSR regulation / land transaction permit zones)
  const regimes = buildPolicyRegimeBands([
    { id: 'dsr-stage3', label: '스트레스 DSR 3단계', startTime: '2025-07', endTime: '2026-12' },
  ]);

  return { observedPoints, observedStyle, estimateBands, estimateStyle, regimes };
}
```

- **Licensed TradingView Advanced Charts (`tradingview-advanced`)**:
  1. Ensure the SA has `kit:tradingview-advanced` scope and run `cerebro kit pull tradingview-advanced --lock` (downloads via short-lived R2 STS lease into `~/.cerebro/cache/kits/tradingview-advanced/<version>/` and serves locally from BFF).
  2. Wire `createCerebroDatafeed({ symbols, fetchBars })` from `@cerebro/vis` to feed DuckDB / `insight-gateway` bars directly into the Charting Library widget without external vendor servers.

## 2. Interactive `insight-gateway` What-if Simulation Panels

Combine map selection (`complexId`) with user-controlled macro/financial sliders (`interestRateBpsDelta`, `jeonseRatioOverride`) via `client.queryInsight`:

```ts
const valuation = await client.queryInsight<{
  complexValuation: {
    fairPrice84Manwon: number | null;
    gapManwon: number | null;
    expectedReturn5yPct: number | null;
  };
}>({
  insight: 'estate-valuation',
  // Omit `revision` to use the immutable revision pinned in cerebro.lock, or pass explicit revision
  query: `
    query Sim($complexId: ID!, $rateDeltaBps: Int!) {
      complexValuation(complexId: $complexId, rateDeltaBps: $rateDeltaBps) {
        fairPrice84Manwon
        gapManwon
        expectedReturn5yPct
      }
    }
  `,
  variables: { complexId: selectedComplexId, rateDeltaBps: userSliderBps },
});
```

## 3. Combining Read-Only Cerebro Data with Writable Local User State

Cerebro DuckLake tables and `insight-gateway` models are strictly read-only. Store user-authored watchlists, custom region tags, memo notes, and saved filter presets in `.cerebro/local_user.sqlite` via `CerebroAppClient`:

```ts
export interface WatchlistEntry {
  complexId: string;
  targetBuyManwon: number;
  memo: string;
  updatedAt: string;
}

// Save or update a user's personal watchlist item
await client.putUserState('watchlist', complexId, {
  complexId,
  targetBuyManwon: 145000,
  memo: '역세권 평지, 초품아 현장 확인 예정',
  updatedAt: new Date().toISOString(),
} satisfies WatchlistEntry);

// List all saved entries in the 'watchlist' namespace
const allWatchlist = await client.getUserState<{
  namespace: string;
  items: Array<{ key: string; value: WatchlistEntry; updatedAt: string }>;
}>('watchlist');

// Remove an item
await client.deleteUserState('watchlist', complexId);
```

- **Custom Local BFF SQL `JOIN` Extension**: Because `server/bff.mjs` lives inside the user's app directory, you can also extend `server/bff.mjs` with custom domain routes that read `.cerebro/local_user.sqlite` (`node:sqlite` `DatabaseSync`) and enrich or filter DuckDB query results before returning JSON to the UI.

## 4. Mandatory Governance Bar & BYOK Deployment

1. **Governance Bar (`evaluateGovernanceStatus`)**:
   ```tsx
   import { useEffect, useState } from 'react';
   import { createAppClient, evaluateGovernanceStatus, type GovernanceStatusView } from '@cerebro/vis';

   const client = createAppClient();

   export function GovernanceFooter({ lastQueryContext }: { lastQueryContext?: Record<string, unknown> }) {
     const [view, setView] = useState<GovernanceStatusView | null>(null);

     useEffect(() => {
       void client.getGovernance().then((lock) => {
         setView(evaluateGovernanceStatus(lock, lastQueryContext));
       });
     }, [lastQueryContext]);

     if (!view) return null;
     return (
       <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-4 py-2 text-xs text-slate-600">
         <div className="flex flex-wrap items-center gap-2">
           <span className="font-semibold">{view.reproducible ? 'Locked (cerebro.lock)' : 'Unlocked'}</span>
           {view.badges.map((b) => (
             <span key={`${b.kind}:${b.id}`} className="rounded border border-slate-300 bg-white px-2 py-0.5 font-mono">
               {b.kind}:{b.id}@{b.revisionOrVersion}
             </span>
           ))}
         </div>
         {view.warnings.length > 0 && (
           <div className="font-medium text-amber-700">
             {view.warnings.map((w) => w.message).join(' · ')}
           </div>
         )}
       </footer>
     );
   }
   ```
2. **BYOK (`.env`) for Custom Ports or Self-Deployment**:
   - Platform-issued `external_sdk` keys (`kakao-maps`, `naver-maps`, `google-maps`) are restricted to `http://localhost:43110` and `http://127.0.0.1:43110`.
   - To run on a custom domain/port or deploy internally, copy `.env.example` to `.env` and set the kit's `byokEnvVar` from `cerebro kit manifest <id>`:
     ```dotenv
     CEREBRO_KIT_KAKAO_MAPS_KEY=your_own_javascript_app_key
     CEREBRO_KIT_NAVER_MAPS_KEY=your_own_ncp_client_id
     CEREBRO_KIT_GOOGLE_MAPS_KEY=your_own_google_maps_browser_key
     ```
