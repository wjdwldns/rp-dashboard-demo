import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import plotly.express as px
import streamlit as st

from src.sample_data import REAL_DATES, TODAY, as_of

PERIODS = {"1M": 22, "3M": 66, "6M": 130, "1Y": 260}

INK = "#e6e8eb"
INK_2 = "#9aa1ab"
GRID = "#232830"
AXIS = "#3a414c"
BG = "#0f1216"
UP, DOWN = "#f0605d", "#4c9aff"  # 국내 관례: 상승 빨강, 하락 파랑

# 검증된 다크 카테고리 팔레트 (dataviz reference), 고정 순서
PALETTE = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]

# 같은 지표는 어느 페이지에서든 같은 색을 유지한다
SERIES_COLOR = {
    "기준금리": "#8a919c",
    "콜금리(익일)": PALETTE[0], "KOFR": PALETTE[1], "CP(91일)": PALETTE[2],
    "CD(91일)": PALETTE[3], "통안채(91일)": PALETTE[4], "SOFR": PALETTE[6],
    "국고채 3년": PALETTE[0], "국고채 5년": PALETTE[6], "국고채 10년": PALETTE[7],
    "통안채 1년": PALETTE[4], "산금채 1년": PALETTE[2], "여전채 AA- 3년(추정)": PALETTE[1],
    "회사채 AA- 3년": PALETTE[3], "회사채 BBB- 3년": PALETTE[5],
    "콜 − 기준금리": PALETTE[0],
    "CD91 − KOFR": PALETTE[3], "CD91 − 기준금리": PALETTE[0], "CD91 − 통안91": PALETTE[4], "CP91 − CD91": PALETTE[2],
    "현재": PALETTE[0], "1개월 전": PALETTE[1], "3개월 전": "#8a919c",
    "원/달러": PALETTE[0], "미국채 10년": PALETTE[7], "미국채 2년": PALETTE[6], "MMF(7일)": PALETTE[2], "CMA(수시형)": PALETTE[3],
    "국고채": PALETTE[0], "산금채": PALETTE[2], "통안증권": PALETTE[4],
    "기관 RP": PALETTE[0], "대고객 RP 수시형": PALETTE[1], "대고객 RP 약정형": PALETTE[2],
    "담보 제공": PALETTE[0], "가용": "#4a525e",
}

DATE_AXIS = dict(tickformat="%m/%d", hoverformat="%Y-%m-%d")
FONT = "Pretendard Variable, Pretendard, -apple-system, 'Segoe UI', sans-serif"

pio.templates["desk"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, size=12, color=INK_2),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=PALETTE,
    xaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, showgrid=False, ticks="", title=None, automargin=True),
    yaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks="", title=None, automargin=True),
    hovermode="x unified",
    hoverlabel=dict(bgcolor="#1d222a", bordercolor=AXIS, font=dict(family=FONT, color=INK, size=12)),
    legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", title=None, font=dict(color=INK_2)),
    margin=dict(l=0, r=8, t=28, b=0),
    bargap=0.3, barcornerradius=4,
))
pio.templates.default = "desk"

CSS = """
<style>
.block-container { padding-top: 2.2rem; max-width: 1400px; }
h1 { font-size: 1.6rem !important; font-weight: 700 !important; letter-spacing: -0.02em; padding-bottom: 0 !important; }
h3 { font-size: 1.02rem !important; font-weight: 600 !important; margin-top: 1.4rem !important; padding-bottom: .25rem !important; }
::selection { background: rgba(76,154,255,.35); }
* { scrollbar-color: #2a3038 transparent; }
[data-testid="stDataFrame"], [data-testid="stTable"] { font-variant-numeric: tabular-nums; }

.page-meta { display:flex; flex-wrap:wrap; gap:.4rem .6rem; align-items:center; color:%(ink2)s; font-size:.82rem; margin:.15rem 0 1.1rem; }
.pill { white-space:nowrap; border:1px solid #2c323b; border-radius:999px; padding:.08rem .55rem; font-size:.75rem; color:%(ink2)s; }
.pill.live { border-color: rgba(10,172,35,.45); color:#53c556; }

.strip { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px,1fr)); border:1px solid #232830;
         border-radius:10px; background:#141820; margin-bottom:.6rem; }
.strip > div { padding:.8rem 1rem; border-left:1px solid #232830; min-width:0; }
.strip > div:first-child { border-left:none; }
.strip .lbl { color:%(ink2)s; font-size:.78rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.strip .val { color:%(ink)s; font-size:1.45rem; font-weight:600; letter-spacing:-0.01em; margin-top:.15rem;
              font-variant-numeric: tabular-nums; white-space:nowrap; }
.strip .chg { font-size:.78rem; font-variant-numeric: tabular-nums; margin-top:.1rem; color:%(ink2)s; }
.strip .chg.up { color:%(up)s; } .strip .chg.down { color:%(down)s; }

.news a { color:%(ink)s; text-decoration:none; font-weight:600; font-size:.95rem; line-height:1.45; }
.news a:hover { text-decoration:underline; text-underline-offset:3px; }
.news .item { padding:.8rem 0; border-bottom:1px solid #232830; }
.news .sum { color:%(ink2)s; font-size:.85rem; margin-top:.2rem; line-height:1.5; }
.news .src { color:#6b727d; font-size:.75rem; margin-top:.25rem; }
.events { list-style:none; padding:0; margin:0; }
.events li { display:flex; flex-wrap:wrap; gap:.15rem .8rem; padding:.55rem 0; border-bottom:1px solid #232830; font-size:.9rem; }
.events .d { color:%(ink2)s; font-variant-numeric: tabular-nums; min-width:4.6rem; white-space:nowrap; }
.events .t { flex:1 1 9rem; min-width:0; word-break:keep-all; }
.events .amt { color:%(ink2)s; font-variant-numeric: tabular-nums; white-space:nowrap; }
.events li.hl .t { color:#f2b84b; }
</style>
""" % dict(font=FONT, ink=INK, ink2=INK_2, up=UP, down=DOWN)


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, real: bool = False, live: bool = False, detail: str | None = None):
    """real: 최근 값이 실제 데이터인 페이지, live: 실시간 뉴스가 있는 페이지."""
    st.title(title)
    if real:
        d, is_live = as_of()
        badge = (f'<span class="pill live">ECOS·FRED 실시간 {d:%m/%d} 기준</span>' if is_live else
                 f'<span class="pill live">실제 값 {d:%m/%d} 기준</span>'
                 f'<span>{detail or f"최근 {len(REAL_DATES)}영업일 실제 일별 값 · 이전은 실제 월평균 기반"}</span>')
    else:
        badge = f'<span class="pill">샘플 데이터</span><span>기준일 {TODAY:%Y-%m-%d}</span>'
    if live:
        badge += '<span class="pill live">뉴스 실시간</span>'
    st.markdown(f'<div class="page-meta">{badge}</div>', unsafe_allow_html=True)


def stat_strip(items: list[tuple]):
    """items: (라벨, 값 문자열, 변화량 숫자 또는 None, 변화 문자열). 변화량 부호로 빨강/파랑."""
    cells = []
    for label, value, diff, diff_txt in items:
        cls = "" if diff is None or abs(diff) < 1e-9 else ("up" if diff > 0 else "down")
        arrow = {"up": "▲ ", "down": "▼ "}.get(cls, "")
        cells.append(f'<div><div class="lbl">{label}</div><div class="val">{value}</div>'
                     f'<div class="chg {cls}">{arrow}{diff_txt}</div></div>')
    st.markdown(f'<div class="strip">{"".join(cells)}</div>', unsafe_allow_html=True)


def rate_cards(df: pd.DataFrame, cols: list[str]):
    """최신값과 전일 대비 변화(bp)."""
    last, prev = df.iloc[-1], df.iloc[-2]
    items = []
    for col in cols:
        bp = (last[col] - prev[col]) * 100
        if col == "기준금리":  # 매일 0bp라 의미가 없으니 마지막 변경일과 폭을 보여준다
            moves = df[col].diff()
            moves = moves[moves != 0].dropna()
            if len(moves):
                step = moves.iloc[-1] * 100
                items.append((col, f"{last[col]:.3f}%", None, f"{moves.index[-1]:%m/%d} {step:+.0f}bp 이후"))
                continue
        items.append((col, f"{last[col]:.3f}%", round(bp, 1), f"{abs(bp):.1f}bp"))
    stat_strip(items)


def period_filter(df: pd.DataFrame, key: str) -> pd.DataFrame:
    p = st.segmented_control("기간", list(PERIODS), default="3M", key=key, label_visibility="collapsed")
    return df.tail(PERIODS[p or "3M"])


def show(fig, height: int = 340):
    fig.update_layout(height=height)
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def line_chart(df: pd.DataFrame, cols: list[str], unit: str = "%", height: int = 340):
    fig = go.Figure()
    for c in cols:
        is_ref = c == "기준금리"
        fig.add_scatter(
            x=df.index, y=df[c], name=c, mode="lines",
            line=dict(color=SERIES_COLOR.get(c), width=1.5 if is_ref else 2,
                      dash="dot" if is_ref else None, shape="hv" if is_ref else "linear"),
            hovertemplate=f"%{{y:,.2f}}{unit}<extra>{c}</extra>",
        )
    fig.update_layout(showlegend=len(cols) > 1)
    fig.update_xaxes(**DATE_AXIS)
    fig.update_yaxes(ticksuffix=unit if unit in ("%", "bp") else "")
    show(fig, height)


def bar_chart(df: pd.DataFrame, x: str, y: str, color: str | None = None, unit: str = "", height: int = 300):
    colors = {k: SERIES_COLOR.get(k, PALETTE[i % len(PALETTE)]) for i, k in enumerate(df[color].unique())} if color else None
    fig = px.bar(df, x=x, y=y, color=color, color_discrete_map=colors)
    if not color:
        fig.update_traces(marker_color=PALETTE[0])
    fig.update_traces(marker_line_width=0, hovertemplate=f"%{{y:,.1f}}{unit}<extra>%{{fullData.name}}</extra>")
    fig.update_layout(xaxis_title=None, yaxis_title=None, legend_title_text="")
    fig.update_xaxes(**DATE_AXIS)
    fig.update_yaxes(tickformat=",.0f")
    show(fig, height)


def hbar(df: pd.DataFrame, unit: str = "억원", height: int | None = None):
    """가로 막대. 열이 둘 이상이면 누적. 행 순서대로 위에서 아래로 그린다."""
    fig = go.Figure()
    for i, c in enumerate(df.columns):
        fig.add_bar(y=df.index, x=df[c], name=c, orientation="h", marker_line_width=0,
                    marker_color=SERIES_COLOR.get(c, PALETTE[i]),
                    hovertemplate=f"%{{y}}<br>%{{x:,.0f}}{unit}<extra>{c}</extra>")
    fig.update_layout(barmode="stack", showlegend=len(df.columns) > 1, hovermode="closest", bargap=0.35,
                      legend_traceorder="normal")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=True, tickformat=",.0f")
    show(fig, height or 60 + 34 * len(df))


WEEKDAY = "월화수목금토일"
md_wd = lambda d: f"{d:%m/%d} ({WEEKDAY[d.weekday()]})"


def event_list(df: pd.DataFrame, highlight=("휴장", "연말")):
    """일정 목록 (일자·구분·내용·규모(조원)). 휴장·연말 일정은 강조."""
    lis = []
    for _, r in df.iterrows():
        d, amt = r["일자"], r["규모(조원)"]
        amt = "" if pd.isna(amt) else f"{amt:.1f}조"
        cls = "hl" if r["구분"] in highlight else ""
        lis.append(f'<li class="{cls}"><span class="d">{md_wd(d)}</span>'
                   f'<span class="t">{r["내용"]}</span><span class="amt">{amt}</span></li>')
    st.markdown(f'<ul class="events">{"".join(lis)}</ul>', unsafe_allow_html=True)
