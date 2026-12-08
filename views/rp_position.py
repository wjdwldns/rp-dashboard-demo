import plotly.graph_objects as go
import streamlit as st

from src.sample_data import mmf_aum, rp_book
from src.ui import BG, PALETTE, bar_chart, line_chart, page_header, show, stat_strip

page_header("RP 포지션 / 유동성")

book = rp_book()
total = book["금액(억원)"].sum()
wavg_rate = (book["금리(%)"] * book["금액(억원)"]).sum() / total
wavg_days = (book["잔존일수"] * book["금액(억원)"]).sum() / total
due7 = book.loc[book["잔존일수"] <= 7, "금액(억원)"].sum()

stat_strip([
    ("RP 매도 잔고", f"{total / 10000:,.2f}조원", None, f"{len(book)}건"),
    ("가중평균 조달금리", f"{wavg_rate:.3f}%", None, "금액 가중"),
    ("가중평균 잔존만기", f"{wavg_days:.1f}일", None, "금액 가중"),
    ("7일 내 만기 도래", f"{due7 / 10000:,.2f}조원", None, f"잔고의 {due7 / total:.0%}"),
])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("만기 사다리 (향후 30일)")
    ladder = book[book["잔존일수"] <= 30].groupby("만기일", as_index=False)["금액(억원)"].sum()
    bar_chart(ladder, "만기일", "금액(억원)", unit="억원")
with right:
    st.subheader("구성")
    by = st.segmented_control("기준", ["상대방", "구분", "담보"], default="상대방", label_visibility="collapsed") or "상대방"
    comp = book.groupby(by)["금액(억원)"].sum().sort_values(ascending=False)
    fig = go.Figure(go.Pie(
        labels=comp.index, values=comp.values, hole=0.62, sort=False, direction="clockwise",
        marker=dict(colors=PALETTE[:len(comp)], line=dict(color=BG, width=2)),
        textinfo="percent", textfont=dict(color="#ffffff", size=11),
        hovertemplate="%{label}<br>%{value:,.0f}억원 (%{percent})<extra></extra>",
    ))
    fig.update_layout(legend=dict(orientation="v", x=1, y=0.5, yanchor="middle"), margin=dict(t=8))
    show(fig, 280)

st.subheader("금리 쇼크 시나리오")
s1, s2 = st.columns(2, gap="large")
shock = s1.slider("시장금리 변화 (bp)", -50, 100, 25, step=5)
horizon = s2.slider("롤오버 기간 (일)", 1, 30, 7)

rollover = book[book["잔존일수"] <= horizon]
roll_amt = rollover["금액(억원)"].sum()
# 롤오버분이 같은 약정일수로 (기존 금리 + 쇼크)에 재조달된다고 가정
annual_cost = roll_amt * shock / 10000
period_cost = (rollover["금액(억원)"] * shock / 10000 * rollover["약정일수"] / 365).sum()

stat_strip([
    ("롤오버 대상 금액", f"{roll_amt / 10000:,.2f}조원", None, f"{len(rollover)}건"),
    ("연환산 이자비용 변화", f"{annual_cost:+,.1f}억원", annual_cost, "비용 증가" if annual_cost > 0 else "비용 감소" if annual_cost < 0 else "변화 없음"),
    ("1회 롤오버 기간 비용 변화", f"{period_cost * 10000:+,.0f}만원", None, "약정 기간 기준"),
])
st.caption("가정: 롤오버 대상이 같은 약정일수로 (기존 금리 + 쇼크)에 재조달됨")

st.subheader("MMF 설정액 추이 (RP 매수 수급)")
line_chart(mmf_aum().to_frame(), ["MMF 설정액(조원)"], "조원", height=260)
st.caption("금융투자협회 집계 보도(2025년 말 193.4조 → 11/17 291.4조, 사상 최대)를 이은 경로이며, 12월은 연말 법인 자금 유출을 가정했습니다.")

with st.expander("계약 상세"):
    st.dataframe(book, hide_index=True, width="stretch", column_config={
        "체결일": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "만기일": st.column_config.DateColumn(format="YYYY-MM-DD"),
        "금액(억원)": st.column_config.NumberColumn(format="%,.0f"),
    })
