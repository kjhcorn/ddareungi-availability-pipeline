"""sql/ 폴더의 뷰·집계 테이블을 BigQuery에서 다시 만듭니다. 하루 한 번 실행합니다.

실행: python -m src.build_marts
"""
import os
import sys
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
BUILD = ["01_stg_snapshots.sql", "03_station_hour_profile.sql"]  # 02, 04는 조회용 쿼리


def main() -> int:
    from google.cloud import bigquery

    project = os.environ["GCP_PROJECT"]
    dataset = os.environ.get("BQ_DATASET", "ddareungi")
    client = bigquery.Client(project=project)
    for name in BUILD:
        sql = (SQL_DIR / name).read_text(encoding="utf-8").replace("`ddareungi.", f"`{project}.{dataset}.")
        client.query(sql).result()
        print(f"완료: {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
