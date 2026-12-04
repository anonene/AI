$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$log = 'F:\AI\voxcpm\clone.log'
$cmdline = '"' + $py + '" C:\Users\15641\Downloads\voxcpm_clone.py C:\Users\15641\Downloads\ref_anon.wav C:\Users\15641\Downloads\ref_anon_prompt.txt F:\AI\voxcpm\out "大家好，我是千早爱音！今天也要元气满满，一起加油哦！" "ねえ、今日も一緒に頑張ろうね！私、絶対うまくなるんだから！" > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"CLONE_TASK_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
