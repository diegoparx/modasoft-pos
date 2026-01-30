; Script de Inno Setup para ModaSoft POS
; Compilar con: iscc setup.iss

#define AppName "ModaSoft POS"
#define AppVersion "1.0.0"
#define AppPublisher "Tu Empresa"
#define AppExeName "ModaSoftPOS.exe"
#define AppId "{{REEMPLAZAR-CON-TU-GUID}}"
; Genera tu GUID único en: https://www.guidgenerator.com/

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
OutputDir=Output
OutputBaseFilename=ModaSoftPOS_Setup_v{#AppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
; Icono del instalador (opcional)
; SetupIconFile=icono.ico

; Importante: Usar directorio previo si existe (para actualizaciones)
UsePreviousAppDir=yes
UsePreviousGroup=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Archivos del EXE compilado con PyInstaller
; Asumiendo que compilaste con: pyinstaller --onedir --windowed --name ModaSoftPOS main.py
Source: "dist\ModaSoftPOS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; CRÍTICO: Preservar base de datos existente
Source: "dist\ModaSoftPOS\tienda_ropa.db"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Dirs]
; Crear carpetas que NO se deben borrar al desinstalar
Name: "{app}\productos_img"; Flags: uninsneveruninstall
Name: "{app}\backups"; Flags: uninsneveruninstall

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
{ Código Pascal para prevenir instalación si app está corriendo }
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  
  { Intentar cerrar la app si está corriendo }
  if CheckForMutexes('ModaSoftPOS_Running') then
  begin
    if MsgBox('ModaSoft POS está corriendo. ¿Deseas cerrarla ahora?', mbConfirmation, MB_YESNO) = IDYES then
    begin
      { Intentar cerrar la aplicación }
      Exec('taskkill', '/F /IM ModaSoftPOS.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
      Sleep(1000); { Esperar 1 segundo }
      Result := True;
    end
    else
    begin
      Result := False;
    end;
  end;
end;

[UninstallDelete]
; Archivos temporales que se pueden borrar
Type: filesandordirs; Name: "{app}\temp_updates"
Type: filesandordirs; Name: "{app}\temp_extract"
Type: files; Name: "{app}\*.log"
