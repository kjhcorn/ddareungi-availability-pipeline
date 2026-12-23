-- 대여소 × 평일/주말 × 시간대별 상태 요약
-- empty_rate: 그 시간대에 자전거가 0대였던 비율 (빌리러 왔다가 못 빌릴 위험)
-- full_rate : 거치대가 꽉 찼던 비율 (반납하러 왔다가 못 할 위험)
CREATE OR REPLACE TABLE `ddareungi.mart_station_hour` AS
SELECT
  station_id,
  ANY_VALUE(station_name) AS station_name,
  ANY_VALUE(lat)          AS lat,
  ANY_VALUE(lon)          AS lon,
  is_weekend,
  hour_kst,
  COUNT(*)                           AS snapshots,
  COUNT(DISTINCT date_kst)           AS days,
  ROUND(AVG(bike_count), 1)          AS avg_bikes,
  ROUND(AVG(rack_count), 1)          AS avg_racks,
  ROUND(AVG(CAST(is_empty AS INT64)), 3) AS empty_rate,
  ROUND(AVG(CAST(is_full  AS INT64)), 3) AS full_rate
FROM `ddareungi.stg_snapshots`
GROUP BY station_id, is_weekend, hour_kst;
