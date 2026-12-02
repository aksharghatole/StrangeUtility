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
        context.on('page', lambda tab: tab.on('pageerror', lambda error: print('HANDOFF PAGE ERROR:', error, flush=True)))
        context.add_init_script("window.handoffInitial = {url: location.href, opener: !!window.opener};")
        requests = []
        conversion = {"supported": False, "posts": 0, "valid": True}
        def serve(route):
            u = urlsplit(route.request.url)
            requests.append((route.request.method, u.hostname, u.path))
            if u.hostname == "word-to-pdf-b4dr.onrender.com":
                headers = {"access-control-allow-origin": "https://aksharghatole.github.io"}
                if u.path == "/api/paperwork-capabilities":
                    return route.fulfill(status=200 if conversion["supported"] else 404, headers=headers, json={"paperwork_direct_conversion": 1, "max_upload_bytes": 20971520})
                if u.path == "/api/convert" and route.request.method == "OPTIONS":
                    return route.fulfill(status=200, headers={**headers, "access-control-allow-methods": "POST", "access-control-allow-headers": "content-type"})
                if u.path == "/api/convert" and route.request.method == "POST":
                    conversion["posts"] += 1
                    return route.fulfill(status=200, headers=headers, content_type="application/pdf", body=sample.read_bytes() if conversion["valid"] else b"not a PDF")
                return route.abort()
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
        # Reverse palette handoff: use a retained fixture, keep existing saved colours.
        palette.evaluate("""() => {
          document.querySelector('#workspace').hidden=false;document.querySelector('#welcome').hidden=true;
          const data={format:'colour-lens-palette',version:1,colours:[{hex:'#ABCDEF',name:'Duplicate'},{hex:'#102030',name:'New colour'}]};
          const file=new File([JSON.stringify(data)],'blind-palette.json',{type:'application/json'});
          const a=activity(file.name,'Received palette fixture');a.fileBlob=file;a.fileName=file.name;finish(a,'Received');addBlindAction(a);
        }""")
        with palette.expect_popup() as opened:
            palette.get_by_role("button",name="Review in Blind",exact=True).click()
        review=opened.value
        expect(review.locator("#receivedPaletteStatus")).to_contain_text("2 colours",timeout=90000)
        expect(review.locator("#count")).to_have_text("(1)")
        review.locator("#reviewReceivedPalette").click()
        expect(review.locator("#backupStatus")).to_contain_text("Received backup ready")
        expect(review.locator("#count")).to_have_text("(1)")
        review.locator("#restoreBackup").click()
        expect(review.locator("#count")).to_have_text("(2)")
        expect(review.locator("#backupStatus")).to_contain_text("Restored 1 colour; 1 duplicates skipped")
        with palette.expect_popup() as opened:
            palette.get_by_role("button",name="Review in Blind",exact=True).click()
        discard_palette=opened.value
        expect(discard_palette.locator("#reviewReceivedPalette")).to_be_enabled(timeout=90000)
        discard_palette.locator("#discardReceivedPalette").click()
        expect(discard_palette.locator("#receivedPaletteDialog")).to_be_hidden()
        expect(discard_palette.locator("#count")).to_have_text("(2)")
        palette.evaluate("""() => {
          const file=new File(['{}'],'invalid.json',{type:'application/json'});
          const a=activity(file.name,'Invalid fixture');a.fileBlob=file;a.fileName=file.name;finish(a,'Received');addBlindAction(a);
        }""")
        with palette.expect_popup() as opened:
            palette.locator("#activity .item").filter(has_text="invalid.json").get_by_role("button",name="Review in Blind",exact=True).click()
        invalid=opened.value
        expect(invalid.locator("#receivedPaletteStatus")).to_contain_text("Unsupported backup format",timeout=90000)
        expect(invalid.locator("#reviewReceivedPalette")).to_be_disabled()
        expect(invalid.locator("#count")).to_have_text("(2)")
        assert not any(path.startswith("/api/") for _,_,path in requests), requests
        # Generate a real, searchable colour report from the restored palette.
        with review.expect_popup() as opened:
            review.locator("#paletteReport").click()
        report=opened.value
        expect(report.locator("#paletteReportStatus")).to_contain_text("2 saved colours",timeout=90000)
        expect(report.locator("#count")).to_have_text("0")
        report.locator("#createPaletteReport").click()
        expect(report.locator("#paletteReportDialog")).to_be_hidden(timeout=60000)
        expect(report.locator("#count")).to_have_text("1")
        with report.expect_download(timeout=60000) as downloaded:
            report.locator("#export").click()
        from pypdf import PdfReader
        result=PdfReader(downloaded.value.path())
        assert len(result.pages)==1
        text=result.pages[0].extract_text()
        assert "#ABCDEF" in text and "#102030" in text and "RGB 16, 32, 48" in text and "New colour" in text
        assert "/XObject" in result.pages[0]["/Resources"] or "/Font" in result.pages[0]["/Resources"]
        with review.expect_popup() as opened:
            review.locator("#paletteReport").click()
        discarded_report=opened.value
        expect(discarded_report.locator("#createPaletteReport")).to_be_enabled(timeout=90000)
        discarded_report.locator("#discardPaletteReport").click()
        expect(discarded_report.locator("#count")).to_have_text("0")
        assert not any(path.startswith("/api/") for _,_,path in requests), requests
        # Exercise the reverse handoff with a retained received-file fixture.
        # Actual WebRTC transfer/verification is covered by the DeviceBridge browser suite.
        receiver.evaluate("""async () => {
          document.querySelector('#workspace').hidden=false;document.querySelector('#welcome').hidden=true;
          const file=queued[0], a=activity(file.name,'Received fixture');
          a.fileBlob=file;a.fileName=file.name;finish(a,'Received');
          addPaperworkAction(a);
        }""")
        with receiver.expect_popup() as opened:
            receiver.get_by_role("button", name="Open in Paperwork", exact=True).click()
        editor=opened.value
        try:
            expect(editor.locator("#receivedPDFDialog")).to_be_visible(timeout=30000)
        except AssertionError:
            print("REVERSE HANDOFF DIAGNOSTICS", editor.url, editor.evaluate("window.handoffInitial"), editor.locator("#status").inner_text(), receiver.evaluate("outgoingPDF && {id:outgoingPDF.id, ready:outgoingPDF.ready, sent:outgoingPDF.sent, closed:outgoingPDF.popup.closed}"), flush=True)
            raise
        assert editor.evaluate("window.handoffInitial.opener") is True
        assert '#devicebridge-open=' in editor.evaluate("window.handoffInitial.url")
        assert editor.evaluate("location.hash === '' && !new URL(location.href).searchParams.has('devicebridge-open')")
        expect(editor.locator("#receivedPDFStatus")).to_contain_text("paperwork-selected.pdf",timeout=90000)
        expect(editor.locator("#openReceivedPDF")).to_be_enabled(timeout=30000)
        expect(editor.locator("#count")).to_have_text("0")
        editor.locator("#openReceivedPDF").click()
        expect(editor.locator("#receivedPDFDialog")).to_be_hidden(timeout=60000)
        expect(editor.locator("#count")).to_have_text("1")
        with editor.expect_download(timeout=60000) as downloaded:
            editor.locator("#export").click()
        from pypdf import PdfReader
        assert "Share test document" in PdfReader(downloaded.value.path()).pages[0].extract_text()
        # Browser URL cleanup must not interfere with the editor undo stack.
        editor.locator("#undo").click()
        expect(editor.locator("#count")).to_have_text("0")
        editor.locator("#redo").click()
        expect(editor.locator("#count")).to_have_text("1")
        with receiver.expect_popup() as opened:
            receiver.get_by_role("button", name="Open in Paperwork", exact=True).click()
        discarded=opened.value
        expect(discarded.locator("#openReceivedPDF")).to_be_enabled(timeout=90000)
        discarded.locator("#discardReceivedPDF").click()
        expect(discarded.locator("#receivedPDFDialog")).to_be_hidden()
        expect(discarded.locator("#count")).to_have_text("0")
        assert not any(path.startswith("/api/") for _,_,path in requests), requests
        # Use synthetic responses for UI tests; real conversion and CORS are tested by the backend suite.
        page.locator("#documentTools").click()
        page.locator("#convertWord").click()
        page.locator("#wordFile").set_input_files({"name":"fixture.txt","mimeType":"text/plain","buffer":b"synthetic document"})
        page.locator("#directConvert").click()
        expect(page.locator("#convertStatus")).to_contain_text("No document uploaded.", timeout=30000)
        assert conversion["posts"] == 0
        conversion["supported"] = True
        conversion["valid"] = False
        page.locator("#directConvert").click()
        expect(page.locator("#convertStatus")).to_contain_text("not a PDF", timeout=30000)
        assert conversion["posts"] == 1
        expect(page.locator("#count")).to_have_text("1")
        conversion["valid"] = True
        page.locator("#directConvert").click()
        expect(page.locator("#convertDialog")).to_be_hidden(timeout=30000)
        expect(page.locator("#count")).to_have_text("2")
        assert conversion["posts"] == 2
        page.locator("#undo").click()
        expect(page.locator("#count")).to_have_text("1")
        browser.close()
        print("Paperwork-to-DeviceBridge local PDF handoff and explicit queue approval passed.")

if __name__ == "__main__":
    main()
