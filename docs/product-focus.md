# Product focus — 2026-11-28

## Active products
- Paperwork: document editor and management suite. Evaluate PocketScan camera capture, OCR, and PDF export, Word-to-PDF conversion, and PrintScale tiled output as modules. Keep file uploads explicit; retain local processing where possible. Existing Word-to-PDF hosting is not changed.
- Blind: camera colour recognition and accessibility. Reuse relevant ContrastField contrast logic after review; improve voice and clothing workflows, Android usability and physical-device validation.
- DeviceBridge: secure device pairing and file/text transfer. Evaluate FileManifest hashing and verification and BatchRename filename planning as optional tools. Preserve original filenames and require explicit confirmation for modifications.

## On hold
DataForge, TableDelta, Daily Discovery, WaveCut, SlotWeave, CutLedger, SubtitleBench, ReceiptSplit and ValueLens are independent parked products. PocketScan, Word to PDF, PrintScale, ContrastField and FileManifest are parked standalone products retained as integration references. BatchRename (#55) and UnitSpec (#43) remain in existing feature branches and are not to be merged as standalone products without approval. BatchRename may be reused through a new scoped DeviceBridge PR.

## Preservation and release
The branch `hold/parked-apps` preserves the main snapshot at 40535c13a853be89fff386d0511cef8e264a5011. Existing feature branches preserve unmerged work. The main tree retains dormant app source and tests, and existing direct launch URLs and backend services remain unchanged, so integrations can be developed incrementally without destructive migrations. Only the three flagship products appear on the main portal. Do not remove staging, code, services, or data until migration and rollback have been verified and deletion/decommissioning approved.

## Delivery
One bounded functional change at a time. Check relevant CI, add regressions, merge only after required checks pass, and verify deployment before claiming live. Prioritize actual integration over cosmetic changes; no new standalone product without approval.

## First integration implementation
Paperwork embeds the existing PocketScan module in a scanner dialog and explicitly accepts a size-bounded image PDF from that same-origin frame. Existing PDF pages are appended rather than replaced. The standalone scanner URL remains available for migration; OCR text is not yet embedded as a searchable PDF layer. Browser CI and actual mobile testing must verify the new flow before claiming production readiness.

## Word-to-PDF integration step
Paperwork includes a consent-based conversion form targeting the existing LibreOffice service, and a local append picker for the converted PDF. This is a two-step handoff because the current backend does not expose cross-origin PDF responses. Do not silently upload or retry. A single-step response handoff requires a separately verified service configuration and cutover approval.

## PrintScale integration step
Paperwork reuses the parked layout geometry to create physically sized overlapping image PDF sheets using the existing local PDF engine. Direct download and undoable append are available; no browser print-dialog dependency for PDF creation. Real printer calibration remains unverified.

## Direct conversion follow-up
A capability-gated CORS response workflow now complements the explicit native form fallback. It uses the same backend, with no new hosting. Production requires a compatible converter deployment; no automatic fallback upload or credentials.

## Existing PDF OCR
Paperwork reuses PocketScan's pinned English OCR engine for current image-only pages, with explicit reviewed text and undoable invisible-layer export. Existing searchable PDFs are not re-OCRed. OCR assets use the existing sibling application's pinned lock, staged inside Paperwork's own offline cache scope. After initial offline asset installation, English recognition can run without network access. No new dependency or service; browser storage may be cleared by the platform.

## Redacted-copy export
Paperwork adds explicit redaction marks and a separate image-only PDF reconstruction workflow. Original PDF objects are not copied. Normal export and sharing are blocked while any mark remains; user confirmation and review are required. No source mutation or service changes. This mode sacrifices text search and vector quality and is limited to marked content; not a guarantee that every sensitive detail is covered.

## Flagship web navigation
Each flagship web interface exposes direct links to the other two products and the portal. Links open in separate tabs without an opener or referrer to protect in-memory edits, camera workflows and transfer rooms. Blind's isolated Android WebView keeps browser-only navigation hidden; no native permission changes. Paperwork's generated shell digest and the other web cache versions refresh the links. Existing hosted destinations remain unchanged; the DeviceBridge interface change requires its own deployed backend version.

## Paperwork mobile page drawer
The page switcher remains visible while editing tools scroll. Its mobile drawer marks the current page, enlarges page actions and returns focus to the switcher when closed by selection, Escape, the Close button or an outside tap. The document surface is inert while the drawer is open; rotating to a desktop-width layout resets the drawer. Browser regressions cover narrow screens, focus and selection without changing PDF contents. Physical phone validation remains outstanding.

## Blind background camera privacy
When the web app is hidden or navigated away from, it stops live capture and speech. Pending camera permission results are discarded and any late stream is released. Returning to the app does not restart the camera; explicitly opening it is required. Frozen and uploaded images remain available when switching tabs. Browser regressions use simulated visibility transitions and Chromium's fake camera; physical-device validation remains outstanding.

## DeviceBridge queue ordering
The send queue supports explicit Up/Down controls with boundary states and keyboard focus retained on the moved file. Transfer order, sequential numbering and renamed ZIP entry order follow the queue. Reordering invalidates old rename previews so the user reviews the new order before applying or packaging. Original files are unchanged. Narrow-screen and archive byte regressions cover the workflow; hosted backend remains unchanged until an approved cutover.

## Standalone migration review — 2026-12-11
The standalone repositories are now progressing independently. Checked Paperwork main `e372a13` (OCR/scanner/conversion migration, successful PDF/regression and Pages jobs), Blind main `39c2a23` (background camera privacy, successful APK/Pages jobs), and DeviceBridge main `2cbe631` (v2.2, successful server/browser jobs). These checks are not a cross-repository parity or physical-device sign-off. The standalone Paperwork and Blind migration plans still require explicit review before changing live launch destinations. DeviceBridge's hosted URL already points to its standalone service; this review does not modify or redeploy it.

The portal now contains exactly three built-in launch links, usable without JavaScript or a working registry request. Automated tests keep them synchronized with the currently approved registry and prevent an incomplete response from replacing a usable launcher. Existing paths, sources and archived/parked work are preserved. When standalone parity and deployment are confirmed, update the registry and built-in links together; retain legacy paths for rollback and storage migration.

## Legacy Blind sample validity
While the standalone migration is still underway, the existing suite URL must not announce or capture stale colours. A separate validity state labels the retained display, blocks speech, saving, copy and garment/contrast capture until a new valid sample, and invalidates during input changes, failed camera permission, transparent sampling, clear and camera background suspension. Existing captured outfits and contrast values remain independent. This is a focused legacy safety fix related to #66, not a duplicate of standalone stable-reading calibration. Browser regression tests cover the validity transitions; physical device TTS and full standalone parity remain outstanding.

### Launcher cutover safeguard
The built-in HTML is the reviewed set of approved product names and launch destinations. The fetched registry may refresh descriptions but cannot change the set, order, name or URL of the three products independently. A mixed-version deployment or registry-only edit keeps the built-in links and shows a status message. Any verified standalone cutover must update the registry, built-in links and flagship navigation in one reviewed change; retain existing legacy paths and data export/import. Current main CI in the standalone repositories is not itself proof of feature, data or device parity.
