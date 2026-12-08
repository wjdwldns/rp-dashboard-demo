import streamlit as st

from src.ui import apply_style

st.set_page_config(page_title="RP 운용 대시보드", page_icon=":material/monitoring:", layout="wide")
apply_style()

pages = {
    "시장": [
        st.Page("views/money_market.py", title="단기자금시장", icon=":material/water_drop:", default=True),
        st.Page("views/bond_sectors.py", title="채권 섹터별 금리", icon=":material/stacked_line_chart:"),
        st.Page("views/macro.py", title="매크로 브리핑", icon=":material/public:"),
    ],
    "운용": [
        st.Page("views/rp_position.py", title="RP 포지션/유동성", icon=":material/account_balance:"),
        st.Page("views/issuance_calendar.py", title="발행·운영 캘린더", icon=":material/calendar_month:"),
    ],
}

st.sidebar.markdown("**RP 운용 대시보드**")
st.sidebar.caption("데모 버전 · 시장 지표는 ECOS·FRED 실제 값 기반(12/07), RP 포지션·발행 일정은 실제 수준에 맞춘 샘플입니다")
st.navigation(pages).run()
