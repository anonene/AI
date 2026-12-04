$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\download_model.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_download_model.py > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"DOWNLOAD_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
