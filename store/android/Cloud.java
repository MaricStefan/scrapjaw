package com.koderium.scrapjaw;

import android.app.Activity;
import android.content.Context;
import android.util.Log;

import com.google.android.gms.common.ConnectionResult;
import com.google.android.gms.common.GoogleApiAvailability;
import com.google.android.gms.games.PlayGames;
import com.google.android.gms.games.PlayGamesSdk;
import com.google.android.gms.games.SnapshotsClient;
import com.google.android.gms.games.snapshot.Snapshot;
import com.google.android.gms.games.snapshot.SnapshotContents;
import com.google.android.gms.games.snapshot.SnapshotMetadataChange;
import com.google.android.gms.tasks.Task;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * Saves the game's progress to the player's Google Play Games account. It never decides which progress is better: the game
 * does ('cloud save' in index.html). This class only makes sure that a copy the game hasn't seen yet is never overwritten.
 * All methods run on the main thread. Listeners are not tied to the activity on purpose: those are dropped when
 * the app goes to the background, and then a save or a sign-in would never finish.
 */
class Cloud {
    interface Listener {
        void tell(String json);
    }

    private static final String TAG = "ScrapjawCloud";
    private static final String NAME = "progress";
    private static final int MAX = 2000000; // Google allows 3 MB; a save is a few KB

    private static boolean ready;

    private final Activity act;
    private final Listener out;
    private String who = "";
    private String seen; // the text Google had when we last looked, null = not looked yet
    private String conflict; // two phones saved at once: the next save settles it
    private String conflictSnapshot;
    private SnapshotContents conflictContents;
    private boolean busy;
    private String nextText, nextLine;

    Cloud(Activity act, Listener out) {
        this.act = act;
        this.out = out;
    }

    /** From Application.onCreate. Phones without Google's services, or a build without a project id, just play without it. */
    static void init(Context c) {
        try {
            String id = c.getString(R.string.game_services_project_id).trim();
            if (!id.matches("[1-9][0-9]{5,}")) return;
            if (GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(c) != ConnectionResult.SUCCESS) return;
            PlayGamesSdk.initialize(c);
            ready = true;
        } catch (RuntimeException e) {
            Log.w(TAG, "init", e);
        }
    }

    /** Is the player signed in? If so, hand over what Google has. */
    void start() {
        if (!ready) {
            state("none");
            return;
        }
        try {
            PlayGames.getGamesSignInClient(act).isAuthenticated().addOnCompleteListener(t ->
                    signedIn(t.isSuccessful() && t.getResult().isAuthenticated()));
        } catch (RuntimeException e) {
            fail("start", e);
        }
    }

    /** The player tapped the button. */
    void signIn() {
        if (!ready) return;
        try {
            PlayGames.getGamesSignInClient(act).signIn().addOnCompleteListener(t ->
                    signedIn(t.isSuccessful() && t.getResult().isAuthenticated()));
        } catch (RuntimeException e) {
            fail("signIn", e);
        }
    }

    private void signedIn(boolean yes) {
        if (!yes) {
            who = "";
            state("out");
            return;
        }
        PlayGames.getPlayersClient(act).getCurrentPlayerId().addOnCompleteListener(t -> {
            if (!t.isSuccessful() || t.getResult() == null) {
                fail("player", t.getException());
                state("out");
                return;
            }
            String id = shortId(t.getResult());
            if (!id.equals(who)) {
                who = id;
                seen = null;
                nextText = null;
            }
            load();
        });
    }

    private Task<SnapshotsClient.DataOrConflict<Snapshot>> open() {
        return PlayGames.getSnapshotsClient(act).open(NAME, true, SnapshotsClient.RESOLUTION_POLICY_MANUAL);
    }

    private void load() {
        if (busy) return;
        busy = true;
        open().addOnCompleteListener(t -> {
            busy = false;
            if (!t.isSuccessful()) {
                fail("load", t.getException());
                return; // offline or an error: say nothing, so nothing gets overwritten
            }
            try {
                take(t.getResult());
            } catch (IOException | RuntimeException e) {
                fail("read", e);
            }
        });
    }

    // tells the game what Google has, one copy or two
    private void take(SnapshotsClient.DataOrConflict<Snapshot> r) throws IOException {
        nextText = null;
        if (r.isConflict() && r.getConflict() != null) {
            SnapshotsClient.SnapshotConflict c = r.getConflict();
            String a = text(c.getSnapshot()), b = text(c.getConflictingSnapshot());
            conflict = c.getConflictId();
            conflictSnapshot = c.getSnapshot().getMetadata().getSnapshotId();
            conflictContents = c.getResolutionSnapshotContents();
            seen = a;
            tell("in", a, b);
            return;
        }
        conflict = null;
        Snapshot s = r.getData();
        String a = text(s);
        PlayGames.getSnapshotsClient(act).discardAndClose(s);
        seen = a;
        tell("in", a, "");
    }

    void save(String text, String line) {
        if (!ready || who.isEmpty() || seen == null || text == null || text.isEmpty() || text.length() > MAX) return;
        nextText = text;
        nextLine = line == null ? "" : line.substring(0, Math.min(line.length(), 200));
        next();
    }

    private void next() {
        if (busy || nextText == null) return;
        final String text = nextText;
        final SnapshotMetadataChange change = new SnapshotMetadataChange.Builder().setDescription(nextLine).build();
        nextText = null;
        busy = true;
        try {
            if (conflict != null) settle(text, change);
            else write(text, change);
        } catch (RuntimeException e) {
            done("save", e);
        }
    }

    private void write(String text, SnapshotMetadataChange change) {
        open().addOnCompleteListener(t -> {
            if (!t.isSuccessful()) {
                done("open", t.getException());
                return;
            }
            try {
                SnapshotsClient.DataOrConflict<Snapshot> r = t.getResult();
                Snapshot s = r.isConflict() ? null : r.getData();
                if (s == null || !text(s).equals(seen)) { // another phone saved in the meantime: the game has to look first
                    busy = false;
                    take(r);
                    return;
                }
                s.getSnapshotContents().writeBytes(text.getBytes(StandardCharsets.UTF_8));
                PlayGames.getSnapshotsClient(act).commitAndClose(s, change).addOnCompleteListener(c -> {
                    if (c.isSuccessful()) saved(text);
                    done("commit", c.isSuccessful() ? null : c.getException());
                });
            } catch (IOException | RuntimeException e) {
                done("write", e);
            }
        });
    }

    private void settle(String text, SnapshotMetadataChange change) {
        conflictContents.writeBytes(text.getBytes(StandardCharsets.UTF_8));
        String id = conflict;
        conflict = null;
        PlayGames.getSnapshotsClient(act).resolveConflict(id, conflictSnapshot, change, conflictContents)
                .addOnCompleteListener(t -> {
                    if (!t.isSuccessful()) {
                        seen = null; // look again before the next save
                        done("settle", t.getException());
                        return;
                    }
                    try {
                        SnapshotsClient.DataOrConflict<Snapshot> r = t.getResult();
                        if (r.isConflict() || !text(r.getData()).equals(text)) {
                            busy = false;
                            take(r);
                            return;
                        }
                        PlayGames.getSnapshotsClient(act).discardAndClose(r.getData());
                        saved(text);
                        done("settle", null);
                    } catch (IOException | RuntimeException e) {
                        seen = null;
                        done("settle", e);
                    }
                });
    }

    private void done(String what, Exception e) {
        busy = false;
        if (e != null) fail(what, e);
        else next();
    }

    private static String text(Snapshot s) throws IOException {
        byte[] b = s == null ? null : s.getSnapshotContents().readFully();
        return b == null ? "" : new String(b, StandardCharsets.UTF_8);
    }

    private void saved(String text) {
        seen = text;
        tell("saved", text, "");
    }

    private void state(String s) {
        tell(s, "", "");
    }

    private void tell(String state, String data, String other) {
        try {
            out.tell(new JSONObject().put("state", state).put("who", who).put("data", data).put("other", other).toString());
        } catch (JSONException e) {
            Log.w(TAG, "tell", e);
        }
    }

    private static void fail(String what, Exception e) {
        Log.w(TAG, what, e);
    }

    // the page only needs to notice that the account changed, so it never gets the real player id
    private static String shortId(String id) {
        try {
            byte[] h = MessageDigest.getInstance("SHA-256").digest(("scrapjaw" + id).getBytes(StandardCharsets.UTF_8));
            StringBuilder s = new StringBuilder();
            for (int i = 0; i < 8; i++) s.append(String.format("%02x", h[i]));
            return s.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            return Integer.toHexString(id.hashCode());
        }
    }
}
