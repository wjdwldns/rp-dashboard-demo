"""데모 데이터.

최근 10영업일(11/24~12/07)은 실제 값이다: 한국은행 ECOS(sample 키), 미국 지표는 FRED.
그 이전 구간은 실제 기준금리 경로 위에 스프레드를 랜덤워크로 얹은 샘플이다.
API 키를 연결하면 이 함수들을 같은 형태의 DataFrame을 돌려주는 함수로 교체하면 된다.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

TODAY = pd.Timestamp(date.today())
AS_OF = pd.Timestamp("2026-12-07")  # 실제 값 스냅샷 기준일

REAL_DATES = pd.to_datetime([f"2026-{d}" for d in
                             ["11-24", "11-25", "11-26", "11-27", "11-30", "12-01", "12-02", "12-03", "12-04", "12-07"]])
nan = np.nan
REAL = {  # ECOS 817Y002 등 (단위 %), FRED (미국, 휴일·미발표는 직전값)
    "콜금리(익일)": [3.096, 3.125, 3.321, 3.305, 3.342, 3.297, 3.239, 3.273, 3.254, 3.253],
    "KOFR": [3.109, 3.142, 3.319, 3.351, 3.363, 3.327, 3.289, 3.264, 3.232, 3.236],
    "CD(91일)": [3.39, 3.39, 3.40, 3.40, 3.40, 3.40, 3.42, 3.41, 3.41, 3.41],
    "통안채(91일)": [3.281, 3.278, 3.305, 3.319, 3.325, 3.328, 3.347, 3.357, 3.357, 3.355],
    "CP(91일)": [3.89, 3.89, 3.90, 3.91, 3.92, 3.93, 3.94, 3.95, 3.96, 3.96],
    "통안채 1년": [3.562, 3.564, 3.601, 3.634, 3.641, 3.658, 3.704, 3.723, 3.716, 3.709],
    "국고채 3년": [3.640, 3.583, 3.622, 3.685, 3.674, 3.693, 3.739, 3.766, 3.741, 3.704],
    "국고채 5년": [3.708, 3.648, 3.687, 3.734, 3.726, 3.736, 3.806, 3.838, 3.816, 3.778],
    "국고채 10년": [3.819, 3.761, 3.790, 3.832, 3.841, 3.860, 3.930, 3.956, 3.929, 3.878],
    "산금채 1년": [3.859, 3.845, 3.875, 3.902, 3.899, 3.915, 3.946, 3.959, 3.950, 3.935],
    "회사채 AA- 3년": [4.318, 4.266, 4.294, 4.340, 4.334, 4.354, 4.403, 4.431, 4.405, 4.379],
    "회사채 BBB- 3년": [10.155, 10.106, 10.131, 10.180, 10.171, 10.188, 10.236, 10.262, 10.236, 10.205],
    "SOFR": [3.94, 3.95, nan, 3.98, 4.03, 4.02, 3.99, 3.93, 3.91, nan],
    "미국채 10년(%)": [4.91, 4.85, nan, 4.94, 4.93, 5.06, 5.07, 5.08, 5.01, nan],
    "미국채 2년(%)": [4.63, 4.61, nan, 4.69, 4.74, 4.84, 4.86, 4.86, 4.79, nan],
    "원/달러": [1346.6, 1343.6, 1343.9, 1342.7, 1341.1, 1333.7, 1324.7, 1326.1, 1321.0, 1317.3],
    "KOSPI": [5006.03, 4697.51, 4711.21, 4915.68, 5221.17, 5284.58, 5348.86, 5518.27, 5241.55, 5223.94],
}
# 여전채 AA- 3년은 ECOS에 없어 국고채 3년 + 신용스프레드 66bp(12/1 보도 기준)로 추정
REAL["여전채 AA- 3년"] = [round(v + 0.66, 3) for v in REAL["국고채 3년"]]

# 기준금리: 2.50 → 2.75(7월) → 3.00(8월) → 3.25(11/26). 7·8월 인상일은 월 단위 자료라 근사치
BASE_STEPS = [("2026-07-15", 2.75), ("2026-08-27", 3.00), ("2026-11-26", 3.25)]


def _bdays(days: int) -> pd.DatetimeIndex:
    return pd.bdate_range(end=AS_OF, periods=days)


def _walk(rng, n, start, vol, revert=0.05):
    """start 주변을 맴도는 평균회귀 랜덤워크."""
    x = np.empty(n)
    x[0] = start
    for i in range(1, n):
        x[i] = x[i - 1] + revert * (start - x[i - 1]) + rng.normal(0, vol)
    return x


def _base_rate(idx: pd.DatetimeIndex) -> np.ndarray:
    base = np.full(len(idx), 2.50)
    for d, v in BASE_STEPS:
        base[idx >= pd.Timestamp(d)] = v
    return base


def _series(rng, name, idx, vol, over_base=True, revert=0.05):
    """앞 구간은 샘플, 마지막 10영업일은 실제 값. 샘플은 실제 첫 값으로 자연스럽게 이어진다."""
    real = pd.Series(REAL[name], index=REAL_DATES).ffill().to_numpy()
    n = len(idx) - len(real)
    if over_base:  # 기준금리 경로 + 스프레드 랜덤워크
        spread0 = real[0] - _base_rate(REAL_DATES[:1])[0]
        prefix = _base_rate(idx[:n]) + _walk(rng, n + 1, spread0, vol, revert)[::-1][:-1]
    else:
        prefix = _walk(rng, n + 1, real[0], vol, revert)[::-1][:-1]
    return np.concatenate([prefix, real])


def money_market_rates(days: int = 260) -> pd.DataFrame:
    rng = np.random.default_rng(1)
    idx = _bdays(days)
    df = pd.DataFrame(index=idx)
    df["기준금리"] = _base_rate(idx)
    for name, vol in [("콜금리(익일)", 0.01), ("KOFR", 0.008), ("CD(91일)", 0.008),
                      ("통안채(91일)", 0.008), ("CP(91일)", 0.01)]:
        df[name] = _series(rng, name, idx, vol)
    df["SOFR"] = _series(rng, "SOFR", idx, 0.015, over_base=False, revert=0.02)
    return df.round(3)


def sector_yields(days: int = 260) -> pd.DataFrame:
    rng = np.random.default_rng(2)
    idx = _bdays(days)
    df = pd.DataFrame(index=idx)
    for name, vol in [("국고채 3년", 0.02), ("국고채 5년", 0.02), ("국고채 10년", 0.022), ("통안채 1년", 0.015),
                      ("산금채 1년", 0.015), ("여전채 AA- 3년", 0.02), ("회사채 AA- 3년", 0.02),
                      ("회사채 BBB- 3년", 0.02)]:
        df[name] = _series(rng, name, idx, vol, revert=0.02)
    return df.round(3)


def macro_indicators(days: int = 260) -> pd.DataFrame:
    rng = np.random.default_rng(3)
    idx = _bdays(days)
    df = pd.DataFrame(index=idx)
    for name, vol in [("원/달러", 4), ("미국채 10년(%)", 0.03), ("미국채 2년(%)", 0.03), ("KOSPI", 50)]:
        df[name] = _series(rng, name, idx, vol, over_base=False, revert=0.02)
    return df.round(2)


def calendar(days_ahead: int = 30) -> pd.DataFrame:
    """국고채·통안채 입찰, 한은 RP 운영은 가상 일정. FOMC는 실제 일정."""
    rows = []
    ktb_cycle = [("국고채 3년", 2.5), ("국고채 10년", 2.0), ("국고채 5년", 2.0), ("국고채 20년", 1.0)]
    for d in pd.bdate_range(TODAY, periods=days_ahead):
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
    events = [("2026-12-09", "해외", "FOMC 금리 결정 (12/8~9, 미 동부시간)")]
    for d, cat, desc in events:
        if pd.Timestamp(d) >= TODAY:
            rows.append((pd.Timestamp(d), cat, desc, np.nan))
    df = pd.DataFrame(rows, columns=["일자", "구분", "내용", "규모(조원)"])
    return df.sort_values("일자").reset_index(drop=True)


def rp_book(n: int = 60) -> pd.DataFrame:
    """RP 매도(조달) 계약 북 (가상). 금액 단위: 억원. 금리는 현재 KOFR 수준에 맞춤."""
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
    df["금리(%)"] = (REAL["KOFR"][-1] + 0.03 + df["약정일수"] * 0.002 + rng.normal(0, 0.02, n)).round(3)
    df["잔존일수"] = (df["만기일"] - TODAY).dt.days
    return df.sort_values("만기일").reset_index(drop=True)


def mmf_aum(days: int = 260) -> pd.Series:
    """MMF 설정액 (가상)."""
    rng = np.random.default_rng(5)
    return pd.Series(_walk(rng, days, 210, 1.5, 0.01), index=_bdays(days), name="MMF 설정액(조원)").round(1)
