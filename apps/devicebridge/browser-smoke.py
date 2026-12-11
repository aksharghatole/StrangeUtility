from playwright.sync_api import sync_playwright,expect
import subprocess, time, os
from pathlib import Path
p=subprocess.Popen(['node','server.cjs'],env={**os.environ,'ICE_SERVERS':'[]','PORT':'3418'})
try:
 time.sleep(.4)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(args=['--no-sandbox'])
  a=browser.new_page(); b=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
  event_requests=[]
  for x in [a,b]:
   x.on('request',lambda req: event_requests.append(req.url) if '/api/events?' in req.url else None)
   x.on('pageerror',lambda e:print('PAGE ERROR',e))
   x.goto('http://localhost:3418')
   suite=x.get_by_role('navigation',name='StrangeUtility products')
   expect(suite).to_be_visible()
   expect(suite.get_by_role('link')).to_have_count(3)
   assert suite.evaluate('el => el.scrollWidth <= el.clientWidth')
  import hashlib
  expected=hashlib.sha256(b'hello').hexdigest()
  a.set_input_files('#integrityFile',{'name':'hash.txt','mimeType':'text/plain','buffer':b'hello'})
  expect(a.locator('#integrityHash')).to_have_value(expected)
  a.fill('#expectedHash',expected.upper()); expect(a.locator('#integrityStatus')).to_contain_text('Match')
  a.fill('#expectedHash','0'*64); expect(a.locator('#integrityStatus')).to_contain_text('Mismatch')
  a.fill('#expectedHash','invalid'); expect(a.locator('#integrityStatus')).to_contain_text('64 hexadecimal')
  a.click('#clearIntegrity'); expect(a.locator('#integrityHash')).to_have_value(''); expect(a.locator('#copyIntegrity')).to_be_disabled()
  # Compare a real manifest with a mixture of unchanged, modified, missing and extra files.
  import json
  fixture_manifest={'version':1,'algorithm':'SHA-256','files':[{'path':name+'.txt','size':5,'sha256':expected} for name in ['same','changed','missing']]}
  a.set_input_files('#manifestInput',{'name':'filemanifest.json','mimeType':'application/json','buffer':json.dumps(fixture_manifest).encode()})
  expect(a.locator('#manifestSource')).to_contain_text('3 expected files')
  a.set_input_files('#manifestFiles',[{'name':'same.txt','mimeType':'text/plain','buffer':b'hello'},{'name':'changed.txt','mimeType':'text/plain','buffer':b'world'},{'name':'extra.txt','mimeType':'text/plain','buffer':b'new'},{'name':'filemanifest.json','mimeType':'application/json','buffer':json.dumps(fixture_manifest).encode()}])
  a.click('#verifyManifest'); expect(a.locator('#manifestStatus')).to_have_text('1 unchanged · 1 modified · 1 missing · 1 added')
  expect(a.locator('#manifestResults')).to_contain_text('missing.txt')
  a.uncheck('#manifestIgnore'); expect(a.locator('#manifestResults')).to_be_empty()
  a.click('#verifyManifest'); expect(a.locator('#manifestStatus')).to_contain_text('2 added')
  a.click('#clearManifest'); expect(a.locator('#verifyManifest')).to_be_disabled()
  a.set_input_files('#manifestInput',{'name':'invalid.json','mimeType':'application/json','buffer':b'{}'})
  expect(a.locator('#manifestStatus')).to_contain_text('Could not load manifest')
  a.click('#clearManifest')
  a.click('#theme'); expect(a.locator('html')).to_have_attribute('data-theme','light'); a.reload(); expect(a.locator('html')).to_have_attribute('data-theme','light'); a.check('#historyEnabled'); b.check('#historyEnabled');
  a.fill('#name','Laptop'); a.click('#create'); expect(a.locator('#roomCode')).not_to_have_text(''); code=a.locator('#roomCode').inner_text(); expect(a.locator('#qr')).to_be_visible(); a.wait_for_function("document.querySelector('#qr').complete && document.querySelector('#qr').naturalWidth > 0")
  b.fill('#name','Phone'); b.fill('#roomInput',code); b.click('#joinForm button'); expect(a.locator('#recipient option')).to_have_text('Phone',timeout=15000); expect(b.locator('#recipient option')).to_have_text('Laptop',timeout=15000)
  assert len(event_requests)>=2 and all('token=' not in url for url in event_requests),event_requests
  a.fill('#message','Hello from laptop'); a.click('#sendText'); expect(b.locator('#activity')).to_contain_text('Hello from laptop'); b.fill('#message','Hello from phone'); b.click('#sendText'); expect(a.locator('#activity')).to_contain_text('Hello from phone')
  a.fill('#sharedNote','Room note from laptop'); expect(b.locator('#sharedNote')).to_have_value('Room note from laptop')
  b.fill('#sharedNote','Updated by phone'); expect(a.locator('#sharedNote')).to_have_value('Updated by phone')
  a.click('#diagnostics'); expect(a.locator('#diagnosticResult')).to_contain_text('Signaling: connected')
  a.context.grant_permissions(['clipboard-read','clipboard-write'])
  a.evaluate("navigator.clipboard.writeText('clipboard sample')")
  a.click('#pasteClipboard'); expect(a.locator('#message')).to_have_value('clipboard sample')
  a.click('#sendText'); expect(b.locator('#activity')).to_contain_text('clipboard sample')
  # Deliberately close one channel and require a fresh open connection before sending files.
  a.evaluate("window.testOldPeer = Array.from(peers.values())[0]; window.testOldPeer.dc.close()")
  deadline=time.monotonic()+20
  while time.monotonic()<deadline:
   if a.evaluate("() => Array.from(peers.values()).some(p => p !== window.testOldPeer && p.dc?.readyState === 'open')"): break
   time.sleep(.2)
  else: raise AssertionError("Peer did not reconnect with a new open channel")
  expect(b.locator('#recipient option')).to_have_text('Laptop',timeout=15000)
  expect(a.locator('#sharedNote')).to_have_value('Updated by phone')
  a.fill('#message','Recovered connection'); a.click('#sendText'); expect(b.locator('#activity')).to_contain_text('Recovered connection')
  payload=bytes(range(256))*4096
  a.set_input_files('#files',[{'name':'a.txt','mimeType':'text/plain','buffer':b'a'},{'name':'b.txt','mimeType':'text/plain','buffer':b'b'}])
  a.locator('#renamePanel summary').click()
  a.fill('#renameFind','a'); a.fill('#renameReplace','b'); a.click('#previewRename')
  expect(a.locator('#renameStatus')).to_contain_text('2 errors'); expect(a.locator('#applyRename')).to_be_disabled()
  a.fill('#renameFind',''); a.fill('#renameReplace',''); a.check('#renameNumbered'); a.click('#previewRename')
  expect(a.locator('#renameResults .rename-row').first).to_contain_text('a_001.txt')
  expect(a.get_by_role('button',name='Move a.txt up from position 1')).to_be_disabled()
  a.get_by_role('button',name='Move b.txt up from position 2').click()
  expect(a.locator('#queue .queued').first).to_contain_text('b.txt')
  expect(a.get_by_role('button',name='Move b.txt down from position 1')).to_be_focused()
  expect(a.locator('#applyRename')).to_be_disabled()
  expect(a.locator('#queueRenameZip')).to_be_disabled()
  a.click('#previewRename')
  expect(a.locator('#renameResults .rename-row').first).to_contain_text('b_001.txt')
  expect(a.locator('#renameResults .rename-row').nth(1)).to_contain_text('a_002.txt')
  a.get_by_role('button',name='Move b.txt down from position 1').click()
  expect(a.locator('#queue .queued').first).to_contain_text('a.txt')
  expect(a.locator('#applyRename')).to_be_disabled()
  a.uncheck('#renameNumbered')
  a.click('#clearQueue')
  a.set_input_files('#files',{'name':'source.bin','mimeType':'application/octet-stream','buffer':payload})
  a.fill('#renameFind','source'); a.fill('#renameReplace','test'); a.click('#previewRename')
  expect(a.locator('#renameResults')).to_contain_text('test.bin'); expect(a.locator('#applyRename')).to_be_enabled()
  a.fill('#renameSuffix','-draft'); expect(a.locator('#applyRename')).to_be_disabled()
  a.fill('#renameSuffix',''); a.click('#previewRename')
  a.once('dialog',lambda d:d.dismiss()); a.click('#applyRename'); expect(a.locator('#queue')).to_contain_text('source.bin')
  a.once('dialog',lambda d:d.accept()); a.click('#applyRename'); expect(a.locator('#queue')).to_contain_text('test.bin')
  a.click('#restoreRename'); expect(a.locator('#queue')).to_contain_text('source.bin')
  a.click('#previewRename'); a.once('dialog',lambda d:d.accept()); a.click('#applyRename')
  expect(a.locator('#queue')).to_contain_text('test.bin')
  a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click(); expect(a.locator('#activity')).to_contain_text('Delivered',timeout=15000)
  with b.expect_download() as d: b.get_by_role('button',name='Download',exact=True).click()
  assert d.value.suggested_filename=='test.bin'
  assert Path(d.value.path()).read_bytes()==payload
  expect(b.locator('#activity')).to_contain_text('CRC32 verified')
  expect(b.locator('#activity')).to_contain_text('SHA-256 verified')
  expect(a.locator('#activity')).to_contain_text('SHA-256 verified')
  b.get_by_role('button',name='Check SHA-256',exact=True).click()
  expect(b.locator('#integrityHash')).to_have_value(hashlib.sha256(payload).hexdigest())
  b.fill('#expectedHash',hashlib.sha256(payload).hexdigest()); expect(b.locator('#integrityStatus')).to_contain_text('Match')
  b.click('#clearIntegrity')
  # A deliberately incorrect SHA-256 must fail even if the CRC32 is correct.
  a.evaluate("() => { window.originalSend=send; send=(p,m)=>window.originalSend(p,m.type==='end'?{...m,sha256:'0'.repeat(64)}:m); }")
  a.set_input_files('#files',{'name':'bad-digest.bin','mimeType':'application/octet-stream','buffer':payload})
  a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click()
  bad=b.locator('#activity .item').filter(has_text='bad-digest.bin')
  expect(bad).to_contain_text('SHA-256 mismatch',timeout=30000)
  expect(bad.get_by_role('button',name='Download',exact=True)).to_have_count(0)
  expect(a.locator('#activity .item').filter(has_text='bad-digest.bin')).to_contain_text('Cancelled by recipient')
  a.evaluate("() => { send=window.originalSend; }")
  # Simulate a compatible older sender which does not advertise SHA-256.
  a.evaluate("() => { send=(p,m)=>{if(m.type==='offer'){const old={...m};delete old.sha256;return window.originalSend(p,old)}return window.originalSend(p,m)}; }")
  a.set_input_files('#files',{'name':'legacy.bin','mimeType':'application/octet-stream','buffer':payload})
  a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click()
  legacy=b.locator('#activity .item').filter(has_text='legacy.bin')
  expect(legacy).to_contain_text('CRC32 verified',timeout=30000)
  expect(legacy).not_to_contain_text('SHA-256 verified')
  expect(a.locator('#activity .item').filter(has_text='legacy.bin')).to_contain_text('Delivered')
  a.evaluate("() => { send=window.originalSend; }")
  # Pause immediately after accepting a deliberately larger transfer.
  a.evaluate("() => { const old=window.setTimeout; window.testOriginalSetTimeout=old; }")
  a.set_input_files('#files',{'name':'pause.bin','mimeType':'application/octet-stream','buffer':payload*8})
  a.click('#sendFiles')
  # Schedule the pause at the first streaming task, before the first binary chunk.
  a.evaluate("() => { const original=stream; window.testOriginalStream=original; stream=(p,t)=>{ const result=original(p,t); if(t.pauseButton) togglePause(p,t); return result; }; }")
  b.get_by_role('button',name='Accept',exact=True).click()
  expect(a.get_by_role('button',name='Resume',exact=True)).to_be_visible()
  expect(b.locator('#activity')).to_contain_text('Paused by sender')
  a.click('button:has-text("Resume")')
  expect(b.locator('#activity .item').filter(has_text='pause.bin')).to_contain_text('CRC32 verified',timeout=30000)
  with b.expect_download() as paused_dl: b.locator('#activity .item').filter(has_text='pause.bin').get_by_role('button',name='Download',exact=True).click()
  assert Path(paused_dl.value.path()).read_bytes()==payload*8
  a.evaluate("() => { stream=window.testOriginalStream; }")
  expect(a.locator('#savedHistory')).to_contain_text('test.bin'); expect(b.locator('#savedHistory')).to_contain_text('test.bin')
  import base64
  png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/x3sAAAAASUVORK5CYII=')
  a.set_input_files('#files',{'name':'preview.png','mimeType':'image/png','buffer':png}); a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click(); b.get_by_role('button',name='Preview',exact=True).click(); expect(b.locator('img.media-preview')).to_be_visible(); b.get_by_role('button',name='Hide preview',exact=True).click(); expect(b.locator('img.media-preview')).to_have_count(0)
  # Exercise the actual disk-write path using a controlled picker substitute.
  b.evaluate("() => { window.showSaveFilePicker = async () => (await navigator.storage.getDirectory()).getFileHandle('disk-test.bin',{create:true}); }")
  a.set_input_files('#files',{'name':'disk-test.bin','mimeType':'application/octet-stream','buffer':payload*4})
  a.click('#sendFiles'); b.get_by_role('button',name='Save to disk',exact=True).click()
  expect(b.locator('#activity .item').filter(has_text='disk-test.bin')).to_contain_text('Saved to disk',timeout=30000)
  expect(b.locator('#activity .item').filter(has_text='disk-test.bin')).not_to_contain_text('SHA-256 verified')
  expect(a.locator('#activity .item').filter(has_text='disk-test.bin')).to_contain_text('Delivered')
  assert b.evaluate("async () => { const f=await (await (await navigator.storage.getDirectory()).getFileHandle('disk-test.bin')).getFile(); const bytes=new Uint8Array(await f.arrayBuffer()); return bytes.length===4194304 && bytes.every((v,i)=>v===i%256); }")
  # Interrupt a memory transfer after the receiver has retained a verified prefix.
  a.evaluate("() => { window.recoveryOriginalStats=transferStats; transferStats=(act,n,total,verb)=>{window.recoveryOriginalStats(act,n,total,verb); const p=Array.from(peers.values())[0],t=p?.sending; if(t?.f.name==='recover.bin' && !t.paused && !window.didRecoveryPause && n>=1048576){window.didRecoveryPause=true;togglePause(p,t);} }; }")
  a.set_input_files('#files',{'name':'recover.bin','mimeType':'application/octet-stream','buffer':payload*8})
  a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click()
  expect(a.get_by_role('button',name='Resume',exact=True)).to_be_visible()
  deadline=time.monotonic()+10
  while time.monotonic()<deadline:
   if b.evaluate("() => Array.from(peers.values())[0]?.receiving?.bytes>=1048576"): break
   time.sleep(.1)
  else: raise AssertionError("No partial bytes received before interruption")
  b.evaluate("() => Array.from(peers.values())[0].dc.close()")
  expect(b.locator('#activity .item').filter(has_text='recover.bin')).to_contain_text('retained for 5 minutes')
  expect(a.locator('#recipient option')).to_have_text('Phone',timeout=20000)
  expect(b.locator('#recipient option')).to_have_text('Laptop',timeout=20000)
  a.get_by_role('button',name='Resume interrupted',exact=True).click()
  expect(b.locator('#activity .item').filter(has_text='recover.bin')).to_contain_text('Resume from 1.0 MiB')
  b.get_by_role('button',name='Resume receiving',exact=True).click()
  item=b.locator('#activity .item').filter(has_text='recover.bin')
  expect(item).to_contain_text('CRC32 verified',timeout=30000)
  expect(item).to_contain_text('SHA-256 verified')
  with b.expect_download() as recovered: item.get_by_role('button',name='Download',exact=True).click()
  assert Path(recovered.value.path()).read_bytes()==payload*8
  a.evaluate("() => { transferStats=window.recoveryOriginalStats; }")
  from zipfile import ZipFile
  with b.expect_download() as batch: b.click('#downloadZip')
  with ZipFile(batch.value.path()) as z:
   assert z.testzip() is None
   assert z.read('test.bin')==payload
   assert z.read('preview.png')==png
  # BatchRename preview feeds exact ZIP entry names without touching source bytes.
  a.set_input_files('#files',[{'name':'one.txt','mimeType':'text/plain','buffer':b'first'},{'name':'two.txt','mimeType':'text/plain','buffer':b'second'}])
  if not a.locator('#renamePanel').evaluate('el => el.open'): a.locator('#renamePanel summary').click()
  a.fill('#renameFind',''); a.fill('#renameReplace',''); a.fill('#renamePrefix','ready-')
  a.fill('#renameZipName','documents.zip')
  a.click('#previewRename')
  expect(a.locator('#queueRenameZip')).to_be_enabled()
  a.fill('#renamePrefix','changed-'); expect(a.locator('#queueRenameZip')).to_be_disabled()
  a.fill('#renamePrefix','ready-'); a.click('#previewRename')
  a.get_by_role('button',name='Move two.txt up from position 2').click()
  expect(a.locator('#queueRenameZip')).to_be_disabled()
  a.click('#previewRename')
  with a.expect_download() as local_zip: a.click('#downloadRenameZip')
  with ZipFile(local_zip.value.path()) as z:
   assert z.testzip() is None
   assert z.namelist()==['ready-two.txt','ready-one.txt']
   assert z.read('ready-one.txt')==b'first' and z.read('ready-two.txt')==b'second'
  expect(a.locator('#queueCount')).to_contain_text('2 selected')
  # Opt in to the portable FileManifest-compatible checksum list.
  a.check('#renameZipManifest')
  with a.expect_download() as local_manifest_zip: a.click('#downloadRenameZip')
  import json
  with ZipFile(local_manifest_zip.value.path()) as z:
   assert z.testzip() is None
   assert z.namelist()==['ready-two.txt','ready-one.txt','filemanifest.json']
   manifest=json.loads(z.read('filemanifest.json'))
   assert manifest['version']==1 and manifest['algorithm']=='SHA-256'
   assert len(manifest['files'])==2
   for row in manifest['files']:
    data=z.read(row['path'])
    assert row['size']==len(data) and row['sha256']==hashlib.sha256(data).hexdigest()
  expect(a.locator('#queueCount')).to_contain_text('2 selected')
  a.once('dialog',lambda d:d.dismiss()); a.click('#queueRenameZip')
  expect(a.locator('#queueCount')).to_contain_text('2 selected')
  a.once('dialog',lambda d:d.accept()); a.click('#queueRenameZip')
  expect(a.locator('#queue')).to_contain_text('documents.zip')
  expect(a.locator('#queueCount')).to_contain_text('1 selected')
  a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click()
  packed=b.locator('#activity .item').filter(has_text='documents.zip')
  expect(packed).to_contain_text('SHA-256 verified',timeout=30000)
  with b.expect_download() as zipped: packed.get_by_role('button',name='Download',exact=True).click()
  with ZipFile(zipped.value.path()) as z:
   assert z.testzip() is None and z.namelist()==['ready-two.txt','ready-one.txt','filemanifest.json']
   assert json.loads(z.read('filemanifest.json'))==manifest
   assert z.read('ready-one.txt')==b'first' and z.read('ready-two.txt')==b'second'
  import tempfile
  with tempfile.TemporaryDirectory() as temp:
   folder=Path(temp)/'sample-folder'; folder.mkdir(); (folder/'hello.txt').write_text('hello'); (folder/'nested').mkdir(); (folder/'nested'/'world.txt').write_text('world')
   a.set_input_files('#folder',str(folder)); expect(a.locator('#queue')).to_contain_text('sample-folder.zip')
   a.click('#sendFiles'); b.get_by_role('button',name='Accept',exact=True).click()
   item=b.locator('#activity .item').filter(has_text='sample-folder.zip')
   with b.expect_download() as folder_dl: item.get_by_role('button',name='Download',exact=True).click()
   with ZipFile(folder_dl.value.path()) as z:
    assert z.testzip() is None
    assert z.read('sample-folder/hello.txt')==b'hello'
    assert z.read('sample-folder/nested/world.txt')==b'world'
  b.click('#clearHistory'); expect(b.locator('#savedHistory')).to_contain_text('No saved file history')
  a.set_input_files('#files',{'name':'decline.txt','mimeType':'text/plain','buffer':b'no'}); a.click('#sendFiles'); b.get_by_role('button',name='Decline',exact=True).click(); expect(a.locator('#activity')).to_contain_text('Declined or recipient busy'); b.click('#leave'); expect(b.locator('#sharedNote')).to_have_value(''); expect(a.locator('#recipient option')).to_have_text('No connected devices'); b.evaluate("navigator.serviceWorker.ready")
  b.wait_for_function("navigator.serviceWorker.controller !== null")
  b.context.set_offline(True); b.reload(); expect(b.locator('#offlineBanner')).to_be_visible(); b.click('#create'); expect(b.locator('#notice')).to_contain_text('Connect to the internet')
  b.set_input_files('#integrityFile',{'name':'offline.txt','mimeType':'text/plain','buffer':b'hello'})
  expect(b.locator('#integrityHash')).to_have_value(expected)
  b.set_input_files('#manifestInput',{'name':'filemanifest.json','mimeType':'application/json','buffer':json.dumps(fixture_manifest).encode()})
  expect(b.locator('#manifestSource')).to_contain_text('3 expected files')
  b.set_input_files('#manifestFiles',{'name':'same.txt','mimeType':'text/plain','buffer':b'hello'})
  b.click('#verifyManifest'); expect(b.locator('#manifestStatus')).to_have_text('1 unchanged · 0 modified · 2 missing · 0 added')
  b.context.set_offline(False)
  # Test strict mode independently from the default compatibility flow.
  c=browser.new_page(); e=browser.new_page()
  for page in [c,e]:
   page.goto('http://localhost:3418'); page.check('#strictPairing'); page.on('dialog',lambda d:d.accept())
  c.fill('#name','Verified laptop'); c.click('#create'); expect(c.locator('#roomCode')).not_to_have_text('')
  e.fill('#name','Verified phone'); e.fill('#roomInput',c.locator('#roomCode').inner_text()); e.click('#joinForm button')
  expect(c.get_by_role('button',name='Verify code',exact=True)).to_be_visible(timeout=15000)
  expect(e.get_by_role('button',name='Verify code',exact=True)).to_be_visible(timeout=15000)
  assert c.locator('.pair-code').inner_text()==e.locator('.pair-code').inner_text()
  expect(c.locator('#recipient option')).to_have_text('No connected devices')
  c.fill('#message','Protected message'); expect(c.locator('#sendText')).to_be_disabled()
  c.get_by_role('button',name='Verify code',exact=True).click(); e.get_by_role('button',name='Verify code',exact=True).click()
  expect(c.locator('#recipient option')).to_have_text('Verified phone'); c.click('#sendText')
  expect(e.locator('#activity')).to_contain_text('Protected message')
  # Use a generated video track in CI; native screen-picker UI requires manual testing.
  c.evaluate("() => { navigator.mediaDevices.getDisplayMedia=async()=>{const canvas=document.createElement('canvas');canvas.width=320;canvas.height=180;const ctx=canvas.getContext('2d');ctx.fillStyle='green';ctx.fillRect(0,0,320,180);const stream=canvas.captureStream(10);window.testScreenStream=stream;window.testScreenCanvas=canvas;window.testScreenInterval=setInterval(()=>{ctx.fillRect(0,0,320,180)},100);return stream;}; screenUI(); }")
  c.click('#startScreen'); expect(e.locator('#screenConsent')).to_be_visible()
  expect(e.locator('#screenVideo')).to_be_hidden()
  e.click('#acceptScreen'); expect(e.locator('#screenVideo')).to_be_visible(timeout=20000)
  deadline=time.monotonic()+20
  while time.monotonic()<deadline:
   if e.evaluate("() => document.querySelector('#screenVideo').videoWidth>0"): break
   time.sleep(.2)
  else: raise AssertionError("No live screen video frames")
  c.click('#stopScreen'); expect(e.locator('#screenVideo')).to_be_hidden()
  assert c.evaluate("() => window.testScreenStream.getTracks().every(t=>t.readyState==='ended')")
  c.evaluate("() => clearInterval(window.testScreenInterval)")
  import io, wave
  sample=io.BytesIO()
  with wave.open(sample,'wb') as wav:
   wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(8000); wav.writeframes(b'\x00\x00'*8000*20)
  media={'name':'watch.wav','mimeType':'audio/wav','buffer':sample.getvalue()}
  c.set_input_files('#watchFile',media); expect(c.locator('#startWatch')).to_be_enabled(timeout=15000)
  c.click('#startWatch'); expect(e.locator('#watchConsent')).to_be_visible()
  e.click('#acceptWatch')
  e.set_input_files('#watchFile',{'name':'different.wav','mimeType':'audio/wav','buffer':b'different'})
  expect(e.locator('#watchStatus')).to_contain_text('Different file')
  e.set_input_files('#watchFile',media)
  expect(c.locator('#watchStatus')).to_contain_text('Both devices ready',timeout=15000)
  c.evaluate("async () => { await document.querySelector('#watchPlayer').play(); }")
  e.click('#watchUnlock')
  deadline=time.monotonic()+10
  while time.monotonic()<deadline:
   if e.evaluate("() => !document.querySelector('#watchPlayer').paused"): break
   time.sleep(.2)
  else: raise AssertionError("Viewer did not play")
  c.evaluate("() => { const p=document.querySelector('#watchPlayer');p.pause();p.currentTime=10; }")
  deadline=time.monotonic()+10
  while time.monotonic()<deadline:
   if e.evaluate("() => { const p=document.querySelector('#watchPlayer');return p.paused&&Math.abs(p.currentTime-10)<1; }"): break
   time.sleep(.2)
  else: raise AssertionError("Viewer did not synchronize pause and seek")
  c.click('#stopWatch'); expect(e.locator('#stopWatch')).to_be_hidden()
  # Focused mobile workspace keeps the recipient selector and incoming activity discoverable.
  e.get_by_role('button',name='Notes',exact=True).click()
  expect(e.locator('#notesPanel')).to_be_visible(); expect(e.locator('#sendPanel')).to_be_hidden()
  expect(e.locator('#recipient')).to_be_visible()
  c.fill('#message','Focused-view notification'); c.click('#sendText')
  expect(e.locator('#incomingBanner')).to_be_visible(); e.click('#incomingBanner')
  expect(e.locator('#activityPanel')).to_be_visible(); expect(e.locator('#activity')).to_contain_text('Focused-view notification')
  expect(e.locator('#activityBadge')).to_be_hidden()
  e.fill('#activitySearch','no-such-message-xyz'); expect(e.locator('#activityFilterStatus')).to_contain_text('No matching')
  e.fill('#activitySearch','Focused-view'); expect(e.locator('#activity .item').filter(has_text='Focused-view notification')).to_be_visible()
  e.get_by_role('button',name='Overview',exact=True).click()
  expect(e.locator('#sendPanel')).to_be_visible()
  e.set_input_files('#files',{'name':'clear-me.txt','mimeType':'text/plain','buffer':b'abc'})
  expect(e.locator('#queueCount')).to_contain_text('1 selected'); e.click('#clearQueue')
  expect(e.locator('#queueCount')).to_have_text('No files selected')
  c.evaluate("() => { navigator.mediaDevices.getDisplayMedia=async()=>{throw new DOMException('cancelled','NotAllowedError')}; screenUI(); }")
  c.click('#startScreen'); expect(c.locator('#notice')).to_contain_text('cancelled or denied'); expect(c.locator('#stopScreen')).to_be_hidden()
  e.set_viewport_size({'width':320,'height':640})
  e.set_input_files('#files',[{'name':'long-'+('x'*120)+'.txt','mimeType':'text/plain','buffer':b'a'},{'name':'short.txt','mimeType':'text/plain','buffer':b'b'}])
  e.get_by_role('button',name='Move short.txt up from position 2').click()
  expect(e.locator('#queue .queued').first).to_contain_text('short.txt')
  assert e.evaluate("() => document.documentElement.scrollWidth<=window.innerWidth+1")
  browser.close()
  print('PASS: QR image, pairing, bidirectional text, byte-identical 1 MiB download, decline, leave, mobile layout.')
finally:
 p.terminate();p.wait()
