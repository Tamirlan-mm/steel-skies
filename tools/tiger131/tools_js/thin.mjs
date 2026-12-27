// node thin.mjs <prefix>: thins many welded objects at once, each to its own absolute error. <prefix>.json [{vo,vn,io,in,err}], .p float32 xyz, .i uint32 -> .o uint32 indices, .n uint32 counts
import fs from 'fs';import{MeshoptSimplifier as S}from 'meshoptimizer/simplifier';
await S.ready;const f=process.argv[2],rd=(n,T)=>{const b=fs.readFileSync(f+n);return new T(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))},P=rd('.p',Float32Array),I=rd('.i',Uint32Array),out=[],cnt=[];
for(const o of JSON.parse(fs.readFileSync(f+'.json'))){let i=I.slice(o.io,o.io+o.in);if(o.err>0&&i.length>36)[i]=S.simplify(i,P.subarray(o.vo*3,(o.vo+o.vn)*3),3,0,o.err,['ErrorAbsolute']);out.push(Buffer.from(i.buffer,i.byteOffset,i.byteLength));cnt.push(i.length)}
fs.writeFileSync(f+'.o',Buffer.concat(out));fs.writeFileSync(f+'.n',Buffer.from(new Uint32Array(cnt).buffer));
