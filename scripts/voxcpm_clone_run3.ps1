$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\clone3.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_clone3.py > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"CLONE3_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
