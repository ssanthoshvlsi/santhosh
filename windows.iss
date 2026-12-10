[Setup]
AppName=PDF Reference Assistant
AppVersion=1.0.0
DefaultDirName={autopf}\PDFReferenceAssistant
DefaultGroupName=PDF Reference Assistant
OutputDir=Output
OutputBaseFilename=PDFReferenceAssistant-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Files]
Source: "..\dist\PDFReferenceAssistant\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\PDF Reference Assistant"; Filename: "{app}\PDFReferenceAssistant.exe"
Name: "{autodesktop}\PDF Reference Assistant"; Filename: "{app}\PDFReferenceAssistant.exe"

[Run]
Filename: "{app}\PDFReferenceAssistant.exe"; Description: "Launch PDF Reference Assistant"; Flags: nowait postinstall skipifsilent
