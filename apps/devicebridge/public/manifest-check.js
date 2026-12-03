'use strict';
// FileManifest v1 compatibility, adapted from apps/filemanifest/core.mjs.
// No network, storage writes or archive extraction.
(function(root){
 const LIMIT=64*1024*1024,COUNT=1000,MANIFEST_BYTES=8*1024*1024,TOTAL=240*1024*1024;
 const validPath=p=>typeof p==='string'&&p.length>0&&p.length<=1024&&!/[\\\x00-\x1f\x7f]/.test(p)&&p.split('/').every(s=>s&&s!=='.'&&s!=='..');
 function validate(m){
  if(!m||m.version!==1||m.algorithm!=='SHA-256'||!Array.isArray(m.files)||m.files.length>COUNT)throw Error('Invalid manifest format or file count.');
  const seen=new Set(),files=[];
  for(const f of m.files){
   if(!f||!validPath(f.path)||seen.has(f.path)||!Number.isSafeInteger(f.size)||f.size<0||f.size>LIMIT||typeof f.sha256!=='string'||!/^[a-f0-9]{64}$/.test(f.sha256))throw Error('Invalid or duplicate manifest entry.');
   seen.add(f.path);files.push({path:f.path,size:f.size,sha256:f.sha256});
  }
  return {version:1,algorithm:'SHA-256',files};
 }
 async function readManifest(blob){
  if(!(blob instanceof Blob)||!blob.size||blob.size>MANIFEST_BYTES)throw Error('Choose a JSON manifest up to 8 MiB.');
  return validate(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await blob.arrayBuffer())));
 }
 function prepare(files,folder=false,ignoreManifest=false){
  if(!Array.isArray(files)||files.length>COUNT+1)throw Error('Select at most 1,000 files plus the manifest.');
  let rootName=null,total=0;const entries=[],seen=new Set();
  for(const file of files){
   if(!(file instanceof Blob))throw Error('Invalid file selection.');
   let path=file.name;
   if(folder){
    const relative=file.webkitRelativePath;
    if(!validPath(relative)||!relative.includes('/'))throw Error('Folder paths unavailable. Select individual files instead.');
    const slash=relative.indexOf('/'),prefix=relative.slice(0,slash);
    if(rootName!==null&&rootName!==prefix)throw Error('Choose one extracted folder.');
    rootName=prefix;path=relative.slice(slash+1);
   }
   if(ignoreManifest&&path==='filemanifest.json')continue;
   if(!validPath(path)||seen.has(path)||file.size>LIMIT)throw Error('Invalid, duplicate or oversized selected file: '+String(path).slice(0,120));
   seen.add(path);total+=file.size;if(total>TOTAL||entries.length>=COUNT)throw Error('Verification limit is 1,000 files and 240 MiB total.');
   entries.push({path,blob:file});
  }
  return entries;
 }
 async function verify(manifest,entries,progress=()=>{},isCurrent=()=>true){
  const expected=new Map(validate(manifest).files.map(f=>[f.path,f]));
  const actual=new Map(entries.map(f=>[f.path,f.blob]));
  const paths=[...new Set([...expected.keys(),...actual.keys()])].sort(),results=[];
  if(!root.crypto?.subtle)throw Error('SHA-256 requires HTTPS or localhost.');
  for(const path of paths){
   if(!isCurrent())throw Error('Verification cancelled.');
   const wanted=expected.get(path),blob=actual.get(path);
   let status;
   if(!wanted)status='added';
   else if(!blob)status='missing';
   else if(blob.size!==wanted.size)status='modified';
   else{
    const digest=await root.crypto.subtle.digest('SHA-256',await blob.arrayBuffer());
    if(!isCurrent())throw Error('Verification cancelled.');
    const hex=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
    status=hex===wanted.sha256?'unchanged':'modified';
   }
   results.push({path,status});progress(results.length,paths.length);
  }
  return results;
 }
 const api={validate,readManifest,prepare,verify};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.DeviceBridgeManifest=api;
})(globalThis);
