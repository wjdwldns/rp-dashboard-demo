"""대시보드 데이터.

- 국내 금리·환율·KOSPI: 1년 전 구간 ECOS 실제 일별 값 (data/kr_daily.csv)
- 미국 지표(SOFR·미국채): FRED 실제 일별 값 (data/us_daily.csv)
- 국공채 발행·잔액: ECOS 실제 월별 값 (data/kr_supply.csv)
- 여전채 AA- 3년: 국고채 3년 + 신용스프레드 추정
- RP 계약 북·담보·발행 일정: 실제 금리 수준에 맞춘 샘플
데이터 갱신: python scripts/fetch_snapshot.py
ECOS·FRED 키가 있으면(src/live.py) 해당 컬럼은 실시간 일별 값으로 바꾼다.
"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from src import live

DATA = Path(__file__).resolve().parent.parent / "data"
# 여전채 AA- 3년은 ECOS에 없어 국고채 3년 + 신용스프레드로 추정 (12/1 보도 66bp)
CARD_SPREAD = 0.66

# 휴장일 (한국): 성탄절, 연말 휴장, 신정
KR_HOLIDAYS = pd.to_datetime(["2026-12-25", "2026-12-31", "2027-01-01"])


def _us(idx: pd.DatetimeIndex, col: str) -> np.ndarray:
    us = live.us_daily()
    if us is None:
        us = pd.read_csv(DATA / "us_daily.csv", parse_dates=["date"]).set_index("date")
    us = us[col].dropna()
    return us.reindex(us.index.union(idx)).ffill().bfill().reindex(idx).to_numpy()


def _live_kr() -> pd.DataFrame | None:
    """ECOS 실시간 값을 모든 지표가 공개된 마지막 날까지만 쓴다.
    지표마다 공개 시점이 달라(콜·KOFR은 하루 늦음) 끝을 맞추지 않으면 앞당겨 채운 값이 '전일 대비 0bp'로 보인다.
    기준금리는 매일 바뀌는 값이 아니라 기준에서 뺀다."""
    kr = live.kr_daily()
    if kr is None:
        return None
    kr = kr.dropna(axis=1, how="all")
    ends = [kr[c].last_valid_index() for c in kr.columns if c != "기준금리"]
    return kr.loc[:min(ends)] if ends else kr


def as_of() -> tuple[pd.Timestamp, bool]:
    """(국내 데이터 기준일, 실시간 여부)."""
    kr = _live_kr()
    return (kr.index[-1], True) if kr is not None else (AS_OF, False)


def _apply_live(df: pd.DataFrame, days: int) -> pd.DataFrame:
    """ECOS 실시간 값이 있으면 그 날짜축으로 옮기고, 받은 컬럼은 실제 값으로 바꾼다. 못 받은 컬럼은 샘플을 이어 쓴다."""
    kr = _live_kr()
    if kr is None:
        return df
    idx = kr.index[-days:]
    out = df.reindex(df.index.union(idx)).ffill().bfill().reindex(idx)
    for c in df.columns:
        if c in kr and kr[c].notna().any():
            out[c] = kr[c].ffill().reindex(idx)
    return out


def _kr_daily() -> pd.DataFrame:
    """ECOS 일별 스냅샷 (data/kr_daily.csv, 전 구간 실제 값).
    기준금리는 주말 포함 매일 공표되므로 앞값으로 채우고, 나머지 지표가 모두 있는 영업일만 남긴다."""
    df = pd.read_csv(DATA / "kr_daily.csv", parse_dates=["date"]).set_index("date")
    df["기준금리"] = df["기준금리"].ffill()
    return df.dropna()


AS_OF = _kr_daily().index[-1]  # 스냅샷 기준일 (모든 지표가 있는 마지막 영업일)


def money_market_rates(days: int = 260) -> pd.DataFrame:
    cols = ["기준금리", "콜금리(익일)", "KOFR", "CD(91일)", "통안채(91일)", "CP(91일)"]
    return _apply_live(_kr_daily()[cols].tail(days), days).round(3)


def sector_yields(days: int = 260) -> pd.DataFrame:
    cols = ["국고채 3년", "국고채 5년", "국고채 10년", "통안채 1년", "산금채 1년", "회사채 AA- 3년", "회사채 BBB- 3년"]
    df = _apply_live(_kr_daily()[cols].tail(days), days)
    df.insert(5, "여전채 AA- 3년(추정)", df["국고채 3년"] + CARD_SPREAD)
    return df.round(3)


def macro_indicators(days: int = 260) -> pd.DataFrame:
    df = _apply_live(_kr_daily()[["원/달러", "KOSPI"]].tail(days), days)
    idx = df.index
    df["미국채 10년(%)"] = _us(idx, "미국채 10년(%)")
    df["미국채 2년(%)"] = _us(idx, "미국채 2년(%)")
    df["SOFR(%)"] = _us(idx, "SOFR")
    return df[["원/달러", "미국채 10년(%)", "미국채 2년(%)", "SOFR(%)", "KOSPI"]].round(2)


def calendar(days_ahead: int = 30) -> pd.DataFrame:
    """국고채·통안채 입찰, 한은 RP 매각은 실제 관행에 맞춘 가상 일정. FOMC는 실제 일정.
    연말(12/24~1/4)에는 국고채·통안채 입찰이 없고, 휴장일은 제외한다."""
    rows = []
    ktb_cycle = [("국고채 30년", 3.5), ("국고채 3년", 3.0), ("국고채 10년", 3.0), ("국고채 5년", 2.5),
                 ("국고채 20년", 1.0), ("국고채 2년", 2.0)]
    rp_amounts = [6.0, 5.5, 7.0, 6.5]
    year_end = (pd.Timestamp("2026-12-24"), pd.Timestamp("2027-01-04"))
    days = [d for d in pd.bdate_range(TODAY, periods=days_ahead) if d not in KR_HOLIDAYS]
    for d in days:
        wd, week = d.weekday(), d.isocalendar().week
        quiet = year_end[0] <= d <= year_end[1]
        if not quiet:
            if wd == 0:
                name, amt = ktb_cycle[week % len(ktb_cycle)]
                rows.append((d, "국고채 입찰", f"{name} 경쟁입찰", amt))
                rows.append((d, "통안채 입찰", "통안채 2년물", 2.5))
            if wd == 1:
                rows.append((d, "통안채 입찰", "통안채 91일물", 0.8))
            if wd == 2 and week % 2 == 0:
                rows.append((d, "통안채 입찰", "통안채 1년물", 1.0))
        if wd == 3:
            rows.append((d, "한은 RP", "한국은행 RP매각 (7일물)", rp_amounts[week % len(rp_amounts)]))
    events = [
        ("2026-12-09", "해외", "FOMC 금리 결정 (12/8~9, 미 동부시간)"),
        ("2026-12-25", "휴장", "성탄절 휴장"),
        ("2026-12-30", "연말", "연내 마지막 영업일 · 연말 자금 수요 집중"),
        ("2026-12-31", "휴장", "연말 휴장 (KRX)"),
        ("2027-01-01", "휴장", "신정"),
        ("2027-01-04", "연말", "새해 첫 영업일"),
    ]
    for d, cat, desc in events:
        if TODAY <= pd.Timestamp(d) <= TODAY + pd.Timedelta(days=days_ahead * 7 // 5):
            rows.append((pd.Timestamp(d), cat, desc, np.nan))
    df = pd.DataFrame(rows, columns=["일자", "구분", "내용", "규모(조원)"])
    return df.sort_values("일자").reset_index(drop=True)


def _next_bday(d: pd.Timestamp, n: int) -> pd.Timestamp:
    """d로부터 n일 뒤, 주말·휴장일이면 다음 영업일로 미룬다."""
    m = d + pd.Timedelta(days=int(n))
    while m.weekday() >= 5 or m in KR_HOLIDAYS:
        m += pd.Timedelta(days=1)
    return m


TODAY = _next_bday(pd.Timestamp(date.today()), 0)  # 주말·휴장일에 열면 다음 영업일 기준으로 본다


def prev_bday(d: pd.Timestamp) -> pd.Timestamp:
    """d 직전 영업일 (주말·휴장일 건너뜀)."""
    p = d - pd.Timedelta(days=1)
    while p.weekday() >= 5 or p in KR_HOLIDAYS:
        p -= pd.Timedelta(days=1)
    return p


INST = [("MMF", 14), ("은행신탁", 8), ("연기금", 5), ("보험사", 4), ("증권사", 5)]  # 상대방, 상대 규모
INST_TERM = {7: 1.2, 14: 0.15, 30: 0.33}            # 기관 기간물: 약정일수 → 하루 평균 신규 건수
RETAIL_TERM = {30: (0.29, -0.40), 60: (0.10, -0.33), 91: (0.09, -0.25), 180: (0.024, -0.15)}  # (건수, 기준금리 대비)
LOOKBACK = 200  # 180일물까지 담으려면 이만큼 거슬러 생성


def rp_contracts() -> pd.DataFrame:
    """RP 매도(조달) 체결 내역 (가상). 금액 단위: 억원.

    날짜마다 고정 시드로 만들어 어느 날의 북이든 같은 계약으로 재현된다 (전일 대비 비교용).
    - 1일물(기관·대고객 수시형): 상대방별 슬롯이 매 영업일 금액만 바뀌어 롤오버
    - 기간물: 약정일수별로 하루 평균 건수만큼 신규 체결
    금리는 체결일의 KOFR·CD91·기준금리 수준에 맞춘다.
    """
    mm = money_market_rates()
    days = [d for d in pd.bdate_range(TODAY - pd.Timedelta(days=LOOKBACK), TODAY) if d not in KR_HOLIDAYS]
    mm = mm.reindex(mm.index.union(days)).ffill().bfill().loc[days]

    rng = np.random.default_rng(4)
    w = np.array([n for _, n in INST], float) / sum(n for _, n in INST)
    inst_coll = (["국고채", "통안채", "은행채", "특수채"], [0.45, 0.25, 0.2, 0.1])
    retail_coll = (["국고채", "통안채", "은행채", "여전채", "회사채"], [0.2, 0.15, 0.3, 0.15, 0.2])
    slots = [(cp, "기관 RP", rng.choice(inst_coll[0], p=inst_coll[1]), float(rng.lognormal(np.log(800), 0.5)))
             for cp, n in INST for _ in range(round(n * 6 / 11))]
    slots += [("개인(대고객)", "대고객 RP 수시형", rng.choice(retail_coll[0], p=retail_coll[1]), float(rng.lognormal(np.log(150), 0.6)))
              for _ in range(6)]

    rows = []
    for d in days:
        r = np.random.default_rng(int(f"{d:%Y%m%d}"))
        kofr, cd91, base = mm.at[d, "KOFR"], mm.at[d, "CD(91일)"], mm.at[d, "기준금리"]
        inst_rate = lambda t: kofr + (cd91 - kofr + 0.03) * np.sqrt(t / 91) + r.normal(0, 0.01)
        for cp, kind, coll, amt in slots:
            rate = inst_rate(1) if kind == "기관 RP" else base - 0.60 + r.normal(0, 0.02)
            rows.append((cp, kind, coll, amt * r.lognormal(0, 0.12), 1, rate, d))
        for t, lam in INST_TERM.items():
            for _ in range(r.poisson(lam)):
                cp = INST[r.choice(len(INST), p=w)][0]
                rows.append((cp, "기관 RP", r.choice(inst_coll[0], p=inst_coll[1]), r.lognormal(np.log(500), 0.5), t, inst_rate(t), d))
        for t, (lam, adj) in RETAIL_TERM.items():
            for _ in range(r.poisson(lam)):
                rows.append(("개인(대고객)", "대고객 RP 약정형", r.choice(retail_coll[0], p=retail_coll[1]), r.lognormal(np.log(150), 0.6),
                             t, base + adj + r.normal(0, 0.02), d))

    df = pd.DataFrame(rows, columns=["상대방", "구분", "담보", "금액(억원)", "약정일수", "금리(%)", "체결일"])
    df["금액(억원)"] = df["금액(억원)"].round(-1)
    df["금리(%)"] = df["금리(%)"].round(3)
    df["만기일"] = [_next_bday(s, t) for s, t in zip(df["체결일"], df["약정일수"])]
    return df


def rp_book(on: pd.Timestamp | None = None, contracts: pd.DataFrame | None = None) -> pd.DataFrame:
    """on(기본: 오늘) 장 마감 기준 살아 있는 계약 (체결일 ≤ on < 만기일)."""
    on = TODAY if on is None else on
    c = rp_contracts() if contracts is None else contracts
    df = c[(c["체결일"] <= on) & (c["만기일"] > on)].copy()
    df["잔존일수"] = (df["만기일"] - on).dt.days
    return df.sort_values("만기일").reset_index(drop=True)


def mmf_rates() -> pd.DataFrame:
    """MMF(7일)·CMA(수시형) 수익률과 KOFR·기준금리 일별 실제 값 (ECOS). 키가 있으면 실시간, 없으면 스냅샷."""
    cols = ["MMF(7일)", "CMA(수시형)", "KOFR", "기준금리"]
    kr = _live_kr()
    if kr is not None and set(cols) <= set(kr.columns):
        return kr[cols].assign(기준금리=kr["기준금리"].ffill()).dropna()
    return _kr_daily()[cols]


def bond_supply() -> pd.DataFrame:
    """국고채·산금채·통안증권 월 발행액·월말 잔액 (조원, ECOS 191Y001 실제 값). 채권마다 공표 시점이 달라 끝이 다르다."""
    df = live.kr_supply()
    if df is None:
        df = pd.read_csv(DATA / "kr_supply.csv", dtype={"date": str})
        df = df.set_index(pd.to_datetime(df.pop("date"), format="%Y%m"))
    return (df / 1000).round(2)


COLLATERAL_MARGIN = 1.05  # RP 매도금액 대비 담보 제공 비율 (105% 가정)
HOLDING_MULT = {"국고채": 1.35, "통안채": 1.25, "은행채": 1.15, "특수채": 1.40, "여전채": 1.10, "회사채": 1.08}


def collateral(book: pd.DataFrame) -> pd.DataFrame:
    """담보 채권 보유·제공 현황 (가상). 단위: 억원.
    제공액 = 종류별 RP 매도금액 × 105%, 보유액은 제공액에 종류별 여유를 둔 샘플."""
    pledged = book.groupby("담보")["금액(억원)"].sum() * COLLATERAL_MARGIN
    df = pd.DataFrame({"담보 제공": pledged})
    df["보유"] = (df["담보 제공"] * df.index.map(HOLDING_MULT)).round(-1)
    df["가용"] = df["보유"] - df["담보 제공"]
    return df[["보유", "담보 제공", "가용"]].sort_values("보유", ascending=False).round(0)
