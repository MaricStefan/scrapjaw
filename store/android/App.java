package com.koderium.scrapjaw;

import android.app.Application;

public class App extends Application {
    @Override
    public void onCreate() {
        super.onCreate();
        Cloud.init(this);
    }
}
