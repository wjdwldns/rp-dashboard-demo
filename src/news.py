"""키 없이 쓸 수 있는 언론사 경제 RSS에서 헤드라인을 가져온다."""
import html
import re

import feedparser
import streamlit as st

FEEDS = {
    "연합뉴스": "https://www.yna.co.kr/rss/economy.xml",
    "매일경제": "https://www.mk.co.kr/rss/30100041/",
}

KEYWORDS = ["금리", "채권", "국채", "국고채", "한은", "한국은행", "기준금리", "통화", "환율", "달러",
            "물가", "CPI", "Fed", "연준", "FOMC", "유동성", "자금", "RP", "크레딧", "회사채", "인플레"]


def _one_line(summary: str, limit: int = 90) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", summary or "")).strip()
    text = re.sub(r"^\([^)]*=[^)]*\)\s*(\S+\s*(기자|특파원)\s*=\s*)?", "", text)  # "(서울=연합뉴스) 홍길동 기자 = " 제거
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


@st.cache_data(ttl=600, show_spinner="뉴스 불러오는 중…")
def fetch_news() -> list[dict]:
    items = []
    for source, url in FEEDS.items():
        for e in feedparser.parse(url).entries:
            items.append({
                "source": source,
                "title": e.get("title", "").strip(),
                "summary": _one_line(e.get("summary", "")),
                "link": e.get("link", ""),
                "published": e.get("published", ""),
            })
    return items


def is_relevant(item: dict) -> bool:
    text = item["title"] + item["summary"]
    return any(k in text for k in KEYWORDS)
