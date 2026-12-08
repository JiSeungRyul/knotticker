"""앱과 설치 파일을 빌드한다: python build.py

dist\\knotticker.exe가 실행 중이면 파일이 잠겨 빌드가 실패하므로,
먼저 앱을 저장 후 종료시키고, 빌드가 끝나면 다시 실행한다.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
from single_instance import installed_data_file, stop_running_app  # noqa: E402

DIST_EXE = ROOT / "dist" / "knotticker.exe"

APP = ["--onefile", "--windowed", "--name", "knotticker", "--icon", "src/assets/icon.ico",
       "--add-data", "src/assets/icon.ico;assets", "--hidden-import", "pystray._win32", "src/main.py"]
SETUP = ["--onefile", "--windowed", "--name", "KnottickerSetup", "--paths", "src",
         "--add-data", "dist/knotticker.exe;.", "installer/setup.py"]


def dist_exe_running():
    script = ("Get-Process knotticker -ErrorAction SilentlyContinue | "
              "ForEach-Object { $_.Path }")
    result = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                            capture_output=True, text=True)
    running = {line.strip().lower() for line in result.stdout.splitlines() if line.strip()}
    return str(DIST_EXE.resolve()).lower() in running


def pyinstaller(args):
    print(f"\n== pyinstaller {args[-1]}")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", *args], cwd=ROOT, check=True)


def main():
    restart = dist_exe_running()
    if restart:
        print("dist\\knotticker.exe 실행 중 -> 종료:", stop_running_app(installed_data_file()))

    pyinstaller(APP)
    pyinstaller(SETUP)
    print("\n빌드 완료:", ROOT / "dist" / "KnottickerSetup.exe")

    if restart:
        subprocess.Popen([str(DIST_EXE)], cwd=str(DIST_EXE.parent))
        print("dist\\knotticker.exe 다시 실행함")


if __name__ == "__main__":
    main()
