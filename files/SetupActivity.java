package com.winlator;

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
import com.winlator.xenvironment.RootFS;
import com.winlator.xenvironment.RootFSInstaller;

import org.json.JSONObject;

import java.io.File;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.io.StringWriter;

public class SetupActivity extends AppCompatActivity {
    private static final String GAME_DIR = "/storage/emulated/0/Download/Ports/Garry's Mod/game";
    private static final String SHORTCUT_NAME = "Garrys Mod.desktop";
    private static final String LOG_FILE = "/storage/emulated/0/Download/gmod_setup_log.txt";

    private TextView status;
    private ProgressBar bar;
    private Button button;
    private final Handler handler = new Handler(Looper.getMainLooper());

    public static void log(String text) {
        try {
            FileWriter fw = new FileWriter(LOG_FILE, true);
            fw.write("[" + System.currentTimeMillis() + "] " + text + "\n");
            fw.close();
        }
        catch (Throwable ignored) {}
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_setup);

        log("==== setup start ====");
        Thread.setDefaultUncaughtExceptionHandler((t, e) -> {
            StringWriter sw = new StringWriter();
            e.printStackTrace(new PrintWriter(sw));
            log("CRASH: " + sw.toString());
            android.os.Process.killProcess(android.os.Process.myPid());
        });

        status = findViewById(R.id.setup_status);
        bar = findViewById(R.id.setup_bar);
        button = findViewById(R.id.setup_button);
        button.setVisibility(View.GONE);
        button.setOnClickListener(v -> {
            button.setVisibility(View.GONE);
            runSetup();
        });

        log("storage permission: " + (ContextCompat.checkSelfPermission(this, Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED));
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE,
                    Manifest.permission.READ_EXTERNAL_STORAGE}, 1);
        }

        handler.postDelayed(this::runSetup, 800);
    }

    private void set(String text, int progress) {
        log("step: " + text + " (" + progress + "%)");
        status.setText(text);
        bar.setProgress(progress);
    }

    private void fail(String text) {
        log("FAIL: " + text);
        status.setText(text);
        button.setText(R.string.setup_retry);
        button.setVisibility(View.VISIBLE);
    }

    private void runSetup() {
        set(getString(R.string.setup_checking), 5);
        try {
            RootFSInstaller.installIfNeeded(this);
        }
        catch (Throwable e) {
            log("rootfs install error: " + e);
        }
        waitRootFS(0);
    }

    private void waitRootFS(int attempt) {
        boolean ready = false;
        try {
            ready = RootFS.find(this).isValid();
        }
        catch (Throwable e) {
            log("rootfs check error: " + e);
        }
        if (ready) {
            log("rootfs ready after " + attempt + "s");
            createContainerStep();
            return;
        }
        if (attempt > 900) {
            log("rootfs timeout");
            fail(getString(R.string.setup_error) + ": system files");
            return;
        }
        set(getString(R.string.setup_files), 10 + Math.min(attempt / 6, 25));
        handler.postDelayed(() -> waitRootFS(attempt + 1), 1000);
    }

    private void createContainerStep() {
        set(getString(R.string.setup_container), 40);
        try {
            ContainerManager manager = new ContainerManager(this);
            log("containers: " + manager.getContainers().size());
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
    }

    private void containerReady(Container container) {
        log("container id=" + container.id);
        set(getString(R.string.setup_config), 70);
        try {
            File desktop = new File(container.getUserDir(), "Desktop");
            if (!desktop.exists()) desktop.mkdirs();
            File shortcut = new File(desktop, SHORTCUT_NAME);
            String bs = "\\\\\\";
            String exe = "D:" + bs + "Ports" + bs + "Garry's Mod" + bs + "game" + bs + "hl2.exe";
            String content = "[Desktop Entry]\n"
                    + "Name=Garry's Mod\n"
                    + "Exec=wine " + exe + "\n"
                    + "Icon=hl2\n"
                    + "Type=Application\n"
                    + "\n[Extra Data]\n"
                    + "execArgs=-steam -game garrysmod -fullscreen -w 1280 -h 800\n"
                    + "forceFullscreen=1\n";
            FileUtils.writeString(shortcut, content);
            log("shortcut written");
        }
        catch (Throwable e) {
            log("shortcut error: " + e);
        }

        handler.postDelayed(() -> {
            if (!new File(GAME_DIR + "/hl2.exe").isFile()) {
                fail(getString(R.string.setup_no_game) + "\n" + GAME_DIR);
                return;
            }
            set(getString(R.string.setup_launch), 100);
            try {
                log("starting game activity");
                Intent intent = new Intent(this, XServerDisplayActivity.class);
                intent.putExtra("container_id", container.id);
                intent.putExtra("exec_path", GAME_DIR + "/hl2.exe");
                intent.putExtra("exec_args", "-steam -game garrysmod -fullscreen -w 1280 -h 800");
                startActivity(intent);
                finish();
            }
            catch (Throwable e) {
                StringWriter sw = new StringWriter();
                e.printStackTrace(new PrintWriter(sw));
                fail(getString(R.string.setup_error) + ": " + e);
                log("launch error: " + sw.toString());
            }
        }, 900);
    }
}
