# Blind — Colour Lens v1.2

A privacy-first colour assistant for Android and the web.

- Live camera and photo colour sampling, 242 named references, exact sampled HEX/RGB/HSL and approximate CMYK.
- Speech, simple colour families, flashlight where supported, saved colours and CSV export.
- Vision assistance: approximate protanopia, deuteranopia, tritanopia and greyscale previews; original sample stays unchanged.
- Clothing: compare two garment colours, brightness contrast, subjective coordination suggestions and spoken results.
- Offline PWA and installable Android APK project.

## Web
https://aksharghatole.github.io/Blind/

## Android APK
Open [Build Android APK](https://github.com/aksharghatole/Blind/actions/workflows/android.yml). After a successful run, download the Blind-Android-debug artifact, unzip it and install app-debug.apk on Android. If Android blocks installation, review the app source and grant install permission only to the trusted file manager used to open the APK. Debug signing is for testing only. See [Android build instructions](android/README.md).

Android uses a native Java shell and local WebView UI. Device testing is required. Colour simulations are not diagnostic or medical tools; do not rely on camera colour identification for safety-critical decisions. Lighting affects measurements. Clothing advice is subjective. Saved colours remain in local device storage; web and APK have separate collections.

## StrangeUtility migration
Source snapshot: https://github.com/aksharghatole/Blind/tree/4485646b40ef039e7c2068ca2d3f5c674b85ae1f
Web preview at `apps/blind/`. Native Android source is retained and built by the monorepo workflow; original APK workflow remains available. Browser uses a new namespaced palette key, and on first launch copies valid saved colours from the original same-origin key if present; original palette is never modified. Android retains its original key. Different origins can transfer saved colours using the versioned text backup in Saved colours: create, copy, paste and restore. Restoring merges by HEX without overwriting existing entries. Backup input is limited to 5,000 colours and 1,000,000 characters; invalid input or failed storage leaves existing colours unchanged. CSV export remains available. The service worker uses isolated cache names and an app-relative scope. Source snapshot had no standalone LICENSE file; do not infer an open-source licence. Camera, offline, speech and physical Android testing pending.

## Integrated contrast assistance
The Text contrast checker incorporates ContrastField's contrast-repair algorithm. Enter two opaque six-digit sRGB colours or capture them from the current sampler; compare WCAG thresholds, preview text, swap colours, speak results, and apply a suggested foreground shade. This is a digital colour-pair check, not a medical assessment, physical calibration, or full accessibility audit. No new dependencies; shared Android/WebView and browser code. Browser and APK CI pending for this change.

## Palette sharing with DeviceBridge
In the browser, Back up or restore colours includes a JSON backup download, validated file selection for review, and on the official site, Share via DeviceBridge. Only saved colour names, HEX values and dates are shared. The receiving DeviceBridge tab requires explicit queue approval and peer sending; on the other device download the JSON and open it in Blind, then press Restore colours to merge. Native Android continues to use the existing clipboard backup path. The hosted DeviceBridge service must be migrated before direct sharing works in production.

## Review palettes received from DeviceBridge
Compatible retained JSON files (up to 4,000,000 bytes) can be opened from DeviceBridge's received-file activity. Blind checks the exact opening window, origin, request ID, UTF-8 decoding and the existing backup schema. The review dialog shows the colour count and up to 20 swatches. Review backup only fills the backup field; Restore colours explicitly merges deduplicated entries and never replaces saved colours. Invalid or discarded backups do not change storage. Browser-only; the existing native clipboard workflow is unchanged. Hosted DeviceBridge migration is required before production use.

## PDF palette reports
From Back up or restore colours, choose Make PDF report in Paperwork. The official browser app shares only a validated saved palette (1–500 entries) with the same-origin editor after an explicit click. Review and create the PDF in Paperwork. No upload, new dependencies, or native APK changes beyond shared HTML. Native backup remains unchanged. Colours are digital samples, not calibrated measurements.
