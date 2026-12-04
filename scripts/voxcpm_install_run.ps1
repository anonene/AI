$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
$log = 'F:\AI\voxcpm\install2.log'
"INSTALL_START $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Encoding utf8
& $uv pip install voxcpm --python 'F:\AI\voxcpm\.venv\Scripts\python.exe' --index-url 'https://pypi.tuna.tsinghua.edu.cn/simple' *>> $log
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding utf8
"INSTALL_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding utf8
