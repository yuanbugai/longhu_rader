$ErrorActionPreference = "Stop"
$taskName = "LHB-Radar-DailySync"
$task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if (-not $task) {
    Write-Host "Scheduled task $taskName does not exist; nothing to remove."
    exit 0
}
Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
Write-Host "[OK] Removed scheduled task: $taskName"
