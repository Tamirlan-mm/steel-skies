import fs from 'fs';import{MeshoptSimplifier as S}from 'meshoptimizer/simplifier';
await S.ready;const f32=f=>{const b=fs.readFileSync(f);return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))},u32=f=>{const b=fs.readFileSync(f);return new Uint32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
for(const j of JSON.parse(fs.readFileSync(process.argv[2]))){const p=f32(j.f+'.p'),a=f32(j.f+'.a');let i=u32(j.f+'.i');const n0=i.length/3;
 // loose parts below j.small metres go first
 {const n=p.length/3,par=new Int32Array(n).map((_,k)=>k),find=x=>{while(par[x]!==x){par[x]=par[par[x]];x=par[x]}return x};const at=new Map();for(let k=0;k<n;k++){const key=Math.round(p[3*k]*5e4)+','+Math.round(p[3*k+1]*5e4)+','+Math.round(p[3*k+2]*5e4);const o=at.get(key);if(o===undefined)at.set(key,k);else par[find(k)]=find(o)}
  for(let t=0;t<i.length;t+=3){const x=find(i[t]);par[find(i[t+1])]=x;par[find(i[t+2])]=find(x)}
  const lo=new Map();for(let k=0;k<n;k++){const r=find(k);let b=lo.get(r);if(!b)lo.set(r,b=[1e9,1e9,1e9,-1e9,-1e9,-1e9]);for(let c=0;c<3;c++){b[c]=Math.min(b[c],p[3*k+c]);b[c+3]=Math.max(b[c+3],p[3*k+c])}}
  const big=new Set();for(const[r,b]of lo)if(Math.hypot(b[3]-b[0],b[4]-b[1],b[5]-b[2])>=j.small)big.add(r);const o=[];for(let t=0;t<i.length;t+=3)if(big.has(find(i[t])))o.push(i[t],i[t+1],i[t+2]);i=new Uint32Array(o)}
 const n1=i.length/3;if(i.length){const w=j.plain?[0,0,0,0,0]:[.1,.1,.1,.3,.3];const[r,e]=S.simplifyWithAttributes(i,p,3,a,5,w,null,0,j.err,['ErrorAbsolute','Prune',...(process.env.PERM?['Permissive']:[])]);i=r;console.log(j.f.split('/').pop(),n0,'->',n1,'->',i.length/3,'err',e.toFixed(4))}
 fs.writeFileSync(j.f+'.o',Buffer.from(i.buffer,i.byteOffset,i.byteLength))}
