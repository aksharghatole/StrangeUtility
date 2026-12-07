"""Real PDF engine browser test. No mocked PDF libraries or private documents."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas


ROOT = Path(__file__).resolve().parents[3]


def fixture(path, labels):
    pdf = canvas.Canvas(str(path), pagesize=(420, 560))
    for label in labels:
        pdf.setFont("Helvetica", 20)
        pdf.drawString(40, 480, label)
        pdf.showPage()
    pdf.save()


def ready(page, url):
    page.goto(url)
    expect(page.locator("#status")).to_contain_text("Ready", timeout=90000)


def open_pdf(page, path):
    page.locator("#file").set_input_files(str(path))
    expect(page.locator("#pdfcanvas")).to_have_css("visibility", "visible", timeout=60000)
    expect(page.locator("#export")).to_be_enabled()


def wait_render(page, position):
    expect(page.locator("#position")).to_have_text(position)
    expect(page.locator("#pdfcanvas")).to_have_css("visibility", "visible", timeout=60000)


def main():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}/apps/paperwork/"
    try:
        with TemporaryDirectory() as directory, sync_playwright() as p:
            folder = Path(directory)
            original = folder / "sample.pdf"
            extra = folder / "extra.pdf"
            fixture(original, ["First page", "Second page"])
            fixture(extra, ["Third page"])
            browser = p.chromium.launch()
            desktop = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
            page = desktop.new_page()
            outgoing = []
            page.on("request", lambda req: outgoing.append((req.method, req.url)))
            page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(url.split('/apps/')[0] + '/') else route.abort())
            ready(page, url)
            expect(page.locator("#quickScan")).to_be_visible()
            expect(page.locator("#quickConvert")).to_be_visible()
            page.locator("#quickPoster").click()
            expect(page.locator("#posterDialog")).to_be_visible()
            page.locator("#posterClose").click()
            page.locator("#quickTools").click()
            expect(page.locator("#exportRange")).to_be_disabled()
            page.locator("#closeWorkspaceTools").click()
            open_pdf(page, original)
            wait_render(page, "1 / 2")
            # A suite link opens a fresh tab without unloading the in-memory PDF.
            peer = "https://aksharghatole.github.io/StrangeUtility/apps/blind/"
            desktop.route(peer, lambda route: route.fulfill(status=200, content_type="text/html", body="<title>Navigation test</title>"))
            with desktop.expect_page() as opened:
                page.get_by_role("navigation", name="StrangeUtility products").get_by_role("link", name="Blind (opens in new tab)").click()
            popup = opened.value
            popup.wait_for_load_state()
            assert popup.url == peer
            assert popup.evaluate("window.opener === null")
            popup.close()
            wait_render(page, "1 / 2")
            expect(page.locator("#count")).to_have_text("2")
            page.locator("#documentTools").click()
            expect(page.locator("#workspaceSummary")).to_contain_text("2 pages")
            page.locator("#pageRange").fill("3")
            expect(page.locator("#exportRange")).to_be_disabled()
            page.locator("#pageRange").fill("2, 1, 2")
            expect(page.locator("#rangeStatus")).to_contain_text("2 pages selected")
            with page.expect_download(timeout=60000) as range_download:
                page.locator("#exportRange").click()
            range_file=folder / "range.pdf"
            range_download.value.save_as(str(range_file))
            range_pdf=PdfReader(str(range_file))
            assert len(range_pdf.pages)==2
            assert "Second page" in range_pdf.pages[0].extract_text()
            assert "First page" in range_pdf.pages[1].extract_text()
            expect(page.locator("#count")).to_have_text("2")
            page.locator("#fitSelect").select_option("actual")
            expect(page.locator("#zoom")).to_have_value("100")
            page.locator("#plus").click()
            expect(page.locator("#zoom")).to_have_value("120")
            page.locator("#fitSelect").select_option("page")
            page.locator('[data-tool="text"]').click()
            page.locator("#marks").click(position={"x": 100, "y": 150})
            expect(page.locator("#textdialog")).to_be_visible()
            page.locator("#textvalue").fill("Test overlay")
            page.locator("#confirmText").click()
            expect(page.locator("#marks g")).to_have_count(1)
            page.locator("#undo").click()
            expect(page.locator("#marks g")).to_have_count(0)
            page.locator("#redo").click()
            expect(page.locator("#marks g")).to_have_count(1)
            page.locator('[data-tool="select"]').click()
            page.locator("#next").click()
            wait_render(page, "2 / 2")
            page.locator("#up").click()
            wait_render(page, "1 / 2")
            page.locator("#rotate").click()
            page.locator("#duplicate").click()
            wait_render(page, "2 / 3")
            page.locator("#remove").click()
            expect(page.locator("#count")).to_have_text("2")
            with page.expect_file_chooser() as chooser:
                page.locator("#add").click()
            chooser.value.set_files(str(extra))
            wait_render(page, "3 / 3")
            with page.expect_download(timeout=60000) as download:
                page.locator("#export").click()
            exported = folder / "export.pdf"
            download.value.save_as(str(exported))
            result = PdfReader(str(exported))
            assert len(result.pages) == 3
            assert "Second page" in result.pages[0].extract_text()
            assert result.pages[0].rotation == 90
            assert "First page" in result.pages[1].extract_text()
            assert len(result.pages[1].images) >= 1, "Overlay should be rasterized into exported page"
            assert "Third page" in result.pages[2].extract_text()
            expect(page.locator("#export")).to_be_enabled()
            with page.expect_download(timeout=60000) as extracted:
                page.locator("#extract").click()
            single = folder / "single.pdf"
            extracted.value.save_as(str(single))
            assert len(PdfReader(str(single)).pages) == 1
            scan_photo = folder / "scan.png"
            Image.new("RGB", (240, 320), (245, 240, 230)).save(scan_photo)
            page.locator("#documentTools").click()
            page.locator("#scan").click()
            frame = page.frame_locator("#scanFrame")
            expect(frame.locator("#sendPaperwork")).to_be_hidden()
            frame.locator("#files").set_input_files(str(scan_photo))
            expect(frame.locator("#pages .page")).to_have_count(1)
            expect(frame.locator("#sendPaperwork")).to_be_visible()
            frame.locator("#mode").select_option("gray")
            frame.locator("#apply").click()
            frame.locator("#text").fill("Reviewed scan text")
            expect(frame.locator("#searchable")).to_be_checked()
            frame.locator("#sendPaperwork").click()
            expect(page.locator("#scanDialog")).to_be_hidden(timeout=90000)
            wait_render(page, "4 / 4")
            with page.expect_download(timeout=60000) as scan_download:
                page.locator("#export").click()
            scan_export = folder / "scan-merged.pdf"
            scan_download.value.save_as(str(scan_export))
            scan_result = PdfReader(str(scan_export))
            assert len(scan_result.pages) == 4
            assert "Third page" in scan_result.pages[2].extract_text()
            assert len(scan_result.pages[3].images) >= 1
            assert "Reviewed scan text" in scan_result.pages[3].extract_text()
            page.locator("#undo").click()
            expect(page.locator("#count")).to_have_text("3")
            page.locator("#redo").click()
            expect(page.locator("#count")).to_have_text("4")
            # Verify the explicit server handoff without uploading any test file to a public service.
            page.locator("#documentTools").click()
            page.locator("#convertWord").click()
            expect(page.locator("#convertDialog")).to_be_visible()
            expect(page.locator("#sendConvert")).to_be_disabled()
            page.locator("#wordFile").set_input_files({"name":"wrong.exe","mimeType":"application/octet-stream","buffer":b"test"})
            expect(page.locator("#sendConvert")).to_be_disabled()
            page.locator("#wordFile").set_input_files({"name":"draft.docx","mimeType":"application/vnd.openxmlformats-officedocument.wordprocessingml.document","buffer":b"synthetic test"})
            expect(page.locator("#sendConvert")).to_be_enabled()
            assert not any("word-to-pdf-b4dr.onrender.com" in address for _,address in outgoing)
            page.evaluate("""() => {
                document.querySelector('#convertForm').addEventListener('submit', event => {
                    event.preventDefault();
                    window.testConversion = {action: event.target.action, method: event.target.method,
                      target: event.target.target, filename: new FormData(event.target).get('file').name};
                }, {once:true});
            }""")
            page.locator("#sendConvert").click()
            assert page.evaluate("window.testConversion") == {"action":"https://word-to-pdf-b4dr.onrender.com/api/convert","method":"post","target":"_blank","filename":"draft.docx"}
            expect(page.locator("#convertStatus")).to_contain_text("No completion has been verified")
            page.locator("#convertedFile").set_input_files({"name":"bad.pdf","mimeType":"application/pdf","buffer":b"not a pdf"})
            expect(page.locator("#convertStatus")).to_contain_text("not a PDF")
            expect(page.locator("#count")).to_have_text("4")
            page.locator("#convertedFile").set_input_files(str(extra))
            expect(page.locator("#convertDialog")).to_be_hidden(timeout=60000)
            wait_render(page, "5 / 5")
            with page.expect_download(timeout=60000) as converted_export:
                page.locator("#export").click()
            converted_output = folder / "converted-merged.pdf"
            converted_export.value.save_as(str(converted_output))
            converted_result = PdfReader(str(converted_output))
            assert len(converted_result.pages) == 5
            assert "Third page" in converted_result.pages[4].extract_text()
            page.locator("#undo").click()
            expect(page.locator("#count")).to_have_text("4")
            # Tiled PDF uses real PDF page dimensions and a shared clipped image.
            page.locator("#documentTools").click()
            page.locator("#poster").click()
            expect(page.locator("#posterDownload")).to_be_disabled()
            page.locator("#posterFile").set_input_files(str(scan_photo))
            page.locator("#posterLock").uncheck()
            page.locator("#posterWidth").fill("400")
            page.locator("#posterHeight").fill("300")
            expect(page.locator("#posterGrid .poster-tile")).to_have_count(6)
            page.locator("#posterOverlap").fill("190")
            expect(page.locator("#posterDownload")).to_be_disabled()
            page.locator("#posterOverlap").fill("10")
            with page.expect_download(timeout=60000) as poster_download:
                page.locator("#posterDownload").click()
            poster_path = folder / "poster.pdf"
            poster_download.value.save_as(str(poster_path))
            poster_pdf = PdfReader(str(poster_path))
            assert len(poster_pdf.pages) == 6
            for index, sheet in enumerate(poster_pdf.pages):
                assert abs(float(sheet.mediabox.width) - 210*72/25.4) < .01
                assert abs(float(sheet.mediabox.height) - 297*72/25.4) < .01
                assert len(sheet.images) == 1
                assert "50 mm" in sheet.extract_text()
                assert f"Sheet {index//3+1} / {index%3+1}" in sheet.extract_text()
                assert b"W" in sheet.get_contents().get_data()
            page.locator("#posterAppend").click()
            expect(page.locator("#posterDialog")).to_be_hidden(timeout=60000)
            wait_render(page, "5 / 10")
            page.locator("#undo").click()
            expect(page.locator("#count")).to_have_text("4")
            assert not any(method not in ('GET', 'HEAD') or not address.startswith(url.split('/apps/')[0] + '/') for method, address in outgoing), outgoing
            page.wait_for_function('navigator.serviceWorker.controller !== null', timeout=60000)
            desktop.set_offline(True)
            page.reload(wait_until='load')
            expect(page.locator('#status')).to_contain_text('Ready', timeout=30000)
            open_pdf(page, original)
            wait_render(page, '1 / 2')
            with page.expect_download(timeout=60000) as offline_download:
                page.locator('#export').click()
            offline_file = folder / 'offline.pdf'
            offline_download.value.save_as(str(offline_file))
            assert len(PdfReader(str(offline_file)).pages) == 2
            page.locator("#documentTools").click()
            page.locator("#poster").click()
            page.locator("#posterFile").set_input_files(str(scan_photo))
            expect(page.locator("#posterDownload")).to_be_enabled()
            with page.expect_download(timeout=60000) as offline_poster:
                page.locator("#posterDownload").click()
            offline_poster_path = folder / "offline-poster.pdf"
            offline_poster.value.save_as(str(offline_poster_path))
            assert len(PdfReader(str(offline_poster_path)).pages) > 0
            page.locator("#posterClose").click()
            desktop.set_offline(False)
            # Fresh browser context: install Paperwork only, then recognize for the first time offline.
            ocr_context=browser.new_context(viewport={"width":1280,"height":900},accept_downloads=True)
            ocr_page=ocr_context.new_page()
            ready(ocr_page,url)
            ocr_page.wait_for_function("navigator.serviceWorker.controller !== null",timeout=90000)
            assert ocr_page.evaluate("""async () => {
                const names=['tesseract.esm.min.js','worker.min.js','tesseract-core-lstm.wasm.js','tesseract-core-lstm.wasm','eng.traineddata.gz'];
                const keys=await caches.keys();
                if(keys.some(k=>k.startsWith('strangeutility-pocketscan-')))return false;
                for(const key of keys.filter(k=>k.startsWith('strangeutility-paperwork-'))){
                    const cache=await caches.open(key);
                    if((await Promise.all(names.map(n=>cache.match(new URL('./vendor/ocr/'+n,location.href).href)))).every(Boolean))return true;
                }
                return false;
            }""")
            ocr_context.set_offline(True)
            ocr_page.reload(wait_until="load")
            expect(ocr_page.locator("#status")).to_contain_text("Ready",timeout=30000)
            scan_img=Image.new("RGB",(1400,1000),"white")
            draw=ImageDraw.Draw(scan_img)
            font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",78)
            draw.text((70,180),"SEARCHABLE DOCUMENT",font=font,fill="black")
            draw.text((70,350),"INVOICE NUMBER 12345",font=font,fill="black")
            image_path=folder/"ocr-fixture.png"
            scan_img.save(image_path)
            scan_pdf=folder/"image-only.pdf"
            pdf=canvas.Canvas(str(scan_pdf),pagesize=(700,500))
            pdf.drawImage(str(image_path),0,0,width=700,height=500)
            pdf.showPage()
            pdf.save()
            assert not PdfReader(str(scan_pdf)).pages[0].extract_text().strip()
            open_pdf(ocr_page,scan_pdf)
            ocr_page.locator("#documentTools").click()
            ocr_page.locator("#ocrPage").click()
            expect(ocr_page.locator("#pdfOCROffline")).to_contain_text("Offline English OCR assets available")
            ocr_page.locator("#runPdfOCR").click()
            expect(ocr_page.locator("#pdfOCRStatus")).to_contain_text("Recognition complete",timeout=180000)
            assert "INVOICE NUMBER 12345" in ocr_page.locator("#pdfOCRText").input_value().upper()
            ocr_page.locator("#pdfOCRText").fill("REVIEWED INVOICE 12345")
            ocr_page.locator("#applyPdfOCR").click()
            expect(ocr_page.locator("#pdfOCRDialog")).to_be_hidden(timeout=30000)
            with ocr_page.expect_download(timeout=60000) as searchable:
                ocr_page.locator("#export").click()
            searchable_path=folder/"searchable.pdf"
            searchable.value.save_as(str(searchable_path))
            result=PdfReader(str(searchable_path)).pages[0]
            assert "REVIEWED INVOICE 12345" in result.extract_text()
            assert len(result.images)==1
            assert b"3 Tr" in result.get_contents().get_data()
            ocr_page.locator("#undo").click()
            with ocr_page.expect_download(timeout=60000) as reverted:
                ocr_page.locator("#export").click()
            assert not PdfReader(reverted.value.path()).pages[0].extract_text().strip()
            ocr_page.locator("#redo").click()
            ocr_page.locator("#documentTools").click()
            ocr_page.locator("#ocrPage").click()
            expect(ocr_page.locator("#pdfOCRText")).to_have_value("REVIEWED INVOICE 12345")
            ocr_page.locator("#clearPdfOCR").click()
            ocr_page.locator("#closePdfOCR").click()
            with ocr_page.expect_download(timeout=60000) as cleared:
                ocr_page.locator("#export").click()
            assert not PdfReader(cleared.value.path()).pages[0].extract_text().strip()
            ocr_page.once('dialog',lambda dialog: dialog.accept())
            open_pdf(ocr_page,searchable_path)
            ocr_page.locator("#documentTools").click()
            ocr_page.locator("#ocrPage").click()
            ocr_page.locator("#runPdfOCR").click()
            expect(ocr_page.locator("#pdfOCRStatus")).to_contain_text("already contains searchable text")
            expect(ocr_page.locator("#applyPdfOCR")).to_be_disabled()
            ocr_page.locator("#closePdfOCR").click()
            # Two scanned pages surrounding a searchable page; approve reviewed text atomically.
            batch_pdf=folder/"batch-ocr.pdf"
            pdf=canvas.Canvas(str(batch_pdf),pagesize=(700,500))
            pdf.drawImage(str(image_path),0,0,width=700,height=500)
            pdf.showPage()
            pdf.drawString(50,400,"Already searchable")
            pdf.showPage()
            pdf.drawImage(str(image_path),0,0,width=700,height=500)
            pdf.showPage()
            pdf.save()
            ocr_page.once('dialog',lambda dialog: dialog.accept())
            open_pdf(ocr_page,batch_pdf)
            expect(ocr_page.locator("#count")).to_have_text("3")
            ocr_page.locator("#documentTools").click()
            ocr_page.locator("#batchOCR").click()
            expect(ocr_page.locator("#batchOCROffline")).to_contain_text("Offline English OCR assets available")
            ocr_page.locator("#batchOCRRange").fill("1-4")
            expect(ocr_page.locator("#startBatchOCR")).to_be_disabled()
            ocr_page.locator("#batchOCRRange").fill("1-3")
            ocr_page.locator("#startBatchOCR").click()
            expect(ocr_page.locator("#batchOCRStatus")).to_contain_text("2 pages ready for review",timeout=180000)
            expect(ocr_page.locator("#batchOCRResults")).to_contain_text("already contains searchable text")
            expect(ocr_page.locator("#applyBatchOCR")).to_be_disabled()
            assert "INVOICE NUMBER 12345" in ocr_page.locator("#batchText-1").input_value().upper()
            assert "INVOICE NUMBER 12345" in ocr_page.locator("#batchText-3").input_value().upper()
            ocr_page.locator("#batchText-1").fill("REVIEWED FIRST PAGE")
            ocr_page.locator("#batchText-3").fill("字")
            ocr_page.get_by_role("checkbox",name="Approve page 1",exact=True).check()
            ocr_page.get_by_role("checkbox",name="Approve page 3",exact=True).check()
            ocr_page.locator("#applyBatchOCR").click()
            expect(ocr_page.locator("#batchOCRStatus")).to_contain_text("No batch changes applied")
            ocr_page.locator("#batchText-3").fill("REVIEWED THIRD PAGE")
            expect(ocr_page.get_by_role("checkbox",name="Approve page 3",exact=True)).not_to_be_checked()
            ocr_page.get_by_role("checkbox",name="Approve page 3",exact=True).check()
            ocr_page.locator("#applyBatchOCR").click()
            expect(ocr_page.locator("#batchOCRDialog")).to_be_hidden()
            with ocr_page.expect_download(timeout=60000) as batch_export:
                ocr_page.locator("#export").click()
            result=PdfReader(batch_export.value.path())
            assert [p.extract_text().strip() for p in result.pages]==["REVIEWED FIRST PAGE","Already searchable","REVIEWED THIRD PAGE"]
            ocr_page.locator("#undo").click()
            with ocr_page.expect_download(timeout=60000) as batch_undo:
                ocr_page.locator("#export").click()
            assert [p.extract_text().strip() for p in PdfReader(batch_undo.value.path()).pages]==["","Already searchable",""]
            # Permanent redaction creates a fresh image-only PDF, not an overlay on source objects.
            redact_page=desktop.new_page()
            ready(redact_page,url)
            sensitive=folder/"sensitive-source.pdf"
            pdf=canvas.Canvas(str(sensitive),pagesize=(420,560))
            pdf.setTitle("PRIVATE-METADATA-938")
            pdf.setFont("Helvetica",18)
            pdf.drawString(40,480,"SECRET-KEY-938")
            pdf.drawString(40,380,"PUBLIC REFERENCE")
            pdf.showPage()
            pdf.drawString(40,480,"SECOND PAGE")
            pdf.showPage()
            pdf.save()
            open_pdf(redact_page,sensitive)
            redact_page.locator('[data-tool="redact"]').click()
            box=redact_page.locator("#marks").bounding_box()
            assert box
            redact_page.mouse.move(box["x"]+box["width"]*30/420,box["y"]+box["height"]*55/560)
            redact_page.mouse.down()
            redact_page.mouse.move(box["x"]+box["width"]*240/420,box["y"]+box["height"]*92/560,steps=8)
            redact_page.mouse.up()
            expect(redact_page.locator("#marks g")).to_have_count(1)
            expect(redact_page.locator("#export")).to_be_disabled()
            expect(redact_page.locator("#extract")).to_be_disabled()
            redact_page.locator("#documentTools").click()
            expect(redact_page.locator("#exportRange")).to_be_disabled()
            expect(redact_page.locator("#shareRange")).to_be_disabled()
            redact_page.locator("#redactExport").click()
            expect(redact_page.locator("#downloadRedacted")).to_be_disabled()
            redact_page.locator("#redactConfirm").check()
            with redact_page.expect_download(timeout=60000) as redacted:
                redact_page.locator("#downloadRedacted").click()
            output=redacted.value.path()
            result=PdfReader(output)
            assert len(result.pages)==2
            assert all(not p.extract_text().strip() for p in result.pages)
            for index, rebuilt in enumerate(result.pages):
                assert len(rebuilt.images)==1, (index, list(rebuilt.images.keys()))
                assert "/Annots" not in rebuilt, (index, rebuilt.get("/Annots"))
                assert "/Font" not in rebuilt["/Resources"] or len(rebuilt["/Resources"]["/Font"])==0, index
                assert "/Metadata" not in rebuilt, index
            assert "/Names" not in result.trailer["/Root"] and "/AcroForm" not in result.trailer["/Root"]
            assert "PRIVATE-METADATA-938" not in str(result.metadata)
            assert b"SECRET-KEY-938" not in output.read_bytes()
            im=result.pages[0].images[0].image.convert("RGB")
            x0,y0=int(im.width*40/420),int(im.height*60/560)
            x1,y1=int(im.width*230/420),int(im.height*90/560)
            assert im.crop((x0,y0,x1,y1)).getextrema()==((0,0),(0,0),(0,0))
            assert im.crop((int(im.width*30/420),int(im.height*160/560),int(im.width*250/420),int(im.height*190/560))).getextrema()[0][0]<255
            redact_page.locator("#undo").click()
            expect(redact_page.locator("#export")).to_be_enabled()
            with redact_page.expect_download(timeout=60000) as original_export:
                redact_page.locator("#export").click()
            assert "SECRET-KEY-938" in PdfReader(original_export.value.path()).pages[0].extract_text()
            redact_page.close()
            ocr_context.close()
            desktop.close()
            mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            phone = mobile.new_page()
            ready(phone, url)
            expect(phone.locator("#quickScan")).to_be_visible()
            assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            phone.locator("#quickTools").click()
            expect(phone.locator("#workspaceTools")).to_be_visible()
            phone.locator("#closeWorkspaceTools").click()
            open_pdf(phone, original)
            wait_render(phone, "1 / 2")
            # Pages stays reachable after horizontally scrolling editing tools.
            phone.locator(".toolbar").evaluate("el => el.scrollLeft=el.scrollWidth")
            toggle=phone.locator("#togglePages")
            assert toggle.evaluate("el => el.getBoundingClientRect().left >= 0 && el.getBoundingClientRect().right <= innerWidth")
            toggle.click()
            expect(toggle).to_have_attribute("aria-expanded","true")
            expect(phone.locator("#sidebar")).to_be_visible()
            expect(phone.locator("#pagelist [aria-current=page]")).to_be_focused()
            assert phone.locator("#main").evaluate("el => el.inert")
            phone.locator("#pagelist button").nth(1).click()
            wait_render(phone, "2 / 2")
            expect(toggle).to_have_attribute("aria-expanded","false")
            expect(toggle).to_be_focused()
            expect(phone.locator("#sidebar")).to_be_hidden()
            assert not phone.locator("#main").evaluate("el => el.inert")
            toggle.click()
            phone.keyboard.press("Escape")
            expect(toggle).to_be_focused()
            expect(phone.locator("#sidebar")).to_be_hidden()
            toggle.click()
            phone.locator("#closePages").click()
            expect(toggle).to_be_focused()
            toggle.click()
            backdrop=phone.locator("#pageBackdrop")
            backdrop.click(position={"x": int(backdrop.bounding_box()["width"])-10, "y": 20})
            expect(phone.locator("#sidebar")).to_be_hidden()
            expect(toggle).to_be_focused()
            # Narrow mobile layout and rotation clear the drawer's inert state.
            phone.set_viewport_size({"width":320,"height":640})
            toggle.click()
            assert phone.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            assert phone.locator("#sidebar").evaluate("el => el.getBoundingClientRect().right <= innerWidth")
            phone.set_viewport_size({"width":844,"height":390})
            expect(toggle).to_be_hidden()
            phone.wait_for_function("!document.getElementById('main').inert")
            expect(phone.locator("#sidebar")).to_be_visible()
            phone.set_viewport_size({"width":390,"height":844})
            expect(toggle).to_be_visible()
            expect(toggle).to_have_attribute("aria-expanded","false")
            expect(phone.locator("#sidebar")).to_be_hidden()
            phone.locator("#prev").click()
            wait_render(phone, "1 / 2")
            mobile.close()
            browser.close()
            print("Real PDF import, zoom, annotation, undo/redo, reorder, rotate, merge, export, extract and mobile navigation passed.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


if __name__ == "__main__":
    main()
