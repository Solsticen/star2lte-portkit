$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$KeyDir = Join-Path $Root 'private\ota'
$Pk8 = Join-Path $KeyDir 'portkit_ota.pk8'
$Pem = Join-Path $KeyDir 'portkit_ota.x509.pem'

if ((Test-Path -LiteralPath $Pk8) -or (Test-Path -LiteralPath $Pem)) {
    throw "Signing key already exists in $KeyDir"
}

New-Item -ItemType Directory -Force -Path $KeyDir | Out-Null
$Rsa = [System.Security.Cryptography.RSA]::Create(4096)
$Dn = [System.Security.Cryptography.X509Certificates.X500DistinguishedName]::new('CN=S9Plus S25FE S26 Port Kit, O=Local ROM Build')
$Req = [System.Security.Cryptography.X509Certificates.CertificateRequest]::new(
    $Dn,
    $Rsa,
    [System.Security.Cryptography.HashAlgorithmName]::SHA256,
    [System.Security.Cryptography.RSASignaturePadding]::Pkcs1
)
$Req.CertificateExtensions.Add(
    [System.Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]::new($false, $false, 0, $true)
)
$Cert = $Req.CreateSelfSigned([datetimeoffset]::UtcNow.AddDays(-1), [datetimeoffset]::UtcNow.AddYears(30))
[IO.File]::WriteAllBytes($Pk8, $Rsa.ExportPkcs8PrivateKey())
$Der = $Cert.Export([System.Security.Cryptography.X509Certificates.X509ContentType]::Cert)
$Base64 = [Convert]::ToBase64String($Der, [Base64FormattingOptions]::InsertLineBreaks)
[IO.File]::WriteAllText($Pem, "-----BEGIN CERTIFICATE-----`n$Base64`n-----END CERTIFICATE-----`n", [Text.UTF8Encoding]::new($false))
$Rsa.Dispose()
$Cert.Dispose()

$PublicHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Pem).Hash.ToLowerInvariant()
Set-Content -LiteralPath (Join-Path $KeyDir 'portkit_ota.x509.pem.sha256') -Value "$PublicHash  portkit_ota.x509.pem" -Encoding ascii
Write-Output "Created unique OTA signing key in $KeyDir"
Write-Output "Public certificate SHA-256: $PublicHash"
