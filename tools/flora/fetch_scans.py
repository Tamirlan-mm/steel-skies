"""CC0 scans for the trees: Poly Haven barks and conifer twigs, ambientCG leaves and barks."""
import json,sys,os,subprocess,concurrent.futures as F
S=sys.argv[1].rstrip('/')+'/ph/'  # python fetch_scans.py <src folder>
UA='asset-fetch/1.0'
def get(u,o):
    os.makedirs(os.path.dirname(o),exist_ok=True)
    if os.path.exists(o) and os.path.getsize(o)>0: return o
    subprocess.run(['curl','-sSL','-m','100','-A',UA,u,'-o',o]); return o
jobs=[]
def api(i): return json.loads(subprocess.run(['curl','-sSL','-m','40','-A',UA,'https://api.polyhaven.com/files/'+i],capture_output=True).stdout)
tex=['pine_bark','bark_willow_02','japanese_sycamore','palm_bark','palm_tree_bark','tree_bark_03','sakura_bark','bark_brown_02','jolcham_oak_bark_01']
mods={'fir_tree_01':['twig','bark','trunk_a'],'pine_tree_01':['twig','bark','trunk'],'fir_sapling_medium':['twig','bark']}
for t in tex:
    d=api(t)
    for k in d:
        if k in('Diffuse','nor_gl','arm','Displacement','Rough','AO'):
            f=d[k].get('2k',{}).get('jpg') or d[k].get('2k',{}).get('png')
            if f: jobs.append((f['url'],S+t+'/'+os.path.basename(f['url'])))
for m,ks in mods.items():
    d=api(m); print(m,[k for k in d])
    for k in d:
        if any(k.startswith(x) for x in ks) and k.rsplit('_',1)[-1] in('diff','alpha','gl','rough','mask','arm','translucent'):
            r='4k' if k.startswith('twig') else '2k'
            q=d[k].get(r) or d[k].get('2k') or d[k].get('1k'); f=q.get('png') if ('alpha' in k or 'mask' in k) and q.get('png') else (q.get('jpg') or q.get('png'))
            jobs.append((f['url'],S+m+'/'+os.path.basename(f['url'])))
with F.ThreadPoolExecutor(12) as ex: list(ex.map(lambda j:get(*j),jobs))
print(len(jobs))

# ambientCG sets: unpacked zips
for a in 'LeafSet016 LeafSet024 LeafSet014 LeafSet009 LeafSet001 LeafSet002 LeafSet013 Bark012 Bark007 Bark014 Bark004 Bark001 Bark015'.split():
    o=S+'../acg/'+a+'/'; os.makedirs(o,exist_ok=True)
    if not os.path.exists(o+a+'_2K-JPG_Color.jpg'):
        get('https://ambientcg.com/get?file='+a+'_2K-JPG.zip',o+'z.zip'); subprocess.run(['unzip','-qo','-d',o,o+'z.zip']); os.remove(o+'z.zip')
