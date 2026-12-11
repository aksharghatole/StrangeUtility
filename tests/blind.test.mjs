import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync,existsSync} from 'node:fs';import {execFileSync} from 'node:child_process';const root='apps/blind/';const read=p=>readFileSync(root+p,'utf8');test('Blind assets and app-relative manifest exist',()=>{const m=JSON.parse(read('manifest.webmanifest'));assert.equal(m.scope,'./');assert.equal(m.start_url,'./');assert.equal(m.id,'./');for(const f of ['index.html','sw.js','icon.svg',...m.icons.map(i=>i.src)])assert.ok(existsSync(root+f));});test('isolated browser cache and storage; native key preserved',()=>{const html=read('index.html'),sw=read('sw.js');assert.match(html,/window\.BlindNative\?'colour-lens':'strangeutility\.blind\.palette\.v1'/);assert.match(html,/localStorage\.setItem\(paletteKey,JSON\.stringify\(saved\)\)/);assert.doesNotMatch(html,/localStorage\.setItem\('colour-lens'/);assert.match(sw,/strangeutility-blind-v9/);assert.match(sw,/req\.url\.startsWith\(self\.registration\.scope\)/);execFileSync(process.execPath,['--check',root+'sw.js']);});test('native project and asset sync retained',()=>{assert.ok(existsSync(root+'android/app/src/main/java/com/colourlens/blind/MainActivity.java'));assert.match(read('android/app/build.gradle'),/rootProject\.projectDir\.parentFile/);assert.match(read('android/app/build.gradle'),/applicationId 'com\.colourlens\.blind'/);});

test('integrated contrast repair agrees with parked ContrastField and unrounded thresholds',async()=>{const {contrast,repair}=await import('../apps/contrastfield/core.mjs');const {runInNewContext}=await import('node:vm');const html=read('index.html');const linear=html.match(/const toLinear=.*?;\n/)[0];const lum=html.match(/function luminance\(rgb\)\{[^\n]+\}/)[0];const ratio=html.match(/function contrast\(a,b\)\{[^\n]+\}/)[0];const fn=html.slice(html.indexOf('function repairTextContrast('),html.indexOf('let contrastSuggestion='));const check=runInNewContext(linear+lum+ratio+fn+';repairTextContrast');const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16));const hex=a=>'#'+Array.from(a,v=>v.toString(16).padStart(2,'0')).join('');for(const [a,b,t] of [['#aaaaaa','#ffffff',4.5],['#777777','#777777',7],['#000000','#ffffff',7],['#ff0000','#222222',4.5],['#aaaaaa','#ffffff',3]]){const got=check(rgb(a),rgb(b),t),expected=repair(a,b,t);assert.equal(got?hex(got):null,expected);if(got)assert.ok(contrast(hex(got),b)>=t)}});

test('sample state blocks stale speech and capture, including transparent pixels',async()=>{
 const {runInNewContext}=await import('node:vm');const html=read('index.html');
 const state=html.slice(html.indexOf('function setSampleState('),html.indexOf('function show('));
 const sample=html.slice(html.indexOf('function sample(){'),html.indexOf('function loop('));
 const speech=html.slice(html.indexOf('function speakColour('),html.indexOf("$('speak').onclick"));
 const nodes=new Map(),copyButton={disabled:false},spoken=[],updates=[];
 const get=id=>{if(!nodes.has(id))nodes.set(id,{textContent:'',disabled:false,value:'1',setAttribute(){}});return nodes.get(id)};
 const env={ $:get,document:{querySelectorAll:()=>[copyButton]},window:{BlindNative:{}},sampleValid:false,pendingSample:false,lastAnnounced:'',lastSpoken:0,mode:'photo',rect:{},src:{width:1,height:1},point:{x:.5,y:.5},sc:{getImageData:()=>({data:env.rgba})},rgba:[255,0,0,0],video:{readyState:2},current:[255,0,0],currentName:'Red',basicColour:()=> 'Red',say:t=>spoken.push(t),status:t=>updates.push(t),stopSpeech:()=>{}};
 runInNewContext(state+sample+speech+";globalThis.api={setSampleState,sample,speakColour,requireSample}",env);
 env.show=(rgb,source)=>env.api.setSampleState(true,source);
 env.api.setSampleState(false,'No current colour');
 env.api.speakColour();assert.equal(spoken.length,0);assert.ok(get('save').disabled&&copyButton.disabled);
 env.rgba=[255,0,0,255];assert.equal(env.api.sample(),true);assert.equal(get('save').disabled,false);
 env.api.speakColour();assert.deepEqual(spoken,['Red']);
 env.rgba=[255,0,0,0];assert.equal(env.api.sample(),false);env.api.speakColour(true);
 assert.deepEqual(spoken,['Red']);assert.ok(get('captureFg').disabled&&get('setGarmentA').disabled);assert.match(get('sampleState').textContent,/Transparent area/);
 env.pendingSample=true;env.rgba=[255,0,0,255];assert.equal(env.api.sample(),false);assert.equal(env.api.requireSample(),false);
 env.pendingSample=false;env.mode='camera';env.video.readyState=1;assert.equal(env.api.sample(),false);assert.match(get('sampleState').textContent,/Waiting for a camera frame/);
});
