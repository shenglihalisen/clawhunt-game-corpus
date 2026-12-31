$ws = 'D:\dsh-home\deepseek-harness\default-workspace'
$v2 = "$ws\game-corpus-v2"
$py$py = (Get-Command python.exe -ErrorAction SilentlyContinue).Source; if (-not $py) { $py = 'python' }
if (-not (Test-Path $py)) { $py = (Get-ChildItem 'D:\app\WorkBuddy\versions\5.14.2' -Recurse -Filter python.exe | Select-Object -First 1).FullName }
$env:PYTHONIOENCODING = 'utf-8'
foreach ($g in 'inkmoth','hivexpress') {
  "=== build $g ==="
  & $py -X utf8 "$v2\tools\produce_game.py" --dir "$v2\games\$g" --stage build 2>&1 | Select-Object -Last 4
  if (Test-Path "$v2\games\$g\index.html") {
    "=== smoke $g ==="
    node "$v2\tools\qa_smoke.mjs" --dir "$v2\games\$g" 2>&1
    $errs = Get-Content "$v2\games\$g\smoke_errors.txt" -Raw -ErrorAction SilentlyContinue
    if ($errs -and $errs.Trim()) {
      "=== fix $g ==="
      & $py -X utf8 "$v2\tools\produce_game.py" --dir "$v2\games\$g" --stage fix 2>&1 | Select-Object -Last 3
      node "$v2\tools\qa_smoke.mjs" --dir "$v2\games\$g" 2>&1
    }
  }
}
"DONE pipeline"
