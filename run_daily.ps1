# Daily run on this computer. Windows Task Scheduler starts it every day at 7:00 am.
#   1. downloads the latest seen_jobs.json from GitHub
#   2. checks all companies and sends ONE email with the new jobs
#   3. uploads the updated seen_jobs.json back to GitHub
# Everything that happens is written to logs\last_daily_run.log

$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force logs | Out-Null
$log = "logs\last_daily_run.log"

"Started $(Get-Date -Format 'yyyy-MM-dd HH:mm')" | Out-File $log -Encoding utf8

cmd /c "git pull --quiet >> $log 2>&1"
cmd /c ".venv\Scripts\python.exe main.py >> $log 2>&1"
$ok = ($LASTEXITCODE -eq 0)

if ($ok) {
    cmd /c "git add seen_jobs.json >> $log 2>&1"
    cmd /c "git diff --cached --quiet"
    if ($LASTEXITCODE -ne 0) {
        $today = Get-Date -Format "yyyy-MM-dd"
        cmd /c "git commit --quiet -m `"Daily run ${today}: update seen jobs`" >> $log 2>&1"
        cmd /c "git push --quiet >> $log 2>&1"
    }
    "Finished OK $(Get-Date -Format 'HH:mm')" | Out-File $log -Append -Encoding utf8
} else {
    "FAILED: see the messages above. seen_jobs.json was not changed." | Out-File $log -Append -Encoding utf8
}
