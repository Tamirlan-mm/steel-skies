"""Painted marks of No. 340 (photos 05, 09, 11: white number 340, red star with white edge, white name) traced stroke by stroke and thrown through base's solved cameras onto the casting
-> full/turret_npz/marks.json, points in the turret frame (x left, v forward from the axis, z). Run again after a change of the shell:  ./full/rq.sh venv/bin/python full/turret_marks.py"""
import os,sys,json,math
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT);sys.path[:0]=[ROOT+'/spec',ROOT+'/full']
import numpy as np,bpy;from mathutils.bvhtree import BVHTree;from mathutils import Matrix;from ray import Cam
K={'05':'kubinka/05_340_rear_left.jpg','09':'kubinka/09_340_right_profile.jpg','11':'kubinka/11_340_front_right.jpg'}
TF=json.load(open('spec/obs/solved.json'))['tF'][0];d=np.load('full/turret_npz/shell.npz');T=BVHTree.FromPolygons(d['v'].tolist(),d['f'].tolist());F=np.diag([1.,-1.,1.])
def hit(k,px,py):
    c=Cam(K[k]);R=F@np.array(Matrix.Rotation(math.radians(c.yaw),3,'Z').inverted())@F;p=R@(c.pos-np.array([0,TF,0]));e=c.ray(px,py);e=R@(e/np.linalg.norm(e));q,_,_,t=T.ray_cast(p.tolist(),e.tolist());return (None,0) if q is None else (np.array(q),t/c.f)
def dense(P,n=5): return [(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for a,b in zip(P,P[1:]) for i in range(n)]+[P[-1]]
# crop (photo, x0, y0, enlargement): list of (width in crop pixels, stroke)
CR={'L340':('05',1015,480,6.818,[(46,[(52,81),(262,93)]),(47,[(268,84),(178,238)]),(47,[(172,238),(245,243),(292,275),(312,325),(298,374),(255,404),(208,405),(163,382),(134,340),(116,300)]),
 (45,[(500,112),(398,296)]),(42,[(476,109),(578,117)]),(46,[(560,112),(588,290),(608,452)]),(42,[(392,290),(626,305)]),
 (48,[(715,118),(752,128),(785,180),(808,280),(822,390),(816,442),(786,456),(742,440),(695,370),(672,270),(664,180),(680,135),(715,118)])]),
'Lname':('11',1190,580,9.2857,[(32,[(258,305),(145,447)]),(32,[(193,430),(218,500),(224,565),(208,645),(150,702)]),(28,[(248,450),(278,560),(308,697)]),(28,[(352,498),(395,520),(428,600),(436,672),(405,710),(368,690),(343,620),(334,545),(352,498)]),
 (27,[(503,512),(507,600),(500,680),(478,712)]),(28,[(520,512),(548,610),(588,732)]),(24,[(652,532),(605,540),(588,585),(608,635),(655,640)]),(26,[(655,532),(672,640),(712,752)]),(24,[(628,640),(645,748)]),(26,[(700,540),(722,640),(757,752)]),(26,[(702,540),(765,545),(797,600),(785,645),(735,648)]),
 (25,[(820,545),(840,650),(872,770)]),(25,[(885,555),(910,660),(945,778)]),(22,[(838,652),(912,664)]),(25,[(935,567),(955,660),(992,776)]),(22,[(990,772),(1002,572)]),(25,[(1000,567),(1020,660),(1058,780)]),(25,[(1045,565),(1068,680),(1102,790)]),(24,[(1096,555),(1072,650)]),(24,[(1072,650),(1095,710),(1130,788)])]),
'R340':('09',690,420,5.1724,[(50,[(728,102),(935,90)]),(48,[(925,85),(752,282)]),(50,[(790,262),(835,268),(853,310),(852,375),(822,440),(768,487),(712,478),(682,430),(677,378)]),
 (44,[(1108,58),(915,318)]),(40,[(1088,55),(1198,53)]),(46,[(1178,58),(1138,290),(1090,490)]),(62,[(925,308),(1172,290)]),(47,[(1370,55),(1418,75),(1432,150),(1412,280),(1383,395),(1330,448),(1268,455),(1232,410),(1232,330),(1250,210),(1285,110),(1328,65),(1370,55)])]),
'Rname':('09',690,430,10.,[(22,[(320,555),(195,740)]),(20,[(200,745),(175,900),(118,1095)]),(22,[(278,825),(283,890),(250,1000),(195,1125),(148,1188),(132,1145),(160,1020),(210,910),(250,840),(278,825)]),(22,[(372,815),(330,900),(265,1050),(205,1170)]),(22,[(385,830),(340,960),(280,1148)]),
 (22,[(498,755),(435,800),(412,880),(425,935),(475,915)]),(22,[(490,780),(440,960),(398,1105)]),(22,[(425,945),(352,1110)]),(22,[(535,790),(505,905),(440,1100)]),(23,[(545,745),(585,705),(598,745),(578,830),(518,918)]),
 (22,[(650,690),(602,870),(560,1045)]),(23,[(705,662),(652,850),(622,1040)]),(20,[(602,895),(648,865)]),(24,[(755,645),(703,850),(710,1045)]),(24,[(822,632),(790,800),(788,1005)]),(22,[(722,1030),(762,840),(812,690)]),(27,[(905,602),(875,760),(886,900),(860,1040)]),(26,[(1105,492),(1000,572),(922,680),(890,770)]),(27,[(900,800),(972,922)])])}
STAR={'L':('05',1015,480,6.818,[(937,172),(970,272),(1045,284),(1004,335),(1043,442),(985,392),(935,426),(930,328),(860,262),(934,258)])}
out=dict(strokes=[],stars=[])
for nm,(k,x0,y0,e,L) in CR.items():
    for w,P in L:
        H=[hit(k,x0+a/e,y0+b/e) for a,b in dense(P)];H=[(q,s) for q,s in H if q is not None and abs(q[0])>.35]
        if len(H)<2: print('lost',nm,P[0]);continue
        out['strokes'].append(dict(part=nm,w=round(w/e*float(np.mean([s for _,s in H]))*(2.1 if nm=='Rname' else 1),4),closed=P[0]==P[-1],p=[[round(float(c),4) for c in q] for q,_ in H]))
k,x0,y0,e,P=STAR['L'];pts=[hit(k,x0+a/e,y0+b/e)[0] for a,b in P];out['stars'].append(dict(part='Lstar',p=[[round(float(c),4) for c in q] for q in pts]))
# right star: nearly weathered away in photo 09; its place is read there, its size taken from the left one
c=np.mean(pts,0);q=hit('09',690+330/5.1724,420+235/5.1724)[0];out['stars'].append(dict(part='Rstar',p=[[round(float(z),4) for z in (q[0]+(-(w[0]-c[0])),q[1]+(w[1]-c[1]),q[2]+(w[2]-c[2]))] for w in pts]))
json.dump(out,open('full/turret_npz/marks.json','w'))
for nm in CR:
    A=np.array([q for s in out['strokes'] if s['part']==nm for q in s['p']]);print(nm,'v %.3f..%.3f z %.3f..%.3f'%(A[:,1].min(),A[:,1].max(),A[:,2].min(),A[:,2].max()),'w',[s['w'] for s in out['strokes'] if s['part']==nm][:6])
for s in out['stars']: A=np.array(s['p']);print(s['part'],A.min(0).round(3),A.max(0).round(3))
