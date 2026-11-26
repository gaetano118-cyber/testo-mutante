; Testo Mutante - installer per Windows (Inno Setup 6: https://jrsoftware.org/isinfo.php)
; Si compila con crea_installer.bat. Non servono diritti di amministratore.
; Ideazione: Gaetano Bonanno - Sviluppo con Claude (Anthropic) - Licenza MIT

#define AppNome "Testo Mutante"
#define AppVer  "1.3.0"
#define AppExe  "TestoMutante.exe"

[Setup]
AppId={{6E4B1C2A-9D3F-4B7E-A8C1-5F2D7E9B3A61}
AppName={#AppNome}
AppVersion={#AppVer}
AppVerName={#AppNome} {#AppVer}
AppPublisher=Gaetano Bonanno
AppComments=Messaggi e file cifrati da mandare ovunque
VersionInfoVersion={#AppVer}
DefaultDirName={autopf}\{#AppNome}
DefaultGroupName={#AppNome}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=TestoMutante_Setup_{#AppVer}
SetupIconFile=icona.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppNome}
LicenseFile=..\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
CloseApplications=yes

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"

[Tasks]
Name: "associa"; Description: "Apri i file .tmut con {#AppNome} (doppio clic)"
Name: "desktop"; Description: "Crea un'icona sul desktop"; Flags: unchecked

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "installato.ini";     DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE";         DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppNome}";             Filename: "{app}\{#AppExe}"
Name: "{group}\Disinstalla {#AppNome}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppNome}";       Filename: "{app}\{#AppExe}"; Tasks: desktop

[Registry]
; Associazione .tmut: per l'utente corrente se installato senza amministratore, per tutti se con.
Root: HKA; Subkey: "Software\Classes\.tmut"; ValueType: string; ValueName: ""; ValueData: "TestoMutante.File"; Flags: uninsdeletevalue; Tasks: associa
Root: HKA; Subkey: "Software\Classes\TestoMutante.File"; ValueType: string; ValueName: ""; ValueData: "File cifrato Testo Mutante"; Flags: uninsdeletekey; Tasks: associa
Root: HKA; Subkey: "Software\Classes\TestoMutante.File\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExe},0"; Tasks: associa
Root: HKA; Subkey: "Software\Classes\TestoMutante.File\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""; Tasks: associa

[Run]
Filename: "{app}\{#AppExe}"; Description: "Avvia {#AppNome}"; Flags: nowait postinstall skipifsilent

[Code]
// Alla disinstallazione: chiede se cancellare anche contatti e chiavi (%APPDATA%\TestoMutante).
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dati: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Dati := ExpandConstant('{userappdata}\TestoMutante');
    if DirExists(Dati) then
      if MsgBox('Vuoi cancellare anche i tuoi contatti e le chiavi?' + #13#10 + Dati + #13#10#13#10 +
                'Se rispondi Sì, i messaggi e i file ricevuti non si potranno più aprire e dovrai rifare gli abbinamenti.' + #13#10 +
                'Se pensi di reinstallare, rispondi No.',
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Dati, True, True, True);
  end;
end;
