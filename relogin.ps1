# 네이버 재로그인 + GitHub 시크릿 갱신을 한 번에.
# 사용: PowerShell에서  cd $HOME\Downloads\naver_autopost ; .\relogin.ps1
Set-Location -Path $PSScriptRoot
python login.py
if ($LASTEXITCODE -ne 0) { Write-Host "로그인이 완료되지 않아 시크릿은 그대로 둡니다. ('로그인 상태 유지' 체크 후 다시 실행)" -ForegroundColor Yellow; exit 1 }
Get-Content auth_state.json -Raw | gh secret set NAVER_AUTH_STATE
if ($LASTEXITCODE -eq 0) { Write-Host "완료: GitHub 시크릿 NAVER_AUTH_STATE 갱신됨. 다음 회차부터 자동 발행 재개." -ForegroundColor Green }
