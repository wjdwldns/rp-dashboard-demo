import streamlit as st

from src.sample_data import money_market_rates
from src.ui import line_chart, page_header, period_filter, rate_cards, stat_strip

page_header("단기자금시장", real=True)

df = money_market_rates()
rate_cards(df, ["기준금리", "콜금리(익일)", "KOFR", "CD(91일)", "통안채(91일)", "CP(91일)"])

view = period_filter(df, "mm_period")

left, right = st.columns(2, gap="large")
with left:
    st.subheader("금리 추이")
    line_chart(view, ["기준금리", "콜금리(익일)", "KOFR", "CD(91일)", "통안채(91일)", "CP(91일)"])
with right:
    st.subheader("스프레드")
    spread = view.assign(**{
        "콜 − 기준금리": (view["콜금리(익일)"] - view["기준금리"]) * 100,
        "CP91 − CD91": (view["CP(91일)"] - view["CD(91일)"]) * 100,
        "CD91 − KOFR": (view["CD(91일)"] - view["KOFR"]) * 100,
    })
    line_chart(spread, ["콜 − 기준금리", "CD91 − KOFR", "CP91 − CD91"], "bp")
    st.caption("스프레드가 벌어지면 단기 자금 사정이 빡빡해지고 있다는 신호입니다.")

st.subheader("한·미 단기금리 비교")
gap = (view["KOFR"] - view["SOFR"]) * 100
c1, c2 = st.columns([3, 1], gap="large")
with c1:
    line_chart(view, ["KOFR", "SOFR"], height=280)
with c2:
    chg = gap.iloc[-1] - gap.iloc[0]
    stat_strip([("KOFR − SOFR", f"{gap.iloc[-1]:.0f}bp", chg, f"{abs(chg):.0f}bp (기간 중)")])
    st.caption("한·미 금리차는 외화자금 사정과 환율에 영향을 줍니다.")
