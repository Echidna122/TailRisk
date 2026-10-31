$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$tailriskCandidates = @(
    (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'),
    (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
    'python'
)
$tailriskPython = $null
foreach ($candidate in $tailriskCandidates) {
    if (($candidate -eq 'python') -or (Test-Path -LiteralPath $candidate)) {
        & $candidate -c 'import numpy, pandas, scipy' 2>$null
        if ($LASTEXITCODE -eq 0) { $tailriskPython = $candidate; break }
    }
}
if (-not $tailriskPython) {
    throw 'Install Python and the packages in requirements.txt. See README.md.'
}
Write-Host 'Open http://127.0.0.1:8765 in your browser. Press Ctrl+C to stop.'
& $tailriskPython server.py
