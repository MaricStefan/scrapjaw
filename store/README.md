# Releasing Scrapjaw on Google Play

Scrapjaw goes on Play as a small Android app of our own that shows the hosted game in its own window (Android's WebView). Versions 1 to 3 were a Trusted Web Activity, which opened the game through Chrome; the project was made with Google's Bubblewrap tool, and `bubblewrap build` is still used to build and sign it. Game updates go live by pushing to GitHub; a new store build is only needed to change the app shell (name, icon, version).

- Package ID: `com.koderium.scrapjaw` (permanent, can never change once published)
- Developer: Koderium
- Game URL: `https://maricstefan.github.io/scrapjaw/`

## What's in this folder

| File | Use |
|---|---|
| `listing.md` | Store texts: name, short and full description, contact, release notes |
| `forms.md` | Answers for Data safety, Content rating, Ads, Target audience and the other App content forms |
| `graphics/` | 512 px icon, 1024×500 feature graphic, seven captioned 1920×1080 store screenshots (`play-*`) and the raw game shots (`screenshot-*`) |
| `make_graphics.py` | Regenerates the icons and graphics from the real game (`py -3 store/make_graphics.py`) |
| `make_trailer.py` | Records the 30-second gameplay trailer from the real game into `store/video/` (not in git). `sheet` draws quick contact sheets, `rec <scene>` records single scenes again, `cut` only cuts again. Scenes are in `trailer_scenes.py`, captions, music and the MP4 in `trailer_cut.py` |
| `twa-manifest.json` | Bubblewrap settings for the Android app |
| `assetlinks.json` | Template for the file that links the website and the app |
| `../privacy.html` | Privacy policy page, served at `/scrapjaw/privacy.html` |

## Release checklist

### 1. Put the game online (GitHub Pages)
1. On GitHub, open the `scrapjaw` repo → Settings → Pages.
2. Source: **Deploy from a branch**, branch **main**, folder **/ (root)**. Save.
3. After a minute, check that https://maricstefan.github.io/scrapjaw/ plays and that https://maricstefan.github.io/scrapjaw/privacy.html opens.

Note: GitHub Pages only serves public repos on a free account. If the repo is private, either make it public or move the hosted copy to a separate public repo.

### 2. Create the Play developer account
1. Sign up at https://play.google.com/console as an **Organization** (Koderium) or **Personal**. There's a one-time $25 fee.
   - An organization account needs a D-U-N-S number for Koderium (free, but it can take a couple of weeks).
   - A personal account works too. New personal accounts must run a **closed test with at least 12 testers for 14 days in a row** before they can publish to everyone, so start recruiting testers early.
2. Verify your identity when asked.

### 3. Build the Android app with Bubblewrap (once)
This is how the project was first made. It is done; for new versions see "The Android app" at the end.
Needs Node.js. Bubblewrap downloads its own Java and Android tools on first run.
```
npm i -g @bubblewrap/cli
mkdir scrapjaw-android && cd scrapjaw-android
bubblewrap init --manifest https://maricstefan.github.io/scrapjaw/manifest.webmanifest
```
When it asks, use the values from `twa-manifest.json` here: package `com.koderium.scrapjaw`, name Scrapjaw, landscape, fullscreen, colour `#1e1922`. Let it create a new signing key (`android.keystore`, alias `scrapjaw`).

**Back up `android.keystore` and its passwords somewhere safe, outside this repo.** Never commit them. If you use Play App Signing (the default), losing this upload key is recoverable through Google support, but it's slow.

Then build:
```
bubblewrap build
```
This makes `app-release-bundle.aab` (for Play) and `app-release-signed.apk` (to try on your own phone).

### 4. Link the website and the app (Digital Asset Links)
Without this, the app shows a browser address bar at the top.
1. Upload the `.aab` once (step 5) so Play creates its app signing key.
2. In Play Console → your app → Setup → **App signing**, copy the **SHA-256 certificate fingerprint** for both the *App signing key* and the *Upload key*.
3. Put both into `assetlinks.json` (replacing the two placeholders).
4. Host it at exactly **`https://maricstefan.github.io/.well-known/assetlinks.json`**. Android only looks at the root of the domain, not inside `/scrapjaw/`, so it can't live in this repo. Two ways:
   - **Easiest:** create a public repo named **`maricstefan.github.io`**, add `.well-known/assetlinks.json` plus an empty `.nojekyll` file, and turn on Pages for it. That repo serves the root of your github.io address.
   - **Or** use a custom domain for the game (for example `scrapjaw.koderium.com`). Then the file goes in this repo at `.well-known/assetlinks.json`, and `host` in `twa-manifest.json` changes to that domain before you build.
5. Check it with Google's tester: https://developers.google.com/digital-asset-links/tools/generator

### 5. Set up the app in Play Console
1. Create app: name **Scrapjaw**, Game, Free, then accept the declarations.
2. Fill **App content** with the answers in `forms.md`.
3. Fill **Main store listing** with `listing.md` and upload the files in `graphics/` (phone screenshots: the `play-*` files in order; reuse them for the tablet slots).
4. **Testing → Closed testing**: create a track, upload the `.aab`, add your testers' emails, and roll it out. (Personal accounts: keep it running 12+ testers for 14 days.)
5. When the test period is done, **Production → Create release**, upload the same or a newer `.aab`, add release notes, and send it for review. Reviews usually take a few days.

### Later updates
- **Game changes:** push to `main`, and players get them on their next launch. No store release needed.
- **App shell changes** (icon, name, Android version): see below.
- **If the game ever adds ads, accounts, online scores or purchases:** update `forms.md`, the Data safety form and `privacy.html` before that release.

## The Android app (version 4 on, no Chrome)
The project is `E:\IDEAS\scrapjaw-android` (outside this repo, because the signing key is there). Copies of its own files are in `store/android/`; keep them the same.
- `LauncherActivity.java` is the whole app: it loads the hosted game, so game updates still arrive by pushing to `main`. Offline, the game's service worker takes over; for a first start without internet there's a copy of the game inside the app (`packGame` in `app/build.gradle` takes it from this repo at every build).
- The game sees `window.ScrapjawApp` (`APP` in `index.html`): `version()`, `exit()`, `buzz(list)`, `moveSave()`, `takeSave()`. The phone's back button calls `scrapBack()`.
- Progress from versions 1 to 3 is in Chrome's storage. "Move old progress" on the title screen opens `?move=<one-time code>` in Chrome, and that page hands the progress back through `scrapjaw://save`. The app only accepts it with the code it gave out.
- **Never run `bubblewrap update`, and answer No if `bubblewrap build` offers to update the project**: both would bring the Chrome version back.
- New version: raise `versionCode` and `versionName` in `app/build.gradle` and the same numbers in `twa-manifest.json`, write the SHA-1 of `twa-manifest.json` into `manifest-checksum.txt`, run `bubblewrap build`, upload the new `.aab`.
- Test app: `gradlew assembleDebug` makes "Scrapjaw Test" (`com.koderium.scrapjaw.dev`), which installs next to the real one and needs no password.
- Tests: `py -3 tests/app.py` (the game's side, with a stand-in for the app).

### Leaderboards and achievements (app version 6, 1.4.0)
`py -3 store/make_play_games.py` makes `store/play-games/achievements.zip` (Play Console -> Play Games Services -> Achievements -> Import) and the leaderboard icons. Done on 2026-12-30: 24 achievements and 4 leaderboards (largest first, tamper protection on, Longest Run is a duration in milliseconds) are saved as drafts, which the alpha and internal testers can use. They go to everyone only with "Review and publish"; after that achievements can't be deleted. The ids are in `PLAY_IDS` in `index.html`.

### Saving with Google Play Games (app version 5, 1.3.0)
- `Cloud.java` reads and writes one saved game (`progress`). It never decides which copy is better and never overwrites one the game hasn't seen; the rules are in `index.html`, section `cloud save`. Tests: `py -3 tests/cloud.py`.
- The project ID goes into `gradle.properties` (`playGamesId=`, not a secret). With 0, saving to Google is off and the app works like 1.2.0.
- Setup in Play Console, once (Grow users → Play Games Services → Setup and management → Configuration):
  1. "No, my game doesn't use Google APIs", name Scrapjaw, Create. The project ID is under the name.
  2. Configure the OAuth consent screen (External, scopes `games` and `games_lite`) and publish it.
  3. Credentials: Google signs this app with **three** keys, so there are three Android OAuth clients and three credentials (package `com.koderium.scrapjaw`), each with the SHA-1 from the App signing page: the key under "Previous app signing keys" (Android 16 and older, so most phones; this is the one for new installs), and the classical and post-quantum keys "in use" (Android 17 and newer). If Google changes a key, add its SHA-1 the same way.
  4. Edit properties: turn **Saved games** on.
  5. Testers → Release tracks: add Internal testing and Closed testing.
  6. Before the public release: publish the Play Games Services project first, then the app.
- Same release: Data safety form and listing (`forms.md`).

Done on 2026-12-29: steps 1 to 5, project ID 468458372262. Still open: step 6, before the public release. Sign-in and saving confirmed by the user on a real phone with 1.3.0 (2026-12-29).
