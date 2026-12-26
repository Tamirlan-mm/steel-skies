# packs the binary files as base64 JSON: some hosts refuse to serve .glb and .hdr to a page
import base64,json,shutil,os
for f in('turret.glb','wheel.glb','hangar.hdr'):
    b=open('view/'+f,'rb').read();json.dump({'bytes':len(b),'b64':base64.b64encode(b).decode()},open('view/'+f.rsplit('.',1)[0]+'.json','w'))
for f in os.listdir('pub'): os.remove('pub/'+f)
for f in os.listdir('view'):
    if not f.endswith(('.glb','.hdr')): shutil.copy('view/'+f,'pub/'+f)
print({f:os.path.getsize('pub/'+f) for f in sorted(os.listdir('pub'))})
