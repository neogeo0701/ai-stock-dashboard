# -*- coding: utf-8 -*-
"""
app.py — AI 국내주식 전략 검증 대시보드 (Streamlit)

설계 원칙(DASHBOARD_BRIEF):
  화려함이 아니라 '투명함'으로 설득한다. 불리한 수치(지수 대비 열위,
  백테스트=약한 증거)도 당당히 표시한다.
모바일 우선 · 읽기 전용 · 한국어 · 차분한 금융 리포트 톤.

데이터는 ./data 폴더(배포용 스냅샷)에서 읽는다. 없으면 상위 프로젝트에서 읽는다(로컬 개발용).
"""

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------
# 데이터 경로 (배포용 ./data 우선, 없으면 로컬 개발용 상위 프로젝트)
# --------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
LOCAL_DATA = HERE / "data"
PROJ = HERE.parent  # stock-ai/

def _find(name_local, *fallbacks):
    p = LOCAL_DATA / name_local
    if p.exists():
        return p
    for fb in fallbacks:
        fp = PROJ / fb
        if fp.exists():
            return fp
    return p  # 존재하지 않아도 경로 반환(에러 메시지에서 사용)

TRACK_CSV = _find("track.csv", "forward/track.csv")
LOCK_JSON = _find("locked.json", "portfolios/locked_20260615.json")
SUMMARY_JSON = _find("backtest_summary.json", "data/backtest_summary.json")
NAMES_JSON = _find("corp_name.json", "data/corp_name.json")

LOCK_DATE = date(2026, 6, 15)

# --------------------------------------------------------------------------
# 페이지 설정 + 스타일 (모바일 우선, 차분한 인디고/네이비)
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="AI 국내주식 전략 검증",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
  :root { --ink:#1f2733; --indigo:#3b4cca; --navy:#28324a; --muted:#6b7280; }
  .block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 860px; }
  html, body, [class*="css"] { -webkit-text-size-adjust: 100%; }
  h1, h2, h3 { color: var(--navy); font-weight: 700; letter-spacing:-0.01em; }
  .hero { background: linear-gradient(135deg,#2b3a67 0%, #3b4cca 100%);
          color:#fff; border-radius:16px; padding:20px 22px; margin-bottom:8px; }
  .hero h1 { color:#fff; font-size:1.35rem; margin:0 0 6px 0; }
  .hero .sub { color:#dfe4ff; font-size:0.92rem; }
  .pill { display:inline-block; background:rgba(255,255,255,.16); color:#fff;
          border-radius:999px; padding:3px 11px; font-size:0.8rem; margin-top:8px; }
  .honest { background:#f4f6fb; border-left:4px solid #3b4cca; color:#33405c;
            border-radius:8px; padding:11px 14px; font-size:0.9rem; margin:10px 0; }
  .sec { border-top:1px solid #e8eaf0; margin-top:26px; padding-top:6px; }
  .num-pos { color:#0a8f3c; font-weight:700; }
  .num-neg { color:#d12f2f; font-weight:700; }
  .num-flat{ color:#48506a; font-weight:700; }
  .small { color:var(--muted); font-size:0.82rem; }
  .card { background:#fff; border:1px solid #e8eaf0; border-radius:12px;
          padding:14px 16px; margin:8px 0; }
  .metric-big { font-size:1.7rem; font-weight:800; line-height:1.1; }
  .metric-lab { font-size:0.8rem; color:var(--muted); }
  footer, #MainMenu, header [data-testid="stToolbar"] { visibility:hidden; }
  .stDataFrame { font-variant-numeric: tabular-nums; }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------------------------------
# 로더
# --------------------------------------------------------------------------
@st.cache_data
def load_track():
    if not Path(TRACK_CSV).exists():
        return pd.DataFrame()
    df = pd.read_csv(TRACK_CSV, dtype={"date": str, "lock_date": str})
    df["dt"] = pd.to_datetime(df["date"], format="%Y%m%d")
    return df.sort_values("dt").reset_index(drop=True)

@st.cache_data
def load_json(path):
    p = Path(path)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


track = load_track()
lock = load_json(LOCK_JSON) or {}
summary = load_json(SUMMARY_JSON) or {}
names = load_json(NAMES_JSON) or {}


def nm(ticker):
    return names.get(ticker, ticker)

def fmt_pct(x, plus=True):
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    s = f"{x:+.2f}%" if plus else f"{x:.1f}%"
    cls = "num-pos" if x > 0 else ("num-neg" if x < 0 else "num-flat")
    return f'<span class="{cls}">{s}</span>'

def won(x):
    try:
        return f"{int(round(float(x))):,}원"
    except Exception:
        return "—"


# ==========================================================================
# 1. 헤더 / 한 줄 요약
# ==========================================================================
if not track.empty:
    last = track.iloc[-1]
    last_date = last["dt"].date()
    a_ret, b_ret, bench_ret = last["A_ret_%"], last["B_ret_%"], last["bench_ret_%"]
else:
    last = None
    last_date = LOCK_DATE
    a_ret = b_ret = bench_ret = 0.0

n_days = (last_date - LOCK_DATE).days
n_obs = len(track)

st.markdown(f"""
<div class="hero">
  <h1>AI 국내주식 전략 검증</h1>
  <div class="sub">결과를 보기 전에 전략을 <b>잠그고</b>, 그 이후 실제 종가로만 채점합니다.
  사후 조정 불가 = 반박 불가.</div>
  <span class="pill">🔒 잠금일 2026-06-15</span>
  <span class="pill">📅 {n_days}일째 · 관측 {n_obs}거래일</span>
</div>
""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
for col, lab, val in [
    (c1, "전략 A (규칙만)", a_ret),
    (c2, "전략 B_strict (AI)", b_ret),
    (c3, "벤치 KODEX200", bench_ret),
]:
    col.markdown(f"""<div class="card" style="text-align:center">
        <div class="metric-lab">{lab}</div>
        <div class="metric-big">{fmt_pct(val)}</div>
        <div class="small">잠금일 대비 누적</div></div>""", unsafe_allow_html=True)

st.markdown('<div class="honest">📌 <b>주간 등락은 노이즈입니다.</b> '
            '판단은 3~6개월 누적·위험조정 기준으로 하세요. 오늘은 잠금 직후라 기록이 막 시작됐습니다.</div>',
            unsafe_allow_html=True)


# ==========================================================================
# 2. 포워드 트랙 (메인 차트)
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.subheader("📈 포워드 트랙 — 잠금 이후 실제 성과")

if n_obs >= 2:
    chart_df = track[["dt", "A_cum", "B_cum", "bench_cum"]].copy()
    chart_df = chart_df.rename(columns={
        "A_cum": "전략A", "B_cum": "전략B_strict", "bench_cum": "벤치(KODEX200)"})
    long = chart_df.melt("dt", var_name="전략", value_name="누적가치")
    import altair as alt
    color_scale = alt.Scale(
        domain=["전략A", "전략B_strict", "벤치(KODEX200)"],
        range=["#3b4cca", "#1f9d8f", "#9aa0a6"])
    line = alt.Chart(long).mark_line(strokeWidth=2.4).encode(
        x=alt.X("dt:T", title=None),
        y=alt.Y("누적가치:Q", title="누적 (1.0 = 시작)",
                scale=alt.Scale(zero=False)),
        color=alt.Color("전략:N", scale=color_scale,
                        legend=alt.Legend(orient="top", title=None)),
    ).properties(height=300)
    rule = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(
        strokeDash=[4, 4], color="#bbb").encode(y="y:Q")
    st.altair_chart(rule + line, width="stretch")
else:
    st.info("아직 0일째입니다 — 거래일이 하루씩 쌓이면 자본곡선 3선(A·B_strict·벤치)이 "
            "여기에 실시간으로 그려집니다. 지금 보이는 건 출발선(누적 0%)입니다.")

g1, g2 = st.columns(2)
g1.markdown(f'<div class="card"><div class="metric-lab">B_strict − 벤치</div>'
            f'<div class="metric-big">{fmt_pct(b_ret - bench_ret)}</div>'
            f'<div class="small">합격기준① B&gt;벤치</div></div>', unsafe_allow_html=True)
g2.markdown(f'<div class="card"><div class="metric-lab">B_strict − A</div>'
            f'<div class="metric-big">{fmt_pct(b_ret - a_ret)}</div>'
            f'<div class="small">합격기준② B≥A</div></div>', unsafe_allow_html=True)


# ==========================================================================
# 3. 잠긴 전략 (증거물)
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.subheader("🔒 잠긴 전략 — 증거물")
st.markdown(f'<div class="small">잠금일 <b>{lock.get("lock_date","20260615")}</b> · '
            f'모멘텀 기준월말 <b>{lock.get("momentum_asof_month","2026-05-31")}</b> · '
            f'보유 {len(lock.get("B_strict", []))}종목 동일비중</div>', unsafe_allow_html=True)
st.markdown('<div class="honest">결과를 보기 <b>전에</b> 종목·비중·진입가까지 확정해 박제했습니다. '
            '이 표는 사후에 바꿀 수 없습니다 — 이게 "짜맞춘 게 아니다"의 증거입니다.</div>',
            unsafe_allow_html=True)

hold = lock.get("B_strict", [])
if hold:
    hdf = pd.DataFrame([{
        "종목": nm(h["ticker"]),
        "종목코드": h["ticker"],
        "비중": f'{h["weight"]*100:.1f}%',
        "진입가": won(h["entry"]),
    } for h in hold])
    hdf.index = range(1, len(hdf) + 1)
    st.dataframe(hdf, width="stretch", height=min(740, 44 + 35 * len(hdf)))


# ==========================================================================
# 4. AI 동작 (전략 B)
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.subheader("🤖 AI 동작 — 위험 공시로 제외한 종목")

excl = lock.get("B_excluded", [])
if excl:
    for e in excl:
        st.markdown(f'<div class="card"><b>{nm(e["ticker"])}</b> ({e["ticker"]})<br>'
                    f'<span class="small">사유: {e.get("reason","")}</span></div>',
                    unsafe_allow_html=True)
else:
    st.markdown('<div class="card">이번 잠금 시점 후보군에는 <b>강한 위험 공시(-2)가 없었습니다</b> → '
                'AI가 제외한 종목 0개. 따라서 B_strict는 A와 동일 보유로 출발합니다.<br>'
                '<span class="small">제외가 0인 것도 정직하게 표시합니다. 위험 공시가 뜨면 그때 '
                'DART 공시 기반으로 제외되고, 여기에 사유가 표시됩니다.</span></div>',
                unsafe_allow_html=True)


# ==========================================================================
# 5. 무결성 검증 로그
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.subheader("🛡️ 무결성 검증 로그 — 룩어헤드 감사")

bc = summary.get("blind_check", {})
mt = summary.get("metrics", {})
corr = bc.get("correlation_B_vs_Bstrict")
b_cum = mt.get("B", {}).get("누적수익률")
bs_cum = mt.get("B_strict", {}).get("누적수익률")
miss = (summary.get("cache_misses") or {}).get("total")

st.markdown(f"""<div class="card">
<b>감사 과정:</b> 의심(AI가 미래를 엿봤나?) → 통로 발견(종목코드·날짜·회사명) →
회사명까지 마스킹한 클린룸으로 재실행 → 결론 유지.<br><br>
<b>B(원본) vs B_strict(클린룸) 상관계수:
<span class="num-flat">{corr:.4f}</span></b> — 거의 1.0.
식별정보를 다 가려도 결과가 사실상 같다 = 룩어헤드 누출은 결과에 영향 없었다는 증거.
</div>""", unsafe_allow_html=True)

k1, k2, k3 = st.columns(3)
k1.markdown(f'<div class="card" style="text-align:center"><div class="metric-lab">정직 정본 (B_strict)</div>'
            f'<div class="metric-big num-flat">{bs_cum*100:.0f}%</div>'
            f'<div class="small">채택</div></div>', unsafe_allow_html=True)
k2.markdown(f'<div class="card" style="text-align:center"><div class="metric-lab">부풀린 값 (B 원본)</div>'
            f'<div class="metric-big" style="color:#b0b4bd;text-decoration:line-through">{b_cum*100:.0f}%</div>'
            f'<div class="small">폐기</div></div>', unsafe_allow_html=True)
k3.markdown(f'<div class="card" style="text-align:center"><div class="metric-lab">AI점수 캐시 미적중</div>'
            f'<div class="metric-big num-flat">{miss}건</div>'
            f'<div class="small">0 = 조작 없음</div></div>', unsafe_allow_html=True)

st.markdown('<div class="small">3대 원칙: ① 생존편향 제거(점추정 구성종목) · '
            '② 매매비용 반영(왕복 0.3%) · ③ 룩어헤드 금지(점추정 공시·클린룸 AI)</div>',
            unsafe_allow_html=True)


# ==========================================================================
# 6. 위험 지표 (정직 비교표)
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.subheader("📊 위험 지표 — 정직 비교표 (백테스트)")

def row(key, label):
    d = mt.get(key, {})
    return {
        "구분": label,
        "누적수익": f'{d.get("누적수익률",0)*100:.0f}%',
        "CAGR": f'{d.get("CAGR",0)*100:.1f}%',
        "MDD": f'{d.get("MDD",0)*100:.1f}%',
        "샤프": f'{d.get("샤프",0):.2f}',
        "승률(월)": f'{d.get("승률(월)",0)*100:.0f}%',
    }

if mt:
    rdf = pd.DataFrame([
        row("A", "전략 A (규칙만)"),
        row("B_strict", "전략 B_strict (AI)"),
        row("bench", "벤치 (KODEX200)"),
    ]).set_index("구분")
    st.dataframe(rdf, width="stretch")

    bench_cum = mt.get("bench", {}).get("누적수익률", 0) * 100
    bs = bs_cum * 100 if bs_cum else 0
    st.markdown(f'<div class="honest">⚠️ <b>현재 백테스트상 전략은 지수를 못 이깁니다.</b> '
                f'벤치(KODEX200) 누적 {bench_cum:.0f}% &gt; B_strict {bs:.0f}%. '
                f'이 불리한 사실을 숨기지 않습니다. 전략의 가치는 "지수 초과"가 아니라 '
                f'"검증 가능한 규칙 + AI 위험필터의 정직한 운용"에 있습니다.</div>',
                unsafe_allow_html=True)


# ==========================================================================
# 7. 백테스트 요약 (약한 증거 라벨)
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
per = summary.get("period", {})
st.subheader(f"🧪 백테스트 요약 — 참고용 ({per.get('years','7')}년)")
st.markdown('<div class="honest">🏷️ <b>이건 「약한 증거」입니다.</b> 과거 데이터에 맞춘 결과일 수 있습니다. '
            '진짜 증거는 위의 <b>포워드 트랙</b>(잠금 이후 실시간)입니다.</div>',
            unsafe_allow_html=True)

eq = summary.get("equity", [])
if eq:
    edf = pd.DataFrame(eq)
    edf["dt"] = pd.to_datetime(edf["date"])
    edf = edf.rename(columns={"A": "전략A", "B_strict": "전략B_strict", "bench": "벤치(KODEX200)"})
    long = edf[["dt", "전략A", "전략B_strict", "벤치(KODEX200)"]].melt(
        "dt", var_name="구분", value_name="누적")
    import altair as alt
    cs = alt.Scale(domain=["전략A", "전략B_strict", "벤치(KODEX200)"],
                   range=["#3b4cca", "#1f9d8f", "#9aa0a6"])
    ch = alt.Chart(long).mark_line(strokeWidth=1.8).encode(
        x=alt.X("dt:T", title=None),
        y=alt.Y("누적:Q", title="누적 (1.0 = 시작)"),
        color=alt.Color("구분:N", scale=cs, legend=alt.Legend(orient="top", title=None)),
    ).properties(height=300)
    st.altair_chart(ch, width="stretch")
    st.caption(f"기간 {per.get('start','')} ~ {per.get('end','')} · {per.get('months','')}개월 · "
               f"매월 리밸런싱 · 매매비용·생존편향·룩어헤드 모두 반영.")


# ==========================================================================
# 8. 푸터 / 정직성 선언
# ==========================================================================
st.markdown('<div class="sec"></div>', unsafe_allow_html=True)
st.markdown("""
<div class="card" style="background:#28324a;color:#dfe4ff;border:none">
<b style="color:#fff">정직성 선언</b><br>
• 백테스트 = <b>약한 증거</b>, 포워드 트랙이 진짜입니다.<br>
• 주간 등락 = <b>노이즈</b>, 판단은 3~6개월 누적·위험조정 기준.<br>
• 불리한 수치(지수 열위)도 <b>숨기지 않습니다</b>.<br>
• 모든 수치는 잠긴 데이터로 <b>재현·검증 가능</b>합니다.
</div>
""", unsafe_allow_html=True)
st.markdown('<div class="small" style="text-align:center;margin-top:14px">'
            '전략 2026-06-15 잠금 · 룩어헤드 검증 완료(클린룸: 종목코드·날짜 제거 + 제목 회사명 마스킹) · '
            '읽기 전용 대시보드</div>', unsafe_allow_html=True)
