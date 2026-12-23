import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from src import collect
from src.checks import CheckError, run_checks

FIX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_parse_page_returns_rows():
    assert len(collect.parse_page(load("page1.json"))) == 1000


def test_parse_page_empty_means_last_page():
    assert collect.parse_page(load("empty.json")) == []


def test_parse_page_raises_on_auth_error():
    with pytest.raises(RuntimeError):
        collect.parse_page({"RESULT": {"CODE": "INFO-100", "MESSAGE": "인증키가 유효하지 않습니다."}})


def test_to_frame_types_and_names():
    df = collect.to_frame(collect.parse_page(load("page3.json")), datetime(2026, 12, 14, 9, tzinfo=collect.KST))
    assert list(df.columns) == list(collect.COLUMNS.values()) + ["collected_at"]
    assert str(df["bike_count"].dtype) == "Int64"
    assert df["collected_at"].dt.tz is not None


def test_collect_pages_until_short_page(monkeypatch):
    pages = {1: "page1.json", 1001: "page2.json", 2001: "page3.json"}
    calls = []

    def fake_fetch(key, start, end, session, retries=3):
        calls.append(start)
        return load(pages.get(start, "empty.json"))

    monkeypatch.setattr(collect, "fetch_page", fake_fetch)
    df = collect.collect("dummy")
    assert len(df) == 2700
    assert calls == [1, 1001, 2001]  # 700건짜리 페이지에서 멈춤


def test_collect_stops_on_empty_page(monkeypatch):
    pages = {1: "page1.json", 1001: "page2.json"}
    monkeypatch.setattr(collect, "fetch_page", lambda k, s, e, sess, retries=3: load(pages.get(s, "empty.json")))
    assert len(collect.collect("dummy")) == 2000


def _frame():
    rows = collect.parse_page(load("page1.json")) + collect.parse_page(load("page2.json"))
    return collect.to_frame(rows, datetime(2026, 12, 14, 9, tzinfo=collect.KST))


def test_checks_pass_on_clean_data():
    assert "빈 대여소" in run_checks(_frame())


def test_checks_block_duplicates():
    df = _frame()
    df = pd.concat([df, df.head(3)])
    with pytest.raises(CheckError, match="중복"):
        run_checks(df)


def test_checks_block_missing_pages():
    with pytest.raises(CheckError, match="페이지 누락"):
        run_checks(_frame().head(500))


def test_checks_block_negative_counts():
    df = _frame()
    df.loc[0, "bike_count"] = -1
    with pytest.raises(CheckError, match="음수"):
        run_checks(df)
