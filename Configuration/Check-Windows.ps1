#Requires -Version 7.0
[CmdletBinding()]
param([ValidateSet('Lab','Personal')][string]$Profile='Lab',
      [string]$WorkspaceRoot,[string]$ProjectRoot,
      [ValidateSet('Text','Json')][string]$Format='Text')
$ErrorActionPreference='Stop'
if (!$IsWindows) { throw 'Use the entry point for your OS.' }
. (Join-Path $PSScriptRoot 'Windows-Checks.ps1')
$m = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'tools.json') | ConvertFrom-Json
$ids = @($m.tools | ForEach-Object { $_.id })
$expected = @('git','node','python','codex','claude','winget')
if ($m.schema -ne 2 -or $ids.Count -ne $expected.Count -or @(Compare-Object $ids $expected -CaseSensitive).Count) { throw 'Unexpected manifest' }
$tools = @(foreach ($tool in $m.tools) {
    if ($tool.windows -cne $tool.id) { throw 'Unexpected Windows tool mapping' }
    $o = Get-SetupObservation $tool.windows
    [pscustomobject]@{tool=$tool.id;command=$tool.windows;status=(Get-SetupStatus $o.found $o.version $tool.minimum);
        version=$o.version;minimum=$tool.minimum;evidence=$o.evidence}
})
$r = [pscustomobject]@{schema=2;platform='windows';profile=$Profile;mode='check-only';
    workspace=(Get-SetupFolder $WorkspaceRoot);project=(Get-SetupFolder $ProjectRoot);tools=$tools;
    manualChecks=@('desktop app and sign-in','plugin source, scope and permissions','project interpreter and lockfile','lab policy')}
if ($Format -eq 'Json') { $r | ConvertTo-Json -Depth 4; return }
Write-Output "$Profile profile (windows, check-only). Workspace: $($r.workspace); project: $($r.project)"
$tools | Format-Table tool,command,status,version,evidence -AutoSize
Write-Output ('Not verified: ' + ($r.manualChecks -join '; '))
