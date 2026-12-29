# NameSift native apps

The native face of NameSift on the same Python API the website uses
(`/api/check`, `/api/plans`, `/api/login`). Nothing in `api/` or `brandstorm/` changes.

```
native/
  shared/      Kotlin Multiplatform: API client, results sheet, Library, Ruled out,
               plan and log in, billing layer. Targets JVM (Android) and iOS.
  androidApp/  Jetpack Compose app: Check, Results, Library, Ruled out, Plans, Account,
               Search, Settings, Industries, States, Guides, Sample report, Help.
  ci/walk.py   Taps through the test app on an emulated phone and saves pictures.
```

iOS comes next as a SwiftUI app on `shared` (framework `NameSiftShared`).

## API contract

| Call | Body | Answer |
|---|---|---|
| `POST /api/check` | `{name, states[≤8], classes[≤6], social, account: {session}}` | the check result (kept raw), `usage`; 402 `limit_reached`; 429 too fast |
| `GET /api/plans` | | `links` (Stripe Payment Links), `gating`, `login`, `email_unlock` |
| `POST /api/login` | `start` email / `verify` token / `checkout` session_id / `session` / `logout` | `plan`, `features`, `session` |

The monthly allowance rides in the `bs_q` cookie, kept on the device. The app never
sends a payment email alone as proof of a plan: only a session from an emailed link
or the Stripe checkout return.

## Content

Industries, classes, states, guides, help and the sample report come from
`androidApp/src/main/assets/content.json`. `python scripts/build_pages.py` writes it from
`scripts/content.py`, the same source the website uses. Don't edit it by hand.

## Billing

Stripe on the web (Dec 26, 2026 pick): the Plans tab opens Stripe's checkout page in a
Custom Tab, then the buyer logs in. `billing/BillingGateway` is the plug-in point for
Google Play Billing or StoreKit later.

## Build

- Shared logic, any machine with a JDK: `./gradlew -Pnamesift.sharedOnly -Pnamesift.noIos :shared:jvmTest`
- Android APK (needs the Android SDK): `./gradlew -Pnamesift.noIos :androidApp:assembleDebug`
- CI: `.github/workflows/native-android.yml` builds on every push to `namesift/native-android`
  and publishes the test APK to the `native-test-builds` branch.

Test builds are signed with the shared public test key (`androidApp/test.keystore`),
so they install over each other. A private upload key comes before Google Play.
The app id is `co.jecigroup.namesift`, so it installs next to the current web-wrapper app.

## Deep links

Log in links and the checkout return (`https://brandstorm.jecigroup.co/login?token=…`
or `?checkout=cs_…`) open the app once the site serves `/.well-known/assetlinks.json`
for this app's signing key. Until then, the Account tab takes a pasted link.
