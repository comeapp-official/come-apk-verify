param(
    [Parameter(Mandatory = $true)]
    [string]$ApkPath
)

$ExpectedVersion = "1.14"
$ExpectedBytes = 3341020
$ExpectedSha256 = "ab4200ba081f53a1f2db32cf59dc6bc5045626a1b25264283dc8023b4122178c"

if (-not (Test-Path -LiteralPath $ApkPath -PathType Leaf)) {
    Write-Error "File not found: $ApkPath"
    exit 2
}

$FileInfo = Get-Item -LiteralPath $ApkPath
$ActualBytes = $FileInfo.Length
$ActualSha256 = (Get-FileHash -LiteralPath $ApkPath -Algorithm SHA256).Hash.ToLowerInvariant()

if ($ActualBytes -eq $ExpectedBytes -and $ActualSha256 -eq $ExpectedSha256) {
    Write-Output "VERIFIED: matches official Come.apk v$ExpectedVersion (https://come.app/app/)"
    Write-Output "  Size:    $ActualBytes bytes"
    Write-Output "  SHA-256: $ActualSha256"
    exit 0
}

Write-Error @"
FAILED: file does NOT match official Come.apk v$ExpectedVersion
  Expected size:    $ExpectedBytes bytes (got $ActualBytes)
  Expected SHA-256: $ExpectedSha256
  Actual SHA-256:   $ActualSha256
  Official reference: https://come.app/app/
"@
exit 1
