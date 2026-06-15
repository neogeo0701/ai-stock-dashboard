# -*- coding: utf-8 -*-
"""
deploy_hf.py — Hugging Face Spaces 에 대시보드를 '끝까지' 자동 배포.

이 스크립트는 토큰을 화면/대화에 노출하지 않습니다.
환경변수 HF_TOKEN 으로만 읽습니다. 직접 실행하세요:

  Windows PowerShell:
    $env:HF_TOKEN="hf_xxx"; python deploy_hf.py
  Git Bash:
    HF_TOKEN=hf_xxx python deploy_hf.py

토큰 발급: https://huggingface.co/settings/tokens  (Type: Write)

성공하면 살아있는 공개 주소를 출력합니다:
  https://huggingface.co/spaces/<유저>/ai-stock-dashboard
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPACE_NAME = "ai-stock-dashboard"


def ensure_hf():
    try:
        import huggingface_hub  # noqa: F401
    except ModuleNotFoundError:
        print("huggingface_hub 설치 중...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "huggingface_hub>=0.25"])


def main():
    token = os.getenv("HF_TOKEN")
    if not token:
        print("[중단] HF_TOKEN 환경변수가 없습니다.")
        print("  PowerShell:  $env:HF_TOKEN=\"hf_xxx\"; python deploy_hf.py")
        print("  토큰 발급:   https://huggingface.co/settings/tokens (Type: Write)")
        sys.exit(1)

    ensure_hf()
    from huggingface_hub import HfApi

    api = HfApi(token=token)
    who = api.whoami()
    user = who["name"]
    repo_id = f"{user}/{SPACE_NAME}"
    print(f"로그인: {user}")

    # 1) Space 생성(Streamlit SDK). 이미 있으면 그대로 사용.
    api.create_repo(repo_id=repo_id, repo_type="space", space_sdk="streamlit",
                    exist_ok=True, private=False)
    print(f"Space 준비: {repo_id}")

    # 2) HF Space 용 README(상단 YAML 메타 필요) 생성
    space_readme = f"""---
title: AI 국내주식 전략 검증
emoji: 📈
colorFrom: indigo
colorTo: blue
sdk: streamlit
app_file: app.py
pinned: false
---

# AI 국내주식 전략 검증 대시보드
결과를 보기 전에 전략을 잠그고, 이후 실제 종가로만 채점한다. 투명함으로 설득하는 읽기 전용 대시보드.
"""
    (HERE / "README_hf.md").write_text(space_readme, encoding="utf-8")

    # 3) 업로드 파일 목록 (가벼움 유지: 앱 + 의존성 + 데이터 + Space README)
    uploads = {
        "app.py": HERE / "app.py",
        "requirements.txt": HERE / "requirements.txt",
        "README.md": HERE / "README_hf.md",
        "data/track.csv": HERE / "data" / "track.csv",
        "data/locked.json": HERE / "data" / "locked.json",
        "data/backtest_summary.json": HERE / "data" / "backtest_summary.json",
        "data/corp_name.json": HERE / "data" / "corp_name.json",
    }
    for path_in_repo, local in uploads.items():
        if not local.exists():
            print(f"  ! 누락(건너뜀): {local}")
            continue
        api.upload_file(path_or_fileobj=str(local), path_in_repo=path_in_repo,
                        repo_id=repo_id, repo_type="space")
        print(f"  업로드 {path_in_repo}")

    url = f"https://huggingface.co/spaces/{repo_id}"
    print("\n✅ 배포 완료(빌드에 1~3분 소요). 살아있는 공개 주소:")
    print(f"   {url}")
    print("   * 첫 빌드 후 위 주소를 모바일에서 열면 됩니다.")


if __name__ == "__main__":
    main()
