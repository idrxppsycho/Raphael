; Inno Setup script for Raphael. build-windows.ps1 fills in the placeholders
; and runs the compiler (iscc). You can also open this file in Inno Setup's
; own window and press Build; the placeholders then need real values.
;
; What a friend gets: one setup file. It installs Raphael, adds a Start Menu
; entry and a desktop icon, and adds Raphael to Apps and features, so
; Uninstall works like any other program.

#define AppName "Raphael"
#define AppVersion "1.0.0"
#define AppPublisher "idrxppsycho"
#define AppUrl "https://github.com/idrxppsycho/Raphael"
#define SourceExe "Raphael.exe"
; The build fills this one with the full path of the built program.
#define SourcePath "Raphael.exe"
#define SourceIcon "Raphael.ico"

[Setup]
AppId={{8F2C1D4A-6A1B-4C3E-9D2A-7B5E4C8F1A03}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}
AppUpdatesURL={#AppUrl}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
; A normal program folder, so the app can read and write its own files.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DisableProgramGroupPage=yes
; Close Raphael's window before a file is replaced, so an update can run.
CloseApplications=yes
RestartApplications=no
OutputDir=.
OutputBaseFilename=RaphaelSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Your picture. The build removes this line when Raphael.ico is missing.
SetupIconFile={#SourceIcon}
UninstallDisplayIcon={app}\{#SourceExe}
; Windows shows this in Apps and features.
UninstallDisplayName={#AppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startwithwindows"; Description: "Start Raphael when I sign in"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "{#SourcePath}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start Menu: one entry, and its own folder in All programs.
Name: "{group}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Comment: "Raphael, your AI assistant"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Tasks: startwithwindows

[Run]
; Offer to open Raphael right after the install.
Filename: "{app}\{#SourceExe}"; Description: "Open Raphael now"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
