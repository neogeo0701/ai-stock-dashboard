# -*- coding: utf-8 -*-
"""
sync_data.py — 상위 프로젝트의 최신 데이터를 대시보드 ./data 로 복사.

대시보드는 ./data 의 스냅샷만 읽는다(배포 시 가벼움 유지).
포워드 트랙을 갱신했거나(예: 매일 mark_to_market 후) 백테스트 요약을
다시 만든 뒤 이 스크립트를 돌리면, 대시보드에 최신 수치가 반영된다.

사용:  python dashboard/sync_data.py
그 다음 git commit & push 하면 배포본도 갱신된다.
"""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent
DATA = HERE / "data"
DATA.mkdir(exist_ok=True)

PAIRS = [
    (PROJ / "forward" / "track.csv", DATA / "track.csv"),
    (PROJ / "portfolios" / "locked_20260615.json", DATA / "locked.json"),
    (PROJ / "data" / "backtest_summary.json", DATA / "backtest_summary.json"),
    (PROJ / "data" / "corp_name.json", DATA / "corp_name.json"),
]

for src, dst in PAIRS:
    if src.exists():
        shutil.copy2(src, dst)
        print(f"  복사 {src.name} -> data/{dst.name}")
    else:
        print(f"  ! 원본 없음(건너뜀): {src}")

# 가장 최근 잠금 파일을 자동으로 locked.json 으로 갱신(월별 리밸 대비)
locks = sorted((PROJ / "portfolios").glob("locked_*.json"))
if locks:
    shutil.copy2(locks[-1], DATA / "locked.json")
    print(f"  최신 잠금 -> data/locked.json ({locks[-1].name})")

print("완료. 이제 git add/commit/push 하면 배포본이 갱신됩니다.")
