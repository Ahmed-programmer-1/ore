#!/usr/bin/env python3
"""
يبني APK على ويندوز عبر WSL1 (لا يحتاج Virtualization).
ضعه بجانب build_calc.py وشغله من PowerShell كمسؤول:  py build_windows.py
"""
import ctypes
import subprocess
import sys
from pathlib import Path

DISTRO = "Ubuntu-22.04"
HERE = Path(__file__).resolve().parent
SOURCE = sys.argv[1] if len(sys.argv) > 1 else "build_calc.py"

# هذا السكربت يعمل داخل أوبنتو. $1 هو مجلد ويندوز و $2 اسم ملف البناء
LINUX = r"""
set -e
WIN="$(wslpath -u "$1")"
mkdir -p /root/apk && cd /root/apk
rm -f ./*.apk
cp "$WIN/$2" build.py
sed -i 's/\r$//' build.py
sed -i 's/arm64-v8a, armeabi-v7a/arm64-v8a/' build.py
SDK=/root/.buildozer/android/platform/android-sdk
if ! ls "$SDK"/build-tools/*/aidl >/dev/null 2>&1; then
    python3 build.py || true
    if ! ls "$SDK"/build-tools/*/aidl >/dev/null 2>&1; then
        yes | "$SDK/tools/bin/sdkmanager" --sdk_root="$SDK" "build-tools;35.0.0" || true
    fi
fi
python3 build.py
cp ./*.apk "$WIN/"
"""


def wsl(*args):
    print("\n>>> wsl " + " ".join(args), flush=True)
    return subprocess.run(["wsl.exe", *args]).returncode


def ready():
    return wsl("-d", DISTRO, "-u", "root", "--", "true") == 0


def setup():
    wsl("--install", "--enable-wsl1", "--no-distribution")
    wsl("--set-default-version", "1")
    wsl("--install", "-d", DISTRO, "--web-download", "--no-launch")
    if not ready():
        try:
            subprocess.run(["ubuntu2204.exe", "install", "--root"])
        except FileNotFoundError:
            pass
    if not ready():
        sys.exit("\nأعد تشغيل الـ VPS ثم شغل نفس الأمر مرة أخرى.\n"
                 "إذا تكررت هذه الرسالة فأرسل لي كل ما ظهر.")


def main():
    if sys.platform != "win32":
        sys.exit("هذا السكربت لويندوز فقط.")
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("افتح PowerShell كمسؤول (Run as administrator) ثم أعد التشغيل.")
    if not (HERE / SOURCE).exists():
        sys.exit(f"الملف {SOURCE} غير موجود بجانب هذا السكربت.")
    if not ready():
        setup()
    result = subprocess.run(
        ["wsl.exe", "-d", DISTRO, "-u", "root", "--",
         "bash", "-s", "--", str(HERE), SOURCE],
        input=LINUX.replace("\r", "").encode("utf-8"))
    if result.returncode:
        sys.exit("\n❌ فشل البناء، أرسل لي آخر 40 سطرا.")
    print("\n✅ ملف APK موجود في:", HERE)


if __name__ == "__main__":
    main()
