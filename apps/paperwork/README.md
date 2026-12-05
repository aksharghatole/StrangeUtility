# Paperwork — browser PDF editor

A static, local-first PDF editor. No backend, sign-in, database, or API key needed.

## Run and deploy
From the monorepo root, run `python apps/paperwork/prepare_vendor.py`, then `python -m http.server 8000` and open http://localhost:8000/apps/paperwork/. The one-time preparation downloads two exact npm archives and verifies their SHA-512 integrity before copying browser builds, fonts and CMaps. No package lifecycle scripts are executed. GitHub Pages CI prepares and publishes the same assets. Do not open the unprepared source HTML directly.

After a successful service-worker installation on HTTPS or trustworthy loopback, the editor and packaged dependencies can be reopened offline. PDFs remain in browser memory; save before closing. Browser cache eviction, unsupported service workers or failed installation can prevent offline use.

## Features
Open and merge PDFs, drag to reorder pages, duplicate, rotate, delete and extract pages, add/move/delete text overlays, pen strokes, highlights, rectangles, whiteout, images, and handwritten visual signatures. Undo/redo, zoom, fit and PDF export.

PDF file bytes stay in browser memory; the app loads its packaged libraries from its own origin. Export copies original PDF pages and adds rasterized annotation overlays. Added text is not searchable; original page content is not deliberately rasterized. Whiteout is NOT secure redaction. Existing PDF text cannot be directly edited. Password-protected PDFs, certificate signatures, forms and advanced PDF features are not guaranteed. Save before closing or refreshing; no persistent storage. Existing digital signatures may become invalid. Do not rely on this version for sensitive/legal records without testing.

## Verification
Real PDF import, annotation, export and mobile browser smoke passed in CI 45616957015 and 45617187462. The self-hosted/offline change adds offline verification; new checks pending.

## Zoom and existing text replacement

- Use the footer percentage field, +/−, Fit page, Fit width, or Actual size. Ctrl/Cmd + wheel or +/− zooms around the document; Ctrl/Cmd + 0 fits the page. Hand mode allows mouse panning and touch scrolling.
- Choose **Edit PDF text** and click a selectable horizontal text run. Change the replacement, size, text color, background cover, and fit-width setting. Leave replacement blank to visually cover the run. Undo and redo are supported.
- This is visual replacement, not native content-stream editing or secure redaction. Original text remains in the exported PDF, and added replacement text is rasterized in the overlay. Complex fonts, vertical/rotated text runs, scans, and patterned backgrounds may not work as expected. Do not use this tool to remove sensitive information.

## StrangeUtility import
Source: https://github.com/aksharghatole/Paperwork/tree/ea71b24311560a1148c5079162074562e750da30
Imported unchanged. Real PDF browser tests passed before this packaging change. No standalone LICENSE was present at this source snapshot; preserve authorship and do not infer an open-source licence.

## Integrated document scanning
Select **Scan pages** to open the existing PocketScan capture, crop, rotation, image cleanup and local English OCR tools inside Paperwork. Choose **Add pages to Paperwork** to append a locally generated image PDF to the current document without a download/re-import step. Existing pages and edits stay intact; the insertion supports undo/redo. Reviewed OCR text can be embedded as an invisible searchable PDF layer; the option can be disabled for image-only output. The scanner needs its own cached assets for offline reopening; first-time scanner use may require a connection. Closing the scanner retains its current session; successful insertion clears it. Browser integration and physical mobile checks are pending.

## Word and document conversion
Choose **Convert document** in Paperwork. The integrated form sends a selected DOCX, DOC, ODT, RTF or TXT (up to 20 MiB) to the existing hosted LibreOffice service only when **Upload and convert** is pressed. This is an explicit external server upload, not a local operation. A native browser form requests a PDF download without requiring CORS; once downloaded, use the second file picker to append the PDF to the editor. Existing pages are retained and the append is undoable. No automatic retry or claim of server success is made. Use self-hosting for confidential files. The original service is unchanged, and the browser regression intercepts submission rather than sending any test document to the public service. Real hosted conversion and a future direct response integration remain to be verified.

## Large-format poster PDF (PrintScale integration)
Choose **Poster PDF** to split a PNG, JPEG or WebP into measured A4 or Letter sheets, with margins, overlap, optional aspect-ratio lock and a sheet grid preview. Download a tiled PDF or append its sheets to the current editor document (undoable). The PDF uses exact millimetre-to-point page dimensions and clips one shared raster image per sheet. Images are converted to JPEG (maximum 16 megapixels for the output raster, white background); this is not a lossless or vector workflow. Print at actual size, check the 50 mm calibration line, and account for printer margins. Maximum 20 MiB input, 40 megapixels decoded, 100 sheets. Local and offline after the existing editor cache is ready; real printer checks pending.

## Document workspace
The start screen groups PDF opening, scanning, conversion and poster tools. The compact header's Document tools dialog is available while editing. Export selected pages accepts comma-separated page numbers and ascending ranges, deduplicates in first-occurrence order, preserves annotations and does not change the editor's current page order. Invalid/out-of-range entries block export. The conversion card explicitly labels online upload; all other local workflows retain their existing privacy boundaries.

## Searchable scan handoff
PocketScan's editable reviewed text now travels inside the generated PDF rather than as separate metadata. Paperwork's append and export retain that text layer. It is approximate reading order, not a word-aligned OCR overlay; unsupported characters must be corrected or exported image-only. Visual whiteout cannot securely remove either hidden OCR text or original content. Browser regression covers the actual PDF text through the handoff and export. CI and physical device verification pending.

## Share selected pages with DeviceBridge
From Document tools, select the desired page range and press Share selected pages via DeviceBridge. The official Paperwork site opens the existing DeviceBridge origin and waits for a compatible tab to acknowledge the request. The same edited PDF export engine creates a size-bounded local PDF (64 MiB); a one-shot cross-origin browser message transfers its bytes directly to the other tab. DeviceBridge requires a separate queue confirmation and explicit peer transfer. No file data or room credentials go in the URL or to the signaling server. If the target does not support the handshake, the user can save and select the PDF manually. This feature requires the integrated DeviceBridge service to be deployed; existing Render service has not been changed. Browser regression uses virtual production origins and local fixtures only.

## Direct Word conversion (integration preview)
Choose Convert and add to editor on the official Paperwork origin. The browser first queries an origin-restricted capability endpoint without file data. If compatible, the explicit click uploads the selected document to the existing converter with no credentials; the returned PDF is streamed under a 64 MiB limit, validated, and appended locally. No automatic retry or fallback upload. The separate Upload and download PDF option remains available. A failed response after upload may mean the document reached the service. The existing hosted converter must be migrated before direct conversion works online; the UI regression uses synthetic responses and the API suite exercises real LibreOffice conversion.

## Open PDFs received through DeviceBridge
The official editor accepts a one-shot, origin- and window-checked PDF handoff from DeviceBridge, up to 64 MiB. The new tab displays a review dialog before opening; discard leaves the editor empty. It uses the existing append and PDF validation path, and exports normally. No automatic upload or persistence. The DeviceBridge hosted migration remains necessary for the reverse action to be available online.

The reverse handoff initializes its review dialog before loading the PDF engine and retries readiness probes. The exact opening window, origin and random request ID must all match. If the opener is unavailable, use the manual download fallback. The request ID travels in the URL fragment and is removed using window.history (separate from the editor undo stack). The user must approve opening. Regression verification pending.

## Blind colour palette reports
Review a bounded palette handoff from Blind and generate an A4 report locally with 9 swatches per page, names, searchable HEX/RGB values and page numbers. Standard-font names are searchable; unsupported names use a small raster image. The normal PDF editor opens the result for export, annotation and undo. Same-origin exact opener and request ID are checked; all palette data is validated. Maximum 500 colours. No external conversion service needed.

## OCR on existing scanned PDFs
Open an image-only PDF, choose Document tools → Recognize current page, run local English recognition and review the result before applying. Paperwork reuses the integrity-pinned PocketScan OCR packages, built into its own service-worker scope. After the offline assets are installed, recognition works without a network connection. Original pages are copied, not rasterized in the output. On export a standard-font invisible text layer is added with approximate reading-order placement, not word alignment. Pages with existing extractable text are refused to avoid duplication. Recognition reads the original page rather than editor annotations, and is disabled when annotations exist. Applied text is editor state, supports undo/redo and removal, and travels with the page across export/share. Limits: one page at a time, render up to 2,200 pixels on long edge, 5 MP, 20,000 characters and 500 lines. Unsupported font characters need manual correction. Whiteout and visual editing do not remove hidden text; this is not secure redaction. No document upload. CI exercises real image-only PDF recognition, reviewed text export, unchanged page image, undo/redo, removal and duplicate prevention.

## Batch OCR
Choose Recognize multiple pages in Document tools, select up to eight pages per batch, and run local English OCR with one reusable worker. Already-searchable, annotated or previously OCR-applied pages are skipped. Stop after current page leaves completed results for review; no document mutation occurs during recognition. Each result must be explicitly approved, and editing clears that approval. All approved text is validated before a single undoable commit. Unapproved or failed pages are unchanged. Same rendering, text and font bounds as current-page OCR; offline assets must be installed. Hidden text is not secure redaction. Real browser regression covers mixed scanned/searchable pages, review, invalid-character atomic rejection and undo.

## Offline English OCR
Paperwork's build independently verifies the existing PocketScan lock's package archives and stages OCR runtime files and licenses under vendor/ocr. The asset manifest fingerprints both locks and the runtime bytes. Its service worker precaches these files with the existing PDF shell; this adds a one-time cache/storage cost but no new dependency or service. Both OCR dialogs report whether the required assets are cached. Reconnect if browser storage was cleared or installation incomplete. CI compares release assets byte-for-byte with PocketScan and tests first-ever single-page and batch OCR in a fresh browser context after going offline, without opening PocketScan. No PDF files or recognized text are cached by the service worker.

## Permanent redaction copy (image-only)
Use Redact area to draw black masks, then Document tools → Export redacted copy. All pages are reconstructed in a fresh PDF from rendered opaque pixels, with annotations composited first and redaction masks drawn last using outward pixel rounding. The original PDF objects, OCR layers, links, form fields, attachments and metadata are not copied. Ordinary save, extract, range export and direct share are blocked whenever any redaction mark remains. Undo or remove marks to return to normal editing. Confirm that all sensitive regions are covered and review the downloaded copy before sharing. This deliberately sacrifices selectable text, vector quality and interactivity; it is not a general document sanitization guarantee. Information outside marked regions remains visible; whiteout is not a redaction mark. Limits: 40 pages, 8 MP per page, 100 MP total, 64 MiB output. No upload. Browser regression inspects real PDF structure, checks black pixel coverage, absence of original text/metadata, retained visible content and undo. CI pending.
