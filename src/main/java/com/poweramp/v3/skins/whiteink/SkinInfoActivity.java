package com.poweramp.v3.skins.whiteink;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.view.View;
import android.widget.Toast;

/**
 * Launcher activity of the skin APK.
 *
 * <p>A Poweramp skin does not need this class at all — Poweramp only needs the
 * {@code com.maxmpz.PowerampSkins} meta-data pointing at {@code xml/skins.xml}.
 * The activity exists because:
 * <ul>
 *   <li>the user needs a launcher entry to (re)apply the skin quickly;</li>
 *   <li>during development it forces Poweramp to reload the skin.</li>
 * </ul>
 */
public class SkinInfoActivity extends Activity {

    private static final String PA_PACKAGE = "com.maxmpz.audioplayer";
    private static final String PA_STARTUP_ACTIVITY = "com.maxmpz.audioplayer.StartupActivity";
    private static final String PA_SETTINGS_ACTIVITY = "com.maxmpz.audioplayer.SettingsActivity";

    /** Poweramp expects the style resource, not its name. */
    private static final int SKIN_STYLE = R.style.WhiteInk;

    private static final int REQ_OPEN_THEME_SETTINGS = 1;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_skin_info);
    }

    private String powerampPackage() {
        try {
            getPackageManager().getPackageInfo(PA_PACKAGE, 0);
            return PA_PACKAGE;
        } catch (PackageManager.NameNotFoundException e) {
            Toast.makeText(this, R.string.info_poweramp_missing, Toast.LENGTH_LONG).show();
            return null;
        }
    }

    /** Starts Poweramp with this skin applied. */
    public void applySkin(View view) {
        String pak = powerampPackage();
        if (pak == null) {
            return;
        }

        Intent intent = new Intent(Intent.ACTION_MAIN)
                .setClassName(pak, PA_STARTUP_ACTIVITY)
                .putExtra("theme_pak", getPackageName())
                .putExtra("theme_id", SKIN_STYLE);

        try {
            startActivity(intent);
            finish();
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.info_poweramp_missing, Toast.LENGTH_LONG).show();
        }
    }

    /**
     * Opens Poweramp's skin settings scrolled to this skin.
     *
     * <p>startActivityForResult is required by Poweramp for the {@code open=theme}
     * intent, because Poweramp has to authenticate the caller. On an unverified
     * skin Poweramp will instead show its verification redirect.
     */
    public void openSkinSettings(View view) {
        String pak = powerampPackage();
        if (pak == null) {
            return;
        }

        Intent intent = new Intent(Intent.ACTION_MAIN)
                .setClassName(pak, PA_SETTINGS_ACTIVITY)
                .putExtra("open", "theme")
                .putExtra("theme_pak", getPackageName())
                .putExtra("theme_id", SKIN_STYLE);

        try {
            startActivityForResult(intent, REQ_OPEN_THEME_SETTINGS);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.info_poweramp_missing, Toast.LENGTH_LONG).show();
        }
    }
}
