"""시장 데이터 스냅샷을 data/ 아래 CSV로 저장한다 (키 없이 실행 가능).

- data/kr_monthly.csv : ECOS 월평균 (sample 키는 호출당 10건이라 기간을 나눠 받는다)
- data/us_daily.csv   : FRED 일별 (SOFR, 미국채 2년·10년)
- data/kr_supply.csv  : ECOS 주요 국공채 발행액·잔액 월별 (191Y001, 십억원)
- data/kr_daily.csv   : ECOS 일별 단기금리 (기준금리 722Y001, 콜·KOFR·CD·통안·CP·MMF·CMA 817Y002)

실행: python scripts/fetch_snapshot.py
"""
import csv
import io
import json
import urllib.request
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"
MONTH_RANGES = [("202512", "202609"), ("202610", "202611")]

ECOS_MONTHLY = {  # 컬럼명: (통계코드, 항목코드)
    "기준금리": ("722Y001", "0101000"),
    "콜금리(익일)": ("721Y001", "1010000"),
    "CD(91일)": ("721Y001", "2010000"),
    "CP(91일)": ("721Y001", "4020000"),
    "통안채(91일)": ("721Y001", "6010300"),
    "통안채 1년": ("721Y001", "6010100"),
    "국고채 3년": ("721Y001", "5020000"),
    "국고채 5년": ("721Y001", "5040000"),
    "국고채 10년": ("721Y001", "5050000"),
    "산금채 1년": ("721Y001", "6050000"),
    "회사채 AA- 3년": ("721Y001", "7020000"),
    "회사채 BBB- 3년": ("721Y001", "7030000"),
    "원/달러": ("731Y004", "0000001/0000100"),  # 월평균 (0000200은 말일)
    "KOSPI": ("901Y014", "1070000"),  # 월말 종가
}
SUPPLY = {"국고채": "0200000", "산금채": "0500000", "통안증권": "0800000"}  # 191Y001 항목1, 항목2: 3=발행액 4=잔액
KR_DAILY = {  # 컬럼명: (통계코드, 항목코드)
    "기준금리": ("722Y001", "0101000"),
    "콜금리(익일)": ("817Y002", "010101000"), "KOFR": ("817Y002", "010901000"),
    "CD(91일)": ("817Y002", "010502000"), "통안채(91일)": ("817Y002", "010400000"), "CP(91일)": ("817Y002", "010503000"),
    "MMF(7일)": ("817Y002", "010501000"), "CMA(수시형)": ("817Y002", "010504000"),
}
DAILY_START = date(2025, 11, 1)  # 1Y 차트(260영업일)를 채울 만큼
FRED = {"SOFR": "SOFR", "미국채 10년(%)": "DGS10", "미국채 2년(%)": "DGS2"}


def ecos(stat, item, start, end, cycle="M"):
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/{stat}/{cycle}/{start}/{end}/{item}"
    data = json.loads(urllib.request.urlopen(url, timeout=20).read().decode("utf-8"))
    return {r["TIME"]: float(r["DATA_VALUE"]) for r in data.get("StatisticSearch", {}).get("row", [])}


def fred(series_id):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd=2025-12-01"
    text = urllib.request.urlopen(url, timeout=20).read().decode("utf-8")
    return {row[0]: row[1] for row in list(csv.reader(io.StringIO(text)))[1:]}


def write(path, columns, table):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", *columns])
        for key in sorted(table):
            w.writerow([key, *[table[key].get(c, "") for c in columns]])
    print(f"saved {path} ({len(table)} rows)")


def main():
    OUT.mkdir(exist_ok=True)
    monthly = {}
    for col, (stat, item) in ECOS_MONTHLY.items():
        for start, end in MONTH_RANGES:
            for month, value in ecos(stat, item, start, end).items():
                monthly.setdefault(month, {})[col] = value
    write(OUT / "kr_monthly.csv", list(ECOS_MONTHLY), monthly)

    supply = {}
    for name, item in SUPPLY.items():
        for code, kind in [("3", "발행액"), ("4", "잔액")]:
            for start, end in MONTH_RANGES:
                for month, value in ecos("191Y001", f"{item}/{code}", start, end).items():
                    supply.setdefault(month, {})[f"{name} {kind}"] = value
    write(OUT / "kr_supply.csv", [f"{n} {k}" for n in SUPPLY for k in ("발행액", "잔액")], supply)

    daily_kr, d = {}, DAILY_START
    while d <= date.today():  # sample 키는 호출당 10건이라 2주(≤10영업일)씩 나눠 받는다
        e = min(d + timedelta(days=13), date.today())
        for col, (stat, item) in KR_DAILY.items():
            for day, value in ecos(stat, item, f"{d:%Y%m%d}", f"{e:%Y%m%d}", "D").items():
                daily_kr.setdefault(f"{day[:4]}-{day[4:6]}-{day[6:]}", {})[col] = value
        d = e + timedelta(days=1)
    write(OUT / "kr_daily.csv", list(KR_DAILY), daily_kr)

    daily = {}
    for col, sid in FRED.items():
        for day, value in fred(sid).items():
            daily.setdefault(day, {})[col] = value
    write(OUT / "us_daily.csv", list(FRED), daily)


if __name__ == "__main__":
    main()
