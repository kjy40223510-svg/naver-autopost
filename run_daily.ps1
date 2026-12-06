# 매일 예약 실행용: Claude가 daily_prompt.md 지침대로 1편 작성·발행
# - 동시에 두 회차가 돌지 않도록 잠금(앞 회차가 끝날 때까지 대기)
# - 직전 발행에서 최소 60분 간격 유지 (놓친 회차를 따라잡을 때 몰아서 올리지 않음)
# - 하루 3편 넘으면 실행 안 함
# 테스트: powershell -File run_daily.ps1 -Dry
param([switch]$Dry)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "$PSScriptRoot\logs" | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$log = "$PSScriptRoot\logs\$stamp.txt"
function Write-Log($m) { "$(Get-Date -Format 'HH:mm:ss') $m" | Out-File -FilePath $log -Append -Encoding utf8 }

$GapMinutes = 60
$DailyMax = 3

# 절전에서 깨어나 실행될 때, 작업 중에는 다시 잠들지 않도록 유지 (끝나면 해제 → 평소대로 절전)
Add-Type -Namespace Win32 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
$ES_CONTINUOUS = [uint32]"0x80000000"; $ES_SYSTEM_REQUIRED = [uint32]"0x00000001"
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS -bor $ES_SYSTEM_REQUIRED)

$mutex = New-Object System.Threading.Mutex($false, "Global\NaverBlogAutoPost")
Write-Log "waiting for lock"
if (-not $mutex.WaitOne([TimeSpan]::FromHours(3))) { Write-Log "lock timeout, skip"; exit 1 }
try {
    $csv = "$PSScriptRoot\posts\log.csv"
    $rows = @()
    if (Test-Path $csv) { $rows = @(Import-Csv -Path $csv -Encoding UTF8 | Where-Object { $_.status -eq "PUBLISHED" }) }
    $today = Get-Date -Format "yyyy-MM-dd"
    # 특정 날짜만 한도 변경: posts\limit_override.txt 에 "2026-12-06=4" 형식
    $ov = "$PSScriptRoot\posts\limit_override.txt"
    if (Test-Path $ov) { foreach ($l in Get-Content $ov) { if ($l -match "^$today=(\d+)") { $DailyMax = [int]$Matches[1] } } }
    $todayCount = @($rows | Where-Object { $_.date -eq $today }).Count
    if (-not $Dry -and $todayCount -ge $DailyMax) { Write-Log "DAILY_LIMIT ($todayCount), skip"; exit 0 }

    if (-not $Dry -and $rows.Count -gt 0) {
        $last = ($rows | ForEach-Object { [datetime]::ParseExact("$($_.date) $($_.time)", "yyyy-MM-dd HH:mm", $null) } | Sort-Object | Select-Object -Last 1)
        $wait = $last.AddMinutes($GapMinutes) - (Get-Date)
        if ($wait.TotalSeconds -gt 0) {
            Write-Log ("last publish {0:HH:mm}, waiting {1:N0} min for gap" -f $last, $wait.TotalMinutes)
            Start-Sleep -Seconds ([int]$wait.TotalSeconds + 5)
        }
    }

    $env:PYTHONIOENCODING = "utf-8"
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    $OutputEncoding = [System.Text.Encoding]::UTF8
    $allowed = "WebSearch,WebFetch,Read,Write,Edit,Glob,Grep,Bash(python make_cards.py:*),Bash(python post.py:*),Bash(python count_chars.py:*),Bash(python keywords.py:*)"
    if ($Dry) { $mode = "DRY_RUN=1 (test mode: run post.py WITHOUT --publish, temp-save only)" } else { $mode = "DRY_RUN=0 (publish with --publish)" }
    $prompt = "Read daily_prompt.md in the current folder and follow it exactly to write and post one blog post. Mode: $mode. Daily limit today: $DailyMax posts. Ignore any DRY_RUN environment variable; use this mode. Write your final summary in Korean."
    Write-Log "start claude ($mode)"
    & "$env:USERPROFILE\.local\bin\claude.exe" -p $prompt --allowedTools $allowed *>&1 | Out-File -FilePath $log -Append -Encoding utf8
    Write-Log "done"
}
finally {
    $mutex.ReleaseMutex(); $mutex.Dispose()
    [void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS)
}
