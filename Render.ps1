[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string] $Project,
    [Parameter(Mandatory = $true)] [string] $Shot,
    [ValidateSet('NVIDIA', 'OPTIX', 'CUDA', 'CPU', 'HIP', 'ONEAPI')] [string] $Device = 'NVIDIA',
    [ValidateRange(1, 8192)] [int] $Samples = 64,
    [ValidateRange(1, 100)] [int] $Percent = 100,
    [int] $First = 0,
    [int] $Last = 0,
    [ValidateSet('PNG', 'OPEN_EXR')] [string] $Format = 'PNG',
    [string] $Revision = '1',
    [string] $Blender,
    [switch] $Inspect
)
$ErrorActionPreference = 'Stop'
if (-not $Blender) {
    $found = Get-Command blender.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { $Blender = $found.Source }
    else { $Blender = Join-Path $env:ProgramFiles 'Blender Foundation\Blender 4.3\blender.exe' }
}
if (-not (Test-Path -LiteralPath $Blender -PathType Leaf)) {
    throw 'Supply the path to blender.exe with -Blender.'
}
$manifest = (Resolve-Path -LiteralPath $Project).Path
$scriptPath = Join-Path $PSScriptRoot 'studio\render.py'
$renderArgs = @('--background', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
    '--python', $scriptPath, '--', '--project', $manifest, '--shot', $Shot,
    '--samples', $Samples, '--device', $Device.ToUpperInvariant(), '--percent', $Percent, '--format', $Format.ToUpperInvariant(),
    '--revision', $Revision)
if ($First -or $Last) {
    if ($First -lt 1 -or $Last -lt $First) { throw 'Set both -First and -Last to an ordered frame range.' }
    $renderArgs += @('--range', $First, $Last)
}
if ($Inspect) { $renderArgs += '--inspect' }
& $Blender @renderArgs
if ($LASTEXITCODE -ne 0) { throw "Blender returned exit code $LASTEXITCODE." }
