; Inno Setup script for Advanced To-Do List.
;
; He asked for this on 10 December and again on 15 December: clicking the
; download should start an installer, he picks the folder (he uses D:), and the
; program keeps its own files in that same folder. So the app is no longer one
; loose exe that runs the moment it is double-clicked.
;
; Build:  ISCC.exe installer\AdvancedTodoList.iss
; Input:  build\AdvancedTodoList.exe   (PyInstaller output)
; Output: dist\AdvancedTodoList.exe    (the installer people download)

#define MyAppName "Advanced To-Do List"
#define MyAppVersion "2.1.0"
#define MyAppPublisher "CodePrint"
#define MyAppExeName "AdvancedTodoList.exe"

[Setup]
AppId={{8F3A1B2C-4D5E-4F60-9A7B-1C2D3E4F5A6B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
VersionInfoVersion=2.1.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} installer
DefaultDirName={code:DefaultInstallDir}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=yes
AllowNoIcons=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=AdvancedTodoList
SetupIconFile=..\assets\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no
; The app keeps its data in its own folder, so the installer must not wipe
; anything it did not put there when it uninstalls.

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "..\build\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
{ He installs his programs on D. Offer that when the drive exists, and fall
  back to the normal per-user location on a machine without a D: drive. }
function DefaultInstallDir(Param: String): String;
begin
  if DirExists('D:\') then
    Result := 'D:\AdvancedToDoList'
  else
    Result := ExpandConstant('{autopf}\AdvancedToDoList');
end;

{ Keep his tasks, accounts and saved sign-in when the installer is run again
  over an older copy: they live in the same folder as the exe. }
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
