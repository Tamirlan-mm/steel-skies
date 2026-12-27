"""venv/bin/python full/lod2.py <bake folder> <out folder> [error mm]   reduced meshes for the middle distance with meshoptimizer (error-bounded, keeps uv seams); writes <out>/mid/<set>.npz/.json and <out>/proxy.json (position-only shadow bodies, one per moving frame)"""
import sys,json,os,subprocess,base64,numpy as np
src,dst=sys.argv[1:3];err=float(sys.argv[3])/1000 if len(sys.argv)>3 else .008;os.makedirs(dst+'/mid',exist_ok=True);tmp=dst+'/raw';os.makedirs(tmp,exist_ok=True);here=os.path.dirname(os.path.abspath(__file__));job=[];S={};body={}
for s in('hull','fit','rear','run','turret'):
    if not os.path.exists(f'{src}/{s}.npz'): continue
    J=json.load(open(f'{src}/{s}.json'));Z=np.load(f'{src}/{s}.npz');S[s]=(J,Z)
    for g in J['groups']:
        f=f'{tmp}/{s}_{g}';Z[g+'|p'].astype('<f4').tofile(f+'.p');np.concatenate([Z[g+'|n'],Z[g+'|u']],1).astype('<f4').tofile(f+'.a');Z[g+'|i'].astype('<u4').tofile(f+'.i');c=len(J['layout'].get(g,[1]));job.append(dict(f=f,err=err*(1.5 if c>20 else 1),small=.03 if c>1 else .05))
json.dump(job,open(tmp+'/job.json','w'));subprocess.run(['node',here+'/../tools_js/lod2.mjs',tmp+'/job.json'],check=True)
for s,(J,Z) in S.items():
    out={};n=0
    for g in J['groups']:
        i=np.fromfile(f'{tmp}/{s}_{g}.o','<u4')
        if not len(i): continue
        if not g.startswith(('lid_','cupola_lid','loader_lid','deck_hatch','escape_lid')):      # lids move, they cast on their own
            q=Z[g+'|p'];f=i.reshape(-1,3)
            if g=='link': b=np.array([[x,y,z] for x in(0,1) for y in(0,1) for z in(0,1)])*(q.max(0)-q.min(0))+q.min(0);q=b;f=np.array([0,2,3,0,3,1,4,5,7,4,7,6,0,1,5,0,5,4,2,6,7,2,7,3,0,4,6,0,6,2,1,3,7,1,7,5]).reshape(-1,3)
            for M in J['layout'].get(g,[np.eye(4).ravel().tolist()]): M=np.array(M).reshape(4,4);body.setdefault(J['frame'][g],[]).append((q@M[:3,:3].T+M[:3,3],f,g=='link'))
        u,first,inv=np.unique(i,return_index=True,return_inverse=True);od=np.argsort(first);rank=np.empty(len(od),'i4');rank[od]=np.arange(len(od));keep=u[od]
        for k in 'pnu': out[g+'|'+k]=Z[g+'|'+k][keep]
        out[g+'|i']=rank[inv.ravel()].astype('i4');n+=len(i)//3*len(J['layout'].get(g,[1]))
    J['groups']=[g for g in J['groups'] if g+'|i' in out];J.pop('see',0);np.savez(f'{dst}/mid/{s}.npz',**out);json.dump(J,open(f'{dst}/mid/{s}.json','w'));print(s,'full',sum(len(Z[g+'|i'])//3*len(J['layout'].get(g,[1])) for g in J['groups']),'mid',n,{g:len(out[g+'|i'])//3 for g in J['groups']})
P={};job=[]
for fr,L in body.items():
    v=[];f=[];k=0
    for a,b,box in L:
        if not box: v.append(a);f.append(b+k);k+=len(a)
    v=np.concatenate(v);f=np.concatenate(f);key,first,inv=np.unique(np.round(v*2e4).astype('i8'),axis=0,return_index=True,return_inverse=True);f=inv.ravel()[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];v=v[first];n=f'{tmp}/body_{fr}';v.astype('<f4').tofile(n+'.p');np.zeros((len(v),5),'<f4').tofile(n+'.a');f.astype('<u4').tofile(n+'.i');job.append(dict(f=n,err=.014,small=.12,plain=1));body[fr]=(v,[q for q in L if q[2]])
json.dump(job,open(tmp+'/job2.json','w'));subprocess.run(['node',here+'/../tools_js/lod2.mjs',tmp+'/job2.json'],check=True)
for fr,(v,boxes) in body.items():
    i=np.fromfile(f'{tmp}/body_{fr}.o','<u4').astype('i8');u,inv=np.unique(i,return_inverse=True);p=[v[u]];t=[inv.ravel()];k=len(u)
    for a,b,_ in boxes: p.append(a);t.append(b.ravel()+k);k+=len(a)
    p=np.concatenate(p);i=np.concatenate(t);lo=p.min(0);sz=np.maximum(p.max(0)-lo,1e-6)
    P[fr]=dict(lo=lo.round(5).tolist(),size=sz.round(5).tolist(),v=len(p),t=len(i)//3,b64p=base64.b64encode(np.round((p-lo)/sz*65535).astype('<u2').tobytes()).decode(),b64i=base64.b64encode(i.astype('<u2' if len(p)<65536 else '<u4').tobytes()).decode())
json.dump(P,open(f'{dst}/proxy.json','w'));print('proxy',{k:(v['v'],v['t']) for k,v in P.items()},os.path.getsize(f'{dst}/proxy.json'))
