; Knotticker 설치 프로그램 (Inno Setup). python build.py가 dist\knotticker.exe를 만든 뒤 컴파일한다.
; 관리자 권한 없이 %LOCALAPPDATA%\Knotticker에 설치하고, 바탕화면/시작프로그램 바로가기를 만든다.
; 메모(%APPDATA%\Knotticker)는 설치/제거와 상관없이 그대로 둔다.

#define AppVersion GetDateTimeString('yyyy.mm.dd.hhnn', '', '')

[Setup]
AppId={{3F08BEF7-747B-4390-8DBC-5FA5F5B24790}
AppName=Knotticker
AppVersion={#AppVersion}
AppVerName=Knotticker
DefaultDirName={localappdata}\Knotticker
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=KnottickerSetup
SetupIconFile=..\src\assets\icon.ico
UninstallDisplayIcon={app}\knotticker.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Files]
Source: "..\dist\knotticker.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userdesktop}\Knotticker"; Filename: "{app}\knotticker.exe"; WorkingDir: "{app}"
Name: "{userstartup}\Knotticker"; Filename: "{app}\knotticker.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\knotticker.exe"; WorkingDir: "{app}"; Description: "Knotticker 실행"; Flags: nowait postinstall skipifsilent

[Code]
// 실행 중인 앱에 "종료" 신호를 보내 메모를 저장하고 스스로 끝나게 한다. (src/single_instance.py와 같은 이름 규칙)
// 신호를 못 받는 예전 버전이거나 5초 안에 안 끝나면 강제 종료한다.
const
  EVENT_MODIFY_STATE = $0002;

function OpenEvent(Access: Cardinal; Inherit: Integer; Name: String): THandle;
  external 'OpenEventW@kernel32.dll stdcall';
function SetEvent(Handle: THandle): Integer;
  external 'SetEvent@kernel32.dll stdcall';
function CloseHandle(Handle: THandle): Integer;
  external 'CloseHandle@kernel32.dll stdcall';

// single_instance.names()와 같아야 한다: md5(데이터 파일 경로 소문자, UTF-8)의 앞 16자리
function QuitEventName: String;
var
  DataFile: String;
begin
  DataFile := ExpandConstant('{userappdata}\Knotticker\stickers.json');
  Result := 'Local\Knotticker-' + Copy(GetMD5OfString(Utf8Encode(Lowercase(DataFile))), 1, 16) + '-quit';
end;

// 실행 중인 exe는 쓰기용으로 열 수 없다. 프로세스가 완전히 끝나야(임시 폴더 정리까지) 풀린다.
function ExeLocked(Exe: String): Boolean;
var
  Stream: TFileStream;
begin
  Result := False;
  if not FileExists(Exe) then
    Exit;
  try
    Stream := TFileStream.Create(Exe, fmOpenReadWrite or fmShareExclusive);
    Stream.Free;
  except
    Result := True;
  end;
end;

function WaitUnlocked(Exe: String; Millis: Integer): Boolean;
var
  Waited: Integer;
begin
  Waited := 0;
  while ExeLocked(Exe) and (Waited < Millis) do begin
    Sleep(200);
    Waited := Waited + 200;
  end;
  Result := not ExeLocked(Exe);
end;

procedure StopRunningApp;
var
  Exe: String;
  Event: THandle;
  Code: Integer;
begin
  Exe := ExpandConstant('{app}\knotticker.exe');
  if not ExeLocked(Exe) then begin
    Log('Knotticker: not running');
    Exit;
  end;
  Event := OpenEvent(EVENT_MODIFY_STATE, 0, QuitEventName);
  if Event <> 0 then begin
    SetEvent(Event);
    CloseHandle(Event);
    if WaitUnlocked(Exe, 5000) then begin
      Log('Knotticker: quit');
      Exit;
    end;
  end;
  Exec('taskkill.exe', '/IM knotticker.exe /F', '', SW_HIDE, ewWaitUntilTerminated, Code);
  WaitUnlocked(Exe, 3000);
  Log('Knotticker: killed');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunningApp;
  Result := '';
end;

function InitializeUninstall: Boolean;
begin
  StopRunningApp;
  Result := True;
end;
