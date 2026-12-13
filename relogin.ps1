# 네이버 재로그인 (PC 전용). 2026-12-13~: 로그인 쿠키를 GitHub 서버로 보내지 않는다 (같이 쓰면 네이버가 세션을 끊음).
# 사용: PowerShell에서  cd $HOME\Downloads\naver_autopost ; .\relogin.ps1
Set-Location -Path $PSScriptRoot
python login.py
if ($LASTEXITCODE -eq 0) { Write-Host "완료: PC 로그인 저장됨. 자동 발행은 PC 예약 작업이 합니다." -ForegroundColor Green }
else { Write-Host "로그인이 완료되지 않았어요. '로그인 상태 유지' 체크 후 다시 실행해 주세요." -ForegroundColor Yellow }
