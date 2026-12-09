$src = Join-Path $env:USERPROFILE 'Downloads\qianqing_fonts\fonts'
$fontDir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Fonts'
New-Item -ItemType Directory -Path $fontDir -Force | Out-Null
$reg = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts'
$map = @{
  'DreamHanSerifCN-W27.ttf' = 'Dream Han Serif CN W27 (TrueType)'
  'OPPOSans-M.ttf' = 'OPPOSans M (TrueType)'
  'OPPOSans-B.ttf' = 'OPPOSans B (TrueType)'
  'FZQKBYSJW--GB1-0.ttf' = 'FZQingKeBenYueSongS-R-GB (TrueType)'
  'HONORSansCN-Medium.ttf' = 'HONOR Sans CN Medium (TrueType)'
  'HONORSansCN-Heavy.ttf' = 'HONOR Sans CN Heavy (TrueType)'
  'HONORSansCN-Bold.ttf' = 'HONOR Sans CN Bold (TrueType)'
  'HONORSansCN-Regular.ttf' = 'HONOR Sans CN (TrueType)'
  'Slidefontliuyun-Regular.ttf' = 'Slidefontliuyun (TrueType)'
  'FZZJ-LJDFONT.ttf' = 'FZZJ-LJDFONT (TrueType)'
  'FZZCHJW--GB1-0.ttf' = 'FZZhengHeiS-B-GB (TrueType)'
  'Sarasa-Gothic-SC-Bold-Italic.ttf' = 'Sarasa Gothic SC Bold Italic (TrueType)'
}
$result = @()
foreach ($file in $map.Keys) {
  $target = Join-Path $fontDir $file
  Copy-Item (Join-Path $src $file) $target -Force
  New-ItemProperty -Path $reg -Name $map[$file] -Value $target -PropertyType String -Force | Out-Null
  $result += "INSTALLED $($map[$file])"
}
$result | Out-File (Join-Path $env:USERPROFILE 'Downloads\qianqing_fonts\result.txt') -Encoding utf8
Write-Output ($result -join "`n")
