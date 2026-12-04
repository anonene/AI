$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\greet.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_greet.py > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"GREET_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
