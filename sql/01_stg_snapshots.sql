-- 수집 원본을 분석용으로 정리하는 뷰
-- 같은 대여소·같은 시각이 두 번 적재된 경우(재실행 등) 한 건만 남기고, KST 기준 날짜·시간·요일을 붙입니다.
CREATE OR REPLACE VIEW `ddareungi.stg_snapshots` AS
SELECT
  station_id,
  station_name,
  rack_count,
  bike_count,
  lat,
  lon,
  collected_at,
  DATETIME(collected_at, 'Asia/Seoul')                       AS collected_kst,
  DATE(collected_at, 'Asia/Seoul')                           AS date_kst,
  EXTRACT(HOUR FROM DATETIME(collected_at, 'Asia/Seoul'))    AS hour_kst,
  EXTRACT(DAYOFWEEK FROM DATETIME(collected_at, 'Asia/Seoul')) IN (1, 7) AS is_weekend,
  bike_count = 0                                             AS is_empty,
  bike_count >= rack_count                                   AS is_full
FROM `ddareungi.raw_snapshots`
WHERE bike_count IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY station_id, TIMESTAMP_TRUNC(collected_at, HOUR)
  ORDER BY collected_at DESC
) = 1;
