$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\test_design.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_test_design.py > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"TEST_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
