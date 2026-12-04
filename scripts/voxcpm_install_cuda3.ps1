$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
$log = 'F:\AI\voxcpm\install_cuda4.log'
$cmdline = '"' + $uv + '" pip install "torch==2.14.1+cu130" torchaudio torchcodec --reinstall-package torch --reinstall-package torchaudio --reinstall-package torchcodec --python F:\AI\voxcpm\.venv\Scripts\python.exe --index-url https://download.pytorch.org/whl/cu130 --extra-index-url https://pypi.tuna.tsinghua.edu.cn/simple --index-strategy unsafe-best-match > "' + $log + '" 2>&1'
cmd /c $cmdline
"EXITCODE=$LASTEXITCODE" | Out-File $log -Append -Encoding ascii
"CUDA4_FINISHED $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding ascii
