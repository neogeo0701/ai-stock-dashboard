# AI 국내주식 전략 검증 대시보드

아버지(모바일 열람)에게 시스템의 **엄밀함·정직함**을 보여주는 읽기 전용 웹 대시보드.
화려함이 아니라 **투명함**으로 설득한다 — 불리한 수치(지수 열위, 백테스트=약한 증거)도 당당히 표시.

## 구성
```
dashboard/
  app.py                  # Streamlit 대시보드 본체
  requirements.txt        # streamlit, pandas, altair
  sync_data.py            # 상위 프로젝트 최신 데이터를 ./data 로 복사
  data/
    track.csv             # 포워드 트랙(잠금 이후 실시간 성과)
    locked.json           # 잠긴 포트폴리오(증거물)
    backtest_summary.json # 백테스트 요약 지표(오프라인 재현)
    corp_name.json        # 종목코드 -> 회사명
```

## 로컬 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```
브라우저가 자동으로 http://localhost:8501 을 연다.

## 데이터 갱신
상위 프로젝트에서 포워드 트랙을 갱신했거나 백테스트 요약을 다시 만든 뒤:
```bash
python sync_data.py      # 최신 데이터를 ./data 로 복사
git add -A && git commit -m "데이터 갱신" && git push
```
Streamlit Cloud가 push를 감지해 자동 재배포한다.

## 무료 배포 (Streamlit Community Cloud)
1. 이 `dashboard/` 폴더를 GitHub 저장소로 올린다.
2. https://share.streamlit.io 에서 GitHub로 로그인.
3. New app → 저장소 선택, Main file path = `app.py` → Deploy.
4. 몇 분 뒤 `https://<이름>.streamlit.app` 링크가 생긴다. 모바일에서 그 링크로 열람.

데이터는 잠긴 스냅샷이라 비밀키가 필요 없다(읽기 전용·공개 안전).

## 토큰으로 자동 배포 (Hugging Face)
```bash
export HF_TOKEN=hf_xxx   # PowerShell: $env:HF_TOKEN="hf_xxx"
python deploy_hf.py
```
살아있는 공개 주소가 출력된다: https://huggingface.co/spaces/<user>/ai-stock-dashboard
