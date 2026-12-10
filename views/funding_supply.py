import pandas as pd
import streamlit as st

from src.sample_data import _base_rate, bond_supply, mmf_rates
from src.ui import bar_chart, line_chart, page_header, period_filter, rate_cards, stat_strip

page_header("RP·단기자금 수급", real=True, detail="ECOS 일별·월별 실제 값")

rates = mmf_rates()
rates["기준금리"] = _base_rate(rates.index)
supply = bond_supply()

# 채권마다 공표 시점이 달라(국고채는 두세 달 늦음) 각자의 마지막 값과 그 전월을 비교한다
def last_month(col: str) -> tuple[pd.Timestamp, float, float]:
    s = supply[col].dropna()
    return s.index[-1], s.iloc[-1], s.iloc[-1] - s.iloc[-2]

rate_cards(rates, ["MMF(7일)", "CMA(수시형)", "KOFR"])
items = []
for name in ["통안증권", "국고채", "산금채"]:
    m, bal, chg = last_month(f"{name} 잔액")
    items.append((f"{name} 잔액 ({m:%y.%m}월말)", f"{bal:,.1f}조원", chg, f"{abs(chg):,.1f}조원 (전월 대비)"))
stat_strip(items)

st.subheader("RP 매수 측 금리 (MMF·CMA vs KOFR)")
view = period_filter(rates, "fs_period")
line_chart(view, ["기준금리", "KOFR", "MMF(7일)", "CMA(수시형)"], height=320)

left, right = st.columns(2, gap="large")
with left:
    st.subheader("월 발행액")
    issued = (supply[["국고채 발행액", "산금채 발행액", "통안증권 발행액"]].dropna()  # 셋 다 공표된 달까지만 (일부만 있으면 급감처럼 보임)
              .rename(columns=lambda c: c.replace(" 발행액", ""))
              .rename_axis("월").reset_index()
              .melt(id_vars="월", var_name="채권", value_name="발행액(조원)")
              .assign(월=lambda d: d["월"].dt.strftime("%y년 %m월")))  # 월 단위라 날짜축 대신 범주로
    bar_chart(issued, "월", "발행액(조원)", color="채권", unit="조원", height=300)
with right:
    st.subheader("월말 잔액")
    bal = supply[[c for c in supply.columns if c.endswith("잔액")]].rename(columns=lambda c: c.replace(" 잔액", ""))
    table = pd.DataFrame({
        "기준월": [f"{bal[c].dropna().index[-1]:%Y-%m}" for c in bal],
        "잔액(조원)": [bal[c].dropna().iloc[-1] for c in bal],
        "전월 대비": [bal[c].dropna().diff().iloc[-1] for c in bal],
        "1년 추이": [bal[c].dropna().tolist() for c in bal],
    }, index=bal.columns)
    st.dataframe(table, width="stretch", column_config={
        "잔액(조원)": st.column_config.NumberColumn(format="%,.1f"),
        "전월 대비": st.column_config.NumberColumn(format="%+,.1f"),
        "1년 추이": st.column_config.LineChartColumn(),
    })
