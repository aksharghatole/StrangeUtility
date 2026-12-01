"""Exercise actual Paperwork and DeviceBridge UI on isolated virtual production origins."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, unquote
import mimetypes
from playwright.sync_api import sync_playwright, expect
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[3]
PAPER = "https://aksharghatole.github.io/StrangeUtility/apps/paperwork/"
BRIDGE = "https://devicebridge-4ncq.onrender.com/"

def main():
    with TemporaryDirectory() as temp, sync_playwright() as p:
        sample = Path(temp) / "sample.pdf"
        pdf = canvas.Canvas(str(sample))
        pdf.drawString(30, 700, "Share test document")
        pdf.showPage()
        pdf.save()
        browser = p.chromium.launch()
        context = browser.new_context(service_workers="block", accept_downloads=True)
        requests = []
        def serve(route):
            u = urlsplit(route.request.url)
            requests.append((route.request.method, u.hostname, u.path))
            if route.request.method != "GET":
                return route.abort()
            if u.hostname == "aksharghatole.github.io" and u.path.startswith("/StrangeUtility/apps/paperwork/"):
                base = ROOT / "apps/paperwork"
                relative = unquote(u.path.removeprefix("/StrangeUtility/apps/paperwork/")) or "index.html"
            elif u.hostname == "aksharghatole.github.io" and u.path.startswith("/StrangeUtility/apps/blind/"):
                base = ROOT / "apps/blind"
                relative = unquote(u.path.removeprefix("/StrangeUtility/apps/blind/")) or "index.html"
            elif u.hostname == "devicebridge-4ncq.onrender.com":
                base = ROOT / "apps/devicebridge/public"
                relative = unquote(u.path.lstrip("/")) or "index.html"
            else:
                return route.abort()
            path = (base / relative).resolve()
            if not path.is_relative_to(base.resolve()) or not path.is_file():
                return route.fulfill(status=404, body="Not found")
            kind = "text/javascript" if path.suffix in (".js", ".mjs") else mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            return route.fulfill(path=str(path), content_type=kind)
        context.route("**/*", serve)
        page = context.new_page()
        page.goto(PAPER)
        expect(page.locator("#status")).to_contain_text("Ready", timeout=90000)
        page.locator("#file").set_input_files(str(sample))
        expect(page.locator("#count")).to_have_text("1")
        page.locator("#documentTools").click()
        with page.expect_popup() as opened:
            page.locator("#shareRange").click()
        receiver = opened.value
        expect(receiver.locator("#handoffStatus")).to_contain_text("paperwork-selected.pdf", timeout=90000)
        expect(page.locator("#status")).to_contain_text("PDF ready for review", timeout=90000)
        assert receiver.evaluate("queued.length") == 0
        receiver.locator("#acceptHandoff").click()
        assert receiver.evaluate("queued.length") == 1
        assert receiver.evaluate("queued[0].name") == "paperwork-selected.pdf"
        assert receiver.evaluate("async () => new TextDecoder().decode(await queued[0].slice(0,5).arrayBuffer())") == "%PDF-"
        assert not any(path.startswith("/api/") for _,_,path in requests), requests
        # Repeating the handoff opens a fresh receiver; discarding leaves no queued file.
        page.locator("#documentTools").click()
        with page.expect_popup() as opened:
            page.locator("#shareRange").click()
        other = opened.value
        expect(other.locator("#acceptHandoff")).to_be_enabled(timeout=90000)
        other.locator("#discardHandoff").click()
        expect(other.locator("#paperworkHandoff")).to_be_hidden()
        assert other.evaluate("queued.length") == 0
        assert all(method == "GET" for method,_,_ in requests), requests
        blind = context.new_page()
        blind.goto("https://aksharghatole.github.io/StrangeUtility/apps/blind/")
        blind.locator("#manualHex").fill("#ABCDEF")
        blind.locator("#lookup").click()
        blind.locator("#save").click()
        blind.locator("#paletteTransfer summary").click()
        with blind.expect_popup() as opened:
            blind.locator("#sharePalette").click()
        palette = opened.value
        expect(palette.locator("#handoffTitle")).to_have_text("Palette from Blind")
        expect(palette.locator("#acceptHandoff")).to_be_enabled(timeout=90000)
        expect(blind.locator("#backupStatus")).to_contain_text("Palette ready for review")
        assert palette.evaluate("queued.length") == 0
        palette.locator("#acceptHandoff").click()
        data = palette.evaluate("async () => JSON.parse(await queued[0].text())")
        assert data["format"] == "colour-lens-palette" and data["colours"][0]["hex"] == "#ABCDEF"
        assert palette.evaluate("queued[0].name") == "blind-palette.json"
        assert not any(path.startswith("/api/") for _,_,path in requests), requests
        browser.close()
        print("Paperwork-to-DeviceBridge local PDF handoff and explicit queue approval passed.")

if __name__ == "__main__":
    main()
