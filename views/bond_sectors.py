import plotly.graph_objects as go
import streamlit as st

from src.sample_data import sector_yields
from src.ui import SERIES_COLOR, line_chart, page_header, period_filter, rate_cards, show

page_header("채권 섹터별 금리")

df = sector_yields()
sectors = list(df.columns)
rate_cards(df, ["국고채 3년", "통안채 1년", "은행채 AAA 3년", "여전채 AA- 3년", "회사채 AA- 3년"])

view = period_filter(df, "bs_period")

st.subheader("섹터 금리 추이")
picked = st.multiselect("섹터 선택", sectors, label_visibility="collapsed",
                        default=["국고채 3년", "통안채 1년", "은행채 AAA 3년", "여전채 AA- 3년", "회사채 AA- 3년"])
if picked:
    line_chart(view, picked)
else:
    st.info("섹터를 하나 이상 선택하세요.")

st.subheader("크레딧 스프레드 (vs 국고채 3년)")
credit = ["은행채 AAA 3년", "여전채 AA- 3년", "회사채 AA- 3년", "회사채 BBB- 3년"]
spread = view[credit].sub(view["국고채 3년"], axis=0) * 100
spread.columns = [c.replace(" 3년", "") for c in credit]
c1, c2 = st.columns([3, 2], gap="large")
with c1:
    plot = spread.iloc[:, :3].rename(columns=lambda c: c + " 3년")
    line_chart(plot, list(plot.columns), "bp")
with c2:
    table = spread.iloc[-1].to_frame("현재(bp)")
    table["기간 평균"] = spread.mean()
    table["평균 대비"] = table["현재(bp)"] - table["기간 평균"]
    st.dataframe(table, width="stretch", column_config={
        c: st.column_config.NumberColumn(c, format="%+.1f" if c == "평균 대비" else "%.1f") for c in table.columns})
    st.caption("BBB-는 스프레드 수준이 달라 표로만 표시합니다.")

st.subheader("국고채 커브")
ktb = df[["통안채 1년", "국고채 3년", "국고채 5년", "국고채 10년"]]
labels = ["1년", "3년", "5년", "10년"]
fig = go.Figure()
for name, row in [("3개월 전", -66), ("1개월 전", -22), ("현재", -1)]:
    fig.add_scatter(x=labels, y=ktb.iloc[row].values, name=name, mode="lines+markers",
                    line=dict(color=SERIES_COLOR[name], width=2, dash="dot" if name == "3개월 전" else None),
                    marker=dict(size=8, line=dict(color="#0f1216", width=2)),
                    hovertemplate="%{y:.2f}%<extra>" + name + "</extra>")
fig.update_layout(hovermode="x unified")
fig.update_yaxes(ticksuffix="%")
show(fig, 300)
