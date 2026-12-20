[CmdletBinding()]
param(
    [string]$OutputDirectory
)

$ErrorActionPreference = 'Stop'

if (-not $OutputDirectory) {
    $runName = 'run-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
    $OutputDirectory = Join-Path $PSScriptRoot $runName
}
$outputPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $outputPath) {
    throw "Output already exists: $outputPath. Choose a new directory."
}

$uvPath = (Get-Command uv -CommandType Application).Source
$null = Get-Command node -CommandType Application
$npmPath = (Get-Command npm.cmd -CommandType Application).Source
$packageDirectory = Join-Path $env:TEMP 'hust-dfir-f5stegojs-012'

& $npmPath install --prefix $packageDirectory --prefer-offline --ignore-scripts --no-audit --no-fund --save-exact f5stegojs@0.1.2
if ($LASTEXITCODE -ne 0) {
    throw "Installing f5stegojs 0.1.2 failed with exit code $LASTEXITCODE."
}

$f5Cli = Join-Path $packageDirectory 'node_modules/f5stegojs/bin/f5stego'
$benchmark = Join-Path $PSScriptRoot 'benchmark.py'
& $uvPath run --python 3.12 $benchmark $outputPath --f5-cli $f5Cli
if ($LASTEXITCODE -ne 0) {
    throw "The experiment failed with exit code $LASTEXITCODE."
}
