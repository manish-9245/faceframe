; Windows installer. Build: iscc packaging\faceframe.iss  (after pyinstaller; output: dist\faceframe-windows-x64-setup.exe)
[Setup]
AppName=faceframe
AppVersion={#GetEnv("FACEFRAME_VERSION")}
AppPublisher=Manish
AppPublisherURL=https://faceframe.buildwithmanish.com
DefaultDirName={autopf}\faceframe
DefaultGroupName=faceframe
OutputDir=..\dist
OutputBaseFilename=faceframe-windows-x64-setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
[Files]
Source: "..\dist\faceframe\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{group}\faceframe"; Filename: "{app}\faceframe.exe"
Name: "{autodesktop}\faceframe"; Filename: "{app}\faceframe.exe"
[Run]
Filename: "{app}\faceframe.exe"; Description: "Open faceframe"; Flags: postinstall nowait skipifsilent
