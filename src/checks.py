"""적재 전에 한 번의 수집 결과를 검사합니다.

검사에 걸리면 그 회차는 적재하지 않습니다. 잘못된 데이터가 쌓인 뒤 고치는 것보다
들어오기 전에 막는 편이 싸기 때문입니다. (장바구니 분석에서 중복 집계로 신뢰도가
950%까지 나왔던 경험을 파이프라인 단계로 옮긴 것)
"""
from __future__ import annotations

import pandas as pd

MIN_STATIONS = 1000        # 서울 따릉이 대여소는 수천 곳. 이보다 적으면 페이지 누락을 의심
SEOUL_LAT = (37.4, 37.75)  # 서울 위도·경도 범위(여유 포함)
SEOUL_LON = (126.7, 127.25)


class CheckError(Exception):
    pass


def run_checks(df: pd.DataFrame, min_stations: int = MIN_STATIONS) -> str:
    """치명적 문제는 CheckError, 가벼운 문제는 경고 문자열로 돌려줍니다."""
    if len(df) < min_stations:
        raise CheckError(f"대여소가 {len(df)}곳뿐입니다(최소 {min_stations}). 페이지 누락 가능성")

    dup = df["station_id"].duplicated().sum()
    if dup:
        raise CheckError(f"같은 대여소 ID가 {dup}건 중복됩니다")

    if df["station_id"].isna().any() or (df["station_id"].astype(str).str.strip() == "").any():
        raise CheckError("대여소 ID가 빈 행이 있습니다")

    negative = (df["bike_count"] < 0).sum() + (df["rack_count"] < 0).sum()
    if negative:
        raise CheckError(f"음수 대수가 {negative}건 있습니다")

    warnings = []
    null_counts = int(df["bike_count"].isna().sum())
    if null_counts:
        warnings.append(f"대수 값 없음 {null_counts}곳")
    out_of_seoul = int((~df["lat"].between(*SEOUL_LAT) | ~df["lon"].between(*SEOUL_LON)).sum())
    if out_of_seoul:
        warnings.append(f"서울 밖 좌표 {out_of_seoul}곳")
    # 거치대보다 자전거가 많은 건 실제로도 생깁니다(거치대 옆 임시 주차). 오류가 아니라 기록만.
    over = int((df["bike_count"] > df["rack_count"]).sum())
    if over:
        warnings.append(f"거치대 초과 {over}곳")
    empty = int((df["bike_count"] == 0).sum())
    summary = f"빈 대여소 {empty}곳({empty / len(df):.1%})"
    return summary + (" / 참고: " + ", ".join(warnings) if warnings else "")
