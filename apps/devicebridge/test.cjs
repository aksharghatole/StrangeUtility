const {test}=require('node:test');const assert=require('node:assert/strict');const server=require('./server.cjs');
test('HTTP room lifecycle, authenticated signaling and QR generation',async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r));const root='http://127.0.0.1:'+server.address().port;const controllers=[];const post=async(p,b)=>{const r=await fetch(root+'/api/'+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});return {status:r.status,...await r.json()};};async function stream(p){const c=new AbortController();controllers.push(c);const r=await fetch(root+'/api/events?'+new URLSearchParams({code:p.code}),{signal:c.signal,headers:{Authorization:'Bearer '+p.token}});assert.equal(r.status,200);return r.body.getReader();}async function wait(reader,needle){let data='';while(!data.includes(needle)){const {value,done}=await reader.read();assert.equal(done,false);data+=Buffer.from(value).toString();}return data;}try{const health=await fetch(root+'/health');assert.equal(health.status,200);assert.deepEqual(await health.json(),{ok:true});const html=await fetch(root);assert.equal(html.headers.get('x-frame-options'),'DENY');assert.match(html.headers.get('content-security-policy'),/form-action 'self'/);assert.match(await html.text(),/DeviceBridge/);assert.equal((await fetch(root+'/api/create',{method:'POST',body:'{}'})).status,400);assert.equal((await post('create',null)).status,400);const a=await post('create',{name:'Laptop'});assert.equal(a.status,200);assert.match(a.code,/^[A-Z2-9]{10}$/);const ar=await stream(a);await wait(ar,'Laptop');const b=await post('join',{code:a.code,name:'Phone'});assert.equal(b.status,200);const br=await stream(b);await wait(br,'Phone');await wait(ar,'Phone');assert.equal((await post('signal',{code:a.code,token:'wrong',to:b.id,kind:'offer',data:{}})).status,401);assert.equal((await post('signal',{code:a.code,token:a.token,to:b.id,kind:'offer',data:{}})).status,400);assert.equal((await post('signal',{code:a.code,token:a.token,to:b.id,kind:'offer',data:{type:'offer',sdp:'test'}})).status,200);assert.match(await wait(br,'event: signal'),/test/);const qr=await fetch(root+'/api/qr?invite='+encodeURIComponent(root+'/?join='+a.code));assert.equal(qr.status,200);assert.match(await qr.text(),/<svg/);assert.equal((await post('leave',b)).status,200);assert.equal((await post('leave',a)).status,200);assert.equal((await post('join',{code:a.code,name:'Other'})).status,404);}finally{for(const c of controllers)c.abort();server.closeAllConnections();await new Promise(r=>server.close(r));}});

test('ZIP writer: stored entries, checksums, safe paths and duplicate names',async()=>{
 const {makeZip,safeName}=require('./public/zip.js');
 assert.equal(safeName('../evil/../../x.txt'),'evil/x.txt');
 const data=await makeZip([{name:'../x.txt',blob:new Blob(['123456789'])},{name:'x.txt',blob:new Blob([])}]);
 const bytes=Buffer.from(await data.arrayBuffer());
 assert.equal(bytes.readUInt32LE(0),0x04034b50);
 assert.equal(bytes.readUInt32LE(14),0xcbf43926);
 assert.equal(bytes.readUInt32LE(18),9);
 assert.equal(bytes.subarray(30,35).toString(),'x.txt');
 assert.ok(bytes.includes(Buffer.from('x.txt (2)')));
 assert.equal(bytes.readUInt32LE(bytes.length-22),0x06054b50);
 assert.equal(bytes.readUInt16LE(bytes.length-12),2);
 await assert.rejects(makeZip([]),/Select/);
});


test('API rejects cross-origin requests and oversized JSON without changing room state',async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const root='http://127.0.0.1:'+server.address().port;
 try{
  const cross=await fetch(root+'/api/create',{method:'POST',headers:{'Content-Type':'application/json','Sec-Fetch-Site':'cross-site'},body:'{}'});
  assert.equal(cross.status,403);
  const tooBig=await fetch(root+'/api/create',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:'x'.repeat(100001)})});
  assert.equal(tooBig.status,413);
  const same=await fetch(root+'/api/create',{method:'POST',headers:{'Content-Type':'application/json','Sec-Fetch-Site':'same-origin'},body:JSON.stringify({name:'Test'})});
  assert.equal(same.status,200);
  const session=await same.json();
  const unauthorized=await fetch(root+'/api/events?'+new URLSearchParams({code:session.code,token:'not-a-token'}));
  assert.equal(unauthorized.status,401);const legacy=await fetch(root+'/api/events?'+new URLSearchParams({code:session.code,token:session.token}));assert.equal(legacy.status,401);const missing=await fetch(root+'/api/events?'+new URLSearchParams({code:session.code}));assert.equal(missing.status,401);
  const leave=await fetch(root+'/api/leave',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(session)});
  assert.equal(leave.status,200);
 }finally{server.closeAllConnections();await new Promise(r=>server.close(r));}
});

require('node:test')('queued rename preserves extensions and rejects collisions',()=>{const {plan,exportPlan}=require('./public/rename.js');const assert=require('node:assert/strict');assert.equal(plan(['a.jpg'],{prefix:'x-',numbered:true,start:7})[0].target,'x-a_007.jpg');assert.equal(plan(['a+b.txt'],{find:'+',replace:'-'})[0].target,'a-b.txt');assert.deepEqual(JSON.parse(exportPlan(plan(['a.txt'],{prefix:'new-'}))),[{original:'a.txt',target:'new-a.txt'}]);for(const rows of [plan(['a.txt','b.txt'],{find:'a',replace:'b'}),plan(['A.txt','a.txt']),plan(['a.txt'],{prefix:'/'}),plan(['a.txt'],{find:'a',replace:'CON'})]){assert.ok(rows.some(r=>r.error));assert.throws(()=>exportPlan(rows))}assert.throws(()=>plan(['a'],{start:NaN}));});

require('node:test')('strict ZIP entries preserve preview names and reject silent renaming',async()=>{const {makeZip,validateExactNames}=require('./public/zip.js');const assert=require('node:assert/strict');for(const names of [['A.txt','a.txt'],['é.txt','e\u0301.txt'],['../x.txt'],['CON.txt'],['x'.repeat(201)],['x\u007f.txt']])assert.throws(()=>validateExactNames(names));assert.doesNotThrow(()=>validateExactNames(['hello.txt','world_001.pdf']));await assert.rejects(makeZip([{name:'../x.txt',blob:new Blob(['a'])}],()=>{},{exactNames:true}));const archive=await makeZip([{name:'hello.txt',blob:new Blob(['hello'])}],()=>{},{exactNames:true});assert.ok(archive.size>5);});

require('node:test')('ZIP manifest matches FileManifest v1 and exact archived bytes',async()=>{
 const {makeZip,createManifest,validateManifestEntries}=require('./public/zip.js');
 const {validate,compare}=await import('../filemanifest/core.mjs');
 const entries=[{name:'ready-b.txt',blob:new Blob(['world'])},{name:'ready-a.txt',blob:new Blob(['hello'])}];
 const manifest=await createManifest(entries);validate(manifest);
 assert.equal(manifest.files[0].path,'ready-a.txt');assert.equal(manifest.files[0].sha256,'2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824');
 assert.equal(manifest.files[0].size,5);
 const raw=Buffer.from(await (await makeZip(entries,()=>{},{exactNames:true,manifest:true})).arrayBuffer());
 let offset=0,found;
 while(raw.readUInt32LE(offset)===0x04034b50){const size=raw.readUInt32LE(offset+18),length=raw.readUInt16LE(offset+26),extra=raw.readUInt16LE(offset+28),name=raw.subarray(offset+30,offset+30+length).toString(),start=offset+30+length+extra;if(name==='filemanifest.json')found=JSON.parse(raw.subarray(start,start+size).toString());offset=start+size;}
 assert.deepEqual(found,manifest);assert.equal(compare(found,await createManifest([{name:'ready-a.txt',blob:new Blob(['altered'])},entries[0]]))[0].status,'modified');
 assert.throws(()=>validateManifestEntries([{name:'FILEMANIFEST.JSON',blob:new Blob(['collision'])}]));
 await assert.rejects(makeZip(entries,()=>{},{manifest:true}),/exact archive names/);
 await assert.rejects(makeZip([{name:'filemanifest.json',blob:new Blob(['x'])}],()=>{},{exactNames:true,manifest:true}),/Duplicate/);
});

test('manifest verification detects matching, modified, missing and added files',async()=>{
 const {readManifest,prepare,verify,validate}=require('./public/manifest-check.js');
 const {createManifest}=require('./public/zip.js');
 const file=(name,content)=>new File([content],name);
 const manifest=await createManifest(['same','changed','missing'].map(name=>({name:name+'.txt',blob:file(name+'.txt','hello')})));
 const data=await readManifest(new Blob([JSON.stringify(manifest)]));
 const entries=prepare([file('same.txt','hello'),file('changed.txt','world'),file('extra.txt','x'),file('filemanifest.json',JSON.stringify(manifest))],false,true);
 assert.deepEqual(await verify(data,entries),[{path:'changed.txt',status:'modified'},{path:'extra.txt',status:'added'},{path:'missing.txt',status:'missing'},{path:'same.txt',status:'unchanged'}]);
 assert.throws(()=>validate({...manifest,files:[manifest.files[0],manifest.files[0]]}),/duplicate/);
 assert.throws(()=>validate({...manifest,files:[{...manifest.files[0],path:'../escape'}]}),/Invalid/);
 assert.throws(()=>prepare([file('x.txt','a'),file('x.txt','b')]),/duplicate/);
 const nested=file('same.txt','hello');Object.defineProperty(nested,'webkitRelativePath',{value:'extracted/sub/same.txt'});
 assert.equal(prepare([nested],true)[0].path,'sub/same.txt');
 await assert.rejects(verify(data,entries,()=>{},()=>false),/cancelled/);
 await assert.rejects(readManifest(new Blob(['not JSON'])));
});
