package com.koderium.scrapjaw;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONObject;

import java.io.IOException;
import java.io.InputStream;
import java.security.SecureRandom;
import java.util.HashMap;
import java.util.Map;

/**
 * The game inside its own window. It loads the hosted game, so updates arrive without a new app version; the game's
 * service worker keeps a copy for playing offline, and a copy packed into the app covers a first start without internet.
 * The game talks to the app through window.ScrapjawApp (class Bridge).
 */
public class LauncherActivity extends Activity {
    private static final String HOST = "maricstefan.github.io";
    private static final String HOME = "https://" + HOST + "/scrapjaw/";
    private static final int SLOW_MS = 15000; // no game on screen after this long: start the packed copy
    private static final int COLOR = Color.rgb(0x1E, 0x19, 0x22);

    private final Handler main = new Handler(Looper.getMainLooper());
    private FrameLayout root;
    private Cloud cloud;
    private WebView web;
    private View splash;
    private boolean shown;
    private boolean failed; // the page on screen is an error, not the game
    private volatile boolean packed; // files come from the copy inside the app
    private volatile String incoming = ""; // progress sent over from the browser

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        WindowManager.LayoutParams lp = getWindow().getAttributes();
        if (Build.VERSION.SDK_INT >= 28) {
            lp.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        root = new FrameLayout(this);
        root.setBackgroundColor(COLOR);
        setContentView(root);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.splash);
        logo.setBackgroundColor(COLOR);
        logo.setScaleType(ImageView.ScaleType.CENTER_INSIDE);
        splash = logo;
        cloud = new Cloud(this, json -> {
            if (web != null) web.evaluateJavascript("window.scrapCloud&&scrapCloud(" + JSONObject.quote(json) + ")", null);
        });
        takeIntent(getIntent());
        makeWeb();
        root.addView(splash, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT, Gravity.CENTER));
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::goBack);
        }
        hideBars();
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    private void makeWeb() {
        web = new WebView(this);
        web.setBackgroundColor(COLOR);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setHorizontalScrollBarEnabled(false);
        web.setLongClickable(true);
        web.setOnLongClickListener(v -> true); // no text selection while steering
        web.setHapticFeedbackEnabled(false);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100); // the phone's font size must not break the menus
        s.setSupportZoom(false);
        s.setUseWideViewPort(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            WebView.setWebContentsDebuggingEnabled(true);
        }
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new WebChromeClient());
        web.addJavascriptInterface(new Bridge(), "ScrapjawApp");
        root.addView(web, 0, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));
        web.loadUrl(HOME);
        main.postDelayed(slow, SLOW_MS);
    }

    private final Runnable slow = () -> {
        if (!shown) usePacked();
    };

    private void usePacked() {
        if (packed || web == null) return;
        packed = failed = true;
        web.stopLoading();
        main.post(() -> {
            if (web != null) web.loadUrl(HOME);
        });
    }

    private void showGame() {
        if (shown) return;
        shown = true;
        main.removeCallbacks(slow);
        splash.animate().alpha(0f).setDuration(300).withEndAction(() -> splash.setVisibility(View.GONE));
    }

    // ---- pages and files ----

    private static boolean ours(Uri u) {
        return u != null && "https".equals(u.getScheme()) && HOST.equals(u.getHost())
                && u.getPath() != null && u.getPath().startsWith("/scrapjaw/");
    }

    private class Client extends WebViewClient {


        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            if (ours(r.getUrl())) return false;
            if (r.hasGesture() && "https".equals(r.getUrl().getScheme())) open(r.getUrl(), null);
            return true; // nothing but the game ever opens in here
        }

        @Override
        public void onPageStarted(WebView v, String url, android.graphics.Bitmap icon) {
            failed = false;
        }

        @Override
        public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
            if (!r.isForMainFrame()) return;
            failed = true;
            usePacked();
        }

        @Override
        public void onReceivedHttpError(WebView v, WebResourceRequest r, WebResourceResponse e) {
            if (!r.isForMainFrame()) return;
            failed = true;
            usePacked();
        }

        @Override
        public void onPageFinished(WebView v, String url) {
            if (!failed && url != null && url.startsWith(HOME)) showGame();
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            return packed ? fromApp(r.getUrl()) : null;
        }

        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            root.removeView(v); // the phone took the memory back: start the page again instead of crashing
            v.destroy();
            web = null;
            if (!isFinishing()) recreate();
            return true;
        }
    }

    private WebResourceResponse fromApp(Uri u) {
        String path = u.getPath() == null ? "" : u.getPath();
        String file;
        if (path.endsWith("/three.min.js")) file = "three.min.js";
        else if (!ours(u)) return null;
        else file = path.substring("/scrapjaw/".length());
        if (file.isEmpty()) file = "index.html";
        if (file.contains("..")) return null;
        String type = file.endsWith(".html") ? "text/html" : file.endsWith(".js") ? "text/javascript"
                : file.endsWith(".png") ? "image/png" : file.endsWith(".webmanifest") ? "application/manifest+json" : null;
        if (type == null) return null;
        try {
            InputStream in = getAssets().open("www/" + file);
            Map<String, String> h = new HashMap<>();
            h.put("Access-Control-Allow-Origin", "*");
            h.put("Cache-Control", "no-store");
            return new WebResourceResponse(type, type.startsWith("image") ? null : "utf-8", 200, "OK", h, in);
        } catch (IOException e) {
            return null;
        }
    }

    // ---- the game's side ----

    @SuppressWarnings("unused")
    private class Bridge {
        /** 4 = the first app version without Chrome, 5 = saving to Google Play Games, 6 = leaderboards and achievements. */
        @JavascriptInterface
        public int version() {
            return 6;
        }

        @JavascriptInterface
        public void exit() {
            main.post(LauncherActivity.this::finishAndRemoveTask);
        }

        /** Vibration: "on,off,on,..." in milliseconds. */
        @JavascriptInterface
        public void buzz(String list) {
            try {
                String[] q = list.split(",");
                if (q.length > 20) return;
                long[] t = new long[q.length + 1];
                for (int i = 0; i < q.length; i++) t[i + 1] = Math.max(0, Math.min(1000, Long.parseLong(q[i].trim())));
                Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
                if (v == null || !v.hasVibrator()) return;
                if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createWaveform(t, -1));
                else v.vibrate(t, -1);
            } catch (RuntimeException e) {
                // vibration is never worth a crash
            }
        }

        /** The three below answer through window.scrapCloud(). */
        @JavascriptInterface
        public void cloudStart() {
            main.post(() -> cloud.start());
        }

        @JavascriptInterface
        public void cloudSignIn() {
            main.post(() -> cloud.signIn());
        }

        @JavascriptInterface
        public void cloudSave(String text, String line) {
            main.post(() -> cloud.save(text, line));
        }

        @JavascriptInterface
        public void playAward(String json) {
            main.post(() -> cloud.award(json));
        }

        /** One leaderboard, or the achievements for "". */
        @JavascriptInterface
        public void playShow(String id) {
            main.post(() -> cloud.show(id));
        }

        /** Opens the game in Chrome, where older app versions kept the progress, with a one-time code. */
        @JavascriptInterface
        public void moveSave() {
            byte[] b = new byte[16];
            new SecureRandom().nextBytes(b);
            StringBuilder code = new StringBuilder();
            for (byte x : b) code.append(String.format("%02x", x));
            prefs().edit().putString("move", code.toString()).apply();
            Uri u = Uri.parse(HOME + "?move=" + code + (getPackageName().endsWith(".dev") ? "&dev=1" : ""));
            main.post(() -> open(u, "com.android.chrome"));
        }

        /** The progress that came back, once. */
        @JavascriptInterface
        public String takeSave() {
            String s = incoming;
            incoming = "";
            return s;
        }
    }

    private SharedPreferences prefs() {
        return getSharedPreferences("app", MODE_PRIVATE);
    }

    private void open(Uri u, String pkg) {
        Intent i = new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(pkg == null ? i : new Intent(i).setPackage(pkg));
        } catch (RuntimeException e) {
            if (pkg != null) open(u, null);
        }
    }

    // scrapjaw://save?n=<code>&d=<progress>: accepted once, and only with the code this app handed out
    private void takeIntent(Intent i) {
        Uri u = i == null ? null : i.getData();
        if (u == null || !u.isHierarchical() || !"scrapjaw".equals(u.getScheme()) || !"save".equals(u.getHost())) return;
        String code = prefs().getString("move", ""), got = u.getQueryParameter("n"), d = u.getQueryParameter("d");
        i.setData(null);
        if (code.isEmpty() || !code.equals(got)) return;
        prefs().edit().remove("move").apply();
        if (d != null && d.length() < 200000) incoming = d;
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        takeIntent(i);
        if (!incoming.isEmpty() && web != null) web.evaluateJavascript("window.scrapSave&&scrapSave()", null);
    }

    // ---- phone ----

    private void goBack() {
        if (web == null || !shown) {
            finishAndRemoveTask();
            return;
        }
        web.evaluateJavascript("window.scrapBack?(scrapBack(),1):0", r -> {
            if (!"1".equals(r)) moveTaskToBack(true);
        });
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        goBack();
    }

    @SuppressWarnings("deprecation")
    private void hideBars() {
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController c = getWindow().getDecorView().getWindowInsetsController();
            if (c != null) {
                c.hide(WindowInsets.Type.systemBars());
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean has) {
        super.onWindowFocusChanged(has);
        if (has) hideBars();
    }

    @Override
    protected void onPause() {
        if (web != null) web.onPause(); // the page sees "hidden": it pauses the run and goes silent
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
    }

    @Override
    protected void onDestroy() {
        main.removeCallbacksAndMessages(null);
        if (web != null) {
            root.removeView(web);
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
