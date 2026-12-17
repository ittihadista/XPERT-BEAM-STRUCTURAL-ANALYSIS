; ---------------- Xpert Beam Analysis - Windows Installer ----------------
[Setup]
AppName=Xpert Beam Analysis
AppVerName=Xpert Beam Analysis 1.0.2
AppVersion=1.0.2
AppPublisher=YOUSEF MOHAMMED KESHLAF
DefaultDirName={autopf}\XpertBeam
DefaultGroupName=Xpert Beam Analysis
OutputDir=Output
OutputBaseFilename=XpertBeam_v1.0.2_Setup
SetupIconFile=app_icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\XpertBeam.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\XpertBeam\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Xpert Beam Analysis"; Filename: "{app}\XpertBeam.exe"
Name: "{group}\Uninstall Xpert Beam Analysis"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Xpert Beam Analysis"; Filename: "{app}\XpertBeam.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\XpertBeam.exe"; Description: "{cm:LaunchProgram,Xpert Beam Analysis}"; Flags: nowait postinstall skipifsilent