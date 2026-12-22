param([switch]$LiveCheck)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
$options = @('tabs')
& $python -u (Join-Path $PSScriptRoot 'musicx_launcher.py') @options
exit $LASTEXITCODE
