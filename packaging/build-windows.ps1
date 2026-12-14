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
#   -NoInstaller     make only Raphael.exe, without the setup program
#   -Iscc <file>     path to iscc.exe (Inno Setup), if it is not found alone
#
# The setup program needs Inno Setup 6: winget install JRSoftware.InnoSetup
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
    [string]$CertThumbprint = "",
    [string]$Iscc = "",
    [switch]$NoInstaller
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

# Keep one absolute folder. Split-Path of a bare file name gives an empty
# string, and Join-Path then fails when it wants the folder.
$SourceDir = Split-Path -Parent $Source
if (-not $SourceDir) { $SourceDir = "." }
$SourceDir = (Resolve-Path $SourceDir).Path

# Prepare the app before packing it. The screens always change; the address
# changes only when you give one.
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3 is needed to prepare the app. Install it from https://www.python.org/downloads/ , or run tools/prepare-app.py on another computer and pass -Source <the -ready file>."
}
# A build with no address would ship an app pointed at localhost, which answers
# nobody. Use the address this PC used before, then the known server.
if (-not $ModelUrl) {
    $saved = Get-ChildItem -Path $SourceDir -Filter "*-ready.ps1" -ErrorAction SilentlyContinue | Select-Object -First 1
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
$SourcePath = (Resolve-Path $Source).Path
Write-Host "Prepared: $SourcePath"

# Never ship a program that still looks for a model on the local machine.
if ((Get-Content -Raw $SourcePath) -match "(?m)^[ \t]*backend: '[a-z]+', model: '[^']*', url: 'http://localhost") {
    Write-Warning ""
    Write-Warning "This app still points at a local server (localhost:11434): $SourcePath"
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
    inputFile   = $SourcePath
    outputFile  = $exe
    title       = "Raphael"
    product     = "Raphael"
    version     = $Version
    description = "Raphael - your AI assistant"
    # Keep the console. It shows setup progress and any error the user must see.
}

$icon = Join-Path $SourceDir "Raphael.ico"
if (Test-Path $icon) {
    $opts.iconFile = (Resolve-Path $icon).Path
} else {
    Write-Host "No Raphael.ico next to the script, so the app gets the default icon."
}

Invoke-ps2exe @opts

if (-not (Test-Path $exe)) { throw "The build did not produce $exe" }
# Inno Setup compiles from a temp folder, so a relative path would point there.
$exePath = (Resolve-Path $exe).Path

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

# One setup file for a friend: Start Menu entry, desktop icon, and Uninstall in
# Apps and features. It needs Inno Setup 6, a free program for building installers.
if (-not $NoInstaller) {
    if (-not $Iscc) {
        $found = Get-Command iscc.exe -ErrorAction SilentlyContinue
        if ($found) { $Iscc = $found.Source }
    }
    if (-not $Iscc) {
        foreach ($p in @(
            (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
            (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"),
            (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"))) {
            if ($p -and (Test-Path $p)) { $Iscc = $p; break }
        }
    }
    if (-not $Iscc) {
        Write-Warning "Inno Setup 6 was not found, so no setup file was made."
        Write-Warning "Install it once, then build again:"
        Write-Warning "  winget install JRSoftware.InnoSetup"
    } else {
        Write-Host "Making the setup file ..."
        $work = Join-Path ([System.IO.Path]::GetTempPath()) ("raphael-iss-" + [guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Force -Path $work | Out-Null
        try {
            $script = Join-Path $PSScriptRoot "windows-installer.iss"
            if (-not (Test-Path $script)) { throw "windows-installer.iss is missing from packaging\" }
            $text = Get-Content -Raw $script
            $text = $text.Replace('#define AppVersion "1.0.0"', "#define AppVersion `"$Version`"")
            $text = $text.Replace('#define SourcePath "Raphael.exe"', "#define SourcePath `"$exePath`"")
            $outDir = (Resolve-Path $Out).Path
            $text = $text.Replace("OutputDir=.", "OutputDir=$outDir")
            $icon = Join-Path $SourceDir "Raphael.ico"
            if (Test-Path $icon) {
                $text = $text.Replace('#define SourceIcon "Raphael.ico"', "#define SourceIcon `"$icon`"")
            } else {
                # No picture: drop the line, so Inno does not look for a missing file.
                $text = $text -replace '(?m)^SetupIconFile=.*\r?\n', ''
            }
            $filled = Join-Path $work "installer.iss"
            Set-Content -Path $filled -Value $text -Encoding UTF8
            & $Iscc "/Q" $filled
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "The setup file was not made. Read the Inno Setup lines above."
            } else {
                $setup = Join-Path $Out "RaphaelSetup.exe"
                if (Test-Path $setup) {
                    # Sign the setup file too, so Windows trusts the program that installs.
                    if ($CertPath -or $CertThumbprint) {
                        $signArgs = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", "http://timestamp.digicert.com")
                        if ($CertThumbprint) { $signArgs += @("/sha1", $CertThumbprint) }
                        else { $signArgs += @("/f", $CertPath); if ($CertPass) { $signArgs += @("/p", $CertPass) } }
                        $signArgs += $setup
                        & $signtool @signArgs
                    }
                    $s = [math]::Round((Get-Item $setup).Length / 1MB, 1)
                    Write-Host "Done: $setup ($s MB)"
                    Write-Host "Send this one file. It installs Raphael, adds the Start Menu entry, and can be removed in Apps and features."
                } else {
                    Write-Warning "Inno Setup ran but made no RaphaelSetup.exe."
                }
            }
        } finally {
            Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
        }
    }
}

# A missing setup file is a warning, not a failed build: the .exe is still made.
exit 0
