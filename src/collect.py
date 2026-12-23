"""따릉이 실시간 대여소 현황을 한 번 수집해 BigQuery(또는 로컬 CSV)에 적재합니다.

API: 서울 열린데이터광장 '서울시 공공자전거 실시간 대여정보' (bikeList)
     한 번에 최대 1,000건이라 1~1000, 1001~2000 ... 순서로 나눠 부릅니다.

실행
    python -m src.collect                 # BigQuery 적재 (환경변수 필요)
    python -m src.collect --local out/    # 로컬 CSV로 저장 (BigQuery 없이 테스트)

환경변수
    SEOUL_API_KEY   서울 열린데이터광장 인증키
    GCP_PROJECT     BigQuery 프로젝트 ID
    BQ_DATASET      데이터셋 이름 (기본 ddareungi)
    GOOGLE_APPLICATION_CREDENTIALS  서비스 계정 키 파일 경로
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

from src.checks import CheckError, run_checks

API_URL = "http://openapi.seoul.go.kr:8088/{key}/json/bikeList/{start}/{end}/"
PAGE_SIZE = 1000
MAX_PAGES = 10  # 대여소 1만 개까지. 무한 반복 방지용
KST = timezone(timedelta(hours=9))

COLUMNS = {
    "stationId": "station_id",
    "stationName": "station_name",
    "rackTotCnt": "rack_count",
    "parkingBikeTotCnt": "bike_count",
    "shared": "shared_pct",
    "stationLatitude": "lat",
    "stationLongitude": "lon",
}


def fetch_page(key: str, start: int, end: int, session: requests.Session, retries: int = 3) -> dict:
    url = API_URL.format(key=key, start=start, end=end)
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, timeout=20)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as err:
            if attempt == retries:
                raise
            print(f"  {start}-{end} 호출 실패({err}), {attempt * 5}초 뒤 다시 시도", file=sys.stderr)
            time.sleep(attempt * 5)
    raise RuntimeError("unreachable")


def parse_page(payload: dict) -> list[dict]:
    """응답 JSON에서 대여소 행을 꺼냅니다. 마지막 페이지 다음은 INFO-200(데이터 없음)이 옵니다."""
    if "rentBikeStatus" in payload:
        body = payload["rentBikeStatus"]
        code = body.get("RESULT", {}).get("CODE", "")
        if code not in ("INFO-000", ""):
            raise RuntimeError(f"API 오류: {body.get('RESULT')}")
        return body.get("row", [])
    code = payload.get("CODE") or payload.get("RESULT", {}).get("CODE")
    if code == "INFO-200":  # 해당하는 데이터가 없음 = 마지막 페이지를 지남
        return []
    raise RuntimeError(f"예상하지 못한 응답: {str(payload)[:300]}")


def to_frame(rows: list[dict], collected_at: datetime) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise RuntimeError(f"응답에 없는 필드: {missing}")
    df = df[list(COLUMNS)].rename(columns=COLUMNS)
    for col in ("rack_count", "bike_count", "shared_pct"):
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    for col in ("lat", "lon"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["station_name"] = df["station_name"].str.strip()
    df["collected_at"] = pd.Timestamp(collected_at)  # timezone 포함(KST)
    return df


def collect(key: str) -> pd.DataFrame:
    collected_at = datetime.now(KST).replace(second=0, microsecond=0)
    rows: list[dict] = []
    with requests.Session() as session:
        for page in range(MAX_PAGES):
            start = page * PAGE_SIZE + 1
            batch = parse_page(fetch_page(key, start, start + PAGE_SIZE - 1, session))
            rows.extend(batch)
            if len(batch) < PAGE_SIZE:
                break
    return to_frame(rows, collected_at)


def load_to_bigquery(df: pd.DataFrame, project: str, dataset: str, table: str = "raw_snapshots") -> None:
    from google.cloud import bigquery  # BigQuery를 쓸 때만 필요

    client = bigquery.Client(project=project)
    table_id = f"{project}.{dataset}.{table}"
    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        time_partitioning=bigquery.TimePartitioning(field="collected_at"),
        schema=[
            bigquery.SchemaField("station_id", "STRING"),
            bigquery.SchemaField("station_name", "STRING"),
            bigquery.SchemaField("rack_count", "INT64"),
            bigquery.SchemaField("bike_count", "INT64"),
            bigquery.SchemaField("shared_pct", "INT64"),
            bigquery.SchemaField("lat", "FLOAT64"),
            bigquery.SchemaField("lon", "FLOAT64"),
            bigquery.SchemaField("collected_at", "TIMESTAMP"),
        ],
    )
    # 스트리밍 삽입이 아니라 적재 작업(load job)을 씁니다. BigQuery 무료 샌드박스에서도 동작합니다.
    client.load_table_from_dataframe(df, table_id, job_config=job_config).result()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--local", metavar="DIR", help="BigQuery 대신 이 폴더에 CSV로 저장")
    args = parser.parse_args()

    key = os.environ.get("SEOUL_API_KEY")
    if not key:
        print("SEOUL_API_KEY 환경변수가 없습니다.", file=sys.stderr)
        return 2

    df = collect(key)
    try:
        report = run_checks(df)
    except CheckError as err:
        print(f"데이터 검사 실패, 적재하지 않습니다: {err}", file=sys.stderr)
        return 1
    stamp = df["collected_at"].iloc[0]
    print(f"{stamp:%Y-%m-%d %H:%M} KST 대여소 {len(df):,}곳 수집. {report}")

    if args.local:
        out = Path(args.local)
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"snapshot_{stamp:%Y%m%d_%H%M}.csv"
        df.to_csv(path, index=False)
        print(f"저장: {path}")
    else:
        project = os.environ["GCP_PROJECT"]
        dataset = os.environ.get("BQ_DATASET", "ddareungi")
        load_to_bigquery(df, project, dataset)
        print(f"적재: {project}.{dataset}.raw_snapshots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
