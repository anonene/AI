$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
$log = 'F:\AI\voxcpm\install_cuda.log'
"CUDA_INSTALL_START $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Encoding utf8
$py = 'F:\AI\voxcpm\.venv\Scripts\python.exe'
$done = $false
foreach ($cu in @('cu130', 'cu128', 'cu126')) {
    "TRYING $cu" | Out-File $log -Append -Encoding utf8
    & $uv pip install torch torchaudio torchcodec --python $py --index-url "https://download.pytorch.org/whl/$cu" --extra-index-url 'https://pypi.tuna.tsinghua.edu.cn/simple' *>> $log
    "EXITCODE $cu = $LASTEXITCODE" | Out-File $log -Append -Encoding utf8
    if ($LASTEXITCODE -eq 0) { $done = $true; "CUDA_INDEX_USED $cu" | Out-File $log -Append -Encoding utf8; break }
}
"CUDA_INSTALL_DONE success=$done $(Get-Date -Format 'HH:mm:ss')" | Out-File $log -Append -Encoding utf8
