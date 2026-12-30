# Play Console forms: ready answers

These match the game as it is now. Check them again before release if the game ever adds ads, accounts, online scores (the leaderboard on the roadmap!), analytics or purchases: each of those changes the answers below.

## App content → Privacy policy
URL: https://maricstefan.github.io/scrapjaw/privacy.html (the file is `privacy.html` in the repo root)

## App content → Ads
Does your app contain ads? **No**

## App content → App access
All functionality is available without special access (no login). **All functionality is available without any access restrictions**

## App content → Data safety: from app version 1.3.0 on (saving with Google Play Games)
Change the form in the same step as the first release with 1.3.0. Until then the answers in the next section are right. The answers follow Google's own list of what the Play Games software collects (https://developer.android.com/games/pgs/data-collection); you confirm them, so read them once.
- Collect or share any of the required user data types? **Yes**
- Encrypted in transit? **Yes**
- Account creation: **My app does not allow users to create an account**; log in with outside accounts: **Yes** → Other: "Google Play Games profile, created by the player with Google. Signing in is optional."
- Can users ask for their data to be deleted? **Yes**, link https://maricstefan.github.io/scrapjaw/privacy.html#delete
- Data types, all **Collected**, not Shared (Google handles them as our service provider), not ephemeral:
  - Personal info → **User IDs** (the Play Games player): optional; purposes App functionality, Account management
  - Personal info → **Name** (the nickname in the saved game, live since 2026-12-30; Google counts nicknames as names): optional; purpose App functionality. Added in Play Console 2026-12-30.
  - App activity → **Other actions** (saved game progress, and from 1.4.0 on records and achievements): optional; purpose App functionality
  - App activity → **App interactions** (Google's own usage data): required; purpose Analytics
  - App info and performance → **Diagnostics** (Google's own): required; purpose Analytics
- App access stays the same: everything works without signing in.
- Store listing: change "No ads, no accounts, no data collected" to "No ads, no account needed".

## App content → Data safety: up to 1.2.0
- Does your app collect or share any of the required user data types? **No**
- (If asked) Is all user data encrypted in transit? Not applicable: no user data is sent. The game is served over HTTPS.
- (If asked) Do you provide a way for users to request that their data is deleted? Not applicable: no data is collected. Progress lives only on the device and is removed by clearing storage or uninstalling.

Result shown on the store: "No data collected" and "No data shared with third parties".

Why "no" is correct: progress is stored only in on-device local storage and never sent anywhere. The game's server requests (GitHub Pages, cdnjs, Google Fonts) only load the game's own files; Google's form doesn't count data that is used only to serve the app and isn't collected by the developer.

## App content → Content rating (IARC questionnaire)
- Category: **Game**
- Violence: **Yes**. Fantasy/cartoon violence: low-poly tanks shoot and destroy vehicles, buildings and tiny toy-like soldiers. No blood, no gore, no realistic human injury, no dismemberment.
  - Is the violence realistic? **No**
  - Blood or gore? **No**
  - Violence against humans that looks realistic? **No**
- Fear / horror: **No**
- Sexual content or nudity: **No**
- Language (profanity, crude humor): **No**
- Controlled substances (drugs, alcohol, tobacco): **No**
- Gambling or simulated gambling: **No**. (Random upgrade cards and rerolls are not gambling: nothing is bought, and there is no real-world value.)
- Users can interact or exchange content: **No**
- Shares user location: **No**
- Digital purchases: **No**

Expected rating: around PEGI 7 / ESRB Everyone 10+ (mild fantasy violence). The final rating is assigned by IARC.

## App content → Target audience and content
- Target age groups: **13–15, 16–17, 18 and over**
- Appeals to children? **No** (choosing under-13 groups brings the Families policy and extra rules; you can widen this later)

## App content → News app
**No**

## App content → Government app / Financial features / Health
**No** to all

## Store settings
- App or game: **Game**
- Category: **Action**
- Contains ads: **No**
- In-app purchases: **No**
