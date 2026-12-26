param(
    [string]$Version = "2.1.0",
    [string]$Out = "dist",
    [string]$CertPath = "",
    [string]$CertPass = "",
    [string]$CertThumbprint = "",
    [switch]$NoInstaller
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root

$VStrip = $Version.TrimStart("v")
if (-not $VStrip) { $VStrip = "2.1.0" }

$Entry = Join-Path $Root "packaging\raphael_entry.py"
$UiDir = Join-Path $Root "raphael\ui"
if (-not (Test-Path $Entry)) { throw "Missing packaging\raphael_entry.py." }
if (-not (Test-Path $UiDir)) { throw "Missing raphael\ui." }

$OutPath = if ([System.IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path $Root $Out }
New-Item -ItemType Directory -Force -Path $OutPath | Out-Null

$PyExe = ""
$PyPrefix = @()
$pyLauncher = Get-Command py -ErrorAction SilentlyContinue
if ($pyLauncher) {
    & $pyLauncher.Source -3 -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $PyExe = $pyLauncher.Source
        $PyPrefix = @("-3")
    }
}
if (-not $PyExe) {
    $pyCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pyCmd) {
        & $pyCmd.Source -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $PyExe = $pyCmd.Source }
    }
}
if (-not $PyExe) {
    throw "Python 3 is needed to build Raphael. Install it from https://www.python.org/downloads/."
}

$Venv = Join-Path $Root ".build-venv-win"
$VenvPy = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    Write-Host "Making a private build folder (once)..."
    & $PyExe @PyPrefix -m venv $Venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create the build venv." }
}
Write-Host "Installing PyInstaller, pywebview and certifi..."
& $VenvPy -m pip install --quiet --upgrade pip pyinstaller pywebview certifi
if ($LASTEXITCODE -ne 0) { throw "Could not install PyInstaller and pywebview." }

$exe = Join-Path $OutPath "Raphael.exe"
$setup = Join-Path $OutPath "RaphaelSetup.exe"
$buildDir = Join-Path $Root "build"
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
Remove-Item -Force $exe -ErrorAction SilentlyContinue
Remove-Item -Force $setup -ErrorAction SilentlyContinue

$PyArgs = @(
    "-m", "PyInstaller",
    "--noconfirm", "--clean", "--onefile", "--windowed",
    "--name", "Raphael",
    "--distpath", $OutPath,
    "--workpath", $buildDir,
    "--specpath", $buildDir,
    "--paths", $Root,
    "--collect-submodules", "raphael",
    "--collect-all", "webview",
    "--collect-all", "pythonnet",
    "--hidden-import", "webview.platforms.winforms",
    "--hidden-import", "webview.platforms.edgechromium",
    "--collect-data", "certifi",
    "--add-data", "$UiDir;raphael\ui"
)
$modelsDir = Join-Path $Root "models"
if (Test-Path $modelsDir) {
    $PyArgs += @("--add-data", "$modelsDir;models")
}
$icon = Join-Path $Root "Raphael.ico"
if (Test-Path $icon) {
    $PyArgs += @("--icon", $icon)
} else {
    Write-Warning "Raphael.ico is missing; the app gets a default icon."
}
$PyArgs += $Entry

Write-Host "Building Raphael.exe ..."
& $VenvPy @PyArgs
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }
if (-not (Test-Path $exe)) { throw "The build did not produce $exe." }

$signed = $false
if ($CertPath -or $CertThumbprint) {
    $signtool = $null
    $found = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($found) { $signtool = $found.Source }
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
        throw "signtool.exe was not found. Install the Windows SDK, or sign on the computer that has the certificate."
    }
    $signArgs = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", "http://timestamp.digicert.com")
    if ($CertThumbprint) {
        $signArgs += @("/sha1", $CertThumbprint)
    } else {
        if (-not (Test-Path $CertPath)) { throw "No certificate at $CertPath." }
        $signArgs += @("/f", (Resolve-Path $CertPath).Path)
        if ($CertPass) { $signArgs += @("/p", $CertPass) }
    }
    $signArgs += $exe
    & $signtool @signArgs
    if ($LASTEXITCODE -ne 0) { throw "Signing failed." }
    & $signtool verify /pa $exe
    if ($LASTEXITCODE -ne 0) { throw "The signature did not verify." }
    $signed = $true
}

$size = [math]::Round((Get-Item $exe).Length / 1MB, 1)
Write-Host "Done: $exe ($size MB)"
if ($signed) {
    Write-Host "Signed: Windows shows your publisher name."
} else {
    Write-Host "Not signed: Windows shows an unknown publisher (More info -> Run anyway)."
}

if (-not $NoInstaller) {
    $iscc = $null
    $found = Get-Command iscc.exe -ErrorAction SilentlyContinue
    if ($found) { $iscc = $found.Source }
    if (-not $iscc) {
        foreach ($p in @(
            (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 7\ISCC.exe"),
            (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
            (Join-Path $env:ProgramFiles "Inno Setup 7\ISCC.exe"),
            (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"),
            (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 7\ISCC.exe"),
            (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe")
        )) {
            if ($p -and (Test-Path $p)) { $iscc = $p; break }
        }
    }
    if (-not $iscc) {
        Write-Warning "Inno Setup 6 was not found, so no setup file was made. Install it with: winget install JRSoftware.InnoSetup"
    } else {
        $iss = Join-Path $PSScriptRoot "windows-installer.iss"
        if (-not (Test-Path $iss)) { throw "Missing packaging\windows-installer.iss." }
        $work = Join-Path ([System.IO.Path]::GetTempPath()) ("raphael-iss-" + [guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Force -Path $work | Out-Null
        try {
            $text = Get-Content -Raw $iss
            $text = $text.Replace('#define AppVersion "2.1.0"', "#define AppVersion `"$VStrip`"")
            $text = $text.Replace('#define SourcePath "dist\Raphael.exe"', "#define SourcePath `"$exe`"")
            $text = $text.Replace("OutputDir=.", "OutputDir=$OutPath")
            if (Test-Path $icon) {
                $text = $text.Replace('#define SourceIcon "Raphael.ico"', "#define SourceIcon `"$icon`"")
            } else {
                $text = $text -replace '(?m)^SetupIconFile=.*\r?\n', ''
            }
            $filled = Join-Path $work "installer.iss"
            Set-Content -Path $filled -Value $text -Encoding UTF8
            & $iscc "/Q" $filled
            if ($LASTEXITCODE -ne 0) {
                throw "Inno Setup could not make RaphaelSetup.exe. Read the Inno Setup lines above."
            }
            if (-not (Test-Path $setup)) {
                throw "Inno Setup ran but made no RaphaelSetup.exe."
            }
            if ($CertPath -or $CertThumbprint) {
                $setupArgs = @("sign", "/fd", "SHA256", "/td", "SHA256", "/tr", "http://timestamp.digicert.com")
                if ($CertThumbprint) {
                    $setupArgs += @("/sha1", $CertThumbprint)
                } else {
                    $setupArgs += @("/f", (Resolve-Path $CertPath).Path)
                    if ($CertPass) { $setupArgs += @("/p", $CertPass) }
                }
                $setupArgs += $setup
                & $signtool @setupArgs
                if ($LASTEXITCODE -ne 0) { throw "Signing the setup file failed." }
            }
            $ssize = [math]::Round((Get-Item $setup).Length / 1MB, 1)
            Write-Host "Done: $setup ($ssize MB)"
        } finally {
            Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
        }
    }
}

exit 0
