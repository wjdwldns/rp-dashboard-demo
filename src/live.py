"""ECOS·FRED 실시간 조회.

키: Streamlit secrets 또는 환경변수 ECOS_API_KEY, FRED_API_KEY.
키가 없거나 호출이 실패하면 None을 돌려주고, 호출하는 쪽(sample_data)이 CSV·샘플로 대체한다.
"""
import json
import os
import urllib.parse
import urllib.request
from datetime import date, timedelta

import pandas as pd
import streamlit as st

TTL = 6 * 3600
RETRY = 600
LOOKBACK_DAYS = 400  # 260영업일 차트를 채울 만큼

# 817Y002(시장금리 일별)는 항목코드 없이 한 번에 받아 항목명으로 고른다. 이름의 공백은 무시한다.
MARKET_RATES = {
    "콜금리(익일)": ["콜금리(1일", "전체"],
    "KOFR": ["KOFR"],
    "CD(91일)": ["CD(91일)"],
    "CP(91일)": ["CP(91일)"],
    "통안채(91일)": ["통안증권(91일)"],
    "통안채 1년": ["통안증권(1년)"],
    "국고채 3년": ["국고채(3년)"],
    "국고채 5년": ["국고채(5년)"],
    "국고채 10년": ["국고채(10년)"],
    "산금채 1년": ["산금채(1년)"],
    "회사채 AA- 3년": ["회사채(3년,AA-)"],
    "회사채 BBB- 3년": ["회사채(3년,BBB-)"],
    "MMF(7일)": ["MMF(7일)"],
    "CMA(수시형)": ["CMA(수시형)"],
}
ECOS_SINGLE = {  # 컬럼명: (통계코드, 항목코드)
    "기준금리": ("722Y001", "0101000"),
    "원/달러": ("731Y001", "0000001"),  # 매매기준율
    "KOSPI": ("802Y001", "0001000"),
}
SUPPLY = {"국고채": "0200000", "산금채": "0500000", "통안증권": "0800000"}  # 191Y001 월별, 항목2: 3=발행액 4=잔액
FRED = {"SOFR": "SOFR", "미국채 10년(%)": "DGS10", "미국채 2년(%)": "DGS2"}


def _key(name: str) -> str | None:
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:  # secrets.toml이 없으면 예외
        pass
    return os.environ.get(name)


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def _ecos_rows(key: str, stat: str, start: str, end: str, item: str = "", cycle: str = "D") -> list[dict]:
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/100000/{stat}/{cycle}/{start}/{end}"
    data = _get_json(url + (f"/{item}" if item else ""))
    if "StatisticSearch" not in data:  # 오류 시 {"RESULT": {"CODE": ..., "MESSAGE": ...}}
        raise RuntimeError(f"ECOS {stat}: {data.get('RESULT', data)}")
    return data["StatisticSearch"]["row"]


def _series(rows: list[dict]) -> pd.Series:
    s = pd.Series({pd.Timestamp(r["TIME"]): r["DATA_VALUE"] for r in rows})
    return pd.to_numeric(s, errors="coerce").dropna().sort_index()


def parse_market_rates(rows: list[dict]) -> pd.DataFrame:
    by_name = {}
    for r in rows:
        by_name.setdefault(r["ITEM_NAME1"].replace(" ", ""), []).append(r)
    out = {}
    for col, tokens in MARKET_RATES.items():
        name = next((n for n in by_name if all(t.replace(" ", "") in n for t in tokens)), None)
        if name:
            out[col] = _series(by_name[name])
    return pd.DataFrame(out)


@st.cache_data(ttl=TTL, show_spinner="ECOS 데이터 불러오는 중…")
def _kr(key: str) -> pd.DataFrame:
    end = date.today()
    start, end = (end - timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m%d"), end.strftime("%Y%m%d")
    df = parse_market_rates(_ecos_rows(key, "817Y002", start, end))
    for col, (stat, item) in ECOS_SINGLE.items():
        try:
            df = df.join(_series(_ecos_rows(key, stat, start, end, item)).rename(col), how="outer")
        except Exception:
            pass  # 이 컬럼만 샘플로 대체
    return df.sort_index()


@st.cache_data(ttl=TTL, show_spinner="ECOS 발행 통계 불러오는 중…")
def _supply(key: str) -> pd.DataFrame:
    end = date.today()
    start = (end - timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m")
    cols = {}
    for name, item in SUPPLY.items():
        for code, kind in [("3", "발행액"), ("4", "잔액")]:
            rows = _ecos_rows(key, "191Y001", start, end.strftime("%Y%m"), f"{item}/{code}", cycle="M")
            cols[f"{name} {kind}"] = pd.Series({pd.Timestamp(r["TIME"] + "01"): r["DATA_VALUE"] for r in rows})
    return pd.DataFrame(cols).apply(pd.to_numeric, errors="coerce").sort_index()


@st.cache_data(ttl=TTL, show_spinner="FRED 데이터 불러오는 중…")
def _us(key: str) -> pd.DataFrame:
    start = (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()
    cols = {}
    for col, sid in FRED.items():
        q = urllib.parse.urlencode({"series_id": sid, "api_key": key, "file_type": "json", "observation_start": start})
        obs = _get_json(f"https://api.stlouisfed.org/fred/series/observations?{q}")["observations"]
        cols[col] = pd.to_numeric(pd.Series({pd.Timestamp(o["date"]): o["value"] for o in obs}), errors="coerce")
    return pd.DataFrame(cols).dropna(how="all")


@st.cache_data(ttl=RETRY, show_spinner=False)  # 실패(None)도 10분간 기억해 매번 재시도하지 않는다
def kr_daily() -> pd.DataFrame | None:
    key = _key("ECOS_API_KEY")
    try:
        df = _kr(key) if key else None
    except Exception:
        return None
    return df if df is not None and not df.empty else None


@st.cache_data(ttl=RETRY, show_spinner=False)  # 실패(None)도 10분간 기억해 매번 재시도하지 않는다
def us_daily() -> pd.DataFrame | None:
    key = _key("FRED_API_KEY")
    try:
        df = _us(key) if key else None
    except Exception:
        return None
    return df if df is not None and not df.empty else None


@st.cache_data(ttl=RETRY, show_spinner=False)  # 실패(None)도 10분간 기억해 매번 재시도하지 않는다
def kr_supply() -> pd.DataFrame | None:
    key = _key("ECOS_API_KEY")
    try:
        df = _supply(key) if key else None
    except Exception:
        return None
    return df if df is not None and not df.dropna(how="all").empty else None
