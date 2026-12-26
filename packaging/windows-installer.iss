#define AppName "Raphael"
#define AppVersion "2.0.0"
#define AppPublisher "idrxppsycho"
#define AppUrl "https://github.com/idrxppsycho/Raphael"
#define SourceExe "Raphael.exe"
#define SourcePath "dist\Raphael.exe"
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
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no
OutputDir=.
OutputBaseFilename=RaphaelSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile={#SourceIcon}
UninstallDisplayIcon={app}\{#SourceExe}
UninstallDisplayName={#AppName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startwithwindows"; Description: "Start Raphael when I sign in"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "{#SourcePath}"; DestDir: "{app}"; Flags: ignoreversion replacesameversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Comment: "Raphael, your AI companion"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#SourceExe}"; WorkingDir: "{app}"; Tasks: startwithwindows

[Run]
Filename: "{app}\{#SourceExe}"; Description: "Open Raphael now"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
