#!/usr/bin/env python3
"""
Патч Winlator -> «Garry's Mod» APK (с экраном установки).

Запуск:  python3 apply.py <путь-к-winlator-app>
"""
import os
import shutil
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "src"
HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "app", "src", "main")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def must(cond, msg):
    if not cond:
        raise SystemExit("FAILED: " + msg)


# ---------------- 1. applicationId ----------------
gradle = os.path.join(ROOT, "app", "build.gradle")
g = read(gradle)
if "com.garrysmod.port" not in g:
    must("applicationId 'com.winlator'" in g, "applicationId not found")
    g = g.replace("applicationId 'com.winlator'", "applicationId 'com.garrysmod.port'")
    g = g.replace('versionName "11.2"', 'versionName "1.0"')
    write(gradle, g)
print("[ok] applicationId")

# ---------------- 2. app name ----------------
strings = os.path.join(APP, "res", "values", "strings.xml")
s = read(strings)
if ">Garry" not in s:
    must('<string name="app_name">Winlator</string>' in s, "app_name not found")
    s = s.replace('<string name="app_name">Winlator</string>',
                  '<string name="app_name">Garry' + chr(92) + "'s Mod</string>")
    write(strings, s)
print("[ok] app_name")

# ---------------- 3. icons ----------------
icon = os.path.join(HERE, "icon", "ic_launcher.png")
must(os.path.isfile(icon), "icon missing")
res = os.path.join(APP, "res")
for d in os.listdir(res):
    full = os.path.join(res, d)
    if d.startswith("mipmap") and os.path.isdir(full):
        for name in os.listdir(full):
            if name.lower() in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
                shutil.copyfile(icon, os.path.join(full, name))
adaptive = os.path.join(res, "mipmap-anydpi-v26")
if os.path.isdir(adaptive):
    shutil.rmtree(adaptive)
print("[ok] icons")

# ---------------- 4. RootFSInstaller accepts AppCompatActivity ----------------
rfs = os.path.join(APP, "java", "com", "winlator", "xenvironment", "RootFSInstaller.java")
r = read(rfs)
r = r.replace("final MainActivity activity", "final AppCompatActivity activity")
write(rfs, r)
print("[ok] RootFSInstaller")

# ---------------- 5. SetupActivity ----------------
java_dir = os.path.join(APP, "java", "com", "winlator")
setup_java = read(os.path.join(HERE, "files", "SetupActivity.java"))

write(os.path.join(java_dir, "SetupActivity.java"), setup_java)

layout_dir = os.path.join(APP, "res", "layout")
os.makedirs(layout_dir, exist_ok=True)
layout = read(os.path.join(HERE, "files", "activity_setup.xml"))

write(os.path.join(layout_dir, "activity_setup.xml"), layout)
print("[ok] SetupActivity + layout")

# строки
strings2 = read(strings)
add = r'''    <string name="setup_title">Garry\'s Mod</string>
    <string name="setup_subtitle">Порт для Android · Wine + Box64</string>
    <string name="setup_starting">Подготовка…</string>
    <string name="setup_checking">Проверяю системные файлы…</string>
    <string name="setup_files">Устанавливаю системные файлы…</string>
    <string name="setup_container">Готовлю контейнер…</string>
    <string name="setup_container_failed">Не удалось создать контейнер</string>
    <string name="setup_config">Настраиваю Garry\'s Mod…</string>
    <string name="setup_no_game">Не нашёл папку игры. Скопируй её в Download/Ports/Garry\'s Mod и нажми «Повторить»</string>
    <string name="setup_launch">Запускаю Garry\'s Mod…</string>
    <string name="setup_error">Ошибка</string>
    <string name="setup_retry">Повторить</string>
'''
if 'name="setup_title"' not in strings2:
    must("</resources>" in strings2, "strings.xml tail not found")
    strings2 = strings2.replace("</resources>", add + "</resources>")
    write(strings, strings2)
print("[ok] strings")

# ---------------- 6. manifest: SetupActivity как launcher ----------------
manifest = os.path.join(APP, "AndroidManifest.xml")
m = read(manifest)
filter_block = """            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
"""
if "com.winlator.SetupActivity" not in m:
    must(filter_block in m, "launcher filter not found")
    m = m.replace(filter_block, "", 1)
    anchor = """        <activity android:name="com.winlator.XServerDisplayActivity\""""
    must(anchor in m, "XServerDisplayActivity anchor not found")
    setup_block = """        <activity android:name="com.winlator.SetupActivity"
            android:theme="@style/AppThemeDark"
            android:exported="true"
            android:screenOrientation="sensor"
            android:configChanges="keyboard|keyboardHidden|orientation|screenSize|screenLayout|smallestScreenSize|density|navigation">
            <intent-filter>
                <action android:name="android.intent.action.MAIN"/>
                <category android:name="android.intent.category.LAUNCHER"/>
            </intent-filter>
        </activity>

"""
    m = m.replace(anchor, setup_block + anchor, 1)
    write(manifest, m)
print("[ok] manifest")


# ---------------- 7. XServerDisplayActivity: поддержка exec_args ----------------
xsd = os.path.join(APP, "java", "com", "winlator", "XServerDisplayActivity.java")
x = read(xsd)
anchor = '                execPath = WineUtils.unixToDOSPath(intent.getStringExtra("exec_path"), container);'
if 'getStringExtra("exec_args")' not in x:
    must(anchor in x, "exec_path anchor not found")
    x = x.replace(anchor, anchor + '\n                if (intent.hasExtra("exec_args")) execArgs = " " + intent.getStringExtra("exec_args");', 1)
    write(xsd, x)
print("[ok] XServerDisplayActivity exec_args")


# ---------------- 8. логирование запуска X-сервера ----------------
old_exec = """        Executors.newSingleThreadExecutor().execute(() -> {
            if (!isGenerateWineprefix()) {
                setupWineSystemFiles();
                extractGraphicsDriverFiles();
                changeWineAudioDriver();
            }
            setupXEnvironment();
        });"""
new_exec = """        Executors.newSingleThreadExecutor().execute(() -> {
            try {
                com.winlator.SetupActivity.log("XSE: start");
                if (!isGenerateWineprefix()) {
                    com.winlator.SetupActivity.log("XSE: wine files");
                    setupWineSystemFiles();
                    com.winlator.SetupActivity.log("XSE: graphics");
                    extractGraphicsDriverFiles();
                    com.winlator.SetupActivity.log("XSE: audio");
                    changeWineAudioDriver();
                }
                com.winlator.SetupActivity.log("XSE: environment");
                setupXEnvironment();
                com.winlator.SetupActivity.log("XSE: done");
            }
            catch (Throwable e) {
                java.io.StringWriter sw = new java.io.StringWriter();
                e.printStackTrace(new java.io.PrintWriter(sw));
                com.winlator.SetupActivity.log("XSE ERROR: " + sw.toString());
            }
        });"""
if "XSE: start" not in x:
    must(old_exec in x, "XSE exec anchor not found")
    x = x.replace(old_exec, new_exec, 1)
    write(xsd, x)
print("[ok] XSE logging")

print("PATCH DONE")
