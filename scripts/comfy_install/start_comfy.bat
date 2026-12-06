@echo off
powershell -WindowStyle Hidden -Command "try { Invoke-RestMethod http://127.0.0.1:8188/system_stats -TimeoutSec 2 | Out-Null } catch { Start-ScheduledTask -TaskName MuseComfyServer; Start-Sleep 25 }"
start http://127.0.0.1:8188
