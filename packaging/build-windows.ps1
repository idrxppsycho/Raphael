# Turns Raphael-Windows.ps1 into a normal Windows program: Raphael.exe
#
#   powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1 -ModelUrl https://your-server
#
# Options:
#   -Source <file>    use this script instead of finding it next to this folder
#   -ModelUrl <url>   point the app at your online server before packing it
#   -Out <folder>     where to put Raphael.exe (default .\dist)
#   -Version <text>   version number to stamp on the program
#   -CertPath <file>  sign the exe with this .pfx certificate
#   -CertPass <text>  the password of the .pfx
#   -CertThumbprint <hex>  sign with a certificate already in Windows, no .pfx
#
# Without -CertPath the build still works, but Windows shows a warning.
# Needs internet once, to install the ps2exe module. -ModelUrl also needs
# Python 3, because tools/prepare-app.py does the edit.

param(
    [string]$Source = "",
    [string]$Out = ".\dist",
    [string]$Version = "1.0.0",
    [string]$ModelUrl = "",
    [string]$CertPath = "",
    [string]$CertPass = "",
    [string]$CertThumbprint = ""
)

$ErrorActionPreference = "Stop"

# Find the app. Both the old and the new file names work.
if (-not $Source) {
    foreach ($name in @(
        "Raphael-Windows.ps1", "canonraph-Windows.ps1",
        "Raphael-Windows-ready.ps1", "canonraph-Windows-ready.ps1")) {
        if (Test-Path $name) { $Source = $name; break }
    }
}
if (-not $Source -or -not (Test-Path $Source)) {
    throw "I cannot find the app script. Put Raphael-Windows.ps1 (or canonraph-Windows.ps1) in the folder above this script, or pass -Source <path>."
}

# Prepare the app before packing it. The screens always change; the address
# changes only when you give one.
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3 is needed to prepare the app. Install it from https://www.python.org/downloads/ , or run tools/prepare-app.py on another computer and pass -Source <the -ready file>."
}
# A build with no address would ship an app pointed at localhost, which answers
# nobody. Use the address this PC used before, then the known server.
if (-not $ModelUrl) {
    $saved = Get-ChildItem -Path (Split-Path $Source) -Filter "*-ready.ps1" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($saved) {
        $line = Select-String -Path $saved.FullName -Pattern "backend: '[a-z]*', model: '[^']*', url: '([^']*)'" | Select-Object -First 1
        if ($line -and $line.Matches[0].Groups[1].Value -match '^https?://') {
            $ModelUrl = $line.Matches[0].Groups[1].Value
        }
    }
    if (-not $ModelUrl) {
        $ModelUrl = if ($env:RAPHAEL_URL) { $env:RAPHAEL_URL } else { "https://raphael-host.onrender.com" }
    }
    Write-Host "No -ModelUrl given. Using $ModelUrl"
}
Write-Host "Preparing the app for $ModelUrl ..."
$prepared = python tools/prepare-app.py $Source --url $ModelUrl --version $Version --print-output
if ($LASTEXITCODE -ne 0) { throw "prepare-app.py failed. The app was not built." }
$Source = "$prepared".Trim()
if (-not (Test-Path $Source)) { throw "prepare-app.py did not produce a file. The app was not built." }

# Never ship a program that still looks for a model on the local machine.
if ((Get-Content -Raw $Source) -match "url: 'http://localhost") {
    Write-Warning ""
    Write-Warning "This app still points at a local server (localhost:11434)."
    Write-Warning "Users get no answer until they type an address in Settings. Build again with:"
    Write-Warning "  -ModelUrl https://your-server"
    Write-Warning ""
}

New-Item -ItemType Directory -Force -Path $Out | Out-Null

# ps2exe packs the script and PowerShell into one .exe.
if (-not (Get-Module -ListAvailable -Name ps2exe)) {
    Write-Host "Installing ps2exe (once)..."
    # These two lines stop PowerShell from asking questions in the middle.
    if (-not (Get-PackageProvider -Name NuGet -ErrorAction SilentlyContinue)) {
        Install-PackageProvider -Name NuGet -Scope CurrentUser -Force | Out-Null
    }
    if ((Get-PSRepository -Name PSGallery).InstallationPolicy -ne "Trusted") {
        Set-PSRepository -Name PSGallery -InstallationPolicy Trusted
    }
    Install-Module ps2exe -Scope CurrentUser -Force -AllowClobber
}
Import-Module ps2exe

$exe = Join-Path $Out "Raphael.exe"
$opts = @{
    inputFile   = (Resolve-Path $Source).Path
    outputFile  = $exe
    title       = "Raphael"
    product     = "Raphael"
    version     = $Version
    description = "Raphael - your AI assistant"
    # Keep the console. It shows setup progress and any error the user must see.
}

$icon = Join-Path (Split-Path $Source) "Raphael.ico"
if (Test-Path $icon) {
    $opts.iconFile = (Resolve-Path $icon).Path
} else {
    Write-Host "No Raphael.ico next to the script, so the app gets the default icon."
}

Invoke-ps2exe @opts

if (-not (Test-Path $exe)) { throw "The build did not produce $exe" }

# Sign the program, so Windows shows your name and not "unknown publisher".
$signed = $false
if ($CertPath -or $CertThumbprint) {
    $signtool = (Get-Command signtool.exe -ErrorAction SilentlyContinue).Source
    if (-not $signtool) {
        $kits = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
        if (Test-Path $kits) {
            foreach ($k in (Get-ChildItem $kits -Directory | Sort-Object Name -Descending)) {
                $p = Join-Path $k.FullName "x64\signtool.exe"
                if (Test-Path $p) { $signtool = $p; break }
            }
        }
    }
    if (-not $signtool) {
        throw "signtool.exe was not found. Install the Windows SDK, or sign the exe on the machine that has the certificate."
    }
    $signArgs = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", "http://timestamp.digicert.com")
    if ($CertThumbprint) {
        $signArgs += @("/sha1", $CertThumbprint)
    } else {
        if (-not (Test-Path $CertPath)) { throw "No certificate at $CertPath" }
        $signArgs += @("/f", $CertPath)
        if ($CertPass) { $signArgs += @("/p", $CertPass) }
    }
    $signArgs += $exe
    Write-Host "Signing $exe ..."
    & $signtool @signArgs
    if ($LASTEXITCODE -ne 0) { throw "Signing failed. Check the certificate, its password, or the thumbprint." }
    & $signtool verify /pa $exe
    if ($LASTEXITCODE -ne 0) { throw "The signature did not verify." }
    $signed = $true
}

$size = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host ""
Write-Host "Done: $exe ($size MB)"
if ($signed) {
    Write-Host "Signed. Windows shows your publisher name."
} else {
    Write-Host "Not signed. Windows warns about an unknown publisher: More info -> Run anyway."
    Write-Host "To sign it, add: -CertPath C:\path\cert.pfx -CertPass <password>"
    Write-Host "or: -CertThumbprint <thumbprint of a certificate installed in Windows>"
}
