"""Browser-only checks with synthetic colours and Chromium's fake camera."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from PIL import Image
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[3]
KEY = "strangeutility.blind.palette.v1"


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    url = origin + "/apps/blind/"
    try:
        with TemporaryDirectory() as directory, sync_playwright() as p:
            folder = Path(directory)
            photo = folder / "red.png"
            Image.new("RGB", (80, 80), (255, 0, 0)).save(photo)
            transparent = folder / "transparent.png"
            Image.new("RGBA", (80, 80), (0, 0, 0, 0)).save(transparent)
            browser = p.chromium.launch(args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
            context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, accept_downloads=True)
            context.grant_permissions(["camera"], origin=origin)
            page = context.new_page()
            page.goto(origin + "/")
            page.evaluate("""() => localStorage.setItem('colour-lens', JSON.stringify([
                {hex:'#112233',name:'Legacy sample',date:'2026-01-01'},
                {hex:'invalid',name:'Invalid'}
            ]))""")
            page.goto(url)
            suite = page.get_by_role("navigation", name="StrangeUtility products")
            expect(suite).to_be_visible()
            expect(suite.get_by_role("link")).to_have_count(3)
            assert suite.evaluate("el => el.scrollWidth <= el.clientWidth")
            expect(page.locator("#saved")).to_contain_text("Legacy sample")
            assert page.evaluate("(key) => JSON.parse(localStorage.getItem(key)).length", KEY) == 1
            assert page.evaluate("JSON.parse(localStorage.getItem('colour-lens')).length") == 2
            page.evaluate("""() => {
                window.spoken = [];
                speechSynthesis.speak = utterance => spoken.push(utterance.text);
                speechSynthesis.cancel = () => {};
            }""")
            expect(page.locator("#sampleState")).to_contain_text("No current colour")
            for selector in ["#speak", "#save", "#copyAll", "#captureFg", "#captureBg", "#setGarmentA", "#setGarmentB", "#assistSpeak", "[data-code=hex]"]:
                expect(page.locator(selector)).to_be_disabled()
            page.evaluate("speakColour()")
            assert page.evaluate("spoken.length") == 0
            page.locator("#manualHex").fill("#0F0")
            page.locator("#lookup").click()
            expect(page.locator("#hex")).to_have_text("#00FF00", ignore_case=True)
            expect(page.locator("#sampleState")).to_contain_text("Manual colour")
            page.locator("#speak").click()
            assert page.evaluate("spoken.length") == 1
            page.locator("#save").click()
            expect(page.locator("#count")).to_have_text("(2)")
            page.locator("#save").click()
            expect(page.locator("#count")).to_have_text("(2)")
            page.locator("#savedSearch").fill("Legacy")
            expect(page.locator("#saved .saved-item")).to_have_count(1)
            page.locator("#savedSearch").fill("")
            with page.expect_download() as downloaded:
                page.locator("#export").click()
            output = folder / "palette.csv"
            downloaded.value.save_as(str(output))
            with output.open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            assert {row["HEX"].upper() for row in rows} == {"#00FF00", "#112233"}
            page.locator("#paletteTransfer summary").click()
            page.locator("#makeBackup").click()
            backup = page.locator("#backupText").input_value()
            import json
            data = json.loads(backup)
            assert data["version"] == 1 and len(data["colours"]) == 2
            with page.expect_download() as json_download:
                page.locator("#downloadPalette").click()
            json_path = folder / "backup.json"
            json_download.value.save_as(str(json_path))
            assert json.loads(json_path.read_text()) == data
            page.locator("#paletteImport").set_input_files(str(json_path))
            expect(page.locator("#backupStatus")).to_contain_text("Loaded 2 colours for review")
            expect(page.locator("#count")).to_have_text("(2)")
            page.locator("#paletteImport").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b"{}"})
            expect(page.locator("#backupStatus")).to_contain_text("Existing colours unchanged")
            data["colours"].extend([
                {"hex": "#00ff00", "name": "Duplicate"},
                {"hex": "#abcdef", "name": "=Unsafe formula", "date": "2026-01-01"},
            ])
            page.locator("#backupText").fill(json.dumps(data))
            page.locator("#restoreBackup").click()
            expect(page.locator("#backupStatus")).to_contain_text("Restored 1 colour; 3 duplicates skipped")
            expect(page.locator("#count")).to_have_text("(3)")
            page.locator("#restoreBackup").click()
            expect(page.locator("#backupStatus")).to_have_text("No new colours to restore.")
            data["colours"].extend([{"hex": "#123456", "name": "Valid"}, {"hex": "invalid", "name": "Bad"}])
            page.locator("#backupText").fill(json.dumps(data))
            page.locator("#restoreBackup").click()
            expect(page.locator("#backupStatus")).to_contain_text("Existing colours unchanged")
            expect(page.locator("#count")).to_have_text("(3)")
            with page.expect_download() as downloaded:
                page.locator("#export").click()
            downloaded.value.save_as(str(output))
            with output.open(encoding="utf-8", newline="") as handle:
                assert any(row["Name"] == "'=Unsafe formula" for row in csv.DictReader(handle))
            expect(page.locator("#contrastResult")).to_contain_text("21.000:1 · Pass")
            page.locator("#contrastFg").fill("#AAAAAA")
            expect(page.locator("#contrastResult")).to_contain_text("Fail selected target")
            expect(page.locator("#applyContrast")).to_be_visible()
            page.locator("#applyContrast").click()
            expect(page.locator("#contrastResult")).to_contain_text("Pass selected target")
            page.locator("#contrastFg").fill("#777777")
            page.locator("#contrastBg").fill("#777777")
            page.locator("#contrastTarget").select_option("7")
            expect(page.locator("#contrastSuggestionText")).to_contain_text("No black/white blend")
            expect(page.locator("#applyContrast")).to_be_hidden()
            page.locator("#contrastFg").fill("invalid")
            expect(page.locator("#contrastResult")).to_have_text("Enter both colours as #RRGGBB.")
            expect(page.locator("#speakContrast")).to_be_disabled()
            page.locator("#contrastBg").fill("#FFFFFF")
            page.locator("#contrastTarget").select_option("4.5")
            page.locator("#captureFg").click()
            expect(page.locator("#contrastFg")).to_have_value("#00FF00")
            page.locator("#swapContrast").click()
            expect(page.locator("#contrastBg")).to_have_value("#00FF00")
            page.locator("#photo").set_input_files(str(photo))
            expect(page.locator("#status")).to_contain_text("Photo loaded")
            expect(page.locator("#hex")).to_have_text("#FF0000", ignore_case=True)
            page.locator("#extract").click()
            expect(page.locator("#palette .chip")).to_have_count(1)
            page.locator("#assistMode").select_option("deutan")
            page.locator("#assistFilter").click()
            expect(page.locator("#assistFilter")).to_have_attribute("aria-pressed", "true")
            expect(page.locator("#hex")).to_have_text("#FF0000", ignore_case=True)
            page.locator("#setGarmentA").click()
            page.locator("#manualHex").fill("#0000FF")
            page.locator("#lookup").click()
            page.locator("#setGarmentB").click()
            expect(page.locator("#speakOutfit")).to_be_enabled()
            expect(page.locator("#outfitResult")).to_contain_text("Brightness contrast")
            page.locator("#photo").set_input_files(str(transparent))
            expect(page.locator("#sampleState")).to_contain_text("Transparent area")
            expect(page.locator("#speak")).to_be_disabled()
            expect(page.locator("#save")).to_be_disabled()
            expect(page.locator("#captureFg")).to_be_disabled()
            expect(page.locator("#setGarmentA")).to_be_disabled()
            expect(page.locator("#speakOutfit")).to_be_enabled()
            page.locator("#autoSpeak").check()
            page.evaluate("speakColour(true)")
            assert page.evaluate("spoken.length") == 1
            page.locator("#autoSpeak").uncheck()
            page.locator("#clearView").click()
            expect(page.locator("#sampleState")).to_contain_text("Image cleared")
            page.evaluate("""() => {
                window.originalGetUserMedia = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
                navigator.mediaDevices.getUserMedia = async () => { throw new DOMException('Denied','NotAllowedError'); };
            }""")
            page.locator("#camera").click()
            expect(page.locator("#status")).to_contain_text("Permission denied")
            expect(page.locator("#speak")).to_be_disabled()
            page.evaluate("() => { navigator.mediaDevices.getUserMedia = originalGetUserMedia; }")
            page.locator("#camera").click()
            expect(page.locator("#camera")).to_have_text("Stop camera", timeout=20000)
            expect(page.locator("#freeze")).to_be_enabled()
            expect(page.locator("#sampleState")).to_contain_text("Camera sample", timeout=15000)
            page.locator("#freeze").click()
            expect(page.locator("#status")).to_contain_text("Camera frame frozen")
            expect(page.locator("#camera")).to_have_text("Open camera")
            # Simulate the visibility transition deterministically, with real fake-camera tracks.
            page.evaluate("""() => {
                window.setBackground = hidden => {
                    Object.defineProperty(document, 'hidden', { configurable: true, value: hidden });
                    document.dispatchEvent(new Event('visibilitychange'));
                };
            }""")
            page.evaluate("setBackground(true)")
            expect(page.locator("#stageLabel")).to_have_text("Still image")
            page.evaluate("setBackground(false)")
            page.locator("#camera").click()
            expect(page.locator("#camera")).to_have_text("Stop camera", timeout=20000)
            page.evaluate("""() => {
                window.testTracks = document.querySelector('video').srcObject.getTracks();
                setBackground(true);
            }""")
            expect(page.locator("#camera")).to_have_text("Open camera")
            expect(page.locator("#stageLabel")).to_have_text("Ready")
            expect(page.locator("#status")).to_contain_text("Camera stopped in background")
            expect(page.locator("#speak")).to_be_disabled()
            expect(page.locator("#sampleState")).to_contain_text("Camera stopped in background")
            assert page.evaluate("testTracks.every(track => track.readyState === 'ended')")
            page.evaluate("setBackground(false)")
            assert page.evaluate("document.querySelector('video').srcObject === null")
            # Permission may resolve after the tab was hidden; never attach that stream.
            page.evaluate("""() => {
                const devices = navigator.mediaDevices;
                const original = devices.getUserMedia.bind(devices);
                devices.getUserMedia = async options => {
                    const incoming = await original(options);
                    window.pendingTracks = incoming.getTracks();
                    return new Promise(resolve => { window.resolveCamera = () => resolve(incoming); });
                };
            }""")
            page.locator("#camera").click()
            page.wait_for_function("typeof window.resolveCamera === 'function'")
            expect(page.locator("#sampleState")).to_contain_text("Waiting for camera permission")
            expect(page.locator("#speak")).to_be_disabled()
            page.evaluate("setBackground(true)")
            page.evaluate("setBackground(false)")
            page.evaluate("resolveCamera()")
            page.wait_for_function("pendingTracks.every(track => track.readyState === 'ended')")
            expect(page.locator("#camera")).to_have_text("Open camera")
            assert page.evaluate("document.querySelector('video').srcObject === null")
            page.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30000)
            assert page.evaluate("navigator.serviceWorker.controller.scriptURL").endswith("/apps/blind/sw.js")
            assert page.evaluate("caches.keys().then(keys => keys.includes('strangeutility-blind-v9'))")
            context.set_offline(True)
            page.reload(wait_until="load")
            expect(page.locator("#count")).to_have_text("(3)")
            page.locator("#manualHex").fill("#ABCDEF")
            page.locator("#lookup").click()
            expect(page.locator("#hex")).to_have_text("#ABCDEF", ignore_case=True)
            expect(page.locator("#contrastResult")).to_contain_text("21.000:1 · Pass")
            page.locator("#contrastFg").fill("#AAAAAA")
            page.locator("#applyContrast").click()
            expect(page.locator("#contrastResult")).to_contain_text("Pass selected target")
            context.set_offline(False)
            page.goto(origin + "/")
            assert page.evaluate("navigator.serviceWorker.controller === null")
            context.close()
            browser.close()
            print("Blind synthetic photo, palette migration, CSV, assistance, clothing, simulated camera and offline checks passed.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
