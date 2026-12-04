$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\clone2.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_clone2.py C:\Users\15641\Downloads\ref_anon.wav C:\Users\15641\Downloads\ref_anon_prompt.txt F:\AI\voxcpm\out C:\Users\15641\Downloads\voxcpm_clone_texts.txt > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"CLONE2_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
