// node tools_js/game.cjs <built game folder> <picture folder> <WxH> [tiger=4k|2k|off] [parts: play,bench]
// the built game in the installed Chrome (own empty profile, no window), real graphics card, no frame limit:
// play  = a ground battle as the Tiger, frame times from the first frame on, pictures from outside and from the seats
// bench = the game's own measuring paths on tier high
const http=require('http'),fs=require('fs'),path=require('path'),os=require('os'),{chromium}=(()=>{try{return require('playwright-core')}catch(e){return require(process.env.PWCORE)}})();
const[dir,out,size,tiger='4k',parts='play,bench']=process.argv.slice(2),[W,H]=size.split('x').map(Number);
const mt={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.webp':'image/webp','.jpg':'image/jpeg','.png':'image/png','.mp3':'audio/mpeg','.ogg':'audio/ogg','.wasm':'application/wasm'};
(async()=>{fs.mkdirSync(out,{recursive:true});
 const s=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]),f=path.join(dir,path.normalize(u==='/'?'/index.html':u));fs.readFile(f,(e,b)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mt[path.extname(f)]||'application/octet-stream'});r.end(b)})}).listen(0,'127.0.0.1');
 const prof=fs.mkdtempSync(path.join(os.tmpdir(),'t131-'));
 const c=await chromium.launchPersistentContext(prof,{channel:'chrome',headless:true,viewport:{width:W,height:H},args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-gpu-vsync','--disable-frame-rate-limit','--force_high_performance_gpu','--mute-audio']});
 const p=c.pages()[0]||await c.newPage();await c.route('**/*workers.dev/**',r=>r.abort());
 p.on('pageerror',e=>console.log('ERR',String(e.stack||e).slice(0,600)));const said=new Map();p.on('console',m=>{if(!['error','warning'].includes(m.type())||/ERR_FAILED|GPU stall|ReadPixels|X3595/.test(m.text()))return;const t=m.text().slice(0,300),n=said.get(t)||0;said.set(t,n+1);if(!n&&said.size<40)console.log(m.type(),t)});
 await p.addInitScript(()=>{try{localStorage.setItem('steelSkies.graphics','high')}catch(e){}});
 const base='http://127.0.0.1:'+s.address().port+'/?bench=quick&autostart=0&tiers=high&ab=0&paths=ground_pan,scope_600,combined_pan'+(tiger==='auto'?'':'&tiger='+tiger);
 await p.goto(base);await p.waitForFunction(()=>window.__bench&&__bench.shell,null,{timeout:120000});
 await p.addStyleTag({content:'[id*=bench]{display:none!important}'}).catch(()=>{});
 const shot=n=>p.screenshot({path:path.join(out,n+'.png')});
 const rep=()=>p.evaluate(()=>{const T=globalThis.__STEEL_SKIES_TIGER__;try{return JSON.stringify(T&&T.report?T.report():null).slice(0,700)}catch(e){return String(e)}});
 if(parts.includes('play')){
  await p.waitForTimeout(9000);await shot('hangar');console.log('hangar',await rep());
  // the battle: real frames, driven here so that it does not wait for the mouse
  const r=await p.evaluate(async()=>{const S=__bench.shell;globalThis.__STEEL_SKIES_PRESET__={biome:'meadow',tod:'noon',weather:'clear'};const t0=performance.now();const B=S.startBattle('ground','ground','tiger');const made=performance.now()-t0;
   const wait=()=>new Promise(r=>requestAnimationFrame(r));let ready=0;for(;;){await wait();const o=document.getElementById('overlay');if(S.battle!==B)return 'battle gone';if(++ready>40&&performance.now()-t0>12000)break}
   S.setExternalDriver(true);const L=[];let a=performance.now(),big=[];const t1=a;while(performance.now()-t1<14000){await wait();const dt=Math.min(.05,(performance.now()-a)/1000)||.016;S.frame(dt);const b=performance.now();L.push(b-a);if(b-a>40)big.push([Math.round(b-t1),Math.round(b-a)]);a=b}
   const M=L.slice(L.length>>1).sort((x,y)=>x-y);return{made:Math.round(made),frames:L.length,fps:+(1000*M.length/M.reduce((x,y)=>x+y,0)).toFixed(0),p99:+M[Math.floor(M.length*.99)].toFixed(1),over40ms:big.slice(0,20),calls:S.renderer.info.render.calls}});
  console.log('battle',JSON.stringify(r),'\n ',await rep());await shot('battle');
  for(const[st,h]of[['commander',1],['commander',0],['gunner',0],['loader',0],['driver',0],['radio',0]]){
   const q=await p.evaluate(async([st,h])=>{const S=__bench.shell,I=globalThis.__STEEL_SKIES_INTERIOR__;const ok=I.enter(st,!!h);const wait=()=>new Promise(r=>requestAnimationFrame(r));const L=[];let a=performance.now();const t=a;while(performance.now()-t<2500){await wait();S.frame(1/60);const b=performance.now();L.push(b-a);a=b}const M=L.slice(L.length>>1).sort((x,y)=>x-y);return[ok,Math.round(1000*M.length/M.reduce((x,y)=>x+y,0)),+M[Math.floor(M.length*.99)].toFixed(1),+Math.max(...L).toFixed(0)]},[st,h]);
   console.log(st+(h?' hatch':''),'ok',q[0],q[1]+' fps','99%:',q[2],'ms worst',q[3]);await shot('seat_'+st+(h?'H':''))}
  // the gunner's telescope, frame by frame from the key on, then a shot
  await p.evaluate(()=>{const S=__bench.shell,I=globalThis.__STEEL_SKIES_INTERIOR__;I.exit();Object.defineProperty(S.input,'locked',{get(){return true},set(){},configurable:true});
   globalThis.__key=(t,c)=>window.dispatchEvent(new KeyboardEvent(t,{code:c}));globalThis.__run=async(ms,at0)=>{const wait=()=>new Promise(r=>requestAnimationFrame(r));const L=[];let a=performance.now();const t=a;at0&&at0();while(performance.now()-t<ms){await wait();S.frame(Math.min(.05,(performance.now()-a)/1000)||.004);const b=performance.now();L.push(b-a);a=b}
    const M=L.slice(L.length>>2).sort((x,y)=>x-y);return{fps:Math.round(1000*M.length/M.reduce((x,y)=>x+y,0)),p99:+M[Math.floor(M.length*.99)].toFixed(1),first:L.slice(0,8).map(x=>+x.toFixed(1)),worst:+Math.max(...L).toFixed(1)}}});
  console.log('outside again',JSON.stringify(await p.evaluate(()=>__run(1500))));
  console.log('sight',JSON.stringify(await p.evaluate(()=>__run(2500,()=>{__key('keydown','ShiftLeft');setTimeout(()=>__key('keyup','ShiftLeft'),60)}))));await shot('sight');
  console.log('shot',JSON.stringify(await p.evaluate(()=>{const S=__bench.shell,B=S.battle;return __run(70,()=>{B.player.reload=0;B.player.reloadLeft=0;S.input.buttons&&(S.input.buttons[0]=true);window.dispatchEvent(new MouseEvent('mousedown',{button:0}));document.dispatchEvent(new MouseEvent('mousedown',{button:0,bubbles:true}))})})));await shot('sight_shot');
  console.log('after the shot',JSON.stringify(await p.evaluate(()=>{document.dispatchEvent(new MouseEvent('mouseup',{button:0,bubbles:true}));return __run(2500)})));await shot('sight_after');
  await p.evaluate(()=>{const S=__bench.shell;S.endBattle();S.setExternalDriver(false);S.showGarage()})}
 if(parts.includes('bench')){const j=await p.evaluate(()=>__bench.run());for(const r of(j&&j.runs)||[])console.log(r.path,r.error||'','cpu',r.cpu&&r.cpu.p50,r.cpu&&r.cpu.p95,'gpu',r.gpu&&r.gpu.total&&r.gpu.total.p50,r.gpu&&r.gpu.total&&r.gpu.total.p95,'calls',r.calls&&r.calls.p50,'tris',r.triangles&&r.triangles.p50,'tiger',(r.extra&&r.extra.tiger)||r.tiger,'canvas',(j.canvas||[]).join('x'))}
 await c.close();s.close();fs.rmSync(prof,{recursive:true,force:true})})().catch(e=>{console.error('FAIL',e.message.slice(0,900));process.exit(1)});
