import html

import pandas as pd
import streamlit as st

from src.news import fetch_news, is_relevant
from src.sample_data import TODAY, calendar, macro_indicators
from src.ui import line_chart, page_header, stat_strip

page_header("매크로 브리핑", real=True, live=True)

df = macro_indicators()
last = df.iloc[-1]
items = []
for name in df.columns:
    moves = df[name].diff()
    moves = moves[moves != 0]  # 미발표일(직전값 유지)은 건너뛰고 마지막 실제 변화 사용
    diff = moves.iloc[-1] if len(moves) else 0.0
    txt = f"{abs(diff) * 100:.1f}bp" if "%" in name else f"{abs(diff):,.2f}"
    items.append((name, f"{last[name]:,.2f}", diff, txt))
stat_strip(items)
st.caption("원/달러·KOSPI는 ECOS 12/07 값, 미국채·SOFR는 FRED 12/04(현지) 값입니다. 뉴스는 연합뉴스·매일경제 RSS에서 실시간으로 가져옵니다.")

left, right = st.columns([3, 2], gap="large")
with left:
    head, toggle = st.columns([1, 1])
    head.subheader("뉴스 헤드라인")
    only_rel = toggle.toggle("금리·채권·매크로 관련만", value=True)
    news = fetch_news()
    if only_rel:
        news = [n for n in news if is_relevant(n)]
    if not news:
        st.info("뉴스를 불러오지 못했습니다. 네트워크 연결을 확인한 뒤 새로고침하세요.")
    rows = "".join(
        f'<div class="item"><a href="{html.escape(n["link"])}" target="_blank" rel="noopener">{html.escape(n["title"])}</a>'
        f'<div class="sum">{html.escape(n["summary"])}</div><div class="src">{n["source"]}</div></div>'
        for n in news[:20]
    )
    st.markdown(f'<div class="news">{rows}</div>', unsafe_allow_html=True)
with right:
    st.subheader("향후 2주 이벤트")
    ev = calendar()
    ev = ev[(ev["일자"] < TODAY + pd.Timedelta(days=14)) & ev["규모(조원)"].isna()]
    lis = "".join(f'<li><span class="d">{r["일자"]:%m/%d}</span><span>{r["내용"]}</span></li>' for _, r in ev.iterrows())
    st.markdown(f'<ul class="events">{lis}</ul>', unsafe_allow_html=True)
    st.subheader("원/달러")
    line_chart(df.tail(66), ["원/달러"], "원", height=220)
    st.subheader("미국 금리")
    line_chart(df.tail(66).rename(columns=lambda c: c.replace("(%)", "")), ["미국채 10년", "미국채 2년", "SOFR"], height=220)
