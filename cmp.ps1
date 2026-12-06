$files=@("E:\scarthm-project\3d\have yx\latest\scarthm.sb3","C:\Users\Administrator\桌面\scarthm\scarthm.sb3")
Add-Type -AssemblyName System.IO.Compression.FileSystem
foreach($f in $files){
  $z=[System.IO.Compression.ZipFile]::OpenRead($f)
  $e=$z.Entries | Where-Object {$_.Name -eq 'project.json'}
  $sr=New-Object System.IO.StreamReader($e.Open())
  $json=$sr.ReadToEnd(); $sr.Close(); $z.Dispose()
  $p=$json|ConvertFrom-Json
  $targets=@($p.targets|ForEach-Object{$_.name})
  $vars=@($p.targets[0].variables.PSObject.Properties|ForEach-Object{$_.Value[0]})
  $hasDiff=($vars -contains 'yx_diff_orig') -or ($vars -contains 'yx_diff_A')
  $chartEntry=$p.targets[0].variables.PSObject.Properties|Where-Object{$_.Value[0] -eq 'yx_chart-text'}|Select-Object -First 1
  $chart=[string]$chartEntry.Value[1]
  $s=$chart.Split(',')
  $sample=($s[699..704] -join '|')
  Write-Output "==== $f  $((Get-Item $f).Length)"
  Write-Output "targets: $($targets -join ', ')"
  Write-Output "hasDiff:$hasDiff  kana:$(($targets|Where-Object{$_ -in @([char]0x30A4,[char]0x30AC,[char]0x30AF)} ) -join ',')"
  Write-Output "700-705: $sample"
  Write-Output ""
}
