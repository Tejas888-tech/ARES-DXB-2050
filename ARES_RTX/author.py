"""Native, offline ARES detailing. Only used to author or refresh the USD.
Hardware arrays use the project's +X-forward, Z-up joint frames. Albedo is
unlit. Lighting, visibility, interreflection and contact are computed by RTX.
"""
import gzip
import json
import math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdShade, Vt

ROOT = "/World"
LOOKS = ROOT+"/Looks/Flight"
T = Sdf.ValueTypeNames


def groups(seq, size):
    return list(zip(*[iter(seq)]*size))


def surface(stage, name, image, metallic, rough, tint=(1., 1., 1.), raw=False, lift=0.):
    path = LOOKS+"/"+name
    m = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path+"/Preview")
    shader.CreateIdAttr("UsdPreviewSurface")
    reader = UsdShade.Shader.Define(stage, path+"/UV")
    reader.CreateIdAttr("UsdPrimvarReader_float2")
    reader.CreateInput("varname", T.Token).Set("st")
    tx = UsdShade.Shader.Define(stage, path+"/Albedo")
    tx.CreateIdAttr("UsdUVTexture")
    tx.CreateInput("file", T.Asset).Set(Sdf.AssetPath("./ARES_RTX/"+image+".png"))
    tx.CreateInput("sourceColorSpace", T.Token).Set("raw" if raw else "sRGB")
    tx.CreateInput("st", T.Float2).ConnectToSource(reader.CreateOutput("result", T.Float2))
    for key in ("wrapS", "wrapT"):
        tx.CreateInput(key, T.Token).Set("repeat" if image in ("Carbon","Titanium") else "clamp")
    tx.CreateInput("scale", T.Float4).Set(Gf.Vec4f(*tint, 1.))
    tx.CreateInput("bias", T.Float4).Set(Gf.Vec4f(lift,lift,lift,0.))
    shader.CreateInput("diffuseColor", T.Color3f).ConnectToSource(tx.CreateOutput("rgb", T.Float3))
    shader.CreateInput("metallic", T.Float).Set(metallic)
    shader.CreateInput("roughness", T.Float).Set(rough)
    m.CreateSurfaceOutput().ConnectToSource(shader.CreateOutput("surface", T.Token))
    return m


def texcoords(mesh, uv):
    pv = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", T.TexCoord2fArray, UsdGeom.Tokens.vertex)
    pv.Set(Vt.Vec2fArray(uv))


def with_normals(mesh, normals):
    mesh.CreateNormalsAttr(Vt.Vec3fArray(normals))
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)


class Flight:
    def __init__(self, stage, core):
        self.stage = stage
        self.core = core
        with gzip.open(Path(__file__).with_name("FlightHardware.json.gz"),"rt",encoding="utf-8") as f:
            self.data = json.load(f)
        self.material = {n:UsdShade.Material.Get(stage, ROOT+"/Looks/"+n) for n in core["PAL"]}
        UsdGeom.Scope.Define(stage, LOOKS)
        for name, options in {
            "Deck": ("Deck",.46,.53), "Hazard": ("Hazard",.15,.62),
            "Photovoltaic": ("Photovoltaic",.42,.32), "Regolith": ("Regolith",.015,.948),
            "MLI": ("MLI",.77,.27,(1.38,.73,.096),True,.008),
            "Carbon": ("Carbon",.39,.41,(.044,.068,.092),True,.004),
            "Braid": ("Carbon",.57,.35,(.116,.151,.186),True,.009),
            "Titanium": ("Titanium",.56,.34), "Unit01": ("Unit01",.19,.46),
            "Unit02": ("Unit02",.19,.46)
        }.items():
            self.material[name] = surface(stage,name,*options)

    def mesh(self, path, key, data):
        pts = groups(data["xyz"],3)
        obj = self.core["mesh"](self.stage,path,pts,data["tri"],self.material[key])
        if data.get("uv"): texcoords(obj,groups(data["uv"],2))
        if data.get("norm"): with_normals(obj,groups(data["norm"],3))
        return obj

    def xform(self, path, parts=None):
        node = UsdGeom.Xform.Define(self.stage,path)
        if parts: self.batch(path,parts)
        return node

    def batch(self, path, items):
        # Reuse the generator's prototype paths so pre-existing selections stay valid.
        inst = UsdGeom.PointInstancer.Get(self.stage,path+"/Components")
        if inst:
            inst.GetPrototypesRel().ClearTargets(True)
        self.core["solids"](self.stage,path,items,self.material)

    def crew(self):
        base = ROOT+"/Humanoid_Crew_Bots"
        for idx in (1,2):
            path = base+f"/Technician_{idx:02d}"
            bones = {p.GetName():str(p.GetPath()) for p in Usd.PrimRange(self.stage.GetPrimAtPath(path))
                     if p.IsA(UsdGeom.Xform)}
            for bone, pieces in self.data["gear"].items():
                for i, (key, data) in enumerate(pieces):
                    role = {"Carbon":"CarbonFiberBellows","Braid":"BraidedConduit"}.get(key,"Coupling")
                    self.mesh(bones[bone]+f"/{role}_{i:02d}",key,data)
            for bone, data in self.data["plates"].items():
                plate = self.mesh(bones[bone]+f"/MissionDecal_UNIT_{idx:02d}",f"Unit{idx:02d}",data)
                plate.GetPrim().SetDisplayName(f"ARES-DXB // UNIT-{idx:02d}")
            for p in Usd.PrimRange(self.stage.GetPrimAtPath(path)):
                if p.IsA(UsdGeom.Mesh) and p.GetName().startswith((
                    "Thoracic_Shield_", "Deltoid_0", "Forearm_", "Shin_Guard_","Femoral_Shell_",
                    "Pelvic_Plate_","Boot_")):
                    obj = UsdGeom.Mesh(p)
                    texcoords(obj,[((.77*x+.63*y)*2.2,z*3.8) for x,y,z in obj.GetPointsAttr().Get()])
                    self.core["bind"](obj,self.material["Titanium"])

    def terrain(self):
        site = ROOT+"/Regolith"
        terrain = UsdGeom.Mesh.Get(self.stage,site+"/Regolith_120m_x_90m_000")
        pts = terrain.GetPointsAttr().Get()
        self.z = self.data["heights"]
        if len(pts)!=len(self.z) or len(pts)!=241*181:
            raise ValueError("Unexpected terrain grid")
        points = [(p[0],p[1],z) for p,z in zip(pts,self.z)]
        terrain.GetPointsAttr().Set(Vt.Vec3fArray(points))
        terrain.GetExtentAttr().Set(UsdGeom.PointBased.ComputeExtent(terrain.GetPointsAttr().Get()))
        texcoords(terrain,[(x/120+.5,y/90+.5) for x,y,z in points])
        self.core["shade_shell"](terrain,points,terrain.GetFaceVertexIndicesAttr().Get())
        self.core["bind"](terrain,self.material["Regolith"])
        # The wheel lanes and boot lugs are baked into the displaced ground.
        UsdGeom.Imageable(self.stage.GetPrimAtPath(site+"/Patrol_Tracks")).MakeInvisible()
        self.batch(site,self.data["boulders"])
        inst = UsdGeom.PointInstancer.Get(self.stage,site+"/Components")
        # Weathered basalt is a dielectric. Keep the dark metal "Basalt"
        # finish on the joints and avoid specular flashes on loose stones.
        for key,col in [("Basalt",(.058,.042,.039)),("Black",(.038,.030,.028))]:
            m=self.core["make_material"](self.stage,key,LOOKS)
            s=UsdShade.Shader.Get(self.stage,m.GetPath().AppendChild("Preview"))
            s.GetInput("roughness").Set(.92)
            s.GetInput("metallic").Set(.015)
            s.GetInput("diffuseColor").Set(Gf.Vec3f(*col))
        for target in inst.GetPrototypesRel().GetTargets():
            shape,key = target.name.split("_",1)
            rock=self.mesh(str(target),key,self.data["rockForms"][shape])
            if key in ("Basalt","Black"):
                self.core["bind"](rock,UsdShade.Material.Get(self.stage,LOOKS+"/"+key))
        inst.GetExtentAttr().Set(inst.ComputeExtentAtTime(Usd.TimeCode.Default(),Usd.TimeCode.Default()))

        # Distant eroded ridges sit beyond the unchanged working footprint.
        # They close the gap down to the horizon without adding collision.
        for k,dist in enumerate((0.,34.,78.)):
            pts,tri=[],[]
            for j in range(385):
                a=math.tau*j/384
                u,v=math.cos(a), math.sin(a)
                edge=min(60/max(.0001,abs(u)),45/max(.0001,abs(v)))
                crest=(4.3+4.6*k)*(1+.29*math.sin(7*a+2*k)+.21*math.sin(17*a+k)
                      +.14*math.cos(31*a+2*k)+.085*math.sin(76*a+3*k)+.07*math.sin(109*a+k))
                for i in range(15):
                    t=i/14
                    r=edge+dist+45*t-1.5
                    height=-1.7+crest*(1-abs(t-.75)*1.32)+math.sin(14*t+18*a)*.43
                    pts.append((u*r,v*r,height))
                    b=len(pts)-1
                    if i and j:tri.extend((b-16,b-15,b,b-16,b,b-1))
            name=("Rust","Clay","Ochre")[k]
            m=self.core["make_material"](self.stage,name,LOOKS)
            shader=UsdShade.Shader.Get(self.stage,m.GetPath().AppendChild("Preview"))
            shader.CreateInput("emissiveColor",T.Color3f).Set(Gf.Vec3f(.048,.022,.012)*(k+1))
            self.core["mesh"](self.stage,site+f"/DistantHorizon_{k+1}",pts,tri,m)

    def ground(self,x,y):
        # Evaluate the same two triangles and diagonal used by the collision mesh.
        a,b = min(239.999,max(0.,2*x+120)),min(179.999,max(0.,2*y+90))
        k = int(a)+241*int(b)
        u,v = a-int(a),b-int(b)
        z = self.z
        if u>v:return z[k]*(1-u)+z[k+1]*(u-v)+z[k+242]*v
        return z[k]*(1-v)+z[k+241]*(v-u)+z[k+242]*u

    def airlock(self):
        bay = ROOT+"/Bio_Dome_Habitat/South_Airlock"
        # The existing amber guide strips are superseded by the painted deck.
        inst = UsdGeom.PointInstancer.Get(self.stage,bay+"/Components")
        replaced = [i for i,s in enumerate(inst.GetScalesAttr().Get()) if s[0]>19 and abs(s[1]-.11)<.001]
        inst.CreateInvisibleIdsAttr(replaced)
        detail = bay+"/Reinforcement"
        self.xform(detail,self.data["airlock"])
        for i,(name,data) in enumerate(self.data["deck"]):
            obj = self.mesh(detail+f"/{name}_{i:02d}",name,data)
            if name=="Deck": obj.GetPrim().SetDisplayName("AIRLOCK BAY 01 // PRESSURIZED     ROVER DOCK ->")

    def rover(self, index):
        path = ROOT+f"/Autonomous_Rovers/Rover_{index+1:02d}"
        rig = self.data["rover"]
        body = UsdGeom.Xform.Get(self.stage,path)
        self.batch(path,rig["body"])
        height = body.AddTranslateOp(opSuffix="rideHeight")
        for i,(key,data) in enumerate(rig["panels"]):
            self.mesh(path+f"/{key}_{i:02d}",key,data)
        lidar = self.xform(path+"/StereoMast_LiDAR",rig["lidar"])
        lidar.AddTranslateOp().Set(Gf.Vec3d(1.11,0.,3.65))
        scanner = lidar.AddRotateZOp()
        scanner.Set(0.)
        scanner.Set(0.,0.)
        scanner.Set(53.*360,self.core["FPS"]*self.core["DURATION"])
        suspensions = []
        for side, assembly in enumerate(rig["axles"]):
            y = assembly["y"]
            root = path+("/Starboard" if side==0 else "/Port")
            self.xform(root)
            self.xform(root+"/Pivot",assembly["pivot"]).AddTranslateOp().Set(Gf.Vec3d(.357,y,1.436))
            bogie = self.xform(root+"/Bogie",assembly["equalizer"]).AddTranslateOp()
            wheels = []
            for j,w in enumerate(assembly["wheels"]):
                # Leave each existing axle and its wheel-spin animation in place.
                # Sample the other side independently on the same travel clock.
                axle = path+f"/Axle_{j:02d}"
                if side:
                    axle_xf = self.xform(root+f"/Axle_{j:02d}",w["wheel"])
                    shift = axle_xf.AddTranslateOp()
                    spin = axle_xf.AddRotateYOp()
                    drive = self.stage.GetPrimAtPath(axle).GetAttribute("xformOp:rotateY")
                    spin.Set(drive.Get())
                    for frame in drive.GetTimeSamples():spin.Set(drive.Get(frame),frame)
                else:
                    self.batch(axle,w["wheel"])
                    shift = self.stage.GetPrimAtPath(axle).GetAttribute("xformOp:translate")
                pin = self.xform(root+f"/Hub_{j:02d}",w["hub"]).AddTranslateOp()
                wheels.append((w["x"],w["y"],shift,pin))
            links = []
            for j,pieces in enumerate(assembly["arms"]):
                link = self.xform(root+f"/RockerLink_{j:02d}",pieces)
                links.append((link.AddTranslateOp(),link.AddRotateYOp(),link.AddScaleOp()))
            suspensions.append((y,bogie,wheels,links))
        # Native time samples work in the USD timeline with or without the panel.
        def key(op,value):
            if not frame:op.Set(value)
            op.Set(value,frame)
        for tick in range(10*self.core["DURATION"]+1):
            frame = tick*self.core["FPS"]/10
            (x,y,z),a = self.core["drive"](tick/(10*self.core["DURATION"])+index/4)
            c,s = math.cos(math.radians(a)),math.sin(math.radians(a))
            elevation = {(u,v):self.ground(x+c*u-s*v,y+s*u+c*v)
                         for _,_,wheels,_ in suspensions for u,v,_,_ in wheels}
            h = sum(elevation.values())/6+.013
            key(height,Gf.Vec3d(0,0,h-z))
            for lateral,bogie,wheels,links in suspensions:
                ends = []
                for u,v,shift,pin in wheels:
                    az = elevation[u,v]+.619-h
                    key(shift,Gf.Vec3d(u,0,az))
                    ends.append(Gf.Vec3d(u,lateral,az))
                    key(pin,ends[-1])
                rear,center,lead = ends
                mid = Gf.Vec3d(-.775,lateral,.477+(rear[2]+center[2])*.5)
                key(bogie,mid)
                pivot = Gf.Vec3d(.357,lateral,1.436)
                for (move,turn,scale),(a,b) in zip(links,[(pivot,lead),(pivot,mid),(mid,rear),(mid,center)]):
                    diff = b-a
                    key(move,a)
                    key(turn,-math.degrees(math.atan2(diff[2],diff[0])))
                    key(scale,Gf.Vec3f(diff.GetLength(),1,1))

    def optics(self):
        # CAM 01 remains the original /World/RenderCam. CAM 06 uses the two
        # independently tracked cameras created by the replay context.
        UsdGeom.Scope.Define(self.stage,ROOT+"/Cameras")
        for path, eye, target, vfov in (
            ("/Cameras/Cam02_Hydroponics",(0,-8.41,4.07),(0,1.31,5.82),67.),
            ("/Cameras/Cam03_Gantry",(-34.8,-31.6,10.47),(-21,-14,4.84),57.),
            ("/Autonomous_Rovers/Rover_01/Cam04_RoverPOV",(1.66,0,2.78),(11,0,1.02),75.),
            ("/Cameras/Cam05_SolarGrid",(9.4,-37.5,14.8),(25,-14,1.59),59.)):
            cam=UsdGeom.Camera.Define(self.stage,ROOT+path)
            cam.CreateHorizontalApertureAttr(36.)
            cam.CreateVerticalApertureAttr(20.25)
            cam.CreateFocalLengthAttr(10.125/math.tan(math.radians(vfov/2)))
            cam.CreateClippingRangeAttr(Gf.Vec2f(.065,900.))
            cam.CreateFocusDistanceAttr((Gf.Vec3d(*eye)-Gf.Vec3d(*target)).GetLength())
            view=Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye),Gf.Vec3d(*target),Gf.Vec3d(0,0,1))
            cam.AddTransformOp().Set(view.GetInverse())
        for i,side in [(1,-1),(2,1)]:
            rim=UsdLux.RectLight.Define(self.stage,ROOT+f"/Humanoid_Crew_Bots/Technician_{i:02d}/EdgeLight")
            rim.CreateWidthAttr(.38)
            rim.CreateHeightAttr(1.65)
            rim.CreateColorAttr(Gf.Vec3f(.51,.79,1.))
            rim.CreateIntensityAttr(370.)
            eye=Gf.Vec3d(-.69,side*.77,2.26)
            rim.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(eye,Gf.Vec3d(0,0,1.48),Gf.Vec3d(0,0,1)).GetInverse())


def author(stage,core):
    """Apply flight detail once on a newly built stage or an existing base layer."""
    if stage.GetPrimAtPath(LOOKS+"/Titanium"):
        raise ValueError("Flight detail already present. Use the generator for a fresh rebuild.")
    flight = Flight(stage,core)
    flight.terrain()
    flight.crew()
    flight.airlock()
    for n in range(4): flight.rover(n)
    flight.optics()
    return stage
