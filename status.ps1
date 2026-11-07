$ErrorActionPreference = 'Stop'
$Python = 'C:\Users\white\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $Python)) {
    $Python = (Get-Command python -ErrorAction Stop).Source
}
& $Python (Join-Path $PSScriptRoot 'tools\portkit.py') status @args
exit $LASTEXITCODE

