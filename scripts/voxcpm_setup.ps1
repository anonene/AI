$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$mirror = 'https://pypi.tuna.tsinghua.edu.cn/simple'

Write-Output '--- pip install uv ---'
python -m pip install uv -i $mirror 2>&1 | Select-Object -Last 3

$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
if (-not (Test-Path $uv)) { Write-Output 'UV_NOT_FOUND'; exit 1 }
Write-Output ('uv version: ' + (& $uv --version))

Write-Output '--- uv python install 3.12 ---'
& $uv python install 3.12 2>&1 | Select-Object -Last 3

Write-Output '--- create venv ---'
New-Item -ItemType Directory -Path 'F:\AI\voxcpm' -Force | Out-Null
& $uv venv 'F:\AI\voxcpm\.venv' --python 3.12 2>&1
& 'F:\AI\voxcpm\.venv\Scripts\python.exe' --version
Write-Output 'SETUP_DONE'
