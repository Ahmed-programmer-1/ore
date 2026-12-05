#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سكربت واحد: يثبت المتطلبات، يولد مشروع Kivy، يبني APK، ويشغله على الهاتف.
التشغيل (Ubuntu / Debian / WSL2):   python3 build_app.py
توليد ملفات المشروع فقط بدون بناء:  python3 build_app.py --generate-only
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

# ============================================================
#                  عدّل هذا القسم فقط
# ============================================================
APP_NAME = "Calculator"
PACKAGE_NAME = "mycalc"            # حروف إنجليزية صغيرة بدون مسافات
PACKAGE_DOMAIN = "org.example"
VERSION = "1.0"
PERMISSIONS = "INTERNET"          # مثال: INTERNET,VIBRATE
EXTRA_REQUIREMENTS = ""           # مكتبات إضافية يحتاجها كودك، مثال: requests,pillow

BUTTON_TEXT = "اضغطني"
BUTTON_WIDTH = 140                # dp
BUTTON_HEIGHT = 44                # dp
X_INTERVAL = 1.0                  # كل كم ثانية يتكرر كود X

# A: آلة حاسبة
A = r'''
import ast
import re
import operator
from decimal import Decimal, DecimalException, localcontext
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.gridlayout import GridLayout

from kivy.animation import Animation
OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
       ast.Mult: operator.mul, ast.Div: operator.truediv}
calc = {"text": "", "done": False, "log": []}


def evaluate(text):
    source = text.replace("×", "*").replace("÷", "/")
    # إزالة الأصفار الزائدة في أول العدد لأن بايثون يرفضها
    source = re.sub(r"(?<![\d.])0+(?=\d)", "", source)

    def walk(node):
        if isinstance(node, ast.BinOp):
            return OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        return Decimal(ast.get_source_segment(source, node))

    with localcontext() as context:
        context.prec = 12
        result = +walk(ast.parse(source, mode="eval").body)
    if result == 0:
        return "0"
    plain = format(result.normalize(), "f")
    return plain if len(plain) <= 18 else str(result.normalize())


def press(key):
    text = calc["text"]
    if text == "Error" or (calc["done"] and (key.isdigit() or key == ".")):
        text = ""
    calc["done"] = False
    last = re.split(r"[+\-×÷]", text)[-1]
    if key == "C":
        text = ""
    elif key == "DEL":
        text = text[:-1]
    elif key == "=":
        if text:
            try:
                text = evaluate(text.rstrip("+-×÷."))
            except (SyntaxError, DecimalException, ArithmeticError, ValueError, KeyError):
                text = "Error"
            calc["done"] = True
    elif key in "+-×÷":
        if text and text[-1] not in "+-×÷":
            text += key
        elif text:
            text = text[:-1] + key if len(text) > 1 else text
        elif key == "-":
            text = "-"
    elif key == ".":
        if "." not in last and "E" not in last:
            text += "." if last else "0."
    elif key == "%":
        if last and "E" not in last:
            text = text[:-len(last)] + format(Decimal(last) / 100, "f")
    elif "E" not in last:
        text += key
    if key == "=" and calc["done"] and text != "Error" and calc["text"]:
        calc["log"] = (calc["log"] + [calc["text"] + " = " + text])[-3:]
        history.text = "\n".join(calc["log"])
    calc["text"] = text
    display.text = text or "0"
    display.font_size = sp(52 if len(text) <= 11 else 36)
    preview.text = ""
    if not calc["done"] and re.search(r"\d[+\-×÷]", text):
        try:
            preview.text = "= " + evaluate(text.rstrip("+-×÷."))
        except (SyntaxError, DecimalException, ArithmeticError, ValueError, KeyError):
            pass


class RoundButton(Button):
    def __init__(self, tint, **kwargs):
        super().__init__(background_normal="", background_down="",
                         background_color=(0, 0, 0, 0), **kwargs)
        self.tint = tint
        with self.canvas.before:
            self.paint = Color(*tint)
            self.shape = RoundedRectangle(radius=[dp(22)])
        self.bind(pos=self.redraw, size=self.redraw, state=self.redraw)

    def redraw(self, *args):
        self.shape.pos = self.pos
        self.shape.size = self.size
        glow = 1.35 if self.state == "down" else 1
        self.paint.rgba = [min(c * glow, 1) for c in self.tint[:3]] + [1]


def side_label(**kwargs):
    label = Label(halign="right", valign="bottom", **kwargs)
    label.bind(size=lambda widget, size: setattr(widget, "text_size", size))
    return label


history = side_label(font_size=sp(16), color=(0.55, 0.58, 0.75, 1), size_hint_y=0.13)
content.add_widget(history)

display = Label(text="0", font_size=sp(52), size_hint_y=0.14, bold=True,
                halign="right", valign="bottom", max_lines=1, shorten=True,
                shorten_from="left")
display.bind(size=lambda widget, size: setattr(widget, "text_size", size))
content.add_widget(display)
preview = side_label(font_size=sp(22), color=(0.25, 0.9, 0.75, 1), size_hint_y=0.07)
content.add_widget(preview)

grid = GridLayout(cols=4, spacing=dp(10), size_hint_y=0.66)
NUMBER = (0.14, 0.16, 0.22, 1)
OPERATOR = (0.42, 0.30, 0.85, 1)
EXTRA = (0.25, 0.29, 0.38, 1)
EQUAL = (0.05, 0.68, 0.56, 1)
for key in ["C", "DEL", "%", "÷", "7", "8", "9", "×", "4", "5", "6", "-",
            "1", "2", "3", "+", "00", "0", ".", "="]:
    tint = (EQUAL if key == "=" else OPERATOR if key in "+-×÷"
            else EXTRA if key in ("C", "DEL", "%") else NUMBER)
    button = RoundButton(tint, text=key, font_size=sp(26), bold=True)
    # on_press أسرع استجابة من on_release
    def tap(widget):
        press(widget.text)
        Animation.cancel_all(widget, "font_size")
        widget.font_size = sp(34)
        Animation(font_size=sp(26), duration=0.12).start(widget)

    button.bind(on_press=tap)
    grid.add_widget(button)
content.add_widget(grid)
'''

# X: يعمل في الخلفية، ويتكرر كل X_INTERVAL ثانية حتى تضغط الزر.
# لا تعدّل عناصر الواجهة منه مباشرة، استخدم: ui(lambda: ...)
# لا تضع فيه حلقة لا نهائية، فالتكرار يتم تلقائياً.
X = r'''
state["count"] = state.get("count", 0) + 1
print("X يعمل:", state["count"])
'''

# Y: يعمل مرة واحدة بعد توقف X
Y = r'''
message = "كود عكسي غريب , لقد كشفت السر !"
print(message)
content.clear_widgets()
content.add_widget(Label(text=ar(message), font_name=FONT, font_size=sp(22)))
'''
# ============================================================
#                     نهاية قسم التعديل
# ============================================================

MAIN_TEMPLATE = r'''
import os
import threading
import traceback

import arabic_reshaper
from bidi.algorithm import get_display
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

FONT = "Roboto"
for path in ("C:/Windows/Fonts/arial.ttf",
             "/system/fonts/NotoNaskhArabic-Regular.ttf",
             "/system/fonts/NotoNaskhArabicUI-Regular.ttf",
             "/system/fonts/DroidSansArabic.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
    if os.path.exists(path):
        LabelBase.register(name="Arabic", fn_regular=path)
        FONT = "Arabic"
        break


def ar(text):
    return get_display(arabic_reshaper.reshape(text))


def ui(func):
    Clock.schedule_once(lambda dt: func())


def paint_background(widget):
    texture = Texture.create(size=(1, 2), colorfmt="rgb")
    texture.blit_buffer(bytes([8, 10, 22, 36, 24, 66]), colorfmt="rgb", bufferfmt="ubyte")
    texture.mag_filter = "linear"
    texture.uvpos = (0, 0.25)
    texture.uvsize = (1, 0.5)
    with widget.canvas.before:
        Color(1, 1, 1, 1)
        back = Rectangle(texture=texture)

    def redraw(*args):
        back.pos, back.size = widget.pos, widget.size

    widget.bind(pos=redraw, size=redraw)


def decorate(button):
    with button.canvas.before:
        glow = Color(1, 0.25, 0.5, 0.35)
        halo = Line(width=dp(3))
        fill = Color(0.92, 0.18, 0.42, 1)
        body = RoundedRectangle()

    def redraw(*args):
        radius = button.height / 2
        body.pos, body.size, body.radius = button.pos, button.size, [radius]
        halo.rounded_rectangle = (button.x, button.y, button.width, button.height, radius)
        off = button.disabled
        fill.rgba = (0.28, 0.28, 0.36, 1) if off else (0.92, 0.18, 0.42, 1)
        glow.a = 0 if off else 0.35

    button.bind(pos=redraw, size=redraw, disabled=redraw)


class MainApp(App):
    def build(self):
        self.stop_event = threading.Event()
        self.pressed = False

        root = BoxLayout(orientation="vertical")
        header = BoxLayout(size_hint_y=None, height=dp(BUTTON_HEIGHT + 16),
                           padding=dp(8))
        self.button = Button(
            text=ar(BUTTON_TEXT), font_name=FONT, font_size=sp(18),
            size_hint=(None, None),
            size=(dp(BUTTON_WIDTH), dp(BUTTON_HEIGHT)),
            bold=True, background_normal="", background_down="",
            background_disabled_normal="", background_color=(0, 0, 0, 0))
        decorate(self.button)
        paint_background(root)
        self.button.bind(on_release=self.stop_x)
        header.add_widget(Widget())
        header.add_widget(self.button)
        header.add_widget(Widget())

        self.content = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        root.add_widget(header)
        root.add_widget(self.content)

        self.env = {
            "app": self, "content": self.content, "state": {}, "ui": ui, "ar": ar,
            "FONT": FONT, "dp": dp, "sp": sp, "Clock": Clock, "Label": Label,
            "Button": Button, "BoxLayout": BoxLayout, "TextInput": TextInput,
        }
        return root

    def on_start(self):
        self.run_code(A, "A")
        self.worker = threading.Thread(target=self.x_loop, daemon=True)
        self.worker.start()

    def run_code(self, code, name):
        try:
            exec(compile(code, name, "exec"), self.env)
            return True
        except Exception as error:
            details = traceback.format_exc()
            print(details)
            message = "Error in " + name + ": " + str(error)
            ui(lambda: self.content.add_widget(Label(text=message)))
            return False

    def x_loop(self):
        while not self.stop_event.is_set():
            if not self.run_code(X, "X"):
                break
            self.stop_event.wait(X_INTERVAL)
        # لا يعمل Y إلا إذا كان التوقف بسبب ضغط الزر، وبعد انتهاء X فعلياً
        self.stop_event.wait()
        if self.pressed:
            ui(lambda: self.run_code(Y, "Y"))

    def stop_x(self, *args):
        self.pressed = True
        self.button.disabled = True
        self.stop_event.set()

    def on_stop(self):
        self.pressed = False
        self.stop_event.set()


MainApp().run()
'''

SPEC_TEMPLATE = """[app]
title = {title}
package.name = {name}
package.domain = {domain}
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,json
version = {version}
requirements = {requirements}
orientation = portrait
fullscreen = 0
android.permissions = {permissions}
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
"""

APT_PACKAGES = (
    "git zip unzip openjdk-17-jdk python3-pip python3-venv autoconf automake "
    "libtool libltdl-dev pkg-config zlib1g-dev libncurses-dev cmake libffi-dev "
    "libssl-dev autopoint gettext build-essential ccache adb"
).split()

HOME = Path.home()
PROJECT = HOME / "kivy_build" / PACKAGE_NAME
VENV = HOME / "kivy_build" / "venv"
OUTPUT = Path(__file__).resolve().parent


def run(command, **kwargs):
    print("\n>>> " + " ".join(map(str, command)), flush=True)
    subprocess.run([str(c) for c in command], check=True, **kwargs)


def generate():
    for name, code in (("A", A), ("X", X), ("Y", Y)):
        compile(code, name, "exec")   # يكشف أخطاء الصياغة قبل البناء
    PROJECT.mkdir(parents=True, exist_ok=True)
    names = ("A", "X", "Y", "BUTTON_TEXT", "BUTTON_WIDTH", "BUTTON_HEIGHT", "X_INTERVAL")
    settings = "".join(f"{n} = {globals()[n]!r}\n" for n in names)
    (PROJECT / "main.py").write_text(
        "# -*- coding: utf-8 -*-\n" + settings + MAIN_TEMPLATE, encoding="utf-8")
    requirements = "python3,kivy==2.3.1,arabic-reshaper==3.0.0,python-bidi==0.4.2,six"
    if EXTRA_REQUIREMENTS:
        requirements += "," + EXTRA_REQUIREMENTS
    (PROJECT / "buildozer.spec").write_text(SPEC_TEMPLATE.format(
        title=APP_NAME, name=PACKAGE_NAME, domain=PACKAGE_DOMAIN, version=VERSION,
        requirements=requirements, permissions=PERMISSIONS), encoding="utf-8")
    print("تم توليد المشروع في:", PROJECT)


def install():
    if not (3, 10) <= sys.version_info[:2] <= (3, 12):
        sys.exit("استخدم Python من 3.10 إلى 3.12 (مثلا Ubuntu 22.04 أو 24.04).")
    if not shutil.which("apt-get"):
        sys.exit("هذا السكربت يحتاج Ubuntu أو Debian أو WSL2.")
    sudo = [] if os.geteuid() == 0 else ["sudo"]
    run(sudo + ["apt-get", "update"])
    run(sudo + ["apt-get", "install", "-y"] + APT_PACKAGES)
    if not (VENV / "bin" / "pip").exists():
        run([sys.executable, "-m", "venv", VENV])
    run([VENV / "bin" / "pip", "install", "--upgrade",
         "pip", "setuptools", "wheel", "buildozer", "Cython==0.29.34"])


def build():
    env = os.environ.copy()
    env["VIRTUAL_ENV"] = str(VENV)
    env["PATH"] = str(VENV / "bin") + os.pathsep + env["PATH"]
    shutil.rmtree(PROJECT / "bin", ignore_errors=True)
    run([VENV / "bin" / "buildozer", "-v", "android", "debug"], cwd=PROJECT, env=env)
    apks = list((PROJECT / "bin").glob("*.apk"))
    if not apks:
        sys.exit("انتهى البناء بدون ملف APK، راجع السجل أعلاه.")
    target = OUTPUT / apks[0].name
    shutil.copy2(apks[0], target)
    print("\n✅ ملف التطبيق جاهز:", target)
    return target


def deploy(apk):
    result = subprocess.run(["adb", "devices"], capture_output=True, text=True)
    if not any(line.endswith("\tdevice") for line in result.stdout.splitlines()):
        print("لا يوجد هاتف متصل. انقل ملف APK إلى هاتفك وثبته.")
        return
    package = f"{PACKAGE_DOMAIN}.{PACKAGE_NAME}"
    try:
        run(["adb", "install", "-r", apk])
        run(["adb", "shell", "monkey", "-p", package,
             "-c", "android.intent.category.LAUNCHER", "1"])
    except subprocess.CalledProcessError:
        print("تعذر التثبيت التلقائي (تأكد من هاتف واحد متصل). ثبت APK يدوياً.")


if __name__ == "__main__":
    try:
        if "--generate-only" in sys.argv:
            generate()
        else:
            install()
            generate()
            deploy(build())
    except subprocess.CalledProcessError as error:
        sys.exit(f"\n❌ فشلت خطوة (رمز {error.returncode}). انسخ آخر الأسطر وأرسلها لي.")
