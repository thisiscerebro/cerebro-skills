# Spatial SQL, Commercial & WebGL Map Engines (`@cerebro/vis`)

Reference recipes for combining Cerebro DuckLake spatial datasets with Kakao Maps, Naver Maps, Google Maps, MapLibre GL + Deck.gl, and `kr-spatial-boundaries`.

## 1. CRS Transformation & Viewport BBox SQL in DuckDB

Check `spatialCrs` in `cerebro dataset schema <ds>.<table> --format json` first. Korean public datasets frequently store geometries in `EPSG:5179` (UTM-K) or `EPSG:5186`. Always transform to `EPSG:4326` with `always_xy := true` inside DuckDB and bound queries by the active map viewport + `LIMIT` so browser memory stays fast:

```ts
import { createAppClient, normalizeBBox, partitionSpatialRows, type BBox } from '@cerebro/vis';

const client = createAppClient();

export interface ComplexTradeRow {
  complex_id: string;
  complex_name: string;
  median_price_manwon: number | null;
  trade_count: number;
  lon: number | null;
  lat: number | null;
}

export async function fetchViewportComplexes(viewport: BBox) {
  const bbox = normalizeBBox(viewport);
  const res = await client.queryRows<ComplexTradeRow>({
    datasets: ['re_apt_trade'],
    bbox,
    limit: 5000,
    sql: `
      WITH transformed AS (
        SELECT
          complex_id,
          complex_name,
          MEDIAN(price_manwon) AS median_price_manwon,
          COUNT(*) AS trade_count,
          ST_Transform(geom_5179, 'EPSG:5179', 'EPSG:4326', always_xy := true) AS geom_wgs84
        FROM re_apt_trade.trades
        WHERE trade_ym >= $min_ym
        GROUP BY complex_id, complex_name, geom_5179
      )
      SELECT
        complex_id,
        complex_name,
        median_price_manwon,
        trade_count,
        ST_X(geom_wgs84) AS lon,
        ST_Y(geom_wgs84) AS lat
      FROM transformed
      WHERE geom_wgs84 IS NULL
         OR (
           ST_X(geom_wgs84) BETWEEN $west AND $east
           AND ST_Y(geom_wgs84) BETWEEN $south AND $north
         )
      LIMIT 5000
    `,
    params: {
      min_ym: '202501',
      west: bbox.west,
      south: bbox.south,
      east: bbox.east,
      north: bbox.north,
    },
  });

  // Never plot NULL or swapped (lat, lon) coordinates at (0, 0)!
  const partitioned = partitionSpatialRows(
    res.rows,
    (row) => (row.lon !== null && row.lat !== null ? [row.lon, row.lat] : null),
    { koreaBoundsCheck: true },
  );

  return {
    valid: partitioned.valid,       // Array<{ row: ComplexTradeRow; point: [lon, lat] }>
    missingCount: partitioned.missing.length,
    invalidCount: partitioned.invalid.length,
    context: res.context,
  };
}
```

For polygon/choropleth queries, use `client.queryGeoJson({ datasets, sql, geometryColumn: 'geojson' })` with `ST_AsGeoJSON(ST_Transform(geom_5179, 'EPSG:5179', 'EPSG:4326', always_xy := true)) AS geojson` and validate with `validateGeoJsonWgs84(fc, { koreaBoundsCheck: true })`.

## 2. Mounting Any of the 4 Map Providers + Vendor-Native `rawMap` Escape Hatch

`mountMap` bootstraps the selected kit from `/__cerebro/kits/<kitId>/bootstrap` (`Cache-Control: no-store`), injects the vendor script or static bundle once, normalizes `[lon, lat]` center coordinates via `toProviderPoint`, and hands back `{ provider, rawMap, sdkRoot }` for full vendor-native customization:

```tsx
import { useEffect, useRef } from 'react';
import { createAppClient, mountMap, toProviderPoint, type MapProvider } from '@cerebro/vis';

const client = createAppClient();

export function SpatialCanvas({
  provider,
  center,
  zoom = 14,
  enableCadastral = false,
}: {
  provider: MapProvider; // 'kakao' | 'naver' | 'google' | 'maplibre'
  center: readonly [number, number]; // Always [lon, lat] WGS84!
  zoom?: number;
  enableCadastral?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    let disposed = false;
    let cleanup: (() => void) | undefined;

    void mountMap({
      client,
      provider,
      container: containerRef.current,
      center,
      zoom,
      onMapReady: ({ rawMap, sdkRoot }) => {
        if (disposed) return;

        // Escape hatch examples: access 100% of vendor-native map capabilities!
        if (provider === 'kakao' && enableCadastral) {
          const kakao = sdkRoot as { maps: { MapTypeId: { USE_DISTRICT: unknown } } };
          (rawMap as { addOverlayMapTypeId: (id: unknown) => void }).addOverlayMapTypeId(
            kakao.maps.MapTypeId.USE_DISTRICT,
          );
        }

        if (provider === 'naver' && enableCadastral) {
          const naver = sdkRoot as { maps: { CadastralLayer: new () => { setMap: (m: unknown) => void } } };
          new naver.maps.CadastralLayer().setMap(rawMap);
        }
      },
    }).then((handle) => {
      if (disposed) handle.destroy();
      else cleanup = () => handle.destroy();
    });

    return () => {
      disposed = true;
      cleanup?.();
    };
  }, [provider, center[0], center[1], zoom, enableCadastral]);

  return <div ref={containerRef} className="h-[640px] w-full rounded-xl border border-slate-200" />;
}
```

- **Converting Marker Coordinates**: When placing vendor-native markers/polygons on `rawMap`, call `toProviderPoint(provider, [lon, lat], sdkRoot)` so `[lon, lat]` is converted to `new kakao.maps.LatLng(lat, lon)` / `new naver.maps.LatLng(lat, lon)` / `{ lat, lng }` without manual axis-swap bugs.

## 3. High-Density WebGL Layers (`attachDeckOverlay`) & Reference Boundaries

When rendering tens of thousands of points, isochrones, or 3D hexagons (or overlaying WebGL layers atop `maplibre`, `google`, `kakao`, or `naver`), attach a Deck.gl overlay:

```ts
import { attachDeckOverlay } from '@cerebro/vis';

// Example with MapLibreMapboxOverlay or GoogleMapsOverlay from deck.gl:
const overlay = attachDeckOverlay({
  provider: 'maplibre',
  rawMap,
  createOverlay: () => new MapboxOverlay({ interleaved: true, layers: initialLayers }),
});

// Later on filter/slider updates:
overlay.setLayers(updatedLayers);

// On unmount:
overlay.detach();
```

- **Canonical Administrative Boundaries & Offline Korean Fonts (`kr-spatial-boundaries`)**:
  Pull and lock `cerebro kit pull kr-spatial-boundaries --lock`, then call `const asset = await client.bootstrapKit('kr-spatial-boundaries')` (`kind === 'reference_asset'`) to obtain verified `EPSG:4326` administrative boundary PMTiles/GeoJSON URLs and Pretendard PBF font glyph ranges for crisp Korean labels in `maplibre-deckgl`.
