$uv = "$env:LOCALAPPDATA\Python\pythoncore-3.14-64\Scripts\uv.exe"
$log = 'F:\AI\voxcpm\install.log'
$err = 'F:\AI\voxcpm\install.err.log'
if (Test-Path $log) { Remove-Item $log -Force }
if (Test-Path $err) { Remove-Item $err -Force }
$args = @('pip', 'install', 'voxcpm',
    '--python', 'F:\AI\voxcpm\.venv\Scripts\python.exe',
    '--index-url', 'https://pypi.tuna.tsinghua.edu.cn/simple')
$p = Start-Process -FilePath $uv -ArgumentList $args -RedirectStandardOutput $log -RedirectStandardError $err -PassThru -WindowStyle Hidden
Write-Output ('INSTALL_PID=' + $p.Id)
