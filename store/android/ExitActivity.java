package com.koderium.scrapjaw;

import android.app.Activity;
import android.app.ActivityManager;
import android.content.Context;
import android.os.Bundle;

/**
 * Closes the game for good. A web page can't close the app that shows it on every phone, so the game's
 * Leave button opens scrapjaw://exit, which lands here. This removes every task of the app, the browser
 * window inside it included, so nothing is left that the phone could bring back.
 */
public class ExitActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        ActivityManager am = (ActivityManager) getSystemService(Context.ACTIVITY_SERVICE);
        if (am != null) {
            for (ActivityManager.AppTask task : am.getAppTasks()) {
                try {
                    task.finishAndRemoveTask();
                } catch (RuntimeException e) {
                    // the task is already gone
                }
            }
        }
        finishAndRemoveTask();
    }
}
