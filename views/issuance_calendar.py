import pandas as pd
import streamlit as st

from src.sample_data import TODAY, calendar
from src.ui import bar_chart, page_header, stat_strip

page_header("발행·운영 캘린더")

df = calendar()
kinds = st.multiselect("구분", df["구분"].unique().tolist(), default=df["구분"].unique().tolist(),
                       label_visibility="collapsed")
df = df[df["구분"].isin(kinds)]

week = df[df["일자"] < TODAY + pd.Timedelta(days=7)]
total = lambda kind: week.loc[week["구분"] == kind, "규모(조원)"].sum()
stat_strip([
    ("이번 주 국고채 입찰", f"{total('국고채 입찰'):.1f}조원", None, "7일 이내"),
    ("이번 주 통안채 입찰", f"{total('통안채 입찰'):.1f}조원", None, "7일 이내"),
    ("이번 주 한은 RP매각", f"{total('한은 RP'):.1f}조원", None, "7일 이내"),
])

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("주별 국고채·통안채 입찰 규모")
    supply = (df[df["구분"].isin(["국고채 입찰", "통안채 입찰"])]
                .assign(주=lambda d: d["일자"].dt.to_period("W").dt.start_time)
                .groupby(["주", "구분"], as_index=False)["규모(조원)"].sum())
    bar_chart(supply, "주", "규모(조원)", color="구분", unit="조원")
with right:
    st.subheader("일정")
    weekday = "월화수목금토일"
    st.dataframe(
        df.assign(일자=df["일자"].map(lambda d: f"{d:%m/%d} ({weekday[d.weekday()]})")),
        hide_index=True, width="stretch", height=360,
        column_config={"규모(조원)": st.column_config.NumberColumn(format="%.1f")},
    )
st.caption("실데이터 출처: 기재부 국채시장(국고채 발행계획), 한국은행(통안채·RP 운영) 공지")
