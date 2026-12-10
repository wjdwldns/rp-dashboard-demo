import streamlit as st

from src.sample_data import TODAY, as_of
from src.ui import apply_style

st.set_page_config(page_title="RP 운용 대시보드", page_icon=":material/monitoring:", layout="wide")
apply_style()

pages = {
    "운용": [
        st.Page("views/rp_position.py", title="RP 운용 현황", icon=":material/account_balance:", default=True),
    ],
    "시장": [
        st.Page("views/money_market.py", title="단기자금시장", icon=":material/water_drop:"),
        st.Page("views/funding_supply.py", title="RP·단기자금 수급", icon=":material/swap_horiz:"),
        st.Page("views/bond_sectors.py", title="채권 섹터별 금리", icon=":material/stacked_line_chart:"),
        st.Page("views/macro.py", title="매크로·일정", icon=":material/public:"),
    ],
}

st.sidebar.markdown("**RP 운용 대시보드**")
st.sidebar.caption(f"Demo · 운용 {TODAY:%Y-%m-%d} · 시장 {as_of()[0]:%m/%d} 종가")
nav = st.navigation(pages)
st.sidebar.caption("출처: 한국은행 ECOS · FRED · 금융투자협회 · 연합뉴스/매일경제 RSS")
nav.run()
