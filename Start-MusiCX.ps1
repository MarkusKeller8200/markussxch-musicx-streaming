param([switch]$LiveCheck)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$options = @('start')
if ($LiveCheck) { $options += '--live-check' }
& $python -u (Join-Path $PSScriptRoot 'musicx_launcher.py') @options
exit $LASTEXITCODE
