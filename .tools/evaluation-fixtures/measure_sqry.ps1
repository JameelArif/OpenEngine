$sqry = Join-Path (Get-Location) '.tools\sqry-v33.0.1\unpacked\sqry.exe'
$logRoot = Join-Path (Get-Location) '.tools\evaluation-fixtures\logs'
New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
function Invoke-Index([string]$name, [string]$repo) {
  $out = Join-Path $logRoot "$name-sqry.out.txt"
  $err = Join-Path $logRoot "$name-sqry.err.txt"
  $args = @('index','--add-to-gitignore','--threads','4',$repo)
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $p = Start-Process -FilePath $sqry -ArgumentList $args -RedirectStandardOutput $out -RedirectStandardError $err -PassThru -WindowStyle Hidden
  [long]$peak = 0
  while (-not $p.HasExited) {
    $p.Refresh()
    if (-not $p.HasExited -and $p.WorkingSet64 -gt $peak) { $peak = $p.WorkingSet64 }
    Start-Sleep -Milliseconds 100
  }
  $sw.Stop(); $p.WaitForExit()
  $summary = Select-String -Path $out -Pattern '^  Graph:|^  Corpus:|^  Time taken:|^  Top languages:'
  [pscustomobject]@{fixture=$name; exit=$p.ExitCode; seconds=[math]::Round($sw.Elapsed.TotalSeconds,2); sampled_peak_mib=[math]::Round($peak/1MB,1); summary=($summary.Line -join ' | '); warnings=(Get-Content $err -Raw).Trim()}
}
Invoke-Index 'ripgrep' (Join-Path (Get-Location) '.tools\evaluation-fixtures\ripgrep')
Invoke-Index 'fastapi' (Join-Path (Get-Location) '.tools\evaluation-fixtures\fastapi')
Invoke-Index 'nextjs-sparse' (Join-Path (Get-Location) '.tools\evaluation-fixtures\nextjs')
