"""CC0 photographs of the living species (iNaturalist), for comparison only: never commit them."""
import json,os,sys,subprocess,concurrent.futures as F,urllib.parse as P,time
S=sys.argv[1].rstrip('/')+'/'  # python fetch_photos.py <folder>
UA='asset-fetch/1.0'
sp={'oak':'Quercus robur','beech':'Fagus sylvatica','poplar':'Populus nigra','birch':'Betula pendula','spruce':'Picea abies','pine':'Pinus sylvestris','apple':'Malus domestica','palm':'Phoenix dactylifera','hawthorn':'Crataegus monogyna','hazel':'Corylus avellana','tamarix':'Tamarix','atriplex':'Atriplex halimus'}
def go(kv):
    k,n=kv; out=[]
    r=subprocess.run(['curl','-sS','-m','60','-A',UA,'https://api.inaturalist.org/v1/observations?'+P.urlencode({'taxon_name':n,'photo_license':'cc0','per_page':60,'order_by':'votes','quality_grade':'research' if k not in('apple',) else 'any'})],capture_output=True).stdout
    try: d=json.loads(r)
    except Exception as e: return k,[str(r[:100])]
    for o in d.get('results',[]):
        for p in o.get('photos',[]):
            if p.get('license_code')=='cc0': out.append((p['id'],p['url'].replace('/square.','/medium.')))
    out=out[:48]; os.makedirs(S+k,exist_ok=True)
    def g(x):
        f=S+k+'/%d.jpg'%x[0]
        if not os.path.exists(f): subprocess.run(['curl','-sSL','-m','40','-A',UA,x[1],'-o',f])
    with F.ThreadPoolExecutor(8) as ex: list(ex.map(g,out))
    json.dump(out,open(S+k+'/list.json','w')); return k,len(out),d.get('total_results')
res=[]
with F.ThreadPoolExecutor(3) as ex:
    for r in ex.map(go,sp.items()): print(r,flush=True)
