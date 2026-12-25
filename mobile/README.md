# NameSift mobile app (formerly BrandStorm)

Capacitor shell around the live site, https://brandstorm.jecigroup.co. Every page, check and plan comes from the site, so web updates reach the app with no new build.

- `android/` Android project (app id `co.jecigroup.brandstorm`)
- `www/` fallback page and offline page only
- Test APKs build on GitHub Actions (`.github/workflows/android-debug.yml`) on every push to `brandstorm/android-app` that touches `mobile/`.
- `android/app/debug.keystore` is a shared debug key (password `android`) so test builds update in place. It is not a secret and is never used for Google Play.
- Links to other sites (Stripe checkout, USPTO records, Google) open in the phone's browser.

iPhone: run `npx cap add ios` on a Mac (or a cloud Mac build), then sign with an Apple Developer account.

## iPhone

- `ios/` Xcode project (bundle id `co.jecigroup.brandstorm`, iOS 16+), Swift Package Manager, no CocoaPods.
- `.github/workflows/ios-build.yml` builds it on a GitHub macOS runner without code signing, for the Simulator and for devices, on every push here that touches `mobile/`.
- To put it on a real iPhone or TestFlight: an Apple Developer account, then signing (App Store Connect API key in GitHub secrets, or Xcode on a Mac).
