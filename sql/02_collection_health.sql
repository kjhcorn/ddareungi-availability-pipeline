-- 수집 상태 점검: 날짜·시간별로 몇 곳이 들어왔는지, 빠진 시간이 있는지
-- 대시보드 첫 페이지에 두고, 분석 전에 "데이터가 믿을 만한가"부터 봅니다.
WITH hours AS (
  SELECT ts
  FROM UNNEST(GENERATE_TIMESTAMP_ARRAY(
    (SELECT TIMESTAMP_TRUNC(MIN(collected_at), HOUR) FROM `ddareungi.raw_snapshots`),
    (SELECT TIMESTAMP_TRUNC(MAX(collected_at), HOUR) FROM `ddareungi.raw_snapshots`),
    INTERVAL 1 HOUR)) AS ts
),
got AS (
  SELECT TIMESTAMP_TRUNC(collected_at, HOUR) AS ts, COUNT(DISTINCT station_id) AS stations
  FROM `ddareungi.raw_snapshots`
  GROUP BY ts
)
SELECT
  DATETIME(h.ts, 'Asia/Seoul') AS hour_kst,
  IFNULL(g.stations, 0)       AS stations,
  g.ts IS NULL                AS missing
FROM hours h
LEFT JOIN got g USING (ts)
ORDER BY hour_kst;
