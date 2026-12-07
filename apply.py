#!/usr/bin/env python3
"""
Патч Winlator -> «Garry's Mod» APK.

Запуск:  python3 apply.py <путь-к-склонированному-winlator-app>

Что делает:
 1) меняет applicationId на com.garrysmod.port (ставится рядом с обычным Winlator);
 2) меняет название приложения на "Garry's Mod";
 3) подменяет иконки на свою;
 4) в MainActivity добавляет автозапуск игры:
    - находит первый контейнер;
    - создаёт ярлык Garrys Mod.desktop (если нет);
    - сразу открывает XServerDisplayActivity (игра), без интерфейса.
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
        raise SystemExit("PATCH FAILED: " + msg)


# ---------- 1. applicationId ----------
gradle = os.path.join(ROOT, "app", "build.gradle")
g = read(gradle)
if "com.garrysmod.port" not in g:
    must("applicationId 'com.winlator'" in g, "applicationId not found in app/build.gradle")
    g = g.replace("applicationId 'com.winlator'", "applicationId 'com.garrysmod.port'")
    g = g.replace('versionName "11.2"', 'versionName "1.0"')
    write(gradle, g)
print("[ok] applicationId -> com.garrysmod.port")

# ---------- 2. название ----------
strings = os.path.join(APP, "res", "values", "strings.xml")
s = read(strings)
if ">Garry's Mod<" not in s:
    must('<string name="app_name">Winlator</string>' in s, "app_name not found")
    s = s.replace('<string name="app_name">Winlator</string>',
                  '<string name="app_name">Garry' + chr(92) + "'s Mod</string>")
    write(strings, s)
print("[ok] app_name -> Garry's Mod")

# ---------- 3. иконки ----------
icon = os.path.join(HERE, "icon", "ic_launcher.png")
must(os.path.isfile(icon), "icon/ic_launcher.png missing")
res = os.path.join(APP, "res")
for d in sorted(os.listdir(res)):
    full = os.path.join(res, d)
    if not (d.startswith("mipmap") and os.path.isdir(full)):
        continue
    for name in os.listdir(full):
        if name.lower() in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
            shutil.copyfile(icon, os.path.join(full, name))
adaptive = os.path.join(res, "mipmap-anydpi-v26")
if os.path.isdir(adaptive):
    shutil.rmtree(adaptive)
print("[ok] icons replaced")

# ---------- 4. автозапуск игры ----------
act = os.path.join(APP, "java", "com", "winlator", "MainActivity.java")
a = read(act)

OLD_TAIL = """            if (containerId > 0 && startPath != null) {
                showFragment(new ContainerFileManagerFragment(containerId, startPath));
            }
        }
    }
"""

NEW_TAIL = """            if (containerId > 0 && startPath != null) {
                showFragment(new ContainerFileManagerFragment(containerId, startPath));
            }
        }

        if (savedInstanceState == null) {
            new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(
                    new Runnable() { public void run() { garrysModAutostart(); } }, 2000);
        }
    }

    // ================= Garry's Mod port: автозапуск =================
    private void garrysModAutostart() {
        try {
            com.winlator.container.ContainerManager manager =
                    new com.winlator.container.ContainerManager(this);
            java.util.ArrayList<com.winlator.container.Container> list = manager.getContainers();
            if (list.isEmpty()) return;
            com.winlator.container.Container container = list.get(0);

            java.io.File desktopDir = new java.io.File(container.getUserDir(), "Desktop");
            if (!desktopDir.exists()) desktopDir.mkdirs();
            java.io.File shortcutFile = new java.io.File(desktopDir, "Garrys Mod.desktop");

            if (!shortcutFile.isFile()) {
                String exe = "D:\\\\Ports\\\\Garry's Mod\\\\game\\\\hl2.exe";
                String content = "[Desktop Entry]\\n"
                        + "Name=Garry's Mod\\n"
                        + "Exec=wine " + com.winlator.core.StringUtils.escapeDOSPath(exe) + "\\n"
                        + "Icon=hl2\\n"
                        + "Type=Application\\n"
                        + "Terminal=false\\n"
                        + "\\n[Extra Data]\\n"
                        + "execArgs=-steam -game garrysmod -fullscreen -w 1280 -h 800\\n"
                        + "forceFullscreen=1\\n";
                com.winlator.core.FileUtils.writeString(shortcutFile, content);
            }

            android.content.Intent intent = new android.content.Intent(this,
                    com.winlator.XServerDisplayActivity.class);
            intent.putExtra("container_id", container.id);
            intent.putExtra("shortcut_path", shortcutFile.getPath());
            startActivity(intent);
            finish();
        }
        catch (Throwable e) {
            // если что-то не так — остаёмся в обычном интерфейсе
        }
    }
"""

if "garrysModAutostart" not in a:
    must(OLD_TAIL in a, "onCreate tail not found (версия исходников отличается)")
    a = a.replace(OLD_TAIL, NEW_TAIL)
    write(act, a)
print("[ok] autostart patched")

print("PATCH DONE")
