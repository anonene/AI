$cmd = Get-Content 'C:\Users\15641\Downloads\acad_cmd.txt' -Raw -Encoding UTF8
$out = @()
$done = $false
for ($i = 1; $i -le 25 -and -not $done; $i++) {
  try {
    $acad = [System.Runtime.InteropServices.Marshal]::GetActiveObject("AutoCAD.Application.24.3")
    $doc = $acad.ActiveDocument
    $doc.SendCommand($cmd.Trim() + "`n")
    $out += "SENT_OK try=$i cmd=" + $cmd.Trim()
    $done = $true
  } catch {
    if ($i -eq 25) { $out += "FAIL after 25 tries: " + $_.Exception.Message }
    Start-Sleep -Milliseconds 1500
  }
}
$out | Out-File 'C:\Users\15641\Downloads\com_result.txt' -Encoding UTF8
