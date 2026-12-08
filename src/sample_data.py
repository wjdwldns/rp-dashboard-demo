"""데모용 가상 데이터. 실제 API(ECOS/FRED/KRX/인포맥스) 연결 시 이 함수들을 같은 형태의 DataFrame을 돌려주는 함수로 교체하면 된다."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

TODAY = pd.Timestamp(date.today())


def _bdays(days: int) -> pd.DatetimeIndex:
    return pd.bdate_range(end=TODAY, periods=days)


def _walk(rng, n, start, vol, revert=0.05):
    """start 주변을 맴도는 평균회귀 랜덤워크 (단위: %)."""
    x = np.empty(n)
    x[0] = start
    for i in range(1, n):
        x[i] = x[i - 1] + revert * (start - x[i - 1]) + rng.normal(0, vol)
    return x


def money_market_rates(days: int = 260) -> pd.DataFrame:
    """단기자금시장 금리 (%). 기준금리는 중간에 25bp 인하된 것으로 가정."""
    rng = np.random.default_rng(1)
    idx = _bdays(days)
    base = np.where(np.arange(days) < days * 0.55, 2.75, 2.50)
    df = pd.DataFrame(index=idx)
    df["기준금리"] = base
    df["콜금리(익일)"] = base + _walk(rng, days, 0.03, 0.01)
    df["KOFR"] = base + _walk(rng, days, 0.02, 0.008)
    df["RP(7일)"] = base + _walk(rng, days, 0.08, 0.012)
    df["CD(91일)"] = base + _walk(rng, days, 0.22, 0.01)
    df["통안채(91일)"] = base + _walk(rng, days, 0.05, 0.01)
    df["SOFR"] = _walk(rng, days, 3.90, 0.015, 0.02)
    return df.round(3)


def sector_yields(days: int = 260) -> pd.DataFrame:
    """섹터별 채권 금리 (%). 국고채 3년을 기준으로 스프레드를 얹는다."""
    rng = np.random.default_rng(2)
    idx = _bdays(days)
    ktb3 = _walk(rng, days, 2.70, 0.02, 0.02)
    df = pd.DataFrame(index=idx)
    df["국고채 3년"] = ktb3
    df["국고채 5년"] = ktb3 + _walk(rng, days, 0.15, 0.005)
    df["국고채 10년"] = ktb3 + _walk(rng, days, 0.35, 0.008)
    df["통안채 1년"] = ktb3 + _walk(rng, days, -0.15, 0.006)
    df["은행채 AAA 3년"] = ktb3 + _walk(rng, days, 0.25, 0.005)
    df["여전채 AA- 3년"] = ktb3 + _walk(rng, days, 0.55, 0.008)
    df["회사채 AA- 3년"] = ktb3 + _walk(rng, days, 0.45, 0.006)
    df["회사채 BBB- 3년"] = ktb3 + _walk(rng, days, 6.10, 0.01)
    return df.round(3)


def macro_indicators(days: int = 260) -> pd.DataFrame:
    rng = np.random.default_rng(3)
    idx = _bdays(days)
    df = pd.DataFrame(index=idx)
    df["원/달러"] = _walk(rng, days, 1420, 4, 0.03)
    df["미국채 10년(%)"] = _walk(rng, days, 4.20, 0.03, 0.02)
    df["미국채 2년(%)"] = _walk(rng, days, 3.70, 0.03, 0.02)
    df["KOSPI"] = _walk(rng, days, 3100, 25, 0.02)
    return df.round(2)


def calendar(days_ahead: int = 30) -> pd.DataFrame:
    """국고채·통안채 입찰, 한은 RP 운영, 주요 이벤트 (가상 일정)."""
    rows = []
    ktb_cycle = [("국고채 3년", 2.5), ("국고채 10년", 2.0), ("국고채 5년", 2.0), ("국고채 20년", 1.0)]
    for i, d in enumerate(pd.bdate_range(TODAY, periods=days_ahead)):
        wd = d.weekday()
        if wd == 0:
            name, amt = ktb_cycle[(d.isocalendar().week) % len(ktb_cycle)]
            rows.append((d, "국고채 입찰", f"{name} 경쟁입찰", amt))
        if wd == 1:
            rows.append((d, "통안채 입찰", "통안채 91일물", 1.0))
        if wd == 2:
            rows.append((d, "통안채 입찰", "통안채 2년물", 2.0))
        if wd == 3:
            rows.append((d, "한은 RP", "한국은행 RP매각 (7일물)", 8.0))
    events = [(6, "통화정책", "금통위 통화정책방향 결정"), (8, "해외", "미국 CPI 발표"),
              (14, "해외", "FOMC 금리 결정"), (20, "국내", "국내 소비자물가 발표")]
    for offset, cat, desc in events:
        rows.append((TODAY + pd.offsets.BDay(offset), cat, desc, np.nan))
    df = pd.DataFrame(rows, columns=["일자", "구분", "내용", "규모(조원)"])
    return df.sort_values("일자").reset_index(drop=True)


def rp_book(n: int = 60) -> pd.DataFrame:
    """RP 매도(조달) 계약 북. 금액 단위: 억원."""
    rng = np.random.default_rng(4)
    counterparties = ["MMF", "은행신탁", "연기금", "보험사", "증권사", "개인(대고객)"]
    collateral = ["국고채", "통안채", "은행채", "여전채", "회사채"]
    tenors = np.array([1, 7, 14, 30, 60, 90])
    start = TODAY - pd.to_timedelta(rng.integers(0, 60, n), unit="D")
    tenor = rng.choice(tenors, n, p=[0.25, 0.3, 0.15, 0.15, 0.1, 0.05])
    maturity = start + pd.to_timedelta(tenor, unit="D")
    # 이미 만기가 지난 계약은 롤오버된 것으로 보고 앞으로 당긴다
    maturity = pd.DatetimeIndex([m if m > TODAY else TODAY + timedelta(days=int(rng.integers(1, 30))) for m in maturity])
    df = pd.DataFrame({
        "상대방": rng.choice(counterparties, n, p=[0.3, 0.2, 0.15, 0.1, 0.1, 0.15]),
        "담보": rng.choice(collateral, n, p=[0.35, 0.2, 0.2, 0.1, 0.15]),
        "금액(억원)": (rng.lognormal(6, 0.7, n)).round(-1),
        "약정일수": tenor,
        "체결일": start,
        "만기일": maturity,
    })
    df["금리(%)"] = (2.50 + 0.05 + df["약정일수"] * 0.002 + rng.normal(0, 0.02, n)).round(3)
    df["잔존일수"] = (df["만기일"] - TODAY).dt.days
    return df.sort_values("만기일").reset_index(drop=True)


def mmf_aum(days: int = 260) -> pd.Series:
    rng = np.random.default_rng(5)
    return pd.Series(_walk(rng, days, 210, 1.5, 0.01), index=_bdays(days), name="MMF 설정액(조원)").round(1)
