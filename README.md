# RP 운용 대시보드 (Demo)

증권사 RP 운용 데스크가 매일 보는 단기자금시장·채권 금리·조달 포지션을 한 화면에 모은 Streamlit 대시보드입니다.

배포: https://rp-dashboard-demo-kyyagseo8rzwbb9vtxfkdg.streamlit.app/

## 화면 구성

| 페이지 | 내용 |
|---|---|
| 단기자금시장 | 기준금리·콜·KOFR·CD91·통안채 91일·CP91, 익일물 스프레드, CD91 스프레드 모니터 (vs KOFR·기준금리·통안91, CP91 − CD91) |
| 채권 섹터별 금리 | 국고채 3·5·10년, 통안채, 산금채, 여전채, 회사채 AA-/BBB-, 크레딧 스프레드, 국고채 커브 |
| 매크로 브리핑 | 원/달러, 미국채 2·10년, SOFR, KOSPI, 금리·채권 관련 뉴스 헤드라인(실시간 RSS), 주요 이벤트 |
| RP 포지션/유동성 | 매도 잔고, 가중평균 조달금리·잔존만기, 만기 사다리, 상대방·담보 구성, 금리 쇼크 시나리오, MMF 설정액 |
| 발행·운영 캘린더 | 국고채·통안채 입찰, 한국은행 RP 매각, 주별 입찰 규모 |

## 데이터

ECOS·FRED API 키가 있으면 국내 금리·환율·KOSPI와 미국 지표를 **실시간 일별 값**으로 불러옵니다(6시간 캐시). 키가 없거나 호출이 실패하면 아래 스냅샷(기준일 2026-12-07)으로 대체합니다.

| 구분 | 출처 | 비고 |
|---|---|---|
| 국내 금리·환율·KOSPI | 한국은행 ECOS | 최근 10영업일은 일별 실제 값, 그 이전 1년은 월평균 실제 값에 일별 변동만 생성 |
| SOFR, 미국채 | FRED | 1년 전 구간 일별 실제 값 |
| 여전채 AA- 3년 | 추정 | 국고채 3년 + 신용스프레드 |
| MMF 설정액 | 금융투자협회 집계 보도 | 보도 수치를 잇고 일별 변동은 생성 |
| 뉴스 | 연합뉴스·매일경제 RSS | 실시간, 10분 캐시 |
| RP 계약 북, 입찰 일정 | 샘플 | 현재 금리 수준과 시장 관행에 맞춰 생성 (FOMC 일정은 실제) |

## 실행

Python 3.12 기준입니다.

```bash
pip install -r requirements.txt
streamlit run app.py
```

API 키 설정 (선택). 로컬은 `.streamlit/secrets.toml`(git에 올라가지 않음), Streamlit Cloud는 앱 Settings → Secrets에 같은 내용을 넣습니다. 환경변수로 줘도 됩니다.

```toml
ECOS_API_KEY = "발급받은 키"
FRED_API_KEY = "발급받은 키"
```

시장 데이터 스냅샷 갱신 (API 키 불필요):

```bash
python scripts/fetch_snapshot.py
```

## 구조

```
app.py                     # 페이지 라우팅, 공통 스타일
views/                     # 페이지별 화면
src/sample_data.py         # 데이터 로딩·생성 (실시간 값이 있으면 덮어씀)
src/live.py                # ECOS·FRED 실시간 조회
src/news.py                # 뉴스 RSS 수집·필터
src/ui.py                  # 지표 스트립, 차트 테마
scripts/fetch_snapshot.py  # ECOS·FRED 스냅샷 수집
data/                      # 수집된 스냅샷 (CSV)
.streamlit/config.toml     # 테마·폰트
```

## 향후 계획

- ECOS·FRED API 키 연동으로 일별 자동 갱신
- 은행채·여전채 민평금리 (KOFIA BIS·인포맥스), 실제 국고채 발행계획 연동

---

일부 데이터는 샘플 또는 추정치이며, 투자 판단 용도로 제작되지 않았습니다.
