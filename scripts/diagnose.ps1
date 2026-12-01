# Read-only Phase 1 probe. No credentials, external destinations or host changes.
param([int]$Port = 8088)
$ErrorActionPreference = 'Stop'
if ($Port -lt 1 -or $Port -gt 65535) { throw 'Invalid local port' }
$started = [DateTime]::UtcNow.ToString('o')
try {
    $result = Invoke-RestMethod "http://127.0.0.1:$Port/health/ready" -TimeoutSec 12
    [pscustomobject]@{ checked_at=$started; vantage='host-loopback'; target='project-resolve'; readiness=$result } | ConvertTo-Json -Depth 6
} catch {
    [pscustomobject]@{ checked_at=$started; vantage='host-loopback'; target='project-resolve'; readiness='unavailable' } | ConvertTo-Json
    exit 1
}
