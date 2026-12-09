$ErrorActionPreference='SilentlyContinue'
$fs='C:\Users\15641\Apps\fastsh\fastsh.exe'
function Med($a){ $s=@($a|Sort-Object); return $s[[int][math]::Floor($s.Count/2)] }
function TimeIt($label,$sb,$n=3){
  $ts=@()
  for($i=0;$i -lt $n;$i++){ $sw=[Diagnostics.Stopwatch]::StartNew(); & $sb | Out-Null; $sw.Stop(); $ts+=[math]::Round($sw.Elapsed.TotalMilliseconds,1) }
  Write-Output ("{0}: runs=[{1}] median={2}ms" -f $label,($ts -join ','),(Med $ts))
}
# warmup
& $fs run 'echo ok' | Out-Null
powershell -NoProfile -Command 'echo ok' | Out-Null

TimeIt 'A1 PS spawn x12 echo (agent style)' { 1..12 | ForEach-Object { powershell -NoProfile -Command 'echo ok' } }
TimeIt 'A2 fastsh batch x12 echo' { & $fs batch 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' 'echo ok' }
TimeIt 'A3 one PS process, 12 checks inside' { powershell -NoProfile -Command '1..12 | ForEach-Object { echo ok }' }

$dir='C:\Users\15641\Apps'
TimeIt 'B1 PS recursive file count Apps' { (Get-ChildItem $dir -Recurse -File).Count }
TimeIt 'B2 fastsh fd count Apps' { & $fs run "fd -t f . C:/Users/15641/Apps | wc -l" }
TimeIt 'B3 PS Select-String search Apps ps1/txt/md' { Get-ChildItem $dir -Recurse -Include *.ps1,*.txt,*.md | Select-String -Pattern 'fastsh|FlClash|Cuba' }
TimeIt 'B4 fastsh rg search Apps' { & $fs run "rg -l 'fastsh|FlClash|Cuba' C:/Users/15641/Apps" }

TimeIt 'C1 PS spawn x6 mixed checks' {
  powershell -NoProfile -Command 'Get-Date'
  powershell -NoProfile -Command '(Get-ChildItem C:\Users\15641\Apps).Count'
  powershell -NoProfile -Command 'Get-Process | Measure-Object'
  powershell -NoProfile -Command 'Get-PSDrive C'
  powershell -NoProfile -Command 'Test-Path C:\Users\15641\Apps\fastsh\fastsh.exe'
  powershell -NoProfile -Command 'echo done'
}
TimeIt 'C2 fastsh batch x6 mixed checks' { & $fs batch 'date' 'ls C:/Users/15641/Apps | wc -l' 'echo ok' 'df -h C:' 'stat C:/Users/15641/Apps/fastsh/fastsh.exe' 'echo done' }
Write-Output '--- sample fastsh batch output ---'
& $fs batch 'echo ok' 'pwd' 'ls C:/Users/15641/Apps | wc -l'
Write-Output '--- rg correctness sample ---'
& $fs run "rg -l 'fastsh' C:/Users/15641/Apps" | Select-Object -First 5
