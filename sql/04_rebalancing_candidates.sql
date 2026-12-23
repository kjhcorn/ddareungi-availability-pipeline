-- 재배치 후보: 평일 출근 시간(7~9시)에 자주 비는 대여소와 자주 넘치는 대여소
-- days >= 10 : 표본이 적은 대여소는 비율이 들쭉날쭉하므로 제외 (수집 기간이 짧으면 기준을 낮추세요)
WITH morning AS (
  SELECT
    station_id,
    ANY_VALUE(station_name) AS station_name,
    ANY_VALUE(lat) AS lat,
    ANY_VALUE(lon) AS lon,
    SUM(snapshots) AS snapshots,
    MIN(days) AS days,
    ROUND(SUM(empty_rate * snapshots) / SUM(snapshots), 3) AS empty_rate,
    ROUND(SUM(full_rate * snapshots) / SUM(snapshots), 3)  AS full_rate
  FROM `ddareungi.mart_station_hour`
  WHERE NOT is_weekend AND hour_kst BETWEEN 7 AND 9
  GROUP BY station_id
)
SELECT
  *,
  CASE
    WHEN empty_rate >= 0.5 THEN '자주 비는 곳 (채워 넣기)'
    WHEN full_rate  >= 0.5 THEN '자주 넘치는 곳 (빼 오기)'
  END AS action
FROM morning
WHERE days >= 10
  AND (empty_rate >= 0.5 OR full_rate >= 0.5)
ORDER BY GREATEST(empty_rate, full_rate) DESC;
