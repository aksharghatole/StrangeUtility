# Standalone launcher cutover — 2026-12-11

The standalone repositories are canonical. The user approved a launcher-only StrangeUtility, preservation of the legacy source and the standalone launch links.

Archive branch: [archive/pre-standalone-launcher-2026-12-11](https://github.com/aksharghatole/StrangeUtility/tree/archive/pre-standalone-launcher-2026-12-11), pinned commit `c88d87b2771553a0007cbde1cbc5faeee3b03268`. Main no longer contains app source or app-specific workflows; all historical source, tests, documentation and parked work remain in the archive and Git history. #55 and #43 remain untouched. The Pages workflow continues staging the exact archived static routes for compatibility; no automatic redirects, backend or hosting changes, repository deletions or data clearing.

| App | Launcher destination | Observed on 2026-12-11 |
|---|---|---|
| Paperwork | https://aksharghatole.github.io/Paperwork/ | PDF editor loaded, including scanner and conversion controls; main CI and Pages green. |
| Blind | https://aksharghatole.github.io/Blind/ | Colour Lens loaded, including accessibility, clothing and palette backup menus; main APK and Pages green. |
| DeviceBridge | https://devicebridge-4ncq.onrender.com/ | Existing Render service woke and the pairing homepage loaded; displayed v1.4 while source main is v2.2; no deploy or service switch performed. |

These are live homepage checks, not full feature parity, physical device tests or confirmation of the latest standalone build on each host. Existing legacy URLs remain available to export stored palettes, recover offline installs and access workflows still being migrated. Export backups before migrating; do not assume storage or Android signing compatibility. Any future retirement of the frozen static paths requires explicit approval and a verified data/URL rollback plan. Restore the pre-cutover source from the archive branch if necessary; do not force-push main.
