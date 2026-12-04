$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
$log = 'F:\AI\voxcpm\install_cuda2.log'
$cmdline = '"' + $uv + '" pip install --reinstall torch torchaudio torchcodec --python F:\AI\voxcpm\.venv\Scripts\python.exe --index-url https://download.pytorch.org/whl/cu130 --extra-index-url https://pypi.tuna.tsinghua.edu.cn/simple > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"CUDA2_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
