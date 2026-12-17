; ---------------- Xpert Beam Analysis (BETA) - Windows Installer ----------------
[Setup]
AppName=Xpert Beam Analysis
AppVerName=Xpert Beam Analysis 1.0.0 (Beta)
AppVersion=1.0.0-beta
AppPublisher=YOUSEF MOHAMMED KESHLAF
DefaultDirName={autopf}\XBAnalysis_Beta
DefaultGroupName=Xpert Beam Analysis (Beta)
OutputBaseFilename=XB_Analysis_Beta_Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\XBAnalysis_Beta.exe

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; *** يجب أن يطابق اسم المجلد الناتج في dist حرفياً ***
Source: "dist\XBAnalysis_Beta\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Xpert Beam Analysis (Beta)"; Filename: "{app}\XBAnalysis_Beta.exe"
Name: "{group}\Uninstall Xpert Beam Analysis (Beta)"; Filename: "{uninstallexe}"
Name: "{autodesktop}\XB Analysis (Beta)"; Filename: "{app}\XBAnalysis_Beta.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\XBAnalysis_Beta.exe"; Description: "{cm:LaunchProgram,Xpert Beam Analysis (Beta)}"; Flags: nowait postinstall skipifsilent