param([ValidateSet('setup','preflight','start','stop','recover','test')][string]$Action = 'preflight', [switch]$DryRun)
$arguments = @((Join-Path $PSScriptRoot 'lab.py'), $Action)
if ($DryRun) { $arguments += '--dry-run' }
python @arguments
exit $LASTEXITCODE
