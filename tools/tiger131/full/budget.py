"""shares a set's triangle budget among its objects.  An object of n triangles and size d (m) gets about c*sqrt(n*d): long and intricate things
keep their shape, a bolt keeps some tens.  rows: (n, d, lo, front) -> list of target counts"""
FRONT=.18            # lettering: only the front faces stay, thinned
def share(rows,budget):
    def one(c,n,d,lo,fr):
        if lo==0: return 0
        if lo==2: return n*FRONT
        t=min(n,max(20,c*(n*max(d,.004))**.5)); return min(t,n*lo) if lo else t
    a,b=0.,4000.
    for _ in range(50):
        c=(a+b)/2
        if sum(one(c,*r) for r in rows)>budget: b=c
        else: a=c
    return [one(a,*r) for r in rows],a
if __name__=='__main__':
    import json;from sets import SETS
    for s,S in SETS.items():
        R=[]
        for m,g in S['parts']:
            try: R+=[(m,r) for r in json.load(open(f'dry/st_{m}.json')) if g in('*',r[0])]
            except OSError: pass
        if not R: continue
        rows=[]
        for m,(g,nm,n,d,a,mat,lo,fr,w) in R:
            if lo is None: lo=2 if fr and mat.startswith('ink') else 0 if mat.startswith('ink') or nm.startswith('decal') else 0 if nm.startswith('weld') and (w or 0)<.013 else None
            rows.append((n,d,lo,fr))
        T,c=share(rows,S['tris']);G={}
        for (m,r),t in zip(R,T): G[r[0]]=G.get(r[0],0)+t
        z=sorted(zip(T,R),key=lambda q:-q[0]);print('\n',s,'objects',len(R),'c',round(c,1),'sum',round(sum(T)),{k:round(v) for k,v in G.items()});print('   top',[(r[1],r[2],round(t)) for t,(m,r) in z[:7]]);b=[t for t,(m,r) in z if .015<r[3]<.04 and t];print('   small part median',sorted(b)[len(b)//2] if b else '-', 'at floor',sum(1 for t in T if t==20))
