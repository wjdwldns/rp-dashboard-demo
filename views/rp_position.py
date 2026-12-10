import pandas as pd
import streamlit as st

from src.sample_data import TODAY, calendar, collateral, money_market_rates, prev_bday, rp_book, rp_contracts
from src.ui import bar_chart, event_list, hbar, md_wd, page_header, stat_strip

page_header("RP 운용 현황")

contracts = rp_contracts()
book = rp_book(contracts=contracts)
prev = prev_bday(TODAY)
book_prev = rp_book(prev, contracts)
matured = contracts[(contracts["만기일"] > prev) & (contracts["만기일"] <= TODAY)]
new = contracts[(contracts["체결일"] > prev) & (contracts["체결일"] <= TODAY)]
coll = collateral(book)
amt = book["금액(억원)"]
total = amt.sum()
chg = total - book_prev["금액(억원)"].sum()
jo = lambda v: f"{v / 10000:,.2f}조원"

next_day = book["만기일"].min()
due_next = amt[book["만기일"] == next_day].sum()
due7 = amt[book["잔존일수"] <= 7].sum()
year_end = pd.Timestamp(year=TODAY.year, month=12, day=31)
across = amt[book["만기일"] > year_end].sum()
inst = book[book["구분"] == "기관 RP"]
inst_rate = (inst["금리(%)"] * inst["금액(억원)"]).sum() / inst["금액(억원)"].sum()
kofr = money_market_rates()["KOFR"].iloc[-1]  # 시장 페이지와 같은 경로 (실시간 키가 있으면 실시간 값)
free = coll["가용"].sum()

stat_strip([
    ("RP 매도 잔고", jo(total), chg, f"{abs(chg):,.0f}억원 (전일 대비)"),
    (f"{next_day:%m/%d} 만기 도래", jo(due_next), None, f"잔고의 {due_next / total:.0%}"),
    ("7일 내 만기", jo(due7), None, f"잔고의 {due7 / total:.0%}"),
    ("연말 넘는 조달", jo(across), None, f"잔고의 {across / total:.0%}"),
    ("기관 RP 가중금리", f"{inst_rate:.3f}%", None, f"KOFR 대비 {(inst_rate - kofr) * 100:+.1f}bp"),
    ("담보 가용", jo(free), None, f"보유의 {free / coll['보유'].sum():.0%}"),
])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader(f"전일 대비 ({prev:%m/%d} → {TODAY:%m/%d})")
    by = st.segmented_control("기준", ["구분", "상대방", "담보"], default="구분", key="flow_by",
                              label_visibility="collapsed") or "구분"
    s_ = lambda df: df.groupby(by)["금액(억원)"].sum()
    flow = pd.DataFrame({"전일 잔고": s_(book_prev), "만기 상환": s_(matured), "신규 체결": s_(new),
                         "오늘 잔고": s_(book)}).fillna(0)
    flow["증감"] = flow["오늘 잔고"] - flow["전일 잔고"]
    flow = flow.sort_values("오늘 잔고", ascending=False)
    flow.loc["합계"] = flow.sum()
    st.dataframe(flow, width="stretch", height=35 * (len(flow) + 1) + 3, column_config={
        **{c: st.column_config.NumberColumn(format="%,.0f") for c in flow.columns},
        "증감": st.column_config.NumberColumn(format="%+,.0f"),
    })
with right:
    st.subheader("기간물 신규·만기")
    term = pd.concat([new.assign(내역="신규"), matured.assign(내역="만기")])
    term = term[term["약정일수"] > 1].sort_values(["내역", "금액(억원)"], ascending=[False, False])
    if term.empty:
        st.markdown('<div class="page-meta">오늘 1일물 외 신규·만기 없음</div>', unsafe_allow_html=True)
    else:
        st.dataframe(
            term.assign(약정=term["약정일수"].map(lambda d: f"{d}일"))[["내역", "상대방", "구분", "약정", "금액(억원)", "금리(%)"]],
            hide_index=True, width="stretch", column_config={
                "금액(억원)": st.column_config.NumberColumn(format="%,.0f"),
                "금리(%)": st.column_config.NumberColumn(format="%.3f"),
            })

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("만기 구간별 잔고")
    buckets = ["익영업일", "2~7일", "8~30일", "31~90일", "91일 이상"]
    cut = pd.cut(book["잔존일수"], [0, 1, 7, 30, 90, 10_000], labels=buckets)
    cut[book["만기일"] == next_day] = "익영업일"  # 주말·휴장을 끼면 잔존일수가 1보다 크다
    ladder = book.assign(구간=cut).groupby(["구간", "구분"], as_index=False, observed=False)["금액(억원)"].sum()
    bar_chart(ladder, "구간", "금액(억원)", color="구분", unit="억원", height=330)
with right:
    st.subheader("향후 3주 일정")
    ev = calendar()
    with st.container(height=360, border=False):
        event_list(ev[ev["일자"] < TODAY + pd.Timedelta(days=21)])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("7일 내 만기 계약")
    soon = book[book["잔존일수"] <= 7].sort_values(["만기일", "금액(억원)"], ascending=[True, False])
    st.dataframe(
        soon.assign(만기일=soon["만기일"].map(md_wd))[["만기일", "상대방", "구분", "담보", "금액(억원)", "금리(%)"]],
        hide_index=True, width="stretch", height=320,
        column_config={
            "금액(억원)": st.column_config.ProgressColumn(format="%,.0f", min_value=0, max_value=float(soon["금액(억원)"].max())),
            "금리(%)": st.column_config.NumberColumn(format="%.3f"),
        })
with right:
    st.subheader("상대방별 잔고")
    hbar(book.groupby("상대방")["금액(억원)"].sum().sort_values(ascending=False).to_frame())

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("기간별 조달 현황")
    g = book.assign(가중=book["금리(%)"] * amt).groupby(["구분", "약정일수"])
    tenor = g.agg(건수=("금액(억원)", "size"), 금액=("금액(억원)", "sum"), 가중=("가중", "sum")).reset_index()
    tenor["가중금리(%)"] = tenor["가중"] / tenor["금액"]
    tenor["KOFR 대비(bp)"] = (tenor["가중금리(%)"] - kofr) * 100
    tenor["비중"] = tenor["금액"] / total * 100
    tenor["약정"] = tenor["약정일수"].map(lambda d: f"{d}일")
    st.dataframe(
        tenor[["구분", "약정", "금액", "비중", "가중금리(%)", "KOFR 대비(bp)"]].rename(columns={"금액": "금액(억원)"}),
        hide_index=True, width="stretch", height=35 * (len(tenor) + 1) + 3,
        column_config={
            "약정": st.column_config.TextColumn(width="small"),
            "금액(억원)": st.column_config.NumberColumn(format="%,.0f", width="small"),
            "비중": st.column_config.ProgressColumn(format="%.0f%%", min_value=0, max_value=100, width="small"),
            "가중금리(%)": st.column_config.NumberColumn(format="%.3f", width="small"),
            "KOFR 대비(bp)": st.column_config.NumberColumn(format="%+.1f", width="small"),
        })
with right:
    st.subheader("담보 채권 제공·가용")
    hbar(coll[["담보 제공", "가용"]])

with st.expander(f"전체 계약 ({len(book)}건)"):
    st.dataframe(book, hide_index=True, width="stretch", column_config={
        "체결일": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "만기일": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "금액(억원)": st.column_config.NumberColumn(format="%,.0f"),
    })
