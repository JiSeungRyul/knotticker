# Knotticker

Windows에서 쓰는 로컬 스티커 메모 앱입니다. 인터넷 없이 동작하므로 폐쇄망 환경에서도 쓸 수 있습니다.

## 주요 기능

**스티커**
- 스티커를 여러 개 띄워 두고, 각각 따로 이동하고 크기를 바꿀 수 있습니다.
- 스티커마다 제목을 붙일 수 있습니다. 제목에서 Enter를 누르면 본문으로 넘어갑니다.
- 내용은 입력하는 즉시 자동 저장되고, 창 위치는 5초마다 저장됩니다.
- 창을 `x`로 닫아도 노트 목록에 남고, 다음 실행 때 열려 있던 스티커가 다시 열립니다.
- 작업표시줄 버튼으로 각 스티커를 최소화하거나 다시 띄울 수 있습니다.

**서식**
- 글자는 선택한 부분만 굵게, 기울임, 밑줄, 취소선, 색상을 바꿀 수 있습니다.
- 글자색은 7가지(검정, 빨강, 파랑, 노랑, 초록, 보라, 회색)입니다.
- 글꼴(Segoe UI, Arial, Courier New, Times New Roman)과 글자 크기(9~18)를 스티커별로 설정할 수 있습니다.
- 불릿 목록을 지원하고, Enter를 누르면 다음 줄에도 불릿이 이어집니다.
- 배경색은 파스텔 톤 8가지 중에서 고릅니다.

**화면 구성**
- 마우스를 올리면 상단과 하단 바가 나타납니다. 바를 드래그해 창을 옮기고, 오른쪽 아래 `◢`로 크기를 조절합니다.
- 상단 바: `+` 새 메모, 배경색, `≡` 노트 목록, `-` 최소화, `x` 닫기
- 하단 바: `B` `I` `U` `S` 글자 스타일, `•` 불릿, `Aa` 글꼴, 글자 크기, 글자색
- 본문 오른쪽 클릭: 잘라내기/복사/붙여넣기, 항상 위에 표시, 노트 삭제

**노트 목록과 트레이**
- 노트 목록에서 제목과 날짜를 보고, 검색하고, 더블클릭으로 열고, 오른쪽 클릭으로 삭제할 수 있습니다.
- 메모를 그룹으로 묶을 수 있습니다.
  - 목록 상단 `+`(새 메모) 옆의 폴더 아이콘으로 그룹을 만듭니다. 빈 그룹도 유지됩니다.
  - 메모 카드 오른쪽 클릭 → **그룹으로 이동**에서 그룹을 고르거나 새로 만듭니다. 그룹 없는 메모는 "그룹 없음"에 모입니다.
  - 그룹 이름을 클릭하면 접고 펼 수 있고, 접힘 상태는 다음 실행 때도 유지됩니다.
  - 그룹 이름 오른쪽 클릭으로 이름 바꾸기와 삭제를 할 수 있습니다. 그룹을 삭제해도 메모는 지워지지 않고 "그룹 없음"으로 옮겨집니다.
  - 검색 중에는 결과가 있는 그룹만 펼쳐서 보여줍니다.
- 목록의 빈 곳을 오른쪽 클릭하면 새 메모, 새 그룹, 모든 그룹 펼치기/접기를 할 수 있습니다.
- 트레이(시계 옆) 아이콘 메뉴: 메모 목록, 새 메모, 모든 메모 표시/숨기기, 종료
- 노트 목록 창을 닫아도 앱은 트레이에서 계속 실행됩니다. 완전히 끄려면 트레이의 **종료**를 누릅니다.

## 설치 (Windows)

`KnottickerSetup.exe`를 실행하면 됩니다. Python은 필요하지 않습니다.

설치 프로그램은 다음을 수행합니다.
- 실행 중인 Knotticker가 있으면 종료합니다.
- `%LOCALAPPDATA%\Knotticker\knotticker.exe`에 프로그램을 복사합니다.
- 바탕화면 바로가기를 만듭니다.
- 로그인할 때 자동 실행되도록 시작프로그램 바로가기를 만듭니다.
- 설치가 끝나면 앱을 실행합니다.

업데이트할 때도 새 `KnottickerSetup.exe`를 다시 실행하면 됩니다. 메모 데이터는 그대로 유지됩니다.

## 데이터 위치

| 실행 방식 | 저장 위치 |
|---|---|
| 설치한 exe | `%APPDATA%\Knotticker\stickers.json` |
| 개발 환경 (`python src/main.py`) | `data/stickers.json` (git에서 제외됨) |

같은 폴더의 파일:
- `stickers.json`: 메모 내용
- `groups.json`: 그룹 목록과 접힘 상태
- `stickers.backup.json`: 그룹 기능이 들어간 버전을 처음 실행할 때 만든 기존 메모 백업

`stickers.json`과 `groups.json`을 복사하면 메모를 다른 PC로 옮길 수 있습니다. 저장은 임시 파일에 먼저 쓴 뒤 교체하므로, 저장 도중 꺼져도 기존 파일이 깨지지 않습니다.

## 개발 환경에서 실행

```bash
pip install -r requirements.txt
python src/main.py
```

## 빌드

```bash
pyinstaller --onefile --windowed --name knotticker --icon src/assets/icon.ico --add-data "src/assets/icon.ico;assets" --hidden-import pystray._win32 src/main.py
pyinstaller --onefile --windowed --name KnottickerSetup --add-data "dist/knotticker.exe;." installer/setup.py
```

첫 번째 명령으로 앱(`dist/knotticker.exe`)을 만들고, 두 번째 명령으로 그 exe를 담은 설치 파일(`dist/KnottickerSetup.exe`)을 만듭니다. 순서를 지켜야 합니다.
빌드 중에 생기는 `*.spec` 파일은 매번 다시 만들어지므로 git에서 제외합니다.

## 프로젝트 구조

```
src/
  main.py       진입점
  manager.py    노트 목록 창, 그룹, 트레이 명령 처리, 자동 저장
  sticker.py    스티커 창 (서식, 바, 팔레트)
  storage.py    메모/그룹 JSON 저장과 불러오기, 백업
  tray.py       트레이 아이콘
  ui.py         다크 테마 팝업 메뉴, 입력/확인 창, 아이콘 버튼
  config.py     색상, 글꼴, 아이콘 경로
  assets/       아이콘
installer/
  setup.py      설치 프로그램 (KnottickerSetup.exe)
```
