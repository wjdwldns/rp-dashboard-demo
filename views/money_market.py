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
    st.subheader("익일물 스프레드")
    overnight = view.assign(**{
        "콜 − 기준금리": (view["콜금리(익일)"] - view["기준금리"]) * 100,
        "KOFR − 기준금리": (view["KOFR"] - view["기준금리"]) * 100,
    })
    line_chart(overnight, ["콜 − 기준금리", "KOFR − 기준금리"], "bp")
    st.caption("익일물 금리가 기준금리보다 높게 붙으면 하루짜리 자금 사정이 빡빡하다는 신호입니다.")

st.subheader("CD91 스프레드 모니터")
cd = view["CD(91일)"]
spreads = {
    "CD91 − KOFR": ("기간 프리미엄", (cd - view["KOFR"]) * 100),
    "CD91 − 기준금리": ("금리 기대", (cd - view["기준금리"]) * 100),
    "CD91 − 통안91": ("은행 신용", (cd - view["통안채(91일)"]) * 100),
    "CP91 − CD91": ("기업 신용", (view["CP(91일)"] - cd) * 100),
}
items = []
for name, (meaning, s) in spreads.items():
    chg = s.iloc[-1] - s.iloc[0]
    items.append((name, f"{s.iloc[-1]:.0f}bp", chg, f"{abs(chg):.0f}bp (기간 중)", meaning))
stat_strip(items)
line_chart(view.assign(**{k: s for k, (_, s) in spreads.items()}), list(spreads), "bp", height=300)
st.caption(
    "CD91 − KOFR: 1일 담보 조달 대비 3개월 무담보 조달 비용, 벌어지면 기간물 조달이 비싸짐 · "
    "CD91 − 기준금리: 시장의 금리 인상·인하 기대 · "
    "CD91 − 통안91: 같은 만기에서 은행 신용과 국가 신용의 차이 · "
    "CP91 − CD91: 기업 단기 신용 경계감"
)
