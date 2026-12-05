# Fixed local gateway diagnostics. No network access without -Run.
param([string]$Target = 'compose', [switch]$Run, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
if ($args.Count -gt 0) {
    Write-Output '{"schema_version":1,"error":"invalid_arguments"}'
    exit 2
}
$python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $python) {
    Write-Output '{"schema_version":1,"error":"python_unavailable"}'
    exit 127
}
$probeArgs = @('-I', (Join-Path $PSScriptRoot 'diagnostics.py'), '--target', $Target)
if ($Run) { $probeArgs += '--run' }
if ($DryRun) { $probeArgs += '--dry-run' }
& $python.Source @probeArgs
exit $LASTEXITCODE
