// node tools_js/look.cjs <page folder> <picture folder> <WxH> "name=x,height,fwd,tx,ty,tz,fov[=mode];..."
// opens the page in the installed Chrome (own empty profile, no window) on the real graphics card without a frame limit, prints fps and card time per view, saves pictures
const http=require('http'),fs=require('fs'),path=require('path'),os=require('os'),{chromium}=require('playwright-core');
const[dir,out,size,list]=process.argv.slice(2),[W,H]=size.split('x').map(Number),mt={'.html':'text/html','.json':'application/json','.webp':'image/webp','.jpg':'image/jpeg'};
(async()=>{fs.mkdirSync(out,{recursive:true});
 const s=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]),f=path.join(dir,path.normalize(u==='/'?'/index.html':u));fs.readFile(f,(e,b)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mt[path.extname(f)]||'application/octet-stream'});r.end(b)})}).listen(0,'127.0.0.1');
 const prof=fs.mkdtempSync(path.join(os.tmpdir(),'t131-'));
 const c=await chromium.launchPersistentContext(prof,{channel:'chrome',headless:true,viewport:{width:W,height:H},args:['--enable-gpu','--use-angle=d3d11','--ignore-gpu-blocklist','--disable-gpu-vsync','--disable-frame-rate-limit','--force_high_performance_gpu']});
 const p=c.pages()[0]||await c.newPage();p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('LOG',m.text().slice(0,200)));
 const t0=Date.now();await p.goto('http://127.0.0.1:'+s.address().port+'/');await p.waitForFunction(()=>document.body.dataset.ready,null,{timeout:120000});console.log('loaded in',((Date.now()-t0)/1000).toFixed(1),'s');
 console.log(await p.evaluate(()=>{const g=__v.r.getContext(),x=g.getExtension('WEBGL_debug_renderer_info');return x?g.getParameter(x.UNMASKED_RENDERER_WEBGL):'?'}));
 for(const m of list.split(';')){const[n,v,md]=m.split('=');
  await p.evaluate(([v,md])=>{const a=v.split(',').map(Number);if(md)__v.look(md);__v.ctl.minDistance=.05;__v.cam.position.set(...a.slice(0,3));__v.ctl.target.set(...a.slice(3,6));if(a[6]){__v.cam.fov=a[6];__v.cam.updateProjectionMatrix()}__v.ctl.update()},[v,md]);
  await p.waitForTimeout(1200);
  const q=await p.evaluate(()=>new Promise(res=>{const L=[];let a=performance.now();const f=t=>{const b=performance.now();L.push(b-a);a=b;L.length<400&&L.reduce((x,y)=>x+y,0)<4000?requestAnimationFrame(f):(L.sort((x,y)=>x-y),res({n:L.length,mean:L.reduce((x,y)=>x+y,0)/L.length,p99:L[Math.floor(L.length*.99)],ms:document.getElementById('ms').textContent,tris:__v.r.info.render.triangles,calls:__v.r.info.render.calls}))};requestAnimationFrame(f)}));
  console.log(n,(1000/q.mean).toFixed(0)+' fps',q.mean.toFixed(2)+' ms','99%: '+q.p99.toFixed(2)+' ms',q.ms,'tris',q.tris,'calls',q.calls);await p.screenshot({path:path.join(out,n+'.png')})}
 await c.close();s.close();fs.rmSync(prof,{recursive:true,force:true})})().catch(e=>{console.error('FAIL',e.message);process.exit(1)});
