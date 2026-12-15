function Convert-SetupVersion([string]$Text) {
    if ($Text -match '^[vV]?([0-9]{1,8}\.[0-9]{1,8}(?:\.[0-9]{1,8})?)(?:[.+ -].*)?$') {
        $v = [version]$Matches[1]
        return [version]::new($v.Major,$v.Minor,[Math]::Max(0,$v.Build))
    }
    return $null
}
function Get-SetupStatus([bool]$Found,[string]$Observed,[string]$Minimum) {
    if (!$Found) { return 'NotOnPath' }
    $v = Convert-SetupVersion $Observed
    if ($null -eq $v) { return 'Unverified' }
    if ($Minimum) {
        $floor = Convert-SetupVersion $Minimum
        if ($null -eq $floor) { throw 'Invalid version floor' }
        if ($v -lt $floor) { return 'BelowMinimum' }
    }
    return 'Present'
}
function Test-SetupPath([string]$Path) {
    return $Path -match '^[A-Za-z]:\\[^:*?"<>|]*$'
}
function Get-SetupFolder([string]$Path,[scriptblock]$Probe = {
    param($p)
    if ([System.IO.DriveInfo]::new($p.Substring(0,3)).DriveType -eq 'Network') { return 'NonlocalPath' }
    try {
        $item = Get-Item -LiteralPath $p -ErrorAction Stop
        if ($item.PSIsContainer) { return 'Exists' }
        return 'NotAFolder'
    } catch [System.Management.Automation.ItemNotFoundException] { return 'Missing' }
      catch [System.Management.Automation.DriveNotFoundException] { return 'Missing' }
}) {
    if (!$Path) { return 'NotSpecified' }
    if (!(Test-SetupPath $Path)) { return 'NonlocalPath' }
    try { return (& $Probe $Path) } catch { return 'Unverified' }
}
function Get-SetupObservation([string]$Id) {
    $c = Get-Command -Name $Id -CommandType Application,ExternalScript -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$c) { return @{found=$false;version=$null;evidence='PATH lookup'} }
    $p = $c.Path
    if (!(Test-SetupPath $p) -or $p -match '\\Microsoft\\WindowsApps\\') {
        return @{found=$true;version=$null;evidence='app alias or nonlocal path; not run'}
    }
    try {
        $pkg = @{codex='@openai\codex';claude='@anthropic-ai\claude-code'}[$Id]
        if ($pkg) {
            $path = Join-Path (Split-Path -Parent $p) ('node_modules\' + $pkg + '\package.json')
            $item=Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
            if ($item -and !$item.PSIsContainer -and $item.Length -le 131072) {
                $meta = Get-Content -Raw -LiteralPath $path -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
                if ($meta.name -ceq $pkg.Replace('\','/') -and (Convert-SetupVersion $meta.version)) {
                    return @{found=$true;version=[string]$meta.version;evidence='adjacent npm package metadata'}
                }
            }
        }
    } catch {}
    try {
        if ($p -like '*.exe') {
            $v = (Get-Item -LiteralPath $p -ErrorAction Stop).VersionInfo.ProductVersion
            if (Convert-SetupVersion $v) { return @{found=$true;version=$v;evidence='executable file metadata'} }
        }
    } catch {}
    return @{found=$true;version=$null;evidence='command present; version unknown'}
}
