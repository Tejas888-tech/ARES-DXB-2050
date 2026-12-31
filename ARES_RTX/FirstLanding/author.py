"""Rebuild FirstLanding.usdc with Kit Python and Node from the self-contained dashboard."""
import math, sys, tempfile, subprocess, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
import generate_ares_dxb_isaac_sim as core
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdShade, Vt

T=Sdf.ValueTypeNames
def material(stage,name,metal,rough,gain=0.,opacity=1.):
    path='/Mission00/Looks/'+name
    mat=UsdShade.Material.Define(stage,path)
    sh=UsdShade.Shader.Define(stage,path+'/Surface')
    sh.CreateIdAttr('UsdPreviewSurface')
    mat.CreateSurfaceOutput().ConnectToSource(sh.CreateOutput('surface',T.Token))
    reader=UsdShade.Shader.Define(stage,path+'/Paint')
    reader.CreateIdAttr('UsdPrimvarReader_float3')
    reader.CreateInput('varname',T.Token).Set('displayColor')
    reader.CreateInput('fallback',T.Float3).Set((.32,.43,.47))
    sh.CreateInput('emissiveColor' if gain else 'diffuseColor',T.Color3f).ConnectToSource(reader.CreateOutput('result',T.Float3))
    if gain:sh.CreateInput('diffuseColor',T.Color3f).Set((0.,0.,0.))
    sh.CreateInput('metallic',T.Float).Set(metal)
    sh.CreateInput('roughness',T.Float).Set(rough)
    if opacity<1.:sh.CreateInput('opacity',T.Float).Set(opacity)
    return mat

def bring_crew(stage,src,old_path,new_path):
    """Copy the two flight-build technician hierarchies, including the original
    instancers, surface finishes and face meshes. Replace only the motion."""
    source=Sdf.Path(old_path)
    dest=Sdf.Path(new_path)
    dst=stage.GetRootLayer()
    if src.GetPrimAtPath(source) is None:
        raise RuntimeError(f'Missing source model {source}')
    # Retarget the source prototypes before Kit composes the technician hierarchy.
    if not Sdf.CopySpec(src,source,dst,dest):
        raise RuntimeError(f'Could not copy {source}')
    root=stage.GetPrimAtPath(dest)
    for p in Usd.PrimRange(root):
        for rel in p.GetRelationships():
            targets=rel.GetTargets()
            if targets:
                paths=[v.ReplacePrefix(source,dest)
                        .ReplacePrefix('/World/Looks','/Mission00/Suits')
                        .ReplacePrefix(f'/World/{core.BOTS}/Looks','/Mission00/TechnicianFinishes')
                        for v in targets]
                if paths!=targets:rel.SetTargets(paths)
        for attr in p.GetAttributes():
            if attr.GetTypeName()==T.Asset and attr.HasAuthoredValue():
                value=attr.Get()
                if value and 'ARES_RTX/' in value.path:
                    attr.Set(Sdf.AssetPath('../'+value.path.split('ARES_RTX/')[-1]))
            if attr.GetNumTimeSamples()>0:
                val=attr.Get(0)
                attr.Clear()
                if val is not None:attr.Set(val)
        if p.GetName() in ('Collision','EdgeLight','ReachTarget'):p.SetActive(False)
    return root

def texture(stage,mat,filename,emission,opacity,name):
    p=str(mat.GetPath())
    sh=UsdShade.Shader.Get(stage,p+'/Surface')
    reader=UsdShade.Shader.Define(stage,p+'/Coordinates')
    reader.CreateIdAttr('UsdPrimvarReader_float2')
    reader.CreateInput('varname',T.Token).Set('st')
    image=UsdShade.Shader.Define(stage,p+'/Map')
    image.CreateIdAttr('UsdUVTexture')
    image.CreateInput('file',T.Asset).Set(Sdf.AssetPath('./'+filename))
    image.CreateInput('sourceColorSpace',T.Token).Set('sRGB')
    image.CreateInput('st',T.Float2).ConnectToSource(reader.CreateOutput('result',T.Float2))
    for suffix in ('S','T'):
        image.CreateInput('wrap'+suffix,T.Token).Set('repeat' if suffix=='S' or name=='grit' else 'clamp')
    gain={'shear':1.87,'heatFog':1.64,'reentry':2.7,'dustSky':.83,'limb':.68,'flare':1.8,'grit':.67,'globe':.76,'rust':.69}.get(name,1.)
    image.CreateInput('scale',T.Float4).Set((gain,gain,gain,opacity))
    sh.CreateInput('emissiveColor' if emission else 'diffuseColor',T.Color3f).ConnectToSource(image.CreateOutput('rgb',T.Float3))
    if filename.endswith('.png'):
        sh.CreateInput('opacity',T.Float).ConnectToSource(image.CreateOutput('a',T.Float))
        # Thin particles have no volume or refractive interface.
        sh.CreateInput('opacityThreshold',T.Float).Set({'reentry':.083,'shear':.133,'flare':.174,'silt':.135}.get(name,.085))
        sh.CreateInput('ior',T.Float).Set(1.)
        sh.CreateInput('useSpecularWorkflow',T.Int).Set(1)
        sh.CreateInput('specularColor',T.Color3f).Set((0.,0.,0.))

def write(stage,d,buf):
    root=UsdGeom.Xform.Define(stage,'/Mission00')
    stage.SetDefaultPrim(root.GetPrim())
    stage.SetFramesPerSecond(60)
    stage.SetTimeCodesPerSecond(60)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(d['duration']*60)
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    stage.GetRootLayer().customLayerData={'cameraSettings':{'boundCamera':'/Mission00/FlightCamera'}}
    root.GetPrim().CreateAttribute('ares:phases',T.String).Set(json.dumps(d['cues']))
    root.GetPrim().CreateAttribute('ares:duration',T.Double).Set(d['duration'])
    root.GetPrim().CreateAttribute('ares:activation',T.DoubleArray).Set(Vt.DoubleArray(d['activation']))
    def vect(ref,gain=1.):
        i,n=ref
        v=buf[i:i+n].cast('f')
        if gain!=1.:
            for j,c in enumerate(v):v[j]=gain*c
        return Vt.Vec3fArray.FromBuffer(v)
    mats={k:material(stage,k,*v) for k,v in d['coat'].items()}
    source=Sdf.Layer.FindOrOpen(str(core.STAGE_FILE))
    bring_crew(stage,source,'/World/Looks','/Mission00/Suits')
    bring_crew(stage,source,f'/World/{core.BOTS}/Looks','/Mission00/TechnicianFinishes')
    forms=Sdf.Path(f'/World/{core.BOTS}/Forms')
    bring_crew(stage,source,forms.pathString,'/Mission00/Forms')
    suits=Sdf.Layer.CreateAnonymous()
    Sdf.CreatePrimInLayer(suits,forms.GetParentPath())
    def redirect(path):
        spec=suits.GetPrimAtPath(path) if path.IsPrimPath() else None
        if not spec or not spec.HasInfo('references'):return
        refs=spec.referenceList
        for r in list(refs.GetAddedOrExplicitItems()):
            if not r.assetPath and r.primPath.HasPrefix(forms):
                refs.ReplaceItemEdits(r,Sdf.Reference('',r.primPath.ReplacePrefix(forms,'/Mission00/Forms')))
    for index in (1,2):
        path=Sdf.Path(f'/World/{core.BOTS}/Technician_{index:02d}')
        if not Sdf.CopySpec(source,path,suits,path):
            raise RuntimeError(f'Missing technician {path}')
        suits.Traverse(path,redirect)
    # Copy only the material that changes for each kit. Reference the original component library.
    serial='/Mission00/Suits/Flight/Unit01'
    def plate(n):return serial[:-2]+f'{n:02d}'
    for n in range(3,13):
        bring_crew(stage,stage.GetRootLayer(),serial,plate(n))
        for part in Usd.PrimRange(stage.GetPrimAtPath(plate(n))):
            for attr in part.GetAttributes():
                if attr.GetTypeName()==T.Asset and attr.Get() and 'Unit01' in attr.Get().path:
                    attr.Set(Sdf.AssetPath(f'./Unit{n:02d}.png'))
    heroes={}
    for k,v in d['maps'].items():
        args=d['coat'][k]
        texture(stage,mats[k],v,len(args)>2,args[3] if len(args)>3 else 1.,k)
    for obj in d['groups']:
        at=obj['url']
        joint=obj.get('joint')
        if obj.get('unit'):
            model=2 if obj['unit']==2 else 1
            body=bring_crew(stage,suits,f"/World/{core.BOTS}/Technician_{model:02d}",at)
            if obj['unit']>=3:
                for part in Usd.PrimRange(body):
                    for rel in part.GetRelationships():
                        if Sdf.Path(serial) in rel.GetTargets():
                            rel.SetTargets([Sdf.Path(plate(obj['unit']))])
            heroes={p.GetName():p for p in Usd.PrimRange(body) if p.IsA(UsdGeom.Xform)}
            x=UsdGeom.Xform(body)
        elif joint:
            x=UsdGeom.Xform(heroes[obj['name']])
        else:x=(UsdGeom.Camera if obj['isCamera'] else UsdGeom.Xform).Define(stage,at)
        if joint or obj.get('unit'):
            x.ClearXformOpOrder()
            for op in ('xformOp:translate','xformOp:rotateZ','xformOp:rotateXYZ'):
                x.GetPrim().RemoveProperty(op)
        def track(name,op,convert,default=None):
            keys=obj['channels'][name]
            if len(keys)==1 and default is not None and keys[0][1:]==default:return
            attr=op()
            attr.Set(convert(*keys[0][1:]))
            if len(keys)>1:
                for f,*vals in keys:attr.Set(convert(*vals),f)
        if obj['isCamera']:
            x.CreateHorizontalApertureAttr(36.)
            x.CreateVerticalApertureAttr(20.25)
            x.CreateVerticalApertureOffsetAttr(-1.52)
            x.CreateClippingRangeAttr(Gf.Vec2f(.04,1600))
            track('f',x.CreateFocalLengthAttr,float)
            track('focus',x.CreateFocusDistanceAttr,float)
        track('t',x.AddTranslateOp,Gf.Vec3d,[0.,0.,0.])
        track('r',lambda:x.AddOrientOp(UsdGeom.XformOp.PrecisionFloat),lambda a,b,c,w:Gf.Quatf(w,a,b,c).GetNormalized(),[0.,0.,0.,1.])
        track('s',x.AddScaleOp,Gf.Vec3f,[1.,1.,1.])
        track('v',x.CreateVisibilityAttr,lambda v:'inherited' if v else 'invisible',[1])
        if joint and obj['name']=='Head' and x.GetPrim().HasAttribute('xformOp:translate:jawClearance'):
            order=x.GetXformOpOrderAttr()
            order.Set(list(order.Get())+['xformOp:translate:jawClearance'])
        for part in obj['parts']:
            name=part['mat']
            m=UsdGeom.Mesh.Define(stage,at+'/'+name)
            pts=vect(part['xyz'])
            points=m.CreatePointsAttr(pts)
            for frame,key in part.get('wake',()):
                points.Set(vect(key),frame)
            i,n=part['idx']
            m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromBuffer(buf[i:i+n].cast('i')))
            m.CreateFaceVertexCountsAttr(Vt.IntArray(n//12,3))
            m.CreateDoubleSidedAttr(name not in ('shear','reentry'))
            m.CreateSubdivisionSchemeAttr('none')
            # Let Hydra derive normals for the changing nozzle boundaries.
            if 'wake' not in part:
                m.CreateNormalsAttr(vect(part['n']))
                m.SetNormalsInterpolation('vertex')
            m.CreateExtentAttr(Vt.Vec3fArray([(-6.,-6.,-1.3),(6.,6.,.1)]) if 'wake' in part else UsdGeom.PointBased.ComputeExtent(pts))
            gains={'core':2.17,'light':2.3,'hot':4.8,'sky':1.1,'mist':1.3}
            m.CreateDisplayColorPrimvar('vertex').Set(vect(part['rgb'],gains.get(name,1.)))
            if name in ('sky','veil','light','hot','mist','core') or '/CruiseStage_' in at:
                m.GetPrim().CreateAttribute('primvars:doNotCastShadows',T.Bool).Set(True)
            if part['st']:
                i,n=part['st']
                uv=Vt.Vec2fArray.FromBuffer(buf[i:i+n].cast('f'))
                UsdGeom.PrimvarsAPI(m).CreatePrimvar('st',T.TexCoord2fArray,'vertex').Set(uv)
                assert len(uv)==len(pts)
            if name in d['maps'] and len(d['coat'][name])>2:
                m.GetPrim().CreateAttribute('primvars:doNotCastShadows',T.Bool).Set(True)
            core.bind(m,mats[name])
    for name,power,c,rot in [('Sun',2950.,(1.,.896,.79),(31.,-38.,0.)),('Fill',890.,(.77,.85,1.),(18.,42.,0.))]:
        light=UsdLux.DistantLight.Define(stage,'/Mission00/'+name)
        att=light.CreateIntensityAttr(power)
        for f,intensity in [(0,.61),(599.999,.61),(600,1.04),(1979.999,1.04),(1980,.76)]:
            att.Set(power*(.41 if name=='Fill' and 600<=f<1980 else intensity),f)
        light.CreateAngleAttr(1.4)
        light.CreateColorAttr(Gf.Vec3f(*c))
        light.AddRotateXYZOp().Set(Gf.Vec3f(*rot))

    # Recessed work lights above the deployment rails. Illuminate the interior
    # from deck lowering until the paired reserve carriers leave each airframe.
    for station,x in enumerate((-1.76,5.92,13.6),1):
        lamp=UsdLux.RectLight.Define(stage,f'/Mission00/BayLight_{station}')
        lamp.CreateWidthAttr(5.36)
        lamp.CreateHeightAttr(.76)
        lamp.CreateColorAttr(Gf.Vec3f(.84,.91,1.))
        lamp.AddTranslateOp().Set(Gf.Vec3d(x,-42.81,2.146))
        lamp.GetPrim().CreateAttribute('primvars:invisibleToCamera',T.Bool).Set(True)
        energy=lamp.CreateIntensityAttr(0.)
        for when,value in [(0.,0.),(121.42,0.),(122.3,1480.),(174.,1480.),(175.,0.)]:
            energy.Set(value,when*60.)
    # Doorway lighting faces the shaded side when looking directly into a bay.
    inspection=UsdLux.DistantLight.Define(stage,'/Mission00/LoadingFill')
    inspection.AddRotateXYZOp().Set(Gf.Vec3f(-76.,-9.,0.))
    inspection.CreateColorAttr(Gf.Vec3f(.81,.898,1.))
    inspection.CreateAngleAttr(3.)
    face=inspection.CreateIntensityAttr(0.)
    for when,value in [(0.,0.),(112.,0.),(117.,1190.),(130.,1190.),(133.,0.),
                       (164.,0.),(167.,1190.),(175.,1190.),(179.,0.)]:
        face.Set(value,when*60.)
    flame=UsdLux.SphereLight.Define(stage,'/Mission00/EngineGlow')
    flame.CreateColorAttr((1.,.325,.095))
    flame.CreateRadiusAttr(.37)
    flame.GetPrim().CreateAttribute('primvars:invisibleToCamera',T.Bool).Set(True)
    power=flame.CreateIntensityAttr(0)
    pos=flame.AddTranslateOp()
    for f,x,y,z,v in d['lamps']:
        power.Set(v*1.2,f)
        pos.Set(Gf.Vec3d(x,y,z),f)
    stage.GetRootLayer().documentation='Planet maps from Solar System Scope, adapted under CC BY 4.0. See SOURCES.md.'

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['node',str(HERE/'sample.cjs'),tmp],check=True)
        data=json.loads((Path(tmp)/'timeline.json').read_text('utf8'))
        stage=Usd.Stage.CreateInMemory()
        write(stage,data,memoryview(bytearray((Path(tmp)/'mesh.bin').read_bytes())))
        target=HERE/'FirstLanding.usdc'
        if not stage.GetRootLayer().Export(str(target)): raise RuntimeError(str(target))
        check=Usd.Stage.Open(str(target))
        cam=UsdGeom.Camera.Get(check,'/Mission00/FlightCamera')
        assert len(cam.GetFocalLengthAttr().GetTimeSamples())>60
        for prim in check.Traverse():
            for rel in prim.GetRelationships():
                for target_path in rel.GetTargets():
                    if not check.GetPrimAtPath(target_path.GetPrimPath()):
                        raise RuntimeError(f'Broken {rel.GetPath()} binding to {target_path}')
            for attr in prim.GetAttributes():
                if attr.GetTypeName()==T.Asset and attr.Get() and not attr.Get().resolvedPath:
                    raise RuntimeError(f'Missing asset at {attr.GetPath()}')
        print('Authored',target,len(list(check.Traverse())),'prims',target.stat().st_size,'bytes')
