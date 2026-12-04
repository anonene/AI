$ErrorActionPreference = 'Continue'
$log = New-Object System.Collections.ArrayList
function Log($s) { [void]$log.Add($s) }

Log '--- scheduled tasks matching douyin ---'
$tasks = Get-ScheduledTask | Where-Object {
    $_.TaskName -match 'douyin' -or $_.TaskPath -match 'douyin|ByteDance' -or
    (($_.Actions | ForEach-Object { $_.Execute }) -match 'douyin')
}
foreach ($t in $tasks) { Log ($t.TaskPath + $t.TaskName + ' state=' + $t.State) }

Log '--- services matching douyin ---'
$svcs = Get-Service | Where-Object { $_.Name -match 'douyin' -or $_.DisplayName -match 'douyin' }
foreach ($s in $svcs) { Log ($s.Name + ' | ' + $s.DisplayName + ' | status=' + $s.Status) }

Log '--- run keys matching douyin ---'
$runPaths = @(
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
    'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run'
)
$runHits = @()
foreach ($rp in $runPaths) {
    if (Test-Path $rp) {
        $props = Get-ItemProperty -Path $rp
        foreach ($p in $props.PSObject.Properties) {
            if ($p.Value -is [string] -and $p.Value -match 'douyin') {
                Log ($rp + ' :: ' + $p.Name + ' => ' + $p.Value)
                $runHits += [pscustomobject]@{ Path = $rp; Name = $p.Name }
            }
        }
    }
}

Log '--- killing processes (guard first) ---'
Stop-Process -Name douyin_guard -Force -ErrorAction SilentlyContinue
Stop-Process -Name douyin -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Log ('after kill: douyin=' + @(Get-Process -Name douyin -ErrorAction SilentlyContinue).Count + ' guard=' + @(Get-Process -Name douyin_guard -ErrorAction SilentlyContinue).Count)

Log '--- disabling autostart ---'
foreach ($t in $tasks) {
    try { Disable-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop | Out-Null; Log ('task disabled: ' + $t.TaskPath + $t.TaskName) }
    catch { Log ('task disable FAIL: ' + $t.TaskName + ' :: ' + $_.Exception.Message) }
}
foreach ($s in $svcs) {
    try { Stop-Service -Name $s.Name -Force -ErrorAction SilentlyContinue; Set-Service -Name $s.Name -StartupType Disabled -ErrorAction Stop; Log ('service disabled: ' + $s.Name) }
    catch { Log ('service disable FAIL: ' + $s.Name + ' :: ' + $_.Exception.Message) }
}
$ts = [BitConverter]::GetBytes([DateTime]::Now.ToFileTime())
$disabledVal = [byte[]](0x03, 0x00, 0x00, 0x00) + $ts
foreach ($h in $runHits) {
    $ap = $h.Path -replace 'CurrentVersion\\Run$', 'CurrentVersion\Explorer\StartupApproved\Run'
    try {
        if (-not (Test-Path $ap)) { New-Item -Path $ap -Force | Out-Null }
        Set-ItemProperty -Path $ap -Name $h.Name -Value $disabledVal -Type Binary -Force -ErrorAction Stop
        Log ('run entry disabled via StartupApproved: ' + $h.Name)
    } catch { Log ('run entry disable FAIL: ' + $h.Name + ' :: ' + $_.Exception.Message) }
}

Log '--- wait 12s, check respawn ---'
Start-Sleep -Seconds 12
Log ('final: douyin=' + @(Get-Process -Name douyin -ErrorAction SilentlyContinue).Count + ' guard=' + @(Get-Process -Name douyin_guard -ErrorAction SilentlyContinue).Count)
$os = Get-CimInstance Win32_OperatingSystem
Log ('RAM free: ' + [Math]::Round($os.FreePhysicalMemory / 1MB, 2) + ' GB / ' + [Math]::Round($os.TotalVisibleMemorySize / 1MB, 2) + ' GB')

[IO.File]::WriteAllLines('C:\Users\15641\Downloads\douyin_disable_log.txt', $log, (New-Object System.Text.UTF8Encoding($true)))
Write-Output 'SCRIPT_DONE'
