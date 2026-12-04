param([switch]$HklmOnly)
$ErrorActionPreference = 'Continue'
$log = New-Object System.Collections.ArrayList
function Log($s) { [void]$log.Add($s) }

$ts = [BitConverter]::GetBytes([DateTime]::Now.ToFileTime())
$disabledVal = [byte[]](0x03, 0x00, 0x00, 0x00) + $ts

function Disable-Entry($approvedPath, $name) {
    try {
        if (-not (Test-Path $approvedPath)) { New-Item -Path $approvedPath -Force | Out-Null }
        Set-ItemProperty -Path $approvedPath -Name $name -Value $disabledVal -Type Binary -Force -ErrorAction Stop
        Log ("OK   " + $approvedPath + " :: " + $name)
    } catch {
        Log ("FAIL " + $approvedPath + " :: " + $name + " :: " + $_.Exception.Message)
    }
}

# ---- backup first ----
$bk = 'C:\Users\15641\Downloads\startup_backup'
if (-not (Test-Path $bk)) { New-Item -ItemType Directory -Path $bk -Force | Out-Null }
$exports = @(
    @('HKCU\Software\Microsoft\Windows\CurrentVersion\Run', 'hkcu_run.reg'),
    @('HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved', 'hkcu_approved.reg'),
    @('HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run', 'hklm_run.reg'),
    @('HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved', 'hklm_approved.reg')
)
foreach ($e in $exports) {
    Start-Process reg.exe -ArgumentList @('export', $e[0], (Join-Path $bk $e[1]), '/y') -Wait -NoNewWindow
}
Log 'backup done'

$approvedRunHKCU = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
$approvedRunHKLM = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
$approvedFolderHKCU = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder'
$approvedFolderHKLM = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder'

if (-not $HklmOnly) {
    $hkcuNames = @(
        'BaiduYunDetect',
        'iCloudServices',
        'OneDrive',
        'YandexBrowserAutoLaunch_95B3BE8625C56CC06891D375A71972E8',
        'MicrosoftEdgeAutoLaunch_FEAACD18AE62C670201990D89DD1077C',
        'sesvc',
        'QuarkUpdaterTaskUser1.0.0.21',
        'EADM',
        'doubao',
        'AltServer',
        'Mathworks Service Host'
    )
    # Soda Music entry: find by command containing SodaMusic (name is Chinese)
    $runKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
    $props = Get-ItemProperty -Path $runKey
    foreach ($p in $props.PSObject.Properties) {
        if ($p.Value -is [string] -and $p.Value -match 'SodaMusic') { $hkcuNames += $p.Name; Log ('found soda entry name: ' + $p.Name) }
    }
    foreach ($n in $hkcuNames) { Disable-Entry $approvedRunHKCU $n }
}

# HKLM Run entries (needs elevation; failures are logged)
$hklmNames = @('Virtual Pet', 'Logi Download Assistant', 'Autodesk Access', 'Autodesk Access Service')
foreach ($n in $hklmNames) { Disable-Entry $approvedRunHKLM $n }

# ---- Startup folders ----
$shell = New-Object -ComObject WScript.Shell
$folders = @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('CommonStartup'))
foreach ($f in $folders) {
    Log ('folder: ' + $f)
    Get-ChildItem -Path $f -Filter *.lnk | ForEach-Object {
        $lnk = $_
        $target = ''
        try { $target = $shell.CreateShortcut($lnk.FullName).TargetPath } catch {}
        Log ('  item: ' + $lnk.Name + ' => ' + $target)
        $hit = $false
        if ($lnk.Name -match 'OneNote') { $hit = $true }
        if ($target -match 'SLDBGD') { $hit = $true }
        if ($target -match 'Installer' -and $lnk.Name -match 'SOLIDWORKS') { $hit = $true }
        if ($hit) {
            Disable-Entry $approvedFolderHKCU $lnk.Name
            Disable-Entry $approvedFolderHKLM $lnk.Name
        }
    }
}

$logPath = 'C:\Users\15641\Downloads\startup_disable_log.txt'
[IO.File]::WriteAllLines($logPath, $log, (New-Object System.Text.UTF8Encoding($true)))
Write-Output 'SCRIPT_DONE'
