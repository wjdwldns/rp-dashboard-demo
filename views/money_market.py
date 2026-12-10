import streamlit as st

from src.sample_data import mmf_aum, money_market_rates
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
    st.subheader("익일물 스프레드 (콜 − 기준금리)")
    overnight = view.assign(**{"콜 − 기준금리": (view["콜금리(익일)"] - view["기준금리"]) * 100})
    line_chart(overnight, ["콜 − 기준금리"], "bp")

st.subheader("CD91 스프레드 모니터")
cd = view["CD(91일)"]
spreads = {
    "CD91 − KOFR": (cd - view["KOFR"]) * 100,
    "CD91 − 기준금리": (cd - view["기준금리"]) * 100,
    "CD91 − 통안91": (cd - view["통안채(91일)"]) * 100,
    "CP91 − CD91": (view["CP(91일)"] - cd) * 100,
}
items = []
for name, s in spreads.items():
    chg = s.iloc[-1] - s.iloc[0]
    items.append((name, f"{s.iloc[-1]:.0f}bp", chg, f"{abs(chg):.0f}bp (기간 중)"))
stat_strip(items)
line_chart(view.assign(**spreads), list(spreads), "bp", height=300)

st.subheader("MMF 설정액 (RP 매수 수급)")
line_chart(mmf_aum().loc[view.index[0]:].to_frame(), ["MMF 설정액(조원)"], "조원", height=260)
