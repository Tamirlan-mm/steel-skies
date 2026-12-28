# name: (prior, sigma)  metres (yaw, elev in degrees)
PRI=dict(wr=(.4145,.003),wf1=(1.806,.02),wf2=(.878,.02),wf3=(-.124,.02),wf4=(-1.009,.02),wf5=(-1.903,.02),wz=(.452,.04),pit=(0,.01),
 dz1=(0,.006),dz2=(0,.006),dz3=(0,.006),dz4=(0,.006),dz5=(0,.006),
 tyx=(1.40,.03),hubx=(1.44,.06),idF=(2.555,.02),idZ=(.700,.02),idx=(1.44,.06),spF=(-2.655,.02),spZ=(.655,.02),spx=(1.40,.08),
 spoX=(1.300,.015),spoZ=(1.175,.015),spfF=(2.187,.03),sprF=(-2.705,.03),lowX=(.925,.012),roofX=(.925,.015),roofZ=(1.625,.012),glF=(1.408,.025),
 noF=(2.903,.02),noZ=(.762,.02),beF=(2.42,.06),beZ=(.42,.03),
 flF=(2.770,.06),flZ=(1.184,.03),ftF=(3.05,.05),ftZ=(.90,.08),fox=(1.500,.01),fix=(.900,.04),
 drR=(.183,.01),drx=(1.205,.03),drz=(1.552,.03),drFf=(-1.410,.04),drFr=(-2.390,.04),dr2F=(-.42,.04),dr2r=(-2.39,.04),
 deF=(-2.245,.025),rkF=(-2.970,.025),rkZ=(.918,.025),brF=(-2.45,.08),brZ=(.42,.04),exX=(.46,.02),exF=(-3.02,.06),exZ=(1.109,.05),haZ=(1.281,.03),haR=(.263,.03),rfF=(-3.044,.03),rfZ=(1.009,.05),rcF=(-2.70,.05),
 wz_Q=(.452,.04),pit_Q=(0,.01),dr2F_Q=(-.42,.06),dr2r_Q=(-2.39,.06),drx_Q=(1.205,.05),drz_Q=(1.552,.05),flF_Q=(2.77,.06),flZ_Q=(1.184,.04),ftF_Q=(3.05,.05),ftZ_Q=(.88,.08),gnd=(0,.05),
 yaw=(0,3.),elev=(15.,10.),tF=(.480,.015),tZ=(1.634,.012),poV=(.202,.03),poZ=(2.015,.03),pox=(.99,.05),
 cuX=(.365,.02),cuV=(-.425,.02),cuR=(.393,.01),cuZ=(2.68,.03),liR=(.380,.015),coR=(.955,.015),foX=(.985,.02),foZ=(1.85,.06),pkX=(.640,.04),pkV=(.570,.05),pkZ=(2.47,.04),rfV=(-1.47,.04),rrV=(-1.385,.04),rrZ=(2.45,.04),muL=(3.610,.02),trV=(.960,.02),gz=(2.045,.04),gx=(-.040,.02))
import numpy as np
def tur(p,x,v,z):   # turret frame -> vehicle, yaw in deg (+ = to the left)
    a=np.radians(p['yaw']);return (x*np.cos(a)+v*np.sin(a),p['tF']+v*np.cos(a)-x*np.sin(a),z)
def gun(p,x,s,h):   # s along the bore from the trunnion, h above the bore
    e=np.radians(p['elev']);return tur(p,x,p['trV']+s*np.cos(e)-h*np.sin(e),p['gz']+s*np.sin(e)+h*np.cos(e))
def POINT(nm,p):
    if nm[0]=='Q': p={**p,**{k[:-2]:v for k,v in p.items() if k[-2:]=='_Q'}};nm=nm[1:]     # Q.. = tank No. 35: own ride height, own drums
    """names start with L_ or R_ for the side of the vehicle, C_ for the middle"""
    sd={'L':1,'R':-1,'C':0}[nm[0]];a=nm[2:]
    if a[:3]=='hub': i=a[3];return (sd*p['hubx'],p['wf'+i],p['wz']+p.get('dz'+i,0)+p['pit']*p['wf'+i])
    if a[:4]=='tyre': i=a[4];return ((sd*p['tyx'],p['wf'+i],p['wz']+p.get('dz'+i,0)+p['pit']*p['wf'+i]),(1,0,0),p['wr'])
    if a=='idler': return (sd*p['idx'],p['idF'],p['idZ'])
    if a=='sprocket': return (sd*p['spx'],p['spF'],p['spZ'])
    if a=='spofront': return (sd*p['spoX'],p['spfF'],p['spoZ'])
    if a=='sporear': return (sd*p['spoX'],p['sprF'],p['spoZ'])
    if a=='rooffront': return (sd*p['roofX'],p['glF'],p['roofZ'])
    if a=='cornerline': return ((sd*p['roofX'],p['glF'],p['roofZ']),(sd*p['spoX'],p['spfF'],p['spoZ']))
    if a=='ground': return ((sd*1.475,-1.5,p['gnd']),(sd*1.475,1.5,p['gnd']))
    if a=='nose': return ((-.5,p['noF'],p['noZ']),(.5,p['noF'],p['noZ']))
    if a=='belly': return ((-.5,p['beF'],p['beZ']),(.5,p['beF'],p['beZ']))
    if a=='flbendo': return (sd*p['fox'],p['flF'],p['flZ'])
    if a=='flbendi': return (sd*p['fix'],p['flF'],p['flZ'])
    if a=='fltipo': return (sd*p['fox'],p['ftF'],p['ftZ'])
    if a=='fltipi': return (sd*p['fix'],p['ftF'],p['ftZ'])
    if a=='fendedge': return ((sd*p['fox'],-1.5,p['spoZ']),(sd*p['fox'],1.5,p['spoZ']))
    if a=='drumf': return ((sd*p['drx'],p['drFf' if sd>0 else 'dr2F'],p['drz']),(0,1,0),p['drR'])
    if a=='drumr': return ((sd*p['drx'],p['drFr' if sd>0 else 'dr2r'],p['drz']),(0,1,0),p['drR'])
    if a=='knee': return ((-.5,p['rkF'],p['rkZ']),(.5,p['rkF'],p['rkZ']))
    if a=='kneeend': return (sd*p['lowX'],p['rkF'],p['rkZ'])
    if a=='roofrear': return (sd*p['roofX'],p['deF'],p['roofZ'])
    if a=='rearcorner': return ((sd*p['roofX'],p['deF'],p['roofZ']),(sd*p['spoX'],p['sprF'],p['spoZ']))
    if a=='bellyr': return ((-.5,p['brF'],p['brZ']),(.5,p['brF'],p['brZ']))
    if a=='exh': return (sd*p['exX'],p['exF'],p['exZ'])
    if a=='hatch':
        n=np.array([0,p['rkZ']-p['roofZ'],p['rkF']-p['deF']]);n=n/np.linalg.norm(n);t=(p['haZ']-p['roofZ'])/(p['rkZ']-p['roofZ']);return ((0,p['deF']+t*(p['rkF']-p['deF']),p['haZ']),tuple(n),p['haR'])
    if a=='rflapo': return (sd*p['fox'],p['rfF'],p['rfZ'])
    if a=='rflapi': return (sd*.925,p['rfF'],p['rfZ'])
    if a=='port': return tur(p,sd*p['pox'],p['poV'],p['poZ'])
    if a=='cup': o=tur(p,p['cuX'],p['cuV'],p['cuZ']);return (o,(0,0,1),p['cuR'])
    if a=='lid': return (tur(p,p['cuX'],p['cuV'],p['cuZ']),(0,0,1),p['liR'])
    if a=='collar': return ((0,p['tF'],p['tZ']),(0,0,1),p['coR'])
    if a=='fold': return (tur(p,sd*p['foX'],-.35,p['foZ']),tur(p,sd*p['foX'],.15,p['foZ']))
    if a=='peak': return tur(p,sd*p['pkX'],p['pkV'],p['pkZ'])
    if a=='rearfold': return (tur(p,-.35,p['rfV'],p['foZ']),tur(p,.35,p['rfV'],p['foZ']))
    if a=='rearroof': return (tur(p,-.35,p['rrV'],p['rrZ']),tur(p,.35,p['rrV'],p['rrZ']))
    if a=='bore': return (gun(p,p['gx'],.7,0),gun(p,p['gx'],3.5,0))
    if a=='muzzle': return gun(p,p['gx'],p['muL'],0)
    raise KeyError(nm)

def EXTRA(p):   # plate angles that every source gives (degrees from the vertical): glacis 60, side 40, upper rear 48; 0.7 deg play
    a=lambda dh,dz:np.degrees(np.arctan2(dh,dz))
    return np.array([(a(p['noF']-p['glF'],p['roofZ']-p['noZ'])-60)/.12,(a(p['spfF']-p['glF'],p['roofZ']-p['spoZ'])-60)/.2,(a(p['spoX']-p['roofX'],p['roofZ']-p['spoZ'])-40)/.7,(a(p['deF']-p['rkF'],p['roofZ']-p['rkZ'])-47.5)/1.,(p['beZ']-p['brZ'])/.006,(a(p['noF']-p['beF'],p['noZ']-p['beZ'])-53)/2.])
