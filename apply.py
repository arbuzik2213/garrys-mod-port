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
setup_java = r'''package com.winlator;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.Button;
import android.widget.ProgressBar;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.winlator.container.Container;
import com.winlator.container.ContainerManager;
import com.winlator.core.FileUtils;
import com.winlator.core.StringUtils;
import com.winlator.xenvironment.RootFSInstaller;

import org.json.JSONObject;

import java.io.File;

public class SetupActivity extends AppCompatActivity {
    private static final String GAME_DIR = "/storage/emulated/0/Download/Ports/Garry's Mod/game";
    private static final String SHORTCUT_NAME = "Garrys Mod.desktop";

    private TextView status;
    private ProgressBar bar;
    private Button button;
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_setup);

        status = findViewById(R.id.setup_status);
        bar = findViewById(R.id.setup_bar);
        button = findViewById(R.id.setup_button);
        button.setVisibility(View.GONE);
        button.setOnClickListener(v -> {
            button.setVisibility(View.GONE);
            runSetup();
        });

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE,
                    Manifest.permission.READ_EXTERNAL_STORAGE}, 1);
        }

        handler.postDelayed(this::runSetup, 800);
    }

    private void set(String text, int progress) {
        status.setText(text);
        bar.setProgress(progress);
    }

    private void fail(String text) {
        status.setText(text);
        button.setText(R.string.setup_retry);
        button.setVisibility(View.VISIBLE);
    }

    private void runSetup() {
        set(getString(R.string.setup_checking), 5);
        try {
            RootFSInstaller.installIfNeeded(this);
        }
        catch (Throwable ignored) {}

        handler.postDelayed(() -> {
            set(getString(R.string.setup_container), 35);
            try {
                ContainerManager manager = new ContainerManager(this);
                if (!manager.getContainers().isEmpty()) {
                    containerReady(manager.getContainers().get(0));
                    return;
                }
                JSONObject data = new JSONObject();
                data.put("name", "Garry's Mod");
                data.put("screenSize", "1280x800");
                manager.createContainerAsync(data, c -> {
                    if (c == null) fail(getString(R.string.setup_container_failed));
                    else containerReady(c);
                });
            }
            catch (Throwable e) {
                fail(getString(R.string.setup_error) + ": " + e);
            }
        }, 3500);
    }

    private void containerReady(Container container) {
        set(getString(R.string.setup_config), 60);
        File shortcut = new File(container.getUserDir(), "Desktop/" + SHORTCUT_NAME);
        try {
            File desktop = new File(container.getUserDir(), "Desktop");
            if (!desktop.exists()) desktop.mkdirs();
            String exe = "D:\\Ports\\Garry's Mod\\game\\hl2.exe";
            String content = "[Desktop Entry]\n"
                    + "Name=Garry's Mod\n"
                    + "Exec=wine " + StringUtils.escapeDOSPath(exe) + "\n"
                    + "Icon=hl2\n"
                    + "Type=Application\n"
                    + "\n[Extra Data]\n"
                    + "execArgs=-steam -game garrysmod -fullscreen -w 1280 -h 800\n"
                    + "forceFullscreen=1\n";
            FileUtils.writeString(shortcut, content);
        }
        catch (Throwable ignored) {}

        handler.postDelayed(() -> {
            if (!new File(GAME_DIR + "/hl2.exe").isFile()) {
                fail(getString(R.string.setup_no_game) + "\n" + GAME_DIR);
                return;
            }
            set(getString(R.string.setup_launch), 100);
            try {
                Intent intent = new Intent(this, XServerDisplayActivity.class);
                intent.putExtra("container_id", container.id);
                intent.putExtra("shortcut_path", shortcut.getPath());
                startActivity(intent);
                finish();
            }
            catch (Throwable e) {
                fail(getString(R.string.setup_error) + ": " + e);
            }
        }, 900);
    }
}
'''
write(os.path.join(java_dir, "SetupActivity.java"), setup_java)

layout_dir = os.path.join(APP, "res", "layout")
os.makedirs(layout_dir, exist_ok=True)
layout = r'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:gravity="center"
    android:padding="32dp"
    android:background="#0E1116">

    <ImageView
        android:layout_width="96dp"
        android:layout_height="96dp"
        android:src="@mipmap/ic_launcher" />

    <TextView
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="18dp"
        android:text="@string/setup_title"
        android:textColor="#FFFFFF"
        android:textSize="26sp"
        android:textStyle="bold" />

    <TextView
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="4dp"
        android:text="@string/setup_subtitle"
        android:textColor="#8A93A6"
        android:textSize="12sp" />

    <ProgressBar
        android:id="@+id/setup_bar"
        style="?android:attr/progressBarStyleHorizontal"
        android:layout_width="240dp"
        android:layout_height="6dp"
        android:layout_marginTop="28dp"
        android:max="100"
        android:progress="2" />

    <TextView
        android:id="@+id/setup_status"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="14dp"
        android:gravity="center"
        android:text="@string/setup_starting"
        android:textColor="#C7CEDA"
        android:textSize="13sp" />

    <Button
        android:id="@+id/setup_button"
        android:layout_width="wrap_content"
        android:layout_height="wrap_content"
        android:layout_marginTop="22dp"
        android:text="@string/setup_retry"
        android:visibility="gone" />
</LinearLayout>
'''
write(os.path.join(layout_dir, "activity_setup.xml"), layout)
print("[ok] SetupActivity + layout")

# строки
strings2 = read(strings)
add = r'''    <string name="setup_title">Garry\'s Mod</string>
    <string name="setup_subtitle">Порт для Android · Wine + Box64</string>
    <string name="setup_starting">Подготовка…</string>
    <string name="setup_checking">Проверяю системные файлы…</string>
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

print("PATCH DONE")
