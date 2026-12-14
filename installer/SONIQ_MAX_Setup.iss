; SONIQ MAX PRO — Inno Setup 6 Installer Script
; System-wide Windows (x64) installation with per-user AppData config & Equalizer APO VST deployment

#define MyAppName "SONIQ MAX PRO"
#define MyAppVersion "2.5.0"
#define MyAppPublisher "Rajkumar Patil"
#define MyAppURL "https://github.com/Rajkumsr/Soniq-Max"
#define MyAppExeName "SONIQ_MAX.exe"

#ifndef SourceDir
  #define SourceDir "..\dist_release\SONIQ_MAX"
#endif

[Setup]
AppId={{8F54A3E9-62C1-4B2A-9D87-4D62F90C1E25}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=..\LICENSE
SetupIconFile=..\soniq_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
OutputDir=Output
OutputBaseFilename=SONIQ_MAX_Setup_v{#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#MyAppVersion}.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Installer
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "deployvst"; Description: "Deploy SoniqVSTPlugin.dll to Equalizer APO VSTPlugins (if Equalizer APO is installed)"; GroupDescription: "Audio Integration:"
Name: "startup"; Description: "Start {#MyAppName} minimized in the system tray at Windows login"; GroupDescription: "Startup Options:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Excludes: "*.log,active_profile.json,custom_presets.json,SONIQ_APO_Config.txt"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\vst\bin\SoniqVSTPlugin.dll"; DestDir: "{commonpf64}\EqualizerAPO\VSTPlugins"; Tasks: deployvst; Check: DirExists(ExpandConstant('{commonpf64}\EqualizerAPO')); Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SONIQ_MAX"; ValueData: """{app}\{#MyAppExeName}"" --minimized"; Tasks: startup; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "SONIQ_MAX"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{localappdata}\SONIQ_MAX\SONIQ_APO_Config.txt"
Type: files; Name: "{localappdata}\SONIQ_MAX\soniq_sense.log*"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ApoDir: String;
begin
  if CurStep = ssPostInstall then
  begin
    ApoDir := ExpandConstant('{commonpf64}\EqualizerAPO');
    if not DirExists(ApoDir) then
    begin
      if not WizardSilent() then
        MsgBox('Note: Equalizer APO was not detected in "' + ApoDir + '".' + #13#10 + #13#10 +
               'SONIQ MAX PRO works immediately via Direct Soniq Engine, or you can install Equalizer APO 1.3+ later for system-wide APO processing.',
               mbInformation, MB_OK);
    end;
  end;
end;
