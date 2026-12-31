"""Rebake native RTX layers from this project's own rig and choreography.
Run with Kit's Python and Node for authoring only. Playback needs Isaac Sim only.
All overrides compose above the original habitat, which stays byte-for-byte intact.
"""
import sys, json, bisect, tempfile, subprocess, math
from math import sin, cos, pi, atan2, degrees
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import generate_ares_dxb_isaac_sim as core
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdLux, Vt

T = Sdf.ValueTypeNames
S = '/World/Construction'
B = '/World/'+core.BOTS+'/Technician_'
V = Gf.Vec3d
HERO_START = 12.
def geom(stage,path,o):
    m=UsdGeom.Mesh.Define(stage,path)
    pts=Vt.Vec3fArray([Gf.Vec3f(*p) for p in zip(*[iter(o['p'])]*3)])
    m.CreatePointsAttr(pts)
    m.CreateFaceVertexIndicesAttr(o['idx'])
    m.CreateFaceVertexCountsAttr([3]*(len(o['idx'])//3))
    m.CreateDoubleSidedAttr(True)
    m.CreateSubdivisionSchemeAttr('none')
    m.CreateNormalsAttr(list(zip(*[iter(o['n'])]*3)))
    m.SetNormalsInterpolation('vertex')
    m.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(pts))
    if 'c' in o:m.CreateDisplayColorPrimvar('vertex').Set(list(zip(*[iter(o['c'])]*3)))
    return m

def material(stage,key,tint,metal,rough,gain=0.,opacity=1.,vertex=False):
    path=S+'/Looks/'+key
    m=UsdShade.Material.Define(stage,path)
    s=UsdShade.Shader.Define(stage,path+'/Surface')
    s.CreateIdAttr('UsdPreviewSurface')
    m.CreateSurfaceOutput().ConnectToSource(s.CreateOutput('surface',T.Token))
    diffuse=s.CreateInput('diffuseColor',T.Color3f)
    if vertex:
        v=UsdShade.Shader.Define(stage,path+'/Albedo')
        v.CreateIdAttr('UsdPrimvarReader_float3')
        v.CreateInput('varname',T.Token).Set('displayColor')
        v.CreateInput('fallback',T.Float3).Set(tint)
        diffuse.ConnectToSource(v.CreateOutput('result',T.Float3))
    else:diffuse.Set(tint)
    s.CreateInput('metallic',T.Float).Set(metal)
    s.CreateInput('roughness',T.Float).Set(rough)
    if opacity<1:s.CreateInput('opacity',T.Float).Set(opacity)
    if gain:s.CreateInput('emissiveColor',T.Color3f).Set(tint*gain)
    return m

def prototype(stage,path,part,asset,materials):
    tag,h=part.split('_')
    mode=tag[0] if len(tag)>1 else ''
    name={'':'Metal','+':'Light','~':'Glass',':':'Ceramic'}[mode]+h
    if name not in materials:
        rgb=Gf.Vec3f(*(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)))
        metallic,rough,gain,alpha={'':(.42,.37,0,1),'+':(.1,.2,3.45,1),
                   '~':(.12,.22,1.6,.24),':':(.04,.83,0,1)}[mode]
        materials[name]=material(stage,name,rgb,metallic,rough,gain,alpha)
    m=geom(stage,path,asset['parts'][tag[-1]])
    core.bind(m,materials[name])
    return m.GetPath()

def robots(stage,asset,rig='Articulation'):
    # Each link is one local mesh. All 22 additional articulated figures
    # share prototypes rather than duplicating the individual solid arrays.
    mats={'armor':material(stage,'Armor',Gf.Vec3f(.87),.36,.375,vertex=True),
          'light':material(stage,'ServiceLight',Gf.Vec3f(.09,.95,1.),.13,.35,1.45,vertex=True)}
    if rig=='TourRig':
        mats['lens']=material(stage,'OpticalGlass',Gf.Vec3f(.62,.86,.94),.05,.13,opacity=.17)
    tracks=[]
    for i in range(2,24):
        root=B+f'{i+1:02d}'
        a=UsdGeom.Xform.Define(stage,root)
        if i>=16:a.CreateVisibilityAttr().Set('invisible')
        group=asset['roles'][i]
        a.GetPrim().CreateAttribute('ares:squad',T.String).Set(group)
        a.GetPrim().SetDisplayName(f'{group}  /  Unit {i+1:02d}')
        r=root+'/'+rig
        pi=UsdGeom.PointInstancer.Define(stage,r)
        if i==2:
            for name in asset['names']:
                target=r+'/Links/'+name
                UsdGeom.Xform.Define(stage,target)
                pi.GetPrototypesRel().AddTarget(target)
                for kind,o in asset['links'][name].items():
                    if not o['p']:continue
                    m=geom(stage,target+'/'+kind,o)
                    core.bind(m,mats[kind])
            pi.CreateProtoIndicesAttr(list(range(len(asset['names']))))
            pi.CreateExtentAttr([(-24,-36,-2),(20,-10,16)])
        else:
            pi.GetPrim().GetReferences().AddInternalReference(B+'03/'+rig)
        tracks.append((pi.CreatePositionsAttr(),pi.CreateOrientationsAttr()))
    return tracks

def hero_links(stage,asset,is_field):
    cams=[]
    for i in range(2):
        root=stage.GetPrimAtPath(B+f'{i+1:02d}')
        joints={p.GetName():p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Xform)}
        cams.append(SimpleNamespace(root=root,joints=joints))
    if not is_field:
        core._inspection_tracks(stage,cams)
    result=[]
    for i,cam in enumerate(cams):
        j=cam.joints
        cam.root.CreateAttribute('ares:squad',T.String).Set('D')
        move=cam.root.GetAttribute('xformOp:translate')
        turn=cam.root.GetAttribute('xformOp:rotateZ')
        hip=j['Pelvis'].GetAttribute('xformOp:translate')
        # Store the original retimed walk, eye movements and 20 mm hold
        # before adding the bench take. Quaternion interpolation avoids
        # Euler flips as the wrist changes direction over the circuit.
        start,end=268,643
        if not is_field:
            for a in (move,turn,hip):
                values=[a.Get(f) for f in range(start,end+1)]
                for f,val in enumerate(values,start):a.Set(val,f)
        rotations=[]
        for name in asset['names']:
            xf=UsdGeom.Xformable(j[name])
            if not is_field:
                poses=[Gf.Quatf(xf.GetLocalTransformation(Usd.TimeCode(f)).ExtractRotationQuat()) for f in range(start,end+1)]
            old=list(xf.GetXformOpOrderAttr().Get())
            orient=xf.AddOrientOp(UsdGeom.XformOp.PrecisionFloat,'task')
            xf.GetXformOpOrderAttr().Set([orient.GetOpName() if k=='xformOp:rotateXYZ' else k for k in old])
            if not is_field:
                for f,v in enumerate(poses,start):orient.Set(v,f)
            rotations.append(orient)
        for sign,side in [(-1,'R'),(1,'L')]:
            medal=UsdGeom.Cylinder.Define(stage,str(j[side+'_Shoulder'].GetPath())+'/CommandBadge')
            medal.CreateRadiusAttr(.061);medal.CreateHeightAttr(.022);medal.CreateAxisAttr('Y')
            medal.AddTranslateOp().Set(V(0,sign*.12,-.014))
            core.bind(medal,UsdShade.Material.Get(stage,'/World/Looks/Ice'))
        kiosk=UsdGeom.Xform.Define(stage,str(cam.root.GetPath())+'/FusionBench')
        seam=UsdGeom.Xform.Define(stage,str(kiosk.GetPath())+'/Seam').AddTranslateOp()
        if not is_field:
            dot=UsdGeom.Imageable(j['L_Elbow'].GetChild('ReachTarget')).CreateVisibilityAttr()
            dot.Set('inherited',0);dot.Set('invisible',HERO_START*60)
            vis=kiosk.CreateVisibilityAttr()
            vis.Set('invisible',0);vis.Set('inherited',HERO_START*60)
        result.append((move,turn,hip,seam,rotations))
    return result

def car(stage,asset):
    route,dist=asset['patrol'],asset['dist']
    for i in range(4):
        obj=stage.GetPrimAtPath('/World/'+core.ROVERS+f'/Rover_{i+1:02d}')
        pos=obj.GetAttribute('xformOp:translate')
        angle=obj.GetAttribute('xformOp:rotateZ')
        if i==3:
            angle.Set(180.)
            ride=obj.GetAttribute('xformOp:translate:rideHeight')
            if ride:ride.Set(V(0,0,.02))
            axles=[p.GetAttribute('xformOp:rotateY') for p in Usd.PrimRange(obj) if p.GetName().startswith('Axle_')]
            return pos,axles
        last=None
        for f in range(961):
            s=(f/960+i/3)%1*dist[-1]
            n=max(0,bisect.bisect_right(dist,s)-1)
            a,b=route[n:n+2];c,d=route[n-1 if n else -2],route[(n+2)%(len(route)-1)]
            u=(s-dist[n])/(dist[n+1]-dist[n])
            x,y=core.blendvec(a,b,u)
            yaw=degrees(atan2(d[1]-c[1],d[0]-c[0]))
            if last is not None:yaw+=360*round((last-yaw)/360)
            last=yaw
            pos.Set(V(x,y,-.044),6*f);angle.Set(yaw,6*f)

def look(stage,name,eye,center,mm):
    c=UsdGeom.Camera.Define(stage,S+'/Cameras/'+name)
    c.CreateFocalLengthAttr(mm)
    c.CreateHorizontalApertureAttr(36.)
    c.CreateVerticalApertureAttr(20.25)
    c.CreateClippingRangeAttr(Gf.Vec2f(.055,600.))
    op=c.AddTransformOp()
    def set_pose(e,a,t=None):
        m=Gf.Matrix4d().SetLookAt(V(*e),V(*a),V(0,0,1)).GetInverse()
        if t is None:op.Set(m)
        else:op.Set(m,t)
    set_pose(eye,center)
    return set_pose

def flight(stage):
    look(stage,'Swarm',(-2.5,-57,13.2),(0,-17.6,3.66),27.5)
    look(stage,'Builders',(-11.9,-42.1,6.15),(-8.1,-26.4,2.59),33.5)
    look(stage,'BioPods',(2.98,-22.15,3.15),(6.48,-16.61,2.04),36.)
    follow=look(stage,'Spire',(2.8,-37.1,6.2),(8.35,-26,2.17),34.)
    for i in range(193):
        h=1.65+1.338*min(7.24,i*.5/10.5)
        follow((3.04,-37.3,3.7+h),(8.32,-26.58,h),30*i)
    # Soft cool fill offsets the warm sunset on the steel and ceramic.
    f=UsdLux.DistantLight.Define(stage,S+'/ApronFill')
    f.CreateIntensityAttr(345.)
    f.CreateAngleAttr(26.)
    f.CreateColorAttr(Gf.Vec3f(.73,.86,1.))
    f.AddRotateXYZOp().Set(Gf.Vec3f(48,-8,9))

def take(file,n):
    data=file.read(n*4)
    if len(data)!=n*4:raise EOFError()
    return memoryview(data).cast('f')

def sections(stage,file,asset,info,times,workspace=None):
    materials={}
    for part in info['sections']:
        kind,names,cell=part['type'],part['names'],part['cell']
        if cell.startswith('Core'):base=B+cell[-2:]+'/FusionBench'
        elif cell.startswith('Extra'):base=B+cell[-2:]+('/Console' if workspace else '/Equipment')
        else:
            tag=cell if cell[0].isalpha() else ['Wall','Spire','Oxygen'][int(cell[0])]+cell[-1]
            base=(workspace or S)+'/'+tag
        label=('Frame','Courses','Tools')[kind]
        root=base+'/'+label
        pi=UsdGeom.PointInstancer.Define(stage,root)
        keys=list(dict.fromkeys(names))
        pi.CreateProtoIndicesAttr([keys.index(name) for name in names])
        for n,key in enumerate(keys):
            pi.GetPrototypesRel().AddTarget(prototype(stage,root+'/Forms/P'+str(n),key,asset,materials))
        pi.CreateExtentAttr([(-1,-1,0),(1.5,1,2.55)] if cell.startswith('Core') else [(-25,-36,-2),(20,-10,16)])
        pos,ori,scl=pi.CreatePositionsAttr(),pi.CreateOrientationsAttr(),pi.CreateScalesAttr()
        n=len(names)
        last=[None,None,None]
        pending=[False]*3
        with Sdf.ChangeBlock():
            for i,t in enumerate(times):
                chunks=[]
                if not kind or i==0 or kind==2:
                    chunks.extend([(0,pos,take(file,n*3),Vt.Vec3fArray),(1,ori,take(file,n*4),Vt.QuathArray)])
                chunks.append((2,scl,take(file,n*3),Vt.Vec3fArray))
                for j,attr,vals,vec in chunks:
                    if i==0:
                        attr.Set(vec.FromBuffer(vals))
                    if not kind:continue
                    if vals==last[j]:
                        pending[j]=True
                        continue
                    if pending[j]:
                        attr.Set(vec.FromBuffer(last[j]),times[i-1])
                        pending[j]=False
                    attr.Set(vec.FromBuffer(vals),t)
                    last[j]=vals
                if not kind:break

def generate(scratch,key):
    field=key=='Field'
    print('Authoring',key,flush=True)
    asset=json.loads((scratch/'geometry.json').read_text())
    info=json.loads((scratch/(key+'.json')).read_text())
    layer=Sdf.Layer.CreateAnonymous()
    layer.timeCodesPerSecond=layer.framesPerSecond=60.
    stage=Usd.Stage.Open(Sdf.Layer.FindOrOpen(str(core.STAGE_FILE)),layer)
    stage.SetEditTarget(layer)
    UsdGeom.Xform.Define(stage,S)
    heroes=hero_links(stage,asset,field)
    if field:
        flight(stage)
        tracks=robots(stage,asset)
        trailer,axles=car(stage,asset)
        # These metadata overrides are local to the construction preset.
        crew=stage.GetPrimAtPath('/World/'+core.BOTS)
        crew.GetAttribute('units').Set(16)
        crew.GetAttribute(core.FIELDS[3]).Set(4500000.+18500000.*.45)
        stage.GetDefaultPrim().GetAttribute('annual_opex_aed').Set(7400000.)
        crew.CreateAttribute('ares:constructionSpeed',T.Double).Set(1.45)
    times=[60*((0 if field else HERO_START)+i/info['hz']) for i in range(info['n'])]
    size=len(asset['names'])
    with open(scratch/(key+'.bin'),'rb') as file:
        with Sdf.ChangeBlock():
            for index,t in enumerate(times):
                if field:
                    for pos,rot in tracks:
                        points=Vt.Vec3fArray.FromBuffer(take(file,size*3))
                        quats=Vt.QuathArray.FromBuffer(take(file,size*4))
                        pos.Set(points,t);rot.Set(quats,t)
                        if not index:pos.Set(points);rot.Set(quats)
                    travel=take(file,1)[0]
                    trailer.Set(V(-16.10+travel,-28.71,-.02),t)
                    for axle in axles:axle.Set(-degrees(travel/.606),t)
                for move,turn,hip,seam,ops in heroes:
                    values=take(file,10)
                    move.Set(V(*values[:3]),t);turn.Set(degrees(values[3]),t)
                    seam.Set(V(*values[4:7]),t);hip.Set(V(*values[7:10]),t)
                    for op,q in zip(ops,Vt.QuatfArray.FromBuffer(take(file,4*size))):
                        op.Set(q,t)
        sections(stage,file,asset,info,times)
        assert not file.read(1)
    # Typed references and time samples only. No dependence on the scratch data.
    dest=HERE/(key+'.usdc')
    if not layer.Export(str(dest)):raise RuntimeError(dest)
    print('Wrote',dest,dest.stat().st_size,flush=True)

def work_cameras(stage,views,times):
    # A moving lens for the guided task, a static squad view and a macro
    # lens at each pair of wrists. Telemetry shares the same USD timebase.
    base=S+'/Cameras/Work/'
    for unit,view in enumerate(views,3):
        for shot,key in enumerate(('Guide','Crew','Hands','Follow')):
            if shot==1 and view['slot']:continue
            path=base+('Crew'+str(view['zone']) if shot==1 else f'Unit{unit:02d}/'+key)
            cam=UsdGeom.Camera.Define(stage,path)
            cam.CreateHorizontalApertureAttr(36.)
            cam.CreateVerticalApertureAttr(20.25)
            cam.CreateClippingRangeAttr(Gf.Vec2f(.026,600.))
            pose=cam.AddTransformOp()
            focal,focus=cam.CreateFocalLengthAttr(),cam.CreateFocusDistanceAttr()
            if shot==0:
                metric=cam.GetPrim().CreateAttribute('ares:metric',T.String)
                pin=cam.GetPrim().CreateAttribute('ares:pin',T.Float2)
            with Sdf.ChangeBlock():
                for i,(t,values) in enumerate(zip(times,view['lenses'][shot])):
                    eye,aim=V(*values[:3]),V(*values[3:6])
                    m=Gf.Matrix4d().SetLookAt(eye,aim,V(0,0,1)).GetInverse()
                    length=10.125/math.tan(math.radians(values[6])*.5)
                    dist=(eye-aim).GetLength()
                    if not i:
                        pose.Set(m);focal.Set(length);focus.Set(dist)
                    if shot==1:break
                    pose.Set(m,t);focal.Set(length,t);focus.Set(dist,t)
                    if shot==0:
                        if not i or view['metrics'][i]!=view['metrics'][i-1]:
                            metric.Set(view['metrics'][i],t)
                        pin.Set(Gf.Vec2f(*view['pins'][i]),t)

def work_areas(folder):
    asset=json.loads((folder/'geometry.json').read_text(encoding='utf-8'))
    info=json.loads((folder/'WorkAreas.json').read_text(encoding='utf-8'))
    stage=Usd.Stage.CreateInMemory()
    stage.SetTimeCodesPerSecond(60.)
    stage.SetFramesPerSecond(60.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    times=[60*i/info['hz'] for i in range(info['n'])]
    stage.SetStartTimeCode(0.)
    stage.SetEndTimeCode(times[-1])
    # Only mute the normal build cycle while this session layer is
    # composed. Keep the habitat, environment, rover and finance prims.
    for name,count in (('Wall',6),('Spire',4),('Oxygen',4)):
        for n in range(count):
            stage.OverridePrim(S+'/'+name+str(n)).SetActive(False)
    for key in ('Wall','Tower'):stage.OverridePrim(S+'/'+key).SetActive(False)
    for unit in range(3,25):
        root=B+f'{unit:02d}'
        stage.OverridePrim(root+'/Articulation').SetActive(False)
        if unit>16:stage.OverridePrim(root+'/Equipment').SetActive(False)
    truck=stage.OverridePrim('/World/'+core.ROVERS+'/Rover_04')
    truck.CreateAttribute('xformOp:translate',T.Double3,custom=False).Set(V(-16.10,-28.71,-.02))
    tracks=robots(stage,asset,'TourRig')
    size=len(asset['names'])
    assert len(tracks)==len(info['views'])
    with open(folder/'WorkAreas.bin','rb') as file:
        with Sdf.ChangeBlock():
            for index,t in enumerate(times):
                for pos,rot in tracks:
                    points=Vt.Vec3fArray.FromBuffer(take(file,size*3))
                    quats=Vt.QuathArray.FromBuffer(take(file,size*4))
                    pos.Set(points,t);rot.Set(quats,t)
                    if not index:pos.Set(points);rot.Set(quats)
        sections(stage,file,asset,info,times,S+'/Walkthroughs')
        assert not file.read(1)
    work_cameras(stage,info['views'],times)
    dest=HERE/'WorkAreas.usdc'
    if not stage.GetRootLayer().Export(str(dest)):raise RuntimeError(dest)
    print('Wrote',dest,dest.stat().st_size,flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['--walkthroughs']:
        if len(sys.argv)>2:work_areas(Path(sys.argv[2]))
        else:
            with tempfile.TemporaryDirectory(prefix='ares-work-') as tmp:
                subprocess.run(['node',str(HERE/'sample.cjs'),tmp,'--walkthroughs'],check=True,cwd=ROOT)
                work_areas(Path(tmp))
        sys.exit(0)
    def build(folder):
        subprocess.run(['node',str(HERE/'sample.cjs'),str(folder)],check=True,cwd=ROOT)
        for key in ('Fusion','Field'):generate(folder,key)
    if len(sys.argv)>1:
        for key in sys.argv[2:] or ['Fusion','Field']:generate(Path(sys.argv[1]),key)
    else:
        with tempfile.TemporaryDirectory(prefix='ares-bake-') as tmp:build(Path(tmp))

