import streamlit as st

from src.sample_data import as_of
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
st.sidebar.caption(f"Demo · 데이터 기준 {as_of()[0]:%Y-%m-%d}")
nav = st.navigation(pages)
st.sidebar.caption("출처: 한국은행 ECOS · FRED · 금융투자협회 · 연합뉴스/매일경제 RSS")
nav.run()
