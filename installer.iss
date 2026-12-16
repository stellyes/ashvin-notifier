[Setup]
AppId={{B1A03885-C1BC-4A48-95E3-2E0BEB6A6EDD}
AppName=Ashvin Notifier
AppVersion=1.0
DefaultDirName={localappdata}\Programs\Ashvin Notifier
DefaultGroupName=Ashvin Notifier
PrivilegesRequired=lowest
OutputDir=installer-output
OutputBaseFilename=AshvinNotifierSetup
SetupIconFile=build\ashvin.ico
UninstallDisplayIcon={app}\Ashvin Notifier.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "startup"; Description: "Start Ashvin Notifier when I sign in"; Flags: checkedonce
Name: "desktop"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\Ashvin Notifier\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Ashvin Notifier"; Filename: "{app}\Ashvin Notifier.exe"; WorkingDir: "{app}"
Name: "{userstartup}\Ashvin Notifier (installed)"; Filename: "{app}\Ashvin Notifier.exe"; WorkingDir: "{app}"; Tasks: startup
Name: "{userdesktop}\Ashvin Notifier"; Filename: "{app}\Ashvin Notifier.exe"; WorkingDir: "{app}"; Tasks: desktop

[Run]
Filename: "{app}\Ashvin Notifier.exe"; Description: "Launch Ashvin Notifier and set up credentials"; Flags: nowait postinstall skipifsilent
