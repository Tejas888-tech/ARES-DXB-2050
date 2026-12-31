r"""ARES-DXB 2050 | UAE Mars 2117 concept. Metres, Z up, seconds, AED.

Generate beside this script with Python + usd-core or Isaac Sim's Python:
    python generate_ares_dxb_isaac_sim.py
    python generate_ares_dxb_isaac_sim.py --sync-web

On Windows, Open_ARES_Isaac_Sim.cmd starts Isaac Sim with Camera 06.
In the Isaac Sim Script Editor, after saving your current stage, run:
    import runpy
    ares = runpy.run_path(r"C:\path\to\generate_ares_dxb_isaac_sim.py")
    ares["launch_in_kit"]()
The launcher selects denoised RTX Interactive path tracing. Use Window >
ARES cameras for presets 01-06. Keep the ARES_RTX folder beside the stage.
Camera 06 opens full screen with the original three takes and Build Task.
During welding the readouts measure index fingertip to the actual seam vertex.
Select Swarm in Camera 06 or Window > ARES cameras > Swarm construction
to use the 16-24 operator worksite. Select A/B/C to inspect an assembly line
and D for the two fusion benches. Reset starts at the empty foundation.
Wall, Spire and Bio-pods open interactive 24-second walkthroughs.
Choose a numbered unit, a step, Guide, Crew or Hands. Swarm returns to
the previous build time. The three native layers are in ARES_RTX/Swarm.
RTX Live uses RTX Real-Time 2.0 with DLSS Quality where available. Toggle it
off for path-traced motion. Paused frames resolve at full resolution.
Reopen via Window > ARES Camera 06 - Humanoids or ares["show_crew"]().
Press the main Play button for the habitat. To detach, call ares["stop_live"]().
If the stage is already open, use ares["attach_live"]() directly. Opening
ARES_DXB_2050_Habitat.usda still plays the original 96-second loop.
ARES_DXB_2050_Swarm.usda is a portable 16-unit preview for USD viewers.
To regenerate the two native animation layers after editing the rig or
choreography, run ARES_RTX/Swarm/author_swarm.py with Kit's Python
and Node on PATH. Add --walkthroughs to build only WorkAreas.usdc. The launcher does not require Node.

All construction, power, recovery and commercial values are fictional
scenario assumptions. The presentation uses kinematic choreography.
"""
from __future__ import annotations
import argparse
import asyncio
import bisect
import builtins
import importlib.util
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from math import sin, cos, pi, radians, degrees, sqrt, atan2, hypot

# Find the matching USD DLLs in a Windows standalone Kit installation.
if sys.platform == "win32" and importlib.util.find_spec("pxr") is None:
    _kit = Path(sys.executable).resolve().parents[1]
    if _kit.name.lower() == "kit":
        _libs = next((p for p in (_kit.parent/"extscache").glob("omni.usd.libs*")
                      if (p/"pxr").exists()), None)
        if _libs:
            sys.path.insert(0, str(_libs))
            _dirs = [os.add_dll_directory(str(p)) for p in
                     (_libs/"bin", _kit, _kit/"kernel/plugins") if p.exists()]

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics, UsdShade

TITLE = "ARES-DXB 2050: Autonomous Planetary Robotics & Closed-Loop Bio-Habitat Twin (UAE Mars 2117 Concept)"
HERE = Path(__file__).resolve().parent
STAGE_FILE = HERE / "ARES_DXB_2050_Habitat.usda"
FPS, DURATION = 60, 96
BIO, ROVERS, BOTS, GRID = ("Bio_Dome_Habitat", "Autonomous_Rovers",
                           "Humanoid_Crew_Bots", "Solar_LifeSupport_Grid")
# Monetary inputs in millions of AED. Each stream can be toggled independently.
PLAN = dict(deployment=80, saving=.45, core=28, upgrade=6.8, rover=1.6,
            humanoid=2.4, grid=18.4, earth=18.5, agriculture=4.2,
            basicRecovery=91, advancedRecovery=98.5, fixedOps=4.5,
            fleetOps=.10, loopOps=.5, printerOps=.4, gridKW=640,
            speedPerUnit=.045, riskDecay=.055)
FIELDS = ("unit_capex_aed", "power_kw", "oxygen_water_recovery_pct",
          "earth_dual_use_licensing_aed")
# Positive power denotes generation. Negative power denotes demand.
# IP allocations are annual totals for each subsystem, independent of unit count.
ACCOUNTS = {
    BIO: (1, PLAN["deployment"]*(1-PLAN["saving"])+PLAN["core"]+PLAN["upgrade"],
          -302, PLAN["advancedRecovery"], PLAN["agriculture"], "Desert agriculture"),
    ROVERS: (4, PLAN["rover"], -3.5, 0, 8.0, "Autonomous inspection"),
    BOTS: (2, PLAN["humanoid"], -2, 0, 4.5, "Remote maintenance"),
    GRID: (1, PLAN["grid"], PLAN["gridKW"], PLAN["advancedRecovery"],
           PLAN["earth"]-12.5, "Smart-city resource management")
}
OPS = PLAN["fixedOps"] + 6*PLAN["fleetOps"] + PLAN["loopOps"] + PLAN["printerOps"]

# sRGB, metalness, perceptual roughness, opacity, emissive gain
PAL = {
    "Ivory": ("FAF8F5", .28, .33), "Pearl": ("CFCAC3", .42, .39),
    "Navy": ("0F2537", .52, .36), "Rubber": ("18212A", .06, .74),
    "Basalt": ("3F4850", .66, .4), "Steel": ("99ACB3", .75, .28),
    "Foil": ("D4AF37", .78, .24), "Amber": ("FA8034", .36, .32),
    "Copper": ("B65C35", .5, .48), "Clay": ("C77950", .12, .81),
    "Earth": ("B75B3D", .02, .95), "Rust": ("914932", .04, .94),
    "Grit": ("763E32", .04, .93), "Ochre": ("DB8754", .04, .94),
    "Glass": ("68C5D4", .42, .14, .23), "Window": ("24546B", .55, .15),
    "Emerald": ("0E6B50", .1, .42), "Leaf": ("57AF48", .06, .59, 1, .14),
    "Sprout": ("B1D95A", .04, .51, 1, .19),
    "Cells": ("182F60", .54, .27), "Silicon": ("244481", .42, .23),
    "Mint": ("4BFFCB", .07, .27, 1, 2.2), "Ice": ("6DEDFE", .16, .2, 1, 2.5),
    "Lamp": ("FFE4A2", .13, .27, 1, 3), "Hot": ("FF772A", .12, .29, 1, 3),
    "Red": ("E53534", .08, .61), "Black": ("111821", .23, .37),
    "Visage": ("C5C9D1", .13, .52), "Ceramic": ("E2E0DE", .12, .42), "Iris": ("27ADC2", .42, .14, 1, .22),
    "Lens": ("9ADAE9", .28, .1, .27)
}
TAU = 2*pi
I = (1., 0., 0., 0.)
O = (0., 0., 0.)

def plus(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(v,s): return tuple(x*s for x in v)
def mag(v): return sqrt(sum(x*x for x in v))
def unit(v): return mul(v, 1/max(1e-10, mag(v)))
def qx(a): return (cos(a/2),sin(a/2),0.,0.)
def qy(a): return (cos(a/2),0.,sin(a/2),0.)
def qz(a): return (cos(a/2),0.,0.,sin(a/2))
def polar(r,a,z=0): return (r*cos(a),r*sin(a),z)
def align(v):
    x,y,z = unit(v)
    return unit((1+z,-y,x,0.)) if z > -.999999 else (0.,1.,0.,0.)

class Part:
    """One transform with batches of standard solids and custom indexed meshes."""
    def __init__(self, path, pos=O, motion=None):
        self.path, self.pos, self.motion = path, pos, motion
        self.solids = []
        self.meshes = []
        PARTS.append(self)
    def put(self, kind, mat, center, size, q=I):
        self.solids.append([kind, mat, center, size, q])
    def box(self, mat, center, size, q=I):
        self.put("box",mat,center,size,q)
    def cyl(self, mat, center, radius, height, q=I):
        self.put("cyl",mat,center,(radius,radius,height),q)
    def ball(self, mat, center, radius, q=I):
        self.put("ball",mat,center,(radius,)*3 if isinstance(radius,(float,int)) else radius,q)
    def rod(self, mat, a,b,r):
        v = sub(b,a)
        if mag(v) > 1e-5:
            self.cyl(mat,mul(plus(a,b),.5),r,mag(v),align(v))
    def ring(self, mat, center, radius, width, height, a=0, b=TAU, n=None):
        n = n or max(12,int(radius*5*(b-a)/TAU)+4)
        pts, tri = [], []
        for i in range(n+1):
            angle = a+(b-a)*i/n
            for rad,h in ((radius+width/2,-height/2),(radius+width/2,height/2),
                          (radius-width/2,height/2),(radius-width/2,-height/2)):
                pts.append(plus(center,polar(rad,angle,h)))
            if i:
                for j in range(4):
                    u,v = (i-1)*4+j,(i-1)*4+(j+1)%4
                    tri.extend((u,u+4,v+4,u,v+4,v))
        self.mesh(mat,pts,tri)
    def mesh(self, mat, points, indices, colors=None, name="Detail"):
        self.meshes.append((name,mat,points,indices,colors))

def geodesic(part, radius, base, rise, freq):
    """Subdivide a polar icosahedron, project to a sphere and clip at the equator."""
    top=(0.,0.,1.)
    upper=[(2*cos(i*TAU/5)/sqrt(5),2*sin(i*TAU/5)/sqrt(5),1/sqrt(5)) for i in range(5)]
    lower=[polar(2/sqrt(5),(i+.5)*TAU/5,-1/sqrt(5)) for i in range(5)]
    vertices, faces, lookup, edges = [], [], {}, set()
    def index(p):
        x,y,z=unit(p)
        pt=tuple(round(v,5) for v in (radius*x,radius*y,base+rise*z))
        if pt not in lookup:
            lookup[pt]=len(vertices)
            vertices.append(pt)
        return lookup[pt]
    def clip(t):
        poly=[]
        for u,v in zip(t,t[1:]+t[:1]):
            if u[2]>=-1e-7: poly.append(index(u))
            if u[2]*v[2]<-1e-10:
                poly.append(index(plus(u,mul(sub(v,u),u[2]/(u[2]-v[2])))))
        poly=list(dict.fromkeys(poly))
        if len(poly)<3: return
        for j in range(2,len(poly)): faces.extend((poly[0],poly[j-1],poly[j]))
        for a,b in zip(poly,poly[1:]+poly[:1]): edges.add(tuple(sorted((a,b))))
    def tile(a,b,c):
        def mix(i,j): return plus(mul(a,1-(i+j)/freq),plus(mul(b,i/freq),mul(c,j/freq)))
        for i in range(freq):
            for j in range(freq-i):
                clip([mix(i,j),mix(i+1,j),mix(i,j+1)])
                if i+j<freq-1: clip([mix(i+1,j),mix(i+1,j+1),mix(i,j+1)])
    for i in range(5):
        j=(i+1)%5
        tile(top,upper[i],upper[j])
        tile(upper[i],lower[i],upper[j])
        tile(lower[i],lower[j],upper[j])
    part.mesh("Glass",vertices,faces,name="PressureGlazing")
    for a,b in sorted(edges):
        part.rod("Pearl",vertices[a],vertices[b], .066 if radius>10 else .049)
    for i,p in enumerate(vertices):
        part.ball("Ivory" if i%9 else "Ice",p,.109 if radius>10 else .077)

def terrain_height(x,y):
    w = min(1,max(0,(max(abs(x)/52,abs(y)/38)-.88)*4))
    v = min(1,max(0,(y-29)/16))
    ridge = v*v*(7.7 + 2.3*sin(x*.136+y*.11)+1.6*cos(x*.364-y*.236)
                 + 1.14*sin(x*.81+y*.63)+.66*sin(1.63*x-y*.71)+.44*cos(x*2.92))
    return -.055 + ridge + w*w*(1.4+.85*sin(.32*x+.1*y)+.58*cos(.27*y-.21*x)
                          +.32*sin(x*.65)*sin(y*.77)+.14*cos(x*1.7-y*1.2))

def terrain():
    p=Part("Regolith")
    pts, indices, cols=[],[],[]
    nx,ny=240,180
    for j in range(ny+1):
        for i in range(nx+1):
            x,y=i*120/nx-60,j*90/ny-45
            h=terrain_height(x,y)
            pts.append((x,y,h))
            factor=.95+.11*sin(x*.37+y*.27)+.07*cos(y*.84+x*.17)+rng.uniform(-.108,.108)
            cols.append(mul(linear("Earth"),factor))
            k=j*(nx+1)+i
            if i*j: indices.extend((k-nx-2,k-nx-1,k,k-nx-2,k,k-1))
    p.mesh("Earth",pts,indices,cols,"Regolith_120m_x_90m")
    for _ in range(2200):
        x,y=rng.uniform(-59,59),rng.uniform(-44,44)
        outside=abs(x)>40 or y<-34 or y>18
        if not outside and (y>-24 or rng.random()<.5): continue
        r=(.034+rng.random()**4*(1.14 if outside else .13))
        p.put("rock",rng.choice(("Ochre","Rust","Grit","Earth")),(x,y,terrain_height(x,y)),
              (r,r*rng.uniform(.58,1.21),r*rng.uniform(.39,.92)),qz(rng.random()*TAU))

def drum(p,r,base):
    p.cyl("Navy",(0,0,base*.42),r+.09,base*.84)
    for h,m,d,t in ((.19,"Basalt",.46,.38),(.5,"Pearl",.34,.24),(.69,"Lamp",.24,.06),
                    (base-.34,"Window",.12,.56),(base-.04,"Ivory",.32,.22),
                    (base+.08,"Foil",.22,.08),(base+.15,"Ice",.12,.06)):
        p.ring(m,(0,0,h),r+.1,d,t)
    count=56 if r>10 else 32
    for i in range(count):
        a=TAU*i/count
        p.box("Ivory" if i%8 else "Amber",polar(r+.13,a,1.06),
              (.3,TAU*r/count*.956,.68),qz(a))
        p.box("Steel",polar(r+.15,a,1.58),(.25,.14,.45),qz(a))
        if i%4==0:
            p.box("Navy",polar(r+.295,a,1.09),(.055,.83,.25),qz(a))
            for j in (-1,0,1):
                p.box("Ice",polar(r+.33,a+j*.21/r,1.08),(.02,.13,.064),qz(a))

def biosphere():
    p=Part(BIO+"/Central_Geodesic",(0,2,0))
    drum(p,14,2.05)
    geodesic(p,14,2.15,12.85,6)
    p.cyl("Pearl",(0,0,1.84),13.85,.12)
    for r in (3.25,8.3,12.35):
        p.ring("Mint",(0,0,1.915),r,.07,.026)
    for z,rad,mat,h in ((1.98,2.48,"Navy",.2),(2.25,2.2,"Ivory",.32),
                       (7.4,1.5,"Emerald",10.4),(12.4,2.05,"Steel",.52),
                       (13.0,1.4,"Foil",1.1),(14.2,.8,"Navy",1.4),
                       (14.94,1.75,"Ivory",.37),(15.18,1.37,"Foil",.13),
                       (15.32,.97,"Ice",.15)):
        p.cyl(mat,(0,0,z),rad,h)
    for i in range(12):
        a=TAU*i/12
        p.cyl("Mint",polar(1.5,a,7.43),.096,9.72)
        p.box("Ivory",polar(1.56,a+.13,7.4),(.17,.19,10),qz(a+.13))
    for z in (2.8,5,7.4,9.8,11.9):
        p.ring("Foil",(0,0,z),1.6,.34,.24)
        p.ring("Lamp",(0,0,z+.16),1.61,.29,.05)
    for ring,(r,count,tiers) in enumerate(((5.57,8,8),(10.32,15,5))):
        for i in range(count):
            a=-pi/2+TAU*(i+.5)/count
            if ring and i in (0,14): continue  # south entrance
            x,y,_=polar(r,a)
            t=Part(p.path+"/Farm_%d_%02d"%(ring,i),(x,y,1.91))
            h=tiers*1.06+.7
            t.cyl("Navy",(0,0,.21),1.13,.42)
            t.cyl("Emerald",(0,0,h/2),.58,h)
            t.cyl("Ivory",(0,0,h),1.04,.15)
            t.cyl("Mint",(0,0,h-.16),.95,.09)
            for j in range(tiers):
                z=.52+j*1.06
                t.cyl("Ivory",(0,0,z),1.06,.16)
                t.cyl("Mint",(0,0,z+.116),1,.065)
                t.cyl("Emerald",(0,0,z+.36),.91,.38)
                for n in range(11):
                    angle=(n+j*.47)*TAU/11
                    t.put("lettuce",rng.choice(("Sprout","Leaf","Leaf","Emerald")),
                          polar(.865,angle,z+.29+rng.uniform(-.04,.04)),
                          (.48,.39,rng.uniform(.47,.68)),qz(angle+rng.uniform(-.16,.16)))
            for j in range(3):
                b=TAU*j/3
                t.cyl("Steel",polar(1.1,b,h/2),.055,h)
    for i,(x,y,r,tag) in enumerate(((-24,2,6.9,"Crew_Module"),(23,2,6.3,"Robotics_Research"))):
        s=Part(BIO+"/"+tag,(x,y,0))
        drum(s,r,2.05)
        geodesic(s,r,2.15,5.35,4)
        s.cyl("Pearl",(0,0,2.07),r-.15,.07)
        s.cyl("Navy",(0,0,4.02),r*.61,3.8)
        for z,m,d,h in ((2.5,"Ivory",.83,.81),(3.07,"Lamp",.8,.10),(3.84,"Window",.77,1.4),
                        (4.75,"Ivory",.75,.46),(5.07,"Foil",.7,.19),(6.3,"Ivory",.41,.73),
                        (7.5,"Steel",.23,.21)):
            s.cyl(m,(0,0,z),r*d,h)
        for j in range(18):
            b=TAU*j/18
            s.box("Ivory",polar(r*.78,b,3.85),(.18,.12,1.52),qz(b))
        s.cyl("Steel",(0,0,8.54),.065,2.2)
        s.ball("Hot",(0,0,9.68),.13)
        s.box("Pearl",(0,-r,1.41),(3.65,2.25,2.82))
        s.box("Navy",(0,-r-1.14,1.38),(2.61,.12,2.43))
        s.box("Lamp",(0,-r-1.24,2.51),(1.85,.08,.09))
        for k in (-1,1): s.box("Steel",(k*.53,-r-1.23,1.29),(.99,.08,2.09))
        tube=Part(BIO+"/Transit_"+tag,((x/abs(x))*15,2,2.5))
        tube.cyl("Glass",O,1.99,9.6,qy(pi/2))
        tube.box("Navy",(0,0,-1.47),(9.6,2.78,.32))
        for k in (-1,1):
            tube.box("Mint",(0,k*1.4,-1.17),(9.65,.094,.09))
            tube.box("Ivory",(0,k*1.98,0),(9.65,.13,.16))
        for j in range(-4,5):
            for k in range(16):
                a,b=TAU*k/16,TAU*(k+1)/16
                tube.rod("Ivory",(j,2*cos(a),2*sin(a)),(j,2*cos(b),2*sin(b)),.082)

def airlock():
    p=Part(BIO+"/South_Airlock")
    p.box("Basalt",(0,-15.6,.33),(19.8,7,.66))
    p.box("Pearl",(0,-15.6,.715),(20,7.2,.11))
    for i in range(-9,10):
        p.box("Steel",(i,-15.6,.776),(.024,7.2,.013))
        p.box("Foil",(i,-19.18,.48),(.87,.1,.32))
        if i%3==0: p.box("Lamp",(i,-19.26,.49),(.41,.08,.14))
    for y in (-16,-18.9): p.box("Amber",(0,y,.786),(19.88,.11,.02))
    for i in range(5):
        p.box("Pearl",(0,-19.49-i*.52,.34-.08*i),(5.41,.59,.82-.16*i))
        p.box("Lamp",(0,-19.795-i*.52,.7-.16*i),(5.18,.04,.06))
    for mat,y,r,length in (("Pearl",-12.1,2.78,5.7),("Navy",-14.8,2.55,1.3),
                           ("Foil",-15.48,2.25,.16),("Ivory",-15.6,2.12,.18),
                           ("Window",-15.72,1.82,.15),("Steel",-15.83,1.5,.11)):
        p.cyl(mat,(0,y,2.32),r,length,qx(pi/2))
    p.box("Navy",(0,-15.91,2.33),(.064,.03,2.97))
    for j in (-1,1):
        p.box("Ice",(j*.74,-15.91,2.61),(.73,.06,.17))
        p.box("Ivory",(j*2.58,-13.65,1.94),(1.05,3.52,2.29))
        p.box("Amber",(j*2.58,-15.49,1.97),(.69,.19,2.26))
        for i in range(4): p.box("Navy",(j*2.58,-15.61,1.57+i*.24),(.63,.06,.092))
        for k in range(2):
            y=-13.4-1.51*k
            p.rod("Steel",(j*2.78,y,3),(j*1.3,y,4.92),.17)
        for k in range(6): p.cyl("Steel",(j*(3.62+k*1.21),-12.32,1.31),.064,1.11)
        p.rod("Ivory",(j*3.62,-12.32,1.86),(j*9.67,-12.32,1.86),.073)
    p.box("Navy",(0,-15.14,4.69),(3.42,.97,.61))
    p.box("Lamp",(0,-15.67,4.72),(3.18,.14,.12))
    # Free-standing UAE mission standard
    p.cyl("Steel",(-8.45,-13.96,3.85),.065,6.27)
    p.cyl("Navy",(-8.45,-13.96,1.31),.26,1.11)
    p.ball("Foil",(-8.45,-13.96,7.01),.116)
    for color,u0,u1,v0,v1 in (("Red",0,.25,0,1),("Emerald",.25,1,0,1/3),
                               ("Ivory",.25,1,1/3,2/3),("Black",.25,1,2/3,1)):
        pts,idx=[],[]
        for j in range(17):
            u=u0+(u1-u0)*j/16
            for v in (v0,v1): pts.append((-8.45+3.24*u,-13.96+.19*sin(8*u),6.93-1.62*v-.18*u+.096*sin(9*u)))
            n=2*j
            if j: idx.extend((n-2,n-1,n,n,n-1,n+1))
        p.mesh(color,pts,idx,name="Flag")

def solar_and_plant():
    p=Part(GRID+"/Concentrator_Field")
    # Four rows of two-axis concentrator tables with mirrored edge reflectors.
    tilt=radians(24)
    for j in range(4):
        for i in range(5):
            x,y=(14.4 if j==0 else 17.17)+4.48*i,-24.6+3.77*j
            p.cyl("Navy",(x,y,.19),.68,.38)
            p.cyl("Steel",(x,y,.94),.184,1.52)
            p.cyl("Amber",(x,y,1.52),.27,.23)
            p.box("Ivory",(x,y,1.72),(4.21,3.01,.18),qx(tilt))
            def panel(u,v,z):
                return (x+u,y+v*cos(tilt)-z*sin(tilt),1.72+v*sin(tilt)+z*cos(tilt))
            for k in range(6):
                for l in range(4):
                    p.box("Cells" if (k+l)%3 else "Silicon",panel((k-2.5)*.68,(l-1.5)*.715,.112),
                          (.656,.689,.048),qx(tilt))
            for k in (-1,1):
                p.box("Foil",panel(k*2.071,0,.17),(.071,2.96,.14),qx(tilt))
                p.box("Steel",panel(0,k*1.48,.177),(4.15,.11,.18),qx(tilt))
            p.rod("Steel",panel(-2.08,0,.43),panel(2.08,0,.43),.049)
            for u in (-2,2): p.rod("Steel",panel(u,0,.42),panel(u,0,.1),.055)
    plant=Part(GRID+"/Oxygen_Water_Recovery",(34.1,3.2,0))
    plant.box("Navy",O,(8.33,13.6,.72))
    for i,(x,y) in enumerate(((-1.93,-4),(1.93,-4),(-1.93,0),(1.93,0),(-1.93,4),(1.93,4))):
        h=4.95+1.02*(i%2)
        plant.cyl("Ivory",(x,y,h/2+.43),1.54,h)
        plant.ball("Pearl",(x,y,h+.43),(1.54,1.54,.87))
        for z,mat,t in ((.72,"Steel",.56),(1.19,"Foil",.22),(h-.64,"Emerald",.83),
                        (h-.11,"Mint",.095),(h+.28,"Navy",.23)):
            plant.cyl(mat,(x,y,z),1.6,t)
        plant.cyl("Steel",(x,y,h+1.38),.4,.41)
        plant.rod("Foil",(x,y,h+1.53),(x,y,8.31),.107)
        plant.rod("Foil",(x,y,8.31),(0,y,8.31),.107)
        plant.box("Navy",(x,y-1.55,2.62),(.4,.16,2.07))
        plant.box("Ice",(x,y-1.66,2.5),(.13,.08,1.48))
    plant.rod("Steel",(0,-4,8.31),(0,4,8.31),.18)
    for j in range(2):
        plant.rod(("Ice","Foil")[j],(-3.64,-5.82,.65+j*.42),(-8.35,-5.82,.65+j*.42),.16)
    # Repeater and dark-sky navigation beacon.
    for x,y in ((-33,5),(30,12),(-16,16)):
        p.cyl("Navy",(x,y,1.86),.46,3.9)
        p.cyl("Ivory",(x,y,6.28),.15,8.6)
        for z in (4.5,6,8.7,10): p.cyl("Amber",(x,y,z),.22,.28)
        p.ball("Hot",(x,y,10.63),.19)
        p.ball("Ivory",(x,y,8.42),(1.86,1.86,.2),qx(1.06))
        p.rod("Steel",(x,y,8.42),(x,y-1.53,9.22),.067)
        p.ball("Foil",(x,y-1.53,9.22),.22)
    for x,y in ((-17,-23),(6,-18),(36,-23),(11,-35.8),(-16,-32),(42,-8),(-32,-10),(40,-3)):
        p.cyl("Navy",(x,y,.59),.124,1.29)
        p.cyl("Amber",(x,y,1.08),.143,.24)
        p.cyl("Lamp",(x,y,1.33),.115,.24)
        p.cyl("Steel",(x,y,.06),.42,.17)

# A polar gantry deposits one new course every 12 seconds. The eighth
# course completes the demonstration and the cycle resets at 96 seconds.
PRINT_CENTER=(-21,-14,0)
BASE_LAYERS=16
PITCH=.223
def shell_radius(n): return sqrt(6.27**2-(n*PITCH)**2)
def gantry():
    p=Part(BIO+"/Regolith_Printer",PRINT_CENTER)
    p.cyl("Basalt",O,7.13,.26)
    p.ring("Amber",(0,0,.16),6.79,.24,.12)
    for i in range(BASE_LAYERS):
        p.ring("Clay" if i%4 else "Copper",(0,0,.24+i*PITCH),
               shell_radius(i),.51,.21)
    for i in range(8):
        step=BASE_LAYERS+i
        lay=Part(p.path+"/Course_%02d"%step,O,["layer",i])
        lay.ring("Ochre",(0,0,.24+step*PITCH),shell_radius(step),.49,.209, n=72)
    p.cyl("Navy",(0,0,4.68),.82,9.36)
    p.cyl("Amber",(0,0,7.68),.96,2.25)
    p.cyl("Steel",(0,0,9.07),1.15,.56)
    arm=Part(p.path+"/Rotary_Gantry",(0,0,9.37),["arm"])
    arm.box("Amber",(1.1,0,.42),(13.78,1.14,.88))
    arm.box("Navy",(-4.6,0,.31),(2.35,2.05,1.78))
    arm.box("Foil",(-4.61,0,.32),(2.46,2.11,.46))
    arm.box("Ivory",(0,0,1.58),(1.42,1.24,2.93))
    arm.cyl("Hot",(0,0,3.24),.156,.39)
    for s in (-1,1):
        arm.rod("Navy",(0,s*.46,3.02),(7.86,s*.46,.73),.066)
        arm.rod("Navy",(0,s*.46,3.02),(-4.21,s*.46,1.16),.066)
        arm.box("Steel",(1,s*.62,.17),(13.72,.12,.2))
        for i in range(15):
            arm.rod("Navy",(-3.86+i*.76,s*.579,.13+.62*(i%2)),(-3.1+i*.76,s*.579,.75-.62*(i%2)),.058)
    head=Part(arm.path+"/Toolhead",O,["head"])
    head.box("Basalt",(0,0,.19),(1.51,1.52,1.47))
    head.box("Amber",(0,0,-.36),(1.31,1.74,.46))
    head.cyl("Steel",(0,0,-1.78),.34,2.86)
    nozzle=Part(head.path+"/Extruder",O,["tip"])
    nozzle.cyl("Navy",(0,0,1.33),.215,2.53)
    nozzle.cyl("Amber",(0,0,.82),.414,.76)
    nozzle.cyl("Foil",(0,0,.32),.24,.29)
    nozzle.cyl("Hot",(0,0,.13),.164,.18)
    nozzle.ball("Lamp",(0,0,0),.157)

def rover(i):
    p=Part(ROVERS+"/Rover_%02d"%(i+1),O,["rover",i])
    # Local +X forward. Independent rocker arms and six lugged wheels.
    p.box("Navy",(0,0,1.02),(3.86,1.94,.51))
    p.box("Foil",(-.18,0,1.43),(3.29,2.01,.62))
    p.box("Ivory",(0,0,1.79),(3.94,2.13,.34))
    p.box("Pearl",(1.78,0,1.54),(.73,2.04,.63),qy(.28))
    p.box("Navy",(2.08,0,1.49),(.24,2.02,.32),qy(.18))
    p.box("Amber",(-1.8,0,1.56),(.49,2.04,.43))
    p.box("Navy",(-.44,0,2.01),(2.45,1.92,.18))
    p.box("Steel",(2.074,0,.973),(.18,2.09,.12))
    for j in range(5):
        p.box("Rubber",(2.16,(j-2)*.163,1.25),(.12,.068,.13))
    axles={x:Part(p.path+"/Axle_%02d"%j,(x,0,.606),["wheel",i])
           for j,x in enumerate((-1.55,0,1.55))}
    for j in range(8):
        p.box("Cells",(-1.44+j*.287,0,2.12),(.26,1.77,.056))
    for s in (-1,1):
        p.box("Lamp",(2.226,s*.716,1.48),(.076,.44,.17))
        p.box("Hot",(-2.07,s*.718,1.56),(.07,.45,.12))
        p.box("Ivory",(-.31,s*1.053,1.45),(2.26,.094,.44))
        p.box("Amber",(.55,s*1.112,1.45),(.29,.035,.44))
        p.box("Navy",(1.254,s*1.03,1.454),(.54,.075,.34))
        p.box("Ice",(1.235,s*1.076,1.495),(.384,.029,.056))
        p.rod("Steel",(-1.67,s*.99,2.23),(.64,s*.99,2.23),.031)
        for x in (-1.67,.64):
            p.cyl("Steel",(x,s*.99,2.1),.031,.26)
        for j in range(4): p.box("Navy",(-1.28+j*.18,s*1.12,1.45),(.106,.05,.32),qy(.19))
        for x in (-1.55,0,1.55):
            p.rod("Steel",(x*.67,s*.88,1.21),(x,s*1.39,.61),.109)
            p.rod("Ivory",(x*.51+.31,s*1.12,1.33),(x,s*1.37,.62),.079)
            for m,r,w,d in (("Rubber",.589,.59,1.39),("Basalt",.5,.62,1.39),
                            ("Ivory",.349,.08,1.71),("Navy",.244,.086,1.76),
                            ("Foil",.161,.1,1.81)):
                axles[x].cyl(m,(0,s*d,0),r,w,qx(pi/2))
            for k in range(6):
                a=TAU*k/6
                axles[x].cyl("Steel",(.279*cos(a),s*1.77,.279*sin(a)),.033,.064,qx(pi/2))
            for k in range(14):
                a=TAU*k/14
                axles[x].box("Rubber",(.586*sin(a),s*1.39,.586*cos(a)),(.139,.63,.066),qy(a))
    p.cyl("Basalt",(1.06,0,2.53),.13,1.23)
    p.cyl("Ivory",(1.06,0,2.73),.183,.75)
    p.box("Ivory",(1.09,0,3.24),(.55,1.07,.52))
    p.box("Navy",(1.397,0,3.23),(.098,.97,.42))
    for s in (-1,1):
        p.cyl("Steel",(1.49,s*.29,3.25),.166,.12,qy(pi/2))
        p.cyl("Ice",(1.57,s*.29,3.25),.096,.06,qy(pi/2))
    p.cyl("Rubber",(1.11,0,3.61),.28,.21)
    p.cyl("Ice",(1.11,0,3.65),.289,.085)
    p.cyl("Steel",(-1.6,.67,2.86),.028,1.81)
    p.ball("Hot",(-1.6,.67,3.81),.078)
    p.ball("Pearl",(-1.37,-.49,2.48),(.53,.53,.118),qx(-.48))
    p.rod("Steel",(-1.37,-.49,2.1),(-1.37,-.27,2.88),.04)
    p.ball("Foil",(-1.37,-.27,2.88),.076)

# ARES service android. X faces forward, +Y is the technician's left.
# The cranial surface is derived from Blender Studio's CC0 Human Base Meshes
# v1.4.1 (Head - Animation, Realistic), cropped and reshaped for the mask.
# https://www.blender.org/download/demo-files/#assets
# Only compact head vertex, triangle and circuit coordinates are embedded.
import base64
import zlib
from functools import lru_cache

_HEAD_DATA = (
    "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"
    "RzEKO61rQiikLilntK7JzbQdasKRo/S/ywoV46hqHh3pqcp/VWxEIDBXCdamU7VMxGm1ZMj6YNabOuY3c+8HA5ar2oW6vR55ad5N"
    "ucYCP92TmJ/1cMkuSOdUGp589q1fo4fK+mswRZOo4HVDcITiC4KbISEosX9rS+3vokjBKNcv5CHv8LJ519bEAbv7Rw3HaFRNUt6m"
    "yxecI+Vmxc/SJIwj+vsUustPKdIY+3ZTTmlyaKZfRcp7alY8+amGuER7upIIXozmR1QpCC7ixk4pvkn/o0oyF4ZE00vsXHdC2i0y"
    "tOrLB2pMdLd9mGvl9qqo93BzbhaGOhvUNKPuC+SqSU3KY4Z4ihRub78AMJzGPy/VvFUQriWPdsGwk2zbBO9KIlh9zuK56XZN+DAw"
    "aDbmLI4KXkxuJC8snzdDvnZHrd7BYD23g4hy/QstzERnP23r/u0lryDsPr5kRd5CNDNAjGrZ1GfZ4c4KV8Nvdrgf7L3ebVIIF70Y"
    "5aPlaDhXsdicLJPj9XSUc5O0qW7ZuILGjUCnMw0bUfiocyzQCz/YXj6saeGOZOpt2j7UVmAXpQRCq/PlED7HUfsfGiuYogo++3VU"
    "yVv9Up3eaCKNVfu7iGbBzICE2Z2/YDNf4vMDKZNhqsHMgNSSPA47asVetZRE0UDFFWINlpTvGUTCFar7NaUaFs18K5TLa2qfLOlm"
    "RGZjOTZnkhKsADh7ygBMCBwhuv5rLQcfofO2Ysf1lIRfgHQrEJpsJUE2qqqpvGRH2yFxrEP6V2TgsiBqtF+k6pRhTn+TC4C/2hKg"
    "zZF4B2Znhd4CFVLsUo3N3dkivVPg/fmbMRW/aLoIg65mucx+VkIoBQxFJCXJeU9KUeX1S2q/PVFfvX0Z+cfPhq7I5WiOVgQDkXNS"
    "um0pfet1A7vl/hEon3885laXln1xqf5QU/l2RVdOxiWag/Y8duQDwpXhA21fI3FBGgf8hwPYPWKEDTgYkSFnWm+IWCLnnBQKghP0"
    "ZfK8fcVHZzJiCh4bpl6/TY0tQ1+JcNWuDu1ILJK5kmrQYELtxY8aAZVJ0yE13VB6s3KVRKURoTiFBdjuiDZTn3cqawKBWOZiAE8N"
    "xVkNn5M4Pn+fU6Agu48kPx4NWtjnqtPXCwxNLYpgSWYgqeTbmy2afqbUnHxbb22gcOgn6dx/mjoRrbotp30JxH+e5E77WKJUnbfR"
    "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"
    "I4xqb5yYdStG6539LfJo6uAZ16dUpsH7wU4OOL8Hp4Q0ODgkR6JCb6ceNKRvL1r3kB4/20mnFi7QPq+v0XZASn959P1u0f5Rw0Cb"
    "xKu0en3zI1xSU7hkfav6NUVN17jsyty8Kb5Sss7VXpGUmfpTBwXAbMXlIJqC+iSSwy4wTjpAmPyvXFnDUctyaDupINE0bWS+Wsiv"
    "Pe0UZeLYYItLsTJNoBoApPHar6aYWtuWYrWKMqhHXWLBDXWlEYtW+FamwN2Ir2xKPvIl3Bl6CX4FkTJGVeVvXm1l9I66U5WHoi56"
    "kr28Na9eCQMqntcxc4MQdTmCNnL4F5xFr094TU15YyjiuLn1OWgq6kZDkduaVDKVWYyv1l+63ECGMKQUZFWSe+dlOjUKIA9EaSRV"
    "uCy31HgFidQw0qNut1J5VyIINQorOliIHNutyljPGQ7PZgnRRF1yZc06xTgMPT3v3vQSZmR2V5/cZzdpItk/S/qvFwLVxxT7FeZe"
    "l7rwjCBYoisq7MMq3JdvCuGlf4oe5e3+lqpPF4YtKIJl39+ZTx1w+fkLR2ylyhbsHc+nU0EWxlIPqLgpgoXE16Nx2eMV2S8pQcQ0"
    "BtwRJdfYHU38I2X0tP/eqpzEa4N10XJuCOBezNz0g112viBV/XzUliR+qihQyRrrUJNTyONbuX0f0s6tfmzWl5wwNfGizi9W3n7h"
    "l/gCkPyrg1wLrFgawY83MdEP1MGMxtaqF6PqJ2mXS83bak/tORl3K30nP94qMyoDj7xO45CrOl5P0MALfgWMgQlOobGuIUdAOz3w"
    "rPLNP5DnQFyp5RwihmTaZ5gNblX+AFnbDq8vJbZZ6dChUgU2CZQjjtXzxv+jku9VWh+KWhedb14uvZuCEIVYy3KJFx9gc8AoGuHr"
    "2h1LNhHE8TYUVWBz8A8qFUs1I6MPO4w4ZkeccliVQmHEPacyXFI84AAKwrxuCsM6DLNFh6Ug56E5qRCl+eP9RiJ/Mhxz3M7GozgI"
    "gSy1j4m3i1R1x+N2PgbKK1X1gs2+bDPZ4l2BLvl/FcKVjpb4NLLHnAw1m2bS3KEjQA1i/c7swelSmotDt1WnNQ1yKOM2CKj9RoE9"
    "khpb0zW63T3VY9ZtyULnZBrXsVyvBgkFtcvEgikqTW0CFYY37H7vcQCcg40X2gl2FSX2ujMoz2cYLxQuMvBGwVLZdWmfceF0Yk9L"
    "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"
    "dyHdpvWD60pf3VZvuU7pIIclSxtdzXl7Zkfn7l+slwLNPdwXRv9Gobm26TG/sWizQkqYl/aC0W/Ks4TklJTmEWapiPnDezsSS+9Y"
    "bjPjCeuX15yJ7+zvb8ei5XnOsTGplGtSWT9GFufNgksWEMqHbL+9X9pmKSPBs+BQr3F22cAfg+++zkfGE2uOb60so6p/o8p1cz9F"
    "Vlte0DSvDb5+xsRzU56Fy/0tJ9nwXj9kIcktcyMbkjzveoEvxvn+9RPzDDua5Au6Vu3ih+7/m9Jynr+Lv7JHtiUD6rlc/+Dzx3Wu"
    "3ZTHpe5bSF02D3kGpX2Wv5dHjOW5tHa7KU3bFL4867sOdsRzn/f4dqzbPG9sP+G8eeMeGt/rcp1E14/zqOUMG/GNO7Sh/w3nML5v"
    "z/eeqvP2fUNvANyW3pKyfKMDzr2fb97wXh+3s/HE7vm9pf3SC9rljE8PGe9FvBfP9HF7qj/Iurns2NjjflSv48m21me3R9sLfnCH"
    "WfSMpjev20CJacw13J9Waf2tfbhDL+g5rx0YreEfd8jPpXHTb/f7/NhZfvEvr1vb2yLc//0VONw9uGkbfA9SLkdaP06jPQ6s6/b/"
    "/X6x+YLIKcYdWlpx3lgZrC1YDqY074V07LaBdZSLO1zRiPY1XHrvaSw7z+fmZdyhZ6dti1h9fuj36mz73Vdbs93ETsDGHZ4dDvOm"
    "PDsfPldgj8S4CLvP22FzfHpsWh48oXUka1z0gW1LHDxwmw+4nuW9oWVSO8ZE7/3Rh+1G5qVSLzLZ+LvtePV8RmEvuhh3eiNZkjG/"
    "iv42rqyxy2fsjrOH+09pNzz6XrmS7HYvtXvA/syyB+/XdOvF/YPPm8uacJzIn09b3r9a9I9+YNyhdQjntcl+W/b3Ar65n/uPtQGX"
    "1vv/pDy2pM+RyTaR4+BECVly61eHCC/yd3T4fHntdr3t6G8tt3zLdcYdetHO7sZOeej99Z9abs+xHceLpsFjtXyuVp+U1vC9XGG+"
    "UT+N3aPYiB0HrIv4u/ymDOKlwenWaNca6z0e1ip3/TRML4T8pjQSe25aoF9XAo9iy5vGFSJObm/h9AWY3MdqScF2G7tTeaeGv7bt"
    "ve4vXjCN5tAuYk0gS41ZevsW4IxYZtn5YvPHRahfJC421uXsfBlHsH5tAt4J6Vhryd6eYNzhcTT73Ny8nzIWg/5Z1Yw7PAv97015"
    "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"
    "d3Tkv2nNTTM6ehzn73T+Qj/VG0nVl8avR6rIXOsj5b/5HkqCooL6n7falYLqemL/1PNvht7Mbhx/2uS4yed/ZpTGfqUnZ6ltshVI"
    "o+9xqQ97g3LL/1f8RHaExx9oRcMWtOWGl08e3AamveN1MLSvm7VopWOfGIU4ybZy8lEPFqYerKbUtaRYYjkVQqPN8ZrzkoVL1gdd"
    "z9SiB/fQrlWGOaPMSqffb2OHoWlfb1/veCfhp6waJUuOfkVUjLjWR/dX3NN/BVc8kU4GUm0pUYypymWY4lqfTrqXgIyBBq3TqMh/"
    "50c+1BX3ZMrB0qNc5UmXRUv/5Zr808kEvtRH151b/i8fu6KIFCG0KbfO6RLGCVgKhta17CRy+yqdFjZt7EMYlk/ush5Bi3uM+Oj+"
    "ivv6r33bTk4KlCxyIGtnxxZYpyZ83aghpxsyBLEGFIuQjANa8vuncwU7O8FNTD86r0I7eOuaJBVzk0BZtRTezL9OTNifDsQilPaU"
    "U/sFC5ESv7nk0x6netzFTy6q2ab/MpLJzN4DU/TujGt9FumkLHPoBAqz8A2mc5W7zMwK6NKoUncern4d+EdzyBCHJa7woftohn2y"
    "WykNmw1rE+I/7a2rrXXBhor8xrWif4rTDTYNduWzZXFi+j9dhaJVrTfdcgMRAbZ9rY9qVlVa8r/2nJYpWP9PWvY5HIHJT7HiWp/t"
    "dCrTelx+lVHhNmDF6Ymx1Kc6HQG3+mjzOqWbca3PcgvqHi05ZBrs6qYyHSp+9wXR/Oa9suNTI5U8S7rHLrLns+K6hxa9uaf/Er2o"
    "4O3KHY9s/q8xFUxbnGoL4Mc9WOmGnE3gjQ6j/fR9rY+uJ/f8f1Ee8X6diMjnlQX2pfIGETHVFbV93Vn5em/JOa/4Ym2dcx50et1a"
    "/GOraD2P8ONlHiDfAteTitPJV7rHfzWwsiHYrTCKRTOqUd/3vWcVu0DrFI3+trhuvs+WzT2u9RmkG4W9m7Wd85F/ZF1+jVVzFK75"
    "VNKp4bVXshqdulebsoG16MG1P5FOVUHnqHRM7YMNpiGu/THkganRRtR5i/+FttDu8WAa/Kcjct3cMUnXKvVEfWkQ038a7TXwUMvD"
    "o20Hh6/5TNKNpt/L33l+r0CrM9jBut+Va3307jcdm+pzLa7r6xbtVH2PepVpPvuWObJ2rQfzvstx7T5HOm0yqnqUoV99WwIp1w9j"
    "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"
    "S7qn54Myjx7c7zzTX/7//wUwLoHC"
)

@lru_cache(maxsize=1)
def head_data():
    return json.loads(zlib.decompress(base64.b64decode(_HEAD_DATA)))

def link(parent,name,pivot):
    return Part(parent.path+"/"+name,pivot,["joint",parent.motion[1],name])

def skin(p,mat,name,sections,segments=24,span=None,exponent=1.):
    """Form a contoured shell from (height, depth, breadth, X, Y) stations."""
    def power(a): return math.copysign(abs(a)**exponent,a)
    start,end=span if span else (0,TAU)
    stride=segments+int(bool(span))
    pts=[];ids=[]
    for j,row in enumerate(sections):
        z,rx,ry,x,y=(list(row)+[0.,0.])[:5]
        for k in range(stride):
            angle=start+(end-start)*k/segments
            pts.append((x+rx*power(cos(angle)),y+ry*power(sin(angle)),z))
        if j:
            for k in range(segments):
                u=(j-1)*stride+k
                v=(j-1)*stride+(k+1)%stride
                ids.extend((u,v,v+stride,u,v+stride,u+stride))
    if not span:
        for k in range(1,segments-1):
            m=len(pts)-stride
            ids.extend((0,k+1,k,m,m+k,m+k+1))
    p.mesh(mat,pts,ids,name=name)

def conduit(p,mat,path,r):
    for a,b in zip(path,path[1:]):p.rod(mat,a,b,r)

def actuator(p,a,b,r):
    delta=sub(b,a)
    p.rod("Steel",a,b,r*.68)
    for m,x,y,s in (("Navy",.04,.54,1.),("Foil",.49,.55,1.12),("Basalt",.86,.97,1.16)):
        p.rod(m,plus(a,mul(delta,x)),plus(a,mul(delta,y)),r*s)
    for x in (a,b):p.ball("Basalt",x,r*1.4)

def hub(p,center,s,r,depth):
    """Bearing cartridge with an annular cover, encoder and captive bolts."""
    x,y,z=center
    for key,size,h,d in (("Basalt",1,0,depth),("Steel",.93,.54,.17),
                         ("Navy",.81,.652,.095),("Foil",.62,.717,.055),
                         ("Rubber",.49,.75,.05),("Steel",.32,.8,.07),
                         ("Ice",.14,.85,.03)):
        p.cyl(key,(x,y+s*h*depth,z),r*size,d if not h else d*depth,qx(pi/2))
    for j in range(6):
        a=TAU*j/6
        p.cyl("Pearl",(x+.72*r*cos(a),y+s*.72*depth,z+.72*r*sin(a)),r*.055,r*.095,qx(pi/2))

def mask(head):
    data=head_data()
    # Eye positions in the original bust define a repeatable local origin.
    def face(v):
        x,y,z=mul(v,.00130)
        return (.092+x,y,.106+z)
    for name,material in (("mask","Visage"),("cap","Pearl"),("seal","Navy")):
        pts,idx=data[name]
        tints=[mul(linear("Visage"),tone) for tone in data["occlusion"]] if name=="mask" else None
        head.mesh(material,list(map(face,pts)),idx,colors=tints,name="Cranial_"+name)
        if name=="cap":
            cover=[plus(face(pt),mul(unit(plus(pt,(71.,0.,-7.))),.0034)) for pt in pts]
            head.mesh("Lens",cover,idx,name="Translucent_Crown")
    for a,b in data["edge"]:head.rod("Foil",face(a),face(b),.00141)
    for mat,r,points in data["traces"]:
        conduit(head,mat,[face(v) for v in points],.0013*r)
    for pt in data["nodes"]:
        x,y,z=face(pt)
        head.ball("Navy",(x,y,z),(.0073,.0073,.0032))
        head.ball("Ice",(x,y,z+.002),(.0048,.0048,.0037))
    head.ball("Rubber",(.106,0,.016),(.011,.031,.008))
    for s in (-1,1):
        side="L" if s==1 else "R"
        # Recessed transceiver at the ear, moving optics behind the ocular rim.
        hub(head,(-.016,s*.105,.081),s,.022,.019)
        optic=link(head,side+"_Gaze",(.092,s*.041976,.106))
        optic.ball("Ivory",O,.01546)
        optic.ball("Navy",(.0142,0,0),(.00215,.0088,.0088))
        optic.ball("Iris",(.01535,0,0),(.00175,.00745,.00745))
        optic.ball("Black",(.01648,0,0),(.00125,.0044,.0044))
        for k in range(16):
            a=k*TAU/16
            optic.rod("Ice" if k%4==0 else "Steel",
                      (.0168,.005*cos(a),.005*sin(a)),(.0166,.0066*cos(a),.0066*sin(a)),.00027)
        optic.ball("Ivory",(.01735,-.0027,.003),.00133)
        # The eyelid sweeps over the cornea on its own axis.
        lid=link(head,side+"_Shutter",optic.pos)
        pts=[];idx=[]
        for i in range(9):
            for j in range(17):
                phi=(j/16-.5)*2.34
                alpha=.51+.895*i/8-.20*sin(phi)**2
                pts.append((.0187*cos(alpha)*cos(phi),.0166*sin(phi),.0187*sin(alpha)*cos(phi)))
                k=i*17+j
                if i*j: idx.extend((k-18,k-17,k,k-18,k,k-1))
        lid.mesh("Ceramic",pts,idx,name="Lid")

def chest(p):
    skin(p,"Navy","Spine",[(0,.106,.137),(.045,.119,.158),(.16,.123,.157),(.26,.106,.127),(.48,.103,.138),(.55,.068,.106)])
    # Segmented abdomen and floating titanium sternum.
    for j in range(3):
        z=.022+.069*j
        skin(p,"Basalt","Abdominal_Plates",[(z,.111,.141),(z+.011,.13,.154),
             (z+.05,.13,.153),(z+.063,.118,.149)],24,(-1.72,1.72))
    profile=[(.163,.09,.044,.043),(.178,.11,.094,.035),(.212,.133,.121,.023),
             (.326,.149,.146,.017),(.452,.152,.181,.005),(.494,.147,.171),
             (.515,.124,.15),(.519,.105,.141)]
    skin(p,"Ivory","Thoracic_Shield",profile,36,(-1.38,1.38),.83)
    skin(p,"Navy","Rear_Clamshell",[(.162,.095,.106),(.219,.14,.139),(.45,.151,.172),(.511,.132,.151),(.52,.123,.137)],28,(1.49,4.79))
    skin(p,"Foil","Collar_Trim",[(.491,.152,.174),(.50,.147,.173)],36,(-1.46,1.46),.83)
    # Perforated speaker and optical core.
    for mat,r,x,d in (("Navy",.093,.152,.035),("Steel",.086,.172,.015),
                      ("Foil",.078,.183,.011),("Rubber",.072,.189,.009),
                      ("Emerald",.063,.194,.005),("Mint",.053,.198,.003),
                      ("Black",.048,.20,.004),("Window",.025,.202,.008)):
        p.cyl(mat,(x,0,.387),r,d,qy(pi/2))
    for j in range(20):
        a=TAU*j/20
        p.rod("Basalt",(.204,.027*cos(a),.387+.027*sin(a)),(.204,.047*cos(a),.387+.047*sin(a)),.00155)
    p.ball("Ice",(.207,0,.388),(.006,.012,.012))
    for s in (-1,1):
        p.cyl("Basalt",(.156,s*.048,.252),.006,.011,qy(pi/2))
        p.rod("Navy",(.151,s*.061,.268),(.154,s*.034,.226),.003)
        for j in range(6):
            p.rod("Navy",(-.151,s*.021,.279+j*.023),(-.139,s*.091,.279+j*.023),.0059)
        # Floating clavicle linkage, side pistons, flexible service harness.
        for x in (-.067,.051):
            a=(x,s*.105,.501);b=(x,s*.22,.479)
            p.rod("Steel",a,b,.024)
            p.rod("Navy",(x,s*.119,.533),(x,s*.215,.509),.012)
            p.cyl("Foil",(x,s*.18,.494),.026,.014,qx(pi/2))
            actuator(p,(x,s*.136,.121),(x,s*.211,.448),.015)
        p.rod("Steel",(.059,s*.122,.217),(.072,s*.191,.497),.012)
        for k,mat in enumerate(("Emerald","Foil","Ice")):
            path=[(-.015+.011*k+.025*sin(pi*t/15),s*(.14+.027*k/3+.058*sin(t*pi/24)),.087+.025*t) for t in range(16)]
            conduit(p,mat,path,.0031 if k!=2 else .0019)
        # Exposed cervical struts and the rear harness.
        for x in (-.045,.045):
            actuator(p,(x*1.46,s*.064,.501),(x,s*.05,.694),.012)
        conduit(p,"Navy",[(-.067,s*.066,.5),(-.075,s*.055,.633),(-.056,s*.049,.71)],.012)
    for j in range(7):
        p.cyl("Basalt" if j%2==0 else "Rubber",(0,0,.551+.023*j),.056+.006*cos(j*pi),.024)
    p.cyl("Foil",(0,0,.534),.089,.009)
    p.cyl("Navy",(0,0,.519),.115,.025)
    p.cyl("Ice",(0,0,.548),.074,.005)
    p.ball("Navy",(0,0,.70),(.077,.079,.069))

def hand(w,s,side):
    # Palm plane is XZ at rest. A radial thumb opposes the four fingers.
    w.cyl("Steel",O,.038,.049)
    w.cyl("Foil",(0,0,-.013),.039,.011)
    skin(w,"Ceramic","Palm",[(-.137,.047,.021,.002),(-.126,.061,.026,.001),
         (-.086,.067,.035,.006),(-.057,.054,.037,.01),(-.024,.041,.03)],24,exponent=.78)
    w.ball("Ceramic",(.039,-s*.014,-.081),(.032,.024,.047),qy(-.39))
    w.ball("Pearl",(-.003,s*.027,-.081),(.044,.009,.041))
    for k in range(3):
        w.rod("Steel",(-.021+k*.018,s*.036,-.103),(-.012+k*.011,s*.037,-.065),.00155)
    for f,(name,x,base,length,width) in enumerate((
            ("Index",.0445,-.122,.110,.015),("Middle",.0144,-.127,.118,.0154),
            ("Ring",-.0161,-.125,.109,.0148),("Little",-.044,-.116,.088,.0131),
            ("Thumb",.057,-.062,.105,.0188))):
        parent=w
        pivot=(x,-s*.011 if f==4 else 0,base)
        for j,frac in enumerate((.428,.315,.257) if f!=4 else (.369,.351,.28)):
            finger=link(parent,side+"_"+name+str(j+1),pivot)
            d=frac*length
            r=width*(1-j*.083)
            finger.ball("Navy",O,(r*.87,r*.85,r*.87))
            finger.cyl("Foil" if j==0 else "Steel",O,r*.54,r*1.97,qy(pi/2))
            skin(finger,"Ceramic","Phalanx",[(-d+.001,r*.72,r*.73),(-d+.006,r*.87,r*.89),
                 (-d*.43,r*.93,r*.92),(-.004,r*.96,r*.95),(0,r*.8,r*.8)],12,exponent=.88)
            if j==2:
                finger.ball("Ceramic",(0,0,-d+.002),(r*.77,r*.78,r*.74))
                finger.ball("Pearl",(0,s*r*.816,-d*.625),(r*.585,r*.135,r*.72))
            parent=finger
            pivot=(0,0,-d)

def upper_limb(torso,s,side):
    a=link(torso,side+"_Shoulder",(0,s*.269,.466))
    a.ball("Navy",O,(.090,.087,.091))
    hub(a,(0,s*.057,0),s,.077,.088)
    # Clamshells leave a cutout around the actuator and motor assembly.
    shoulder=[(-.288,.057,.056),(-.268,.068,.064),(-.193,.074,.069),
              (-.108,.091,.083),(-.052,.103,.096),(.004,.101,.091),(.063,.077,.066),(.082,.046,.031)]
    shape=(.14,pi-.29) if s==1 else (pi+.29,TAU-.14)
    skin(a,"Ivory","Deltoid",shoulder,24,shape)
    skin(a,"Foil","Deltoid_Trim",[(-.105,.092,.084),(-.095,.095,.086)],24,shape)
    skin(a,"Navy","Scapular_Core",[(-.331,.048,.049),(-.239,.054,.053),(-.140,.046,.046),(-.055,.052,.054)])
    for k in (-1,1):
        actuator(a,(k*.047,0,-.296),(k*.061,0,-.05),.015)
        a.rod("Steel",(k*.051,s*.047,-.285),(k*.082,s*.068,-.071),.0066)
        for z,xx,yy in ((-.285,.051,.047),(-.071,.082,.068)):
            a.ball("Basalt",(k*xx,s*yy,z),.012)
            a.rod("Foil",(k*xx,s*yy,z),(k*.031,0,z),.0072)
    # Inboard return line and guide rails are revealed when the arm lifts.
    for k in (-1,1):
        actuator(a,(k*.025,-s*.044,-.287),(k*.035,-s*.044,-.073),.009)
    conduit(a,"Emerald",[(0,-s*y,z) for y,z in ((.041,-.294),(.056,-.251),
            (.057,-.201),(.052,-.138),(.048,-.071))],.0048)
    a.ball("Window",(0,s*.066,-.195),(.05,.014,.067))
    a.ball("Lens",(0,s*.070,-.195),(.052,.014,.07))
    for n in range(4):
        t=-.224+.019*n
        a.rod("Mint" if n==2 else "Steel",(-.02,s*.081,t),(.02,s*.081,t),.00175)
    b=link(a,side+"_Elbow",(0,0,-.35))
    hub(b,O,s,.067,.12)
    # Flush inspection cap on the inboard face of the elbow bearing.
    for mat,dist,r,thick in (("Steel",.062,.059,.007),("Navy",.067,.05,.006),
                             ("Foil",.071,.035,.004),("Basalt",.074,.030,.005),
                             ("Steel",.078,.019,.004),("Ice",.081,.009,.003)):
        b.cyl(mat,(0,-s*dist,0),r,thick,qx(pi/2))
    for k in range(6):
        b.cyl("Pearl",(.042*cos(k*pi/3),-s*.071,.042*sin(k*pi/3)),.0035,.005,qx(pi/2))
    b.cyl("Navy",(0,0,-.162),.044,.252)
    for k in (-1,1):
        actuator(b,(.037*k,-s*.008,-.056),(.027*k,-s*.011,-.277),.012)
    shell=[(-.319,.044,.042),(-.299,.051,.049),(-.263,.054,.051),
           (-.153,.077,.073),(-.093,.078,.077),(-.061,.068,.069),(-.051,.064,.061)]
    skin(b,"Ivory","Forearm",shell,28,(.14,TAU-.16))
    skin(b,"Navy","Wrist_Cuff",[(-.329,.043,.043),(-.317,.047,.046),(-.285,.055,.053)],28)
    skin(b,"Foil","Cuff_Trim",[(-.293,.054,.053),(-.283,.056,.054)],28)
    b.cyl("Ice",(0,0,-.324),.045,.004)
    # Raised transparent circuit window with nested traces.
    for face in (s,-s):
        b.ball("Window",(0,face*.067,-.153),(.051,.017,.089),qx(-face*.128))
        for j in range(4):
            r=.016+.008*j
            path=[]
            for k in range(23):
                theta=TAU*k/25+.61*j
                z=r*1.57*sin(theta)
                x=r*cos(theta)
                y=.067+.017*sqrt(1-(x/.051)**2-(z/.089)**2)+.128*z+.0009
                path.append((x,face*y,-.153+z))
            conduit(b,"Ice" if j==1 else "Foil" if j==2 else "Pearl",path,.00129)
        b.ball("Lens",(0,face*.071,-.152),(.053,.02,.09),qx(-face*.128))
    b.ball("Navy",(0,0,-.335),.038)
    hand(link(b,side+"_Wrist",(0,0,-.343)),s,side)

def lower_limb(hip,s,side):
    thigh=link(hip,side+"_Hip",(0,s*.119,0))
    hub(thigh,O,s,.086,.137)
    thigh.cyl("Basalt",(0,0,-.24),.069,.435)
    shell=[(-.435,.064,.07),(-.409,.078,.083),(-.318,.089,.091),
           (-.153,.112,.097),(-.09,.113,.101),(-.06,.104,.096)]
    skin(thigh,"Ivory","Femoral_Shell",shell,30,(-2.21,2.21),.86)
    skin(thigh,"Navy","Outer_Inlay",[(-.391,.084,.09),(-.29,.098,.095),(-.14,.115,.102),(-.092,.114,.106)],9,
         (1.31,1.82) if s>0 else (-1.82,-1.31))
    for sign in (-1,1):
        actuator(thigh,(-.056,sign*.054,-.09),(-.05,sign*.039,-.43),.015)
    thigh.rod("Foil",(.023,s*.1,-.138),(.019,s*.091,-.354),.004)
    shin=link(thigh,side+"_Knee",(0,0,-.505))
    hub(shin,O,s,.076,.134)
    shin.ball("Pearl",(.063,0,-.013),(.038,.059,.071))
    shin.cyl("Navy",(0,0,-.217),.049,.376)
    shell=[(-.42,.052,.05,-.004),(-.397,.069,.062),(-.295,.078,.073),
           (-.172,.095,.083,-.012),(-.111,.089,.08),(-.078,.073,.07)]
    skin(shin,"Ivory","Shin_Guard",shell,28,(-1.85,1.85),.82)
    for l in (-1,1):actuator(shin,(-.047,l*.049,-.083),(-.044,l*.029,-.441),.014)
    shin.rod("Emerald",(.087,0,-.132),(.072,0,-.333),.008)
    shin.cyl("Foil",(0,0,-.410),.062,.013)
    foot=link(shin,side+"_Ankle",(0,0,-.49))
    hub(foot,(0,0,.009),s,.049,.107)
    skin(foot,"Rubber","Tread",[(-.109,.168,.073,.066),(-.095,.177,.081,.067),
          (-.062,.175,.082,.065)],24,exponent=.57)
    skin(foot,"Ivory","Boot",[(-.064,.17,.079,.063),(-.046,.168,.078,.062),
          (-.018,.147,.076,.046),(.013,.089,.067)],24,exponent=.65)
    for k in range(3):foot.rod("Basalt",(.09+.032*k,-.051,.009-k*.009),(.09+.032*k,.051,.009-k*.009),.006)
    foot.box("Amber",(-.11,0,-.054),(.009,.073,.017))

def bot(i):
    root=Part(BOTS+"/Technician_%02d"%(i+1),O,["bot",i])
    hip=link(root,"Pelvis",(0,0,1.077))
    skin(hip,"Navy","Pelvic_Frame",[(-.103,.053,.078),(-.065,.094,.145),
         (.004,.121,.176),(.071,.139,.175),(.115,.116,.147)],28)
    shield=[(-.081,.066,.028,.023),(-.063,.064,.053,.046),(-.013,.061,.101,.072),
            (.046,.068,.137,.084),(.064,.069,.139,.086),(.077,.065,.132,.082)]
    skin(hip,"Ivory","Pelvic_Plate",shield,24,(-1.48,1.48),.82)
    skin(hip,"Foil","Plate_Trim",[(.055,.071,.14,.086),(.062,.071,.141,.086)],24,(-1.48,1.48),.82)
    for s in (-1,1):
        hip.cyl("Basalt",(.135,s*.094,.03),.006,.011,qy(pi/2))
    hip.cyl("Steel",(0,0,.116),.12,.032)
    hip.cyl("Foil",(0,0,.128),.126,.015)
    torso=link(hip,"Thorax",(0,0,.134))
    chest(torso)
    head=link(torso,"Head",(0,0,.697))
    mask(head)
    for s,side in ((1,"L"),(-1,"R")):
        upper_limb(torso,s,side)
        lower_limb(hip,s,side)

# A 16-second pass is repeated in alternating directions. Rotations use
# the USD XYZ convention (local X, then Y, then Z), in degrees.
PASS=16
WALK=12
OFFSET=3.
STAGGER=.6  # Give the two technicians distinct footfalls and gaze timing.

def bound(x): return max(0.,min(1.,x))
def ease(a,b,t):
    f=bound((t-a)/(b-a))
    return f*f*(3.-2.*f)

def progress(t):
    # A trapezoidal velocity profile with a half-second acceleration ramp.
    return (t*t if t<.5 else t-.25 if t<WALK-.5 else
            WALK-.5-max(0,WALK-t)**2)/(WALK-.5)

def technician_root(t,i):
    t=(t+OFFSET+i*(PASS+STAGGER))%(2*PASS)
    u=t%PASS
    way=1 if t<PASS else -1
    x=way*7.35*(2*progress(u)-1)
    turn=ease(11.84,12.92,u)+ease(14.99,16,u)
    return (x,-16.69-i*1.49,.797),-90+way*90*(1-turn)

def blendvec(a,b,f):
    return tuple(v+(w-v)*f for v,w in zip(a,b))

def performance(u,travel=1.):
    # A common pose library drives both renderers. One foot is in stance
    # for half the cycle. Solve the thigh and shin from the ankle target.
    u=u%PASS
    q=progress(u)*12
    stride=TAU*q
    wave=sin(stride)
    moving=ease(0,.55,u)*(1-ease(11.45,12,u))
    look=ease(11.83,13.14,u)*(1-ease(14.61,15.95,u))
    point=ease(12.38,13.64,u)*(1-ease(14.34,15.59,u))
    scan=sin((u-13.8)*3.6)*point
    breaths=sin(TAU*u/4.)
    turn=ease(11.84,12.92,u)+ease(14.99,16,u)
    pivot=sin(turn*2*pi)
    lift=moving*(.5-.5*cos(stride*2))
    height=1.087-(.014+.025*travel)*lift
    out={"Shift":(0,.025*moving*cos(stride),height),
         "Pelvis":(0,0,2.4*wave*moving),
         "Thorax":(-1.81*moving*cos(stride),3.15*moving+.82*breaths,-7.6*wave*moving-5*point),
         "Head":(1.54*sin(u*pi/2)+3*look,-1.8*moving+2.05*sin(u*pi/4)+1.6*look+3*scan,
                 9.8*sin(u*pi/4)+3.6*moving*wave+49*look+2.8*scan)}
    blink=sum(ease(t,t+.084,u)*(1-ease(t+.103,t+.205,u))
              for t in (1.24,4.95,8.4,11.78,14.78))
    for s,side in ((1,"L"),(-1,"R")):
        def put(name,v):out[side+"_"+name]=v
        put("Gaze",(0,1.54*breaths+5*look+2.7*scan,3.6*sin(u*TAU/2)+6.1*look-s*(1.7+2.9*look)))
        put("Shutter",(0,61*blink,0))
        cycle=(q+(.25 if s==1 else .75))%1.
        swing=bound((cycle-.5)*2)
        x=1.225*(.25-cycle if cycle<.5 else -.25+.5*ease(0,1,swing))
        x*=moving*travel
        stride_lift=sin(pi*swing)**2*moving
        z=.109+(.047+.069*travel)*stride_lift+.086*max(0,s*pivot)**2
        if turn>0: x+=.058*s*sin(pi*turn)
        down=height-z
        r=hypot(x,down)
        thigh,shin=.505,.49
        a=math.acos(max(-1.,min(1.,(r*r+thigh**2-shin**2)/(2*r*thigh))))
        b=math.acos(max(-1.,min(1.,(r*r+shin**2-thigh**2)/(2*r*shin))))
        thigh_pitch=-degrees(a+atan2(x,down))
        knee=degrees(a+b)
        put("Hip",(-1.45*moving*cos(stride),thigh_pitch,-2.4*wave*moving))
        put("Knee",(0,knee,0))
        put("Ankle",(0,-thigh_pitch-knee+10*sin(2*pi*swing)*stride_lift,0))
        # Arm follows the contralateral leg, then presents the left diagnostic
        # panel and indicates it with the extended right index.
        swing_angle=-s*21*moving*wave*travel
        base=(s*(5.6+2.4*moving),7+swing_angle,0)
        elbow=(0,-15-11*moving-5*s*wave*moving,0)
        wrist=(0,6+2.4*breaths,-s*4)
        if s==1:
            put("Shoulder",blendvec(base,(59.02,-68.37-1.4*scan,-15.71),look))
            put("Elbow",blendvec(elbow,(0,-92.13+2.4*scan,0),look))
            put("Wrist",blendvec(wrist,(.24,-41.4-4*scan,32.1),look))
        else:
            put("Shoulder",blendvec(base,(-34.69,-20.45,56.94),point))
            put("Elbow",blendvec(elbow,(0,-99.16,0),point))
            put("Wrist",blendvec(wrist,(33.78,16.8+4*scan,-45.59),point))
        for f,name in enumerate(("Index","Middle","Ring","Little","Thumb")):
            curl=10+4.3*f+4.8*sin(stride+s*.31+f*.17)*moving+1.4*breaths
            if f==4:
                put("Thumb1",blendvec((-s*32,-36,-s*21),(-s*24,-43,-s*15),look if s==1 else point))
                put("Thumb2",(-s*(24+7*point),6,0))
                put("Thumb3",(-s*(14+8*point),5,0))
                continue
            amount=(14+f*2.5+3.1*scan) if s==1 else (1.6 if f==0 else 45+f*5)
            flex=amount if s==1 else (1.2 if f==0 else 78+f*1.5)
            weight=look if s==1 else point
            spread=(f-1.5)*(2.5+2.8*weight)
            for k,(rest,target) in enumerate(((curl,amount),(curl*1.29,flex),(curl*.6,flex*.52))):
                put(name+str(k+1),(-s*(rest+(target-rest)*weight),spread if not k else 0,0))
    return out

def sparse_track(samples,tolerance):
    """Bound linear interpolation error in every channel between retained keys."""
    keys={0,len(samples)-1}
    pending=[(0,len(samples)-1)]
    while pending:
        a,b=pending.pop()
        worst,chosen=tolerance,None
        for i in range(a+1,b):
            p=blendvec(samples[a],samples[b],(i-a)/(b-a))
            d=max(abs(v-w) for v,w in zip(samples[i],p))
            if d>worst:worst,chosen=d,i
        if chosen is not None:
            keys.add(chosen)
            pending.extend(((a,chosen),(chosen,b)))
    return [[i,*samples[i]] for i in sorted(keys)]

@lru_cache(maxsize=4)
def motion_library(bays=1):
    # A larger web fleet divides each lane into shorter patrols. Solve the
    # shorter stride with the same ankle targets, timing and joint lengths.
    travel=(15.8/bays-1.1)/14.7
    frames=[performance(i/FPS,travel) for i in range(PASS*FPS+1)]
    return {key:sparse_track([f[key] for f in frames],.0003 if key=="Shift" else .11)
            for key in frames[0] if bays==1 or key=="Shift" or
            key.endswith(("_Hip","_Knee","_Ankle","_Shoulder"))}

def repeat_track(op,keys,start,default,kind=Gf.Vec3f):
    value=kind(*default)
    op.Set(value)
    op.Set(value,0.)
    op.Set(value,DURATION*FPS)
    for k in range(DURATION//PASS+1):
        for frame,a,b,c in keys:
            t=frame+(k*PASS-start)*FPS
            if 0<t<DURATION*FPS:op.Set(kind(a,b,c),round(t,4))

@lru_cache(maxsize=1)
def isaac_tracks():
    # Preserve the web clip, adding the fine movements only to the USD rig.
    frames=[_detail_pose((i/FPS)%PASS) for i in range(PASS*FPS+1)]
    return {**motion_library(),
            **{key:sparse_track([f[key] for f in frames],.045) for key in frames[0]}}

def program_link(x,part):
    name=part.motion[2]
    start=OFFSET+part.motion[1]*STAGGER
    pose=performance(start)
    pose.update(_detail_pose(start))
    tracks=isaac_tracks()
    translation=x.AddTranslateOp()
    if name=="Pelvis":repeat_track(translation,tracks["Shift"],start,pose["Shift"],Gf.Vec3d)
    else:translation.Set(Gf.Vec3d(*part.pos))
    rotation=x.AddRotateXYZOp()
    if name.endswith(("_Gaze","_Shutter")):
        # World-space fixation is solved after both arms have been built.
        rotation.Set(Gf.Vec3f(0.))
    else:
        repeat_track(rotation,tracks[name],start,pose[name])
    if name=="Head":
        # Preserve clearance between the chin and the stationary neck pistons.
        x.AddTranslateOp(opSuffix="jawClearance").Set(Gf.Vec3d(.022,0,.014))

def shade_shell(obj,points,indices):
    # Smooth only the technician panels. Habitat geometry stays untouched.
    normals=[O]*len(points)
    for k in range(0,len(indices),3):
        a,b,c=indices[k:k+3]
        u,v=sub(points[b],points[a]),sub(points[c],points[a])
        # Three.js computeVertexNormals accumulates area-weighted face normals.
        n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        for i in (a,b,c):normals[i]=plus(normals[i],n)
    obj.CreateNormalsAttr([unit(n) for n in normals])
    obj.SetNormalsInterpolation(UsdGeom.Tokens.vertex)


def patrol():
    # Tangent-continuous, distance-parameterised solar perimeter in metres.
    controls=[(-9,-30.62),(5,-31.44),(26,-30),(37,-28.6),(41,-18),(39.6,-10.7),
              (30,-8.4),(21,-8.35),(15.6,-8.62),(12.39,-12.5),(12.62,-19.3),
              (8,-22.56),(.5,-25.31),(-8,-23.47),(-12.7,-24.44),(-13.68,-28.86)]
    path=[]
    for i,b in enumerate(controls):
        a,c,d=controls[i-1],controls[(i+1)%len(controls)],controls[(i+2)%len(controls)]
        for j in range(30):
            t=j/30
            pos=tuple(.5*(2*y+(-x+z)*t+(2*x-5*y+4*z-w)*t*t+(-x+3*y-3*z+w)*t**3)
                      for x,y,z,w in zip(a,b,c,d))
            path.append(pos)
    path.append(path[0])
    dist=[0.]
    for a,b in zip(path,path[1:]): dist.append(dist[-1]+mag(sub(b,a)))
    return path,dist

PATH,DIST=patrol()

def road():
    p=Part("Regolith/Patrol_Tracks")
    for side in (-1,1):
        pts,idx=[],[]
        for i,(x,y) in enumerate(PATH):
            u,v=unit(sub(PATH[(i+1)%(len(PATH)-1)],PATH[(i-1)%(len(PATH)-1)]))
            for w in (1.08,1.7): pts.append((x-v*w*side,y+u*w*side,-.049))
            n=i*2
            if i: idx.extend((n-2,n-1,n,n,n-1,n+1))
        p.mesh("Rust",pts,idx,name="Track")

def drive(phase):
    s=(phase%1)*DIST[-1]
    j=bisect.bisect_right(DIST,s)-1
    j=min(j,len(PATH)-2)
    a,b=PATH[j:j+2]
    x,y=plus(a,mul(sub(b,a),(s-DIST[j])/(DIST[j+1]-DIST[j])))
    dx,dy=sub(b,a)
    return (x,y,-.044),degrees(atan2(dy,dx))

def motion(part,t):
    kind,*args=part.motion
    pos=part.pos
    angle=0.
    if kind=="rover": pos,angle=drive(t/DURATION+args[0]/4)
    elif kind=="wheel": angle=degrees(t*DIST[-1]/(DURATION*.606))
    elif kind=="bot":
        pos,angle=technician_root(t,args[0])
    elif kind=="arm": angle=30*t
    elif kind in ("head","tip"):
        n=BASE_LAYERS+min(7,int(t/12))
        pos=(shell_radius(n),0,0) if kind=="head" else (0,0,.39+n*PITCH-9.37)
    return pos,angle

def lettuce_mesh():
    """A compact rosette of folded, tapering leaves with raised central veins."""
    pts,idx=[],[]
    for k in range(9):
        a=2.4*k
        reach=1.08-.076*k
        h=.42+.073*k
        for row in range(6):
            t=row/5
            w=.39*max(.017,sin(pi*t)**.63)
            for s in (-1,0,1):
                x=reach*t**1.33
                z=h*(1.62*t-.62*t*t)-abs(s)*w*.32+.031*sin(14*t+k)
                pts.append((x*cos(a)-s*w*sin(a),x*sin(a)+s*w*cos(a),z))
            if row:
                j=len(pts)-6
                for v in (j,j+1): idx.extend((v,v+3,v+1,v+1,v+3,v+4))
    return pts,idx

def recipe():
    global PARTS, rng
    PARTS=[]
    rng=random.Random(2117)
    for path in ACCOUNTS: Part(path)
    terrain()
    road()
    biosphere()
    airlock()
    gantry()
    solar_and_plant()
    for i in range(4): rover(i)
    for i in range(2): bot(i)
    return PARTS

def linear(name):
    return tuple(((int(PAL[name][0][i:i+2],16)/255+.055)/1.055)**2.4
                 for i in (0,2,4))

def make_material(stage,name,scope="/World/Looks",*,gain_override=None):
    color=Gf.Vec3f(*linear(name))
    _,metal,rough,*rest=PAL[name]
    opacity=rest[0] if rest else 1.
    gain=rest[1] if len(rest)>1 else 0.
    if gain_override is not None: gain=gain_override
    root=scope+"/"+name
    m=UsdShade.Material.Define(stage,root)
    s=UsdShade.Shader.Define(stage,root+"/Preview")
    s.CreateIdAttr("UsdPreviewSurface")
    T=Sdf.ValueTypeNames
    diffuse=s.CreateInput("diffuseColor",T.Color3f)
    diffuse.Set(color)
    if name in ("Earth","Visage"):
        v=UsdShade.Shader.Define(stage,root+"/Tint")
        v.CreateIdAttr("UsdPrimvarReader_float3")
        v.CreateInput("varname",T.Token).Set("displayColor")
        v.CreateInput("fallback",T.Float3).Set(color)
        diffuse.ConnectToSource(v.CreateOutput("result",T.Float3))
    for k,val in (("metallic",metal),("roughness",rough),("opacity",opacity)):
        s.CreateInput(k,T.Float).Set(val)
    if gain: s.CreateInput("emissiveColor",T.Color3f).Set(color*gain)
    m.CreateSurfaceOutput().ConnectToSource(s.CreateOutput("surface",T.Token))
    return m

def clear_cover(obj):
    # A thin, coated sheet passes light. The frame and all objects behind
    # it continue to cast their own shadows in RTX.
    UsdGeom.PrimvarsAPI(obj).CreatePrimvar("doNotCastShadows",Sdf.ValueTypeNames.Bool,
                                           UsdGeom.Tokens.constant).Set(True)

def coated_glass(stage,scope,name,opacity,ior,roughness,metallic):
    mat=make_material(stage,name,scope)
    s=UsdShade.Shader.Get(stage,mat.GetPath().AppendChild("Preview"))
    for key,value in (("opacity",opacity),("ior",ior),("roughness",roughness),("metallic",metallic)):
        s.CreateInput(key,Sdf.ValueTypeNames.Float).Set(value)
    return mat

def farm_looks(stage,materials):
    # Separate bindings keep the crew module, laboratory and transit tubes
    # on their original glazing. The crop LEDs supply a little diffuse fill.
    root=f"/World/{BIO}/Central_Geodesic/Looks"
    UsdGeom.Scope.Define(stage,root)
    return dict(materials,Glass=coated_glass(stage,root,"Glass",.115,1.04,.075,.026),
                Leaf=make_material(stage,"Leaf",root,gain_override=.62),
                Sprout=make_material(stage,"Sprout",root,gain_override=.68))

def technician_looks(stage,materials):
    root=f"/World/{BOTS}/Looks"
    UsdGeom.Scope.Define(stage,root)
    result=dict(materials,Lens=coated_glass(stage,root,"Lens",.042,1.012,.055,0.))
    # The web studio lights are cooler than the Martian sky. Balance only
    # the technicians' highlights and give the dark mechanisms a soft fill.
    for name in ("Ivory","Pearl","Ceramic","Visage","Navy","Steel","Basalt","Foil",
                 "Window","Iris","Ice","Mint"):
        mat=result[name]=make_material(stage,name,root)
        shader=UsdShade.Shader.Get(stage,mat.GetPath().AppendChild("Preview"))
        c=Gf.Vec3f(*linear(name))
        if name in ("Ice","Mint"):
            # Unlit indicators in the near web model.
            shader.GetInput("diffuseColor").Set(Gf.Vec3f(0.))
            shader.GetInput("metallic").Set(0.)
            shader.GetInput("roughness").Set(1.)
            shader.GetInput("emissiveColor").Set(c*1.35)
        elif name=="Iris":
            shader.GetInput("diffuseColor").Set(c*1.39)
        else:
            if name in ("Ivory","Pearl","Ceramic"):
                c=Gf.CompMult(c,Gf.Vec3f(.88,.945,1.03))
                shader.GetInput("diffuseColor").Set(c)
            fill=.06 if name in ("Ivory","Pearl","Ceramic","Visage","Foil") else .16
            shader.CreateInput("emissiveColor",Sdf.ValueTypeNames.Color3f).Set(
                Gf.CompMult(c,Gf.Vec3f(.65,.85,1.))*fill)
    return result

def metadata(prim,name):
    count,cost,power,pct,license_m,market=ACCOUNTS[name]
    attribs=dict(zip(FIELDS,(cost*1e6,power,pct,license_m*1e6)))
    attribs["units"]=count
    attribs["market"]=market
    prim.SetCustomDataByKey("ares",dict(attribs, basis="Illustrative AED, annual IP totals, kW per unit"))
    for key,value in attribs.items():
        dtype=Sdf.ValueTypeNames.Int if key=="units" else (
            Sdf.ValueTypeNames.String if key=="market" else Sdf.ValueTypeNames.Double)
        prim.CreateAttribute(key,dtype,custom=True).Set(value)

def print_space_venture_roi_report(stage):
    """Read the composed stage, so user-authored cost and count changes are respected."""
    capex=income=kw=0.
    print("\nARES-DXB 2050 | Executive Mission & Dual-Use Commercialization Table | AED")
    print(f"{'Subsystem':<24} {'Qty':>3} {'Unit CapEx':>14} {'Total CapEx':>14} {'Net kW':>9} {'Recovery':>9} {'Annual IP':>13}  Earth market")
    for prim in stage.Traverse():
        if not prim.HasAttribute(FIELDS[0]): continue
        n=prim.GetAttribute("units").Get() or 1
        c,p,r,l=[prim.GetAttribute(k).Get() for k in FIELDS]
        market=prim.GetAttribute("market").Get()
        print(f"{prim.GetName():<24} {n:3} {c:14,.0f} {n*c:14,.0f} {n*p:+9.1f} {str(r)+'%' if r else 'n/a':>9} {l:13,.0f}  {market}")
        capex+=n*c
        kw+=n*p
        income+=l
    opex=stage.GetDefaultPrim().GetAttribute("annual_opex_aed").Get()
    net=income-opex
    years=capex/net if net>0 else None
    print(f"Mission CapEx AED {capex:,.0f}   |   Power balance {kw:+.1f} kW   |   Earth IP AED {income:,.0f}/yr")
    print(f"Operating cost AED {opex:,.0f}/yr   |   Simple payback " +
          (f"{years:.2f} years" if years is not None else "unreached") + "   |   Concept assumptions\n")
    return dict(capex=capex, revenue=income, annual_opex=opex, payback=years)

def bind(g,mat):
    UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(mat)

def mesh(stage,path,points,indices,material,colors=None):
    obj=UsdGeom.Mesh.Define(stage,path)
    obj.CreatePointsAttr(points)
    obj.CreateFaceVertexCountsAttr([3]*(len(indices)//3))
    obj.CreateFaceVertexIndicesAttr(indices)
    obj.CreateDoubleSidedAttr(True)
    obj.CreateSubdivisionSchemeAttr("none")
    obj.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(obj.GetPointsAttr().Get()))
    if colors: obj.CreateDisplayColorPrimvar(UsdGeom.Tokens.vertex).Set(colors)
    if material is not None: bind(obj,material)
    return obj

def technician_shapes(stage):
    """The four near-view Three.js unit meshes shared by all 98 links."""
    root=f"/World/{BOTS}/Forms"
    # Reference the individual meshes, never their hidden library parent.
    UsdGeom.Scope.Define(stage,root).MakeInvisible()
    shapes={}
    for kind,n,rows in (("pin",7,0),("cyl",18,0),("ball",18,12),("orb",32,18)):
        pts,normals,tri=[],[],[]
        if rows:
            for j in range(rows+1):
                t=pi*j/rows
                for i in range(n):
                    phi=TAU*i/n
                    pts.append((-cos(phi)*sin(t),cos(t),sin(phi)*sin(t)))
                    if j==rows: continue
                    b=j*n+i
                    a=j*n+(i+1)%n
                    if j: tri.extend((a,b,b+n))
                    if j<rows-1: tri.extend((a,b+n,a+n))
            normals=pts
        else:
            ring=[(sin(TAU*i/n),-cos(TAU*i/n)) for i in range(n)]
            for z in (-.5,.5):
                pts.extend((x,y,z) for x,y in ring)
                normals.extend((x,y,0.) for x,y in ring)
            for i in range(n):
                j=(i+1)%n
                tri.extend((i,j,i+n,j,j+n,i+n))
            for sign in (-1,1):
                base=len(pts)
                pts.append((0.,0.,sign*.5))
                pts.extend((x,y,sign*.5) for x,y in ring)
                normals.extend([(0.,0.,sign)]*(n+1))
                for i in range(n):
                    tri.extend((base,base+1+i,base+1+(i+sign)%n))
        obj=mesh(stage,root+"/"+kind,pts,tri,None)
        obj.CreateNormalsAttr(normals)
        obj.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        shapes[kind]=obj.GetPath()
    return shapes

def solids(stage,path,items,materials,shapes=None):
    """Use encapsulated local prototypes to keep the stage self-contained."""
    pi_path=path+"/Components"
    inst=UsdGeom.PointInstancer.Define(stage,pi_path)
    prototypes={}
    ids,positions,scales,quats=[],[],[],[]
    for kind,mat,pos,scale,rot in items:
        if shapes:
            if kind=="cyl" and scale[0]<.008: kind="pin"
            if kind=="ball" and (path.endswith("_Gaze") or scale[0]>.042): kind="orb"
        key=(kind,mat)
        if key not in prototypes:
            dest=pi_path+"/Prototypes/"+kind+"_"+mat
            if shapes and kind in shapes:
                proto=UsdGeom.Mesh.Define(stage,dest)
                proto.GetPrim().GetReferences().AddInternalReference(shapes[kind])
                if mat=="Lens": clear_cover(proto)
            elif kind=="box":
                proto=UsdGeom.Cube.Define(stage,dest)
                proto.CreateSizeAttr(1.)
            elif kind=="cyl":
                proto=UsdGeom.Cylinder.Define(stage,dest)
                proto.CreateHeightAttr(1.)
                proto.CreateRadiusAttr(1.)
                proto.CreateAxisAttr("Z")
            elif kind=="ball":
                proto=UsdGeom.Sphere.Define(stage,dest)
                proto.CreateRadiusAttr(1.)
            elif kind=="lettuce":
                proto=mesh(stage,dest,*lettuce_mesh(),materials[mat])
            else:
                proto=mesh(stage,dest,[(-1,-.44,.06),(-.34,-1,.14),(.8,-.65,.11),
                           (1,.49,0),(-.3,.79,.1),(-.41,.1,.88),(.43,.14,.7),(0,0,-.4)],
                           [0,1,5,1,2,6,1,6,5,2,3,6,3,4,6,4,5,6,4,0,5,1,0,7,2,1,7,
                            3,2,7,4,3,7,0,4,7], materials[mat])
            if kind not in ("rock","lettuce"): bind(proto,materials[mat])
            inst.GetPrototypesRel().AddTarget(proto.GetPath())
            prototypes[key]=len(prototypes)
        ids.append(prototypes[key])
        positions.append(pos)
        scales.append(scale)
        quats.append(Gf.Quath(rot[0],Gf.Vec3h(*rot[1:])))
    inst.CreateProtoIndicesAttr(ids)
    inst.CreatePositionsAttr(positions)
    inst.CreateOrientationsAttr(quats)
    inst.CreateScalesAttr(scales)
    inst.CreateExtentAttr(inst.ComputeExtentAtTime(Usd.TimeCode.Default(),Usd.TimeCode.Default()))

def xform_motion(x,part):
    kind=part.motion[0] if part.motion else None
    if kind=="joint":
        program_link(x,part)
        return
    pos=x.AddTranslateOp()
    pos.Set(Gf.Vec3d(*part.pos))
    if not kind or kind=="layer": return
    spin=None
    if kind=="wheel": spin=x.AddRotateYOp()
    if kind in ("bot","arm","rover"): spin=x.AddRotateZOp()
    hz={"rover":10,"wheel":2,"bot":30,"arm":1,"head":1,"tip":1}[kind]
    times=([0.]+[v for i in range(1,8) for v in (i*12-.1,i*12)]
           if kind in ("head","tip") else (i/hz for i in range(DURATION*hz+1)))
    last=0.
    for t in times:
        v,a=motion(part,t)
        if spin:
            a+=360*round((last-a)/360)
            last=a
            if not t: spin.Set(a)
            spin.Set(a,t*FPS)
        if kind in ("rover","bot","head","tip"):
            if not t: pos.Set(Gf.Vec3d(*v))
            pos.Set(Gf.Vec3d(*v),t*FPS)

def author_layer(obj,i,points,indices):
    start=i*12*FPS
    obj.CreateVisibilityAttr().Set("invisible")
    obj.GetVisibilityAttr().Set("invisible",0)
    obj.GetVisibilityAttr().Set("inherited",start+10)
    # Variable topology avoids stretching the deposited material.
    fc,fi=obj.GetFaceVertexCountsAttr(),obj.GetFaceVertexIndicesAttr()
    for j in range(1,73):
        fc.Set([3]*(8*j),start+10*j)
        fi.Set(indices[:j*24],start+10*j)

def collision_proxy(stage,path,size,center):
    box=UsdGeom.Cube.Define(stage,path+"/Collision")
    box.CreateSizeAttr(1.)
    box.AddTranslateOp().Set(Gf.Vec3d(*center))
    box.AddScaleOp().Set(Gf.Vec3f(*size))
    box.CreatePurposeAttr(UsdGeom.Tokens.guide)
    box.CreateVisibilityAttr("invisible")
    UsdPhysics.CollisionAPI.Apply(box.GetPrim())

def camera_lights(stage):
    sun=UsdLux.DistantLight.Define(stage,"/World/Sunset")
    sun.CreateIntensityAttr(3100.)
    sun.CreateAngleAttr(2.45)
    sun.CreateColorAttr(Gf.Vec3f(1,.754,.51))
    sun.AddRotateXYZOp().Set(Gf.Vec3f(0,-68,-19))
    sky=UsdLux.DomeLight.Define(stage,"/World/Dust_Sky")
    sky.CreateIntensityAttr(540.)
    sky.CreateColorAttr(Gf.Vec3f(1,.573,.323))
    fill=UsdLux.DistantLight.Define(stage,"/World/Atmospheric_Fill")
    fill.CreateIntensityAttr(260.)
    fill.CreateColorAttr(Gf.Vec3f(.57,.79,1.))
    fill.CreateAngleAttr(33.)
    fill.AddRotateXYZOp().Set(Gf.Vec3f(37,19,5))
    cam=UsdGeom.Camera.Define(stage,"/World/RenderCam")
    cam.CreateProjectionAttr(UsdGeom.Tokens.perspective)
    cam.CreateFocalLengthAttr(30.)
    cam.CreateHorizontalApertureAttr(36.)
    cam.CreateVerticalApertureAttr(20.25)
    cam.CreateClippingRangeAttr(Gf.Vec2f(.08,900.))
    eye=Gf.Vec3d(-5,-78,25.5)
    aim=Gf.Vec3d(3,-4,4.19)
    cam.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse())
    cam.CreateFocusDistanceAttr((eye-aim).GetLength())

def build_stage(parts):
    stage=Usd.Stage.CreateInMemory()
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(DURATION*FPS)
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetFramesPerSecond(FPS)
    world=UsdGeom.Xform.Define(stage,"/World").GetPrim()
    stage.SetDefaultPrim(world)
    world.SetDocumentation(TITLE)
    world.CreateAttribute("annual_opex_aed",Sdf.ValueTypeNames.Double).Set(OPS*1e6)
    world.SetCustomDataByKey("scenario",PLAN)
    stage.GetRootLayer().customLayerData={"cameraSettings":{"boundCamera":"/World/RenderCam"}}
    phys=UsdPhysics.Scene.Define(stage,"/World/Mars_Physics")
    phys.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1))
    phys.CreateGravityMagnitudeAttr(3.71)
    UsdGeom.Scope.Define(stage,"/World/Looks")
    common={name:make_material(stage,name) for name in PAL}
    for part in parts:
        path="/World/"+part.path
        x=UsdGeom.Xform.Define(stage,path)
        xform_motion(x,part)
        if part.path in ACCOUNTS: metadata(x.GetPrim(),part.path)
        if part.path==BOTS:
            crew=technician_looks(stage,common)
            shapes=technician_shapes(stage)
        if part.path==BIO+"/Central_Geodesic": farm=farm_looks(stage,common)
        joint=part.motion and part.motion[0]=="joint"
        central=part.path.startswith(BIO+"/Central_Geodesic")
        materials=crew if joint else farm if central else common
        if part.solids: solids(stage,path,part.solids,materials,shapes if joint else None)
        for j,(label,mat,points,indices,col) in enumerate(part.meshes):
            if joint and label=="Lid":
                # Match the surrounding mask instead of exposing a white
                # ceramic dome during a blink. Shade the moving lower edge.
                mat="Visage"
                col=[mul(linear(mat),.24 if i<17 else .84) for i in range(len(points))]
            if joint and mat=="Visage":
                col=[(r*.77,g*.83,b*.95) for r,g,b in col]
            obj=mesh(stage,path+"/"+label+"_%03d"%j,points,indices,materials[mat],col)
            if joint: shade_shell(obj,points,indices)
            if (central and mat=="Glass") or (joint and mat=="Lens"): clear_cover(obj)
            if label=="Regolith_120m_x_90m": UsdPhysics.CollisionAPI.Apply(obj.GetPrim())
            if part.motion and part.motion[0]=="layer":
                author_layer(obj,part.motion[1],points,indices)
        if part.path.endswith("South_Airlock"): collision_proxy(stage,path,(20,7.2,.77),(0,-15.6,.385))
        if part.motion and part.motion[0] in ("bot","rover"):
            body=UsdPhysics.RigidBodyAPI.Apply(x.GetPrim())
            body.CreateKinematicEnabledAttr(True)
            is_bot=part.motion[0]=="bot"
            collision_proxy(stage,path,(.54,.78,2.20) if is_bot else (4.2,3.52,2.03),
                            (0,0,1.10 if is_bot else 1.04))
    author_gaze(stage)
    camera_lights(stage)
    import runpy
    runpy.run_path(str(HERE/"ARES_RTX"/"author.py"))["author"](stage,globals())
    return stage

def sync_web(parts):
    """Refresh only the embedded model, preserving the standalone UI and library."""
    site=HERE/"index.html"
    text=site.read_text(encoding="utf-8")
    tag='<script type="application/json" id="ares-scene">'
    before,after=text.split(tag,1)
    end=after.split("</script>",1)[1]
    def compact(x):
        if isinstance(x,float):
            x=round(x,5)
            return int(x) if x.is_integer() else x
        if isinstance(x,(list,tuple)): return [compact(v) for v in x]
        if isinstance(x,dict): return {k:compact(v) for k,v in x.items()}
        return x
    data=dict(title=TITLE, palette=PAL, plan=PLAN, duration=DURATION, route=PATH, foliage=lettuce_mesh(),
              dist=DIST, android=dict(fps=FPS,period=PASS,walk=WALK,offset=OFFSET,stagger=STAGGER,tracks=motion_library(),
                           short=[motion_library(n) for n in range(2,5)]),
              groups=[vars(p) for p in parts if not p.path.startswith(BOTS+"/Technician_02/")])
    blob=json.dumps(compact(data),ensure_ascii=True,separators=(",",":"))
    site.write_text(before+tag+blob+"</script>"+end,encoding="utf-8")

def generate(sync=False):
    parts=recipe()
    stage=build_stage(parts)
    if not stage.GetRootLayer().Export(str(STAGE_FILE)): raise OSError(str(STAGE_FILE))
    if sync: sync_web(parts)
    print_space_venture_roi_report(stage)
    print("Saved", STAGE_FILE)
    return stage

# The native scene and Camera 06 read the same joint animation. Only the
# replay cameras, independent clock and close-up lights live in the session.
def _pulse(u,a,b,c,d):
    return ease(a,b,u)*(1-ease(c,d,u))

def _detail_pose(u):
    """Extra motion for the close lens. Angles are local XYZ degrees."""
    base=performance(u)
    pose={}
    def offset(name,vector,weight):
        pose[name]=tuple(a+weight*b for a,b in zip(base[name],vector))

    # Glance first, then let the much slower neck and shoulders catch up.
    # Return from the reach to the original web pointing silhouette before
    # the macro cut, while the index is still extended.
    reach=_pulse(u,12.73,13.60,13.84,14.41)
    lift=_pulse(u,11.83,13.14,14.61,15.95)
    follow=_pulse(u,13.32,13.72,14.12,14.57)
    nod=_pulse(u,4.2,4.58,5.42,5.96)
    offset("Head",(-1.3*lift,-4.2*nod+1.0*lift+9*follow,
                   7.5*nod+1.6*lift+3.8*follow),1)
    # Indicate the illuminated section of the left forearm. Keep the pad
    # clear of the enclosure, and turn the wrist as the arm decelerates.
    offset("R_Shoulder",(-3.08,-27.85,21.85),reach)
    offset("R_Elbow",(0,24.25,0),reach)
    offset("R_Wrist",(-11.49,11.5,8.78),reach)
    present=_pulse(u,12.42,13.07,14.26,15.18)
    offset("L_Wrist",(4.2*sin(3.5*(u-12.6)),-4.5,5.2),present)

    # The leading knuckle closes before the last joint. Spread the fingers
    # during approach, curl the three support fingers and oppose the thumb.
    for side,sign in (("R",1),("L",-1)):
        right=side=="R"
        for f,name in enumerate(("Index","Middle","Ring","Little")):
            for k in range(3):
                key=f"{side}_{name}{k+1}"
                delay=.056*(3-f)+.042*k
                v=u-delay
                open_palm=_pulse(v,12.02,12.48,12.78,13.04)
                if right:
                    close=_pulse(v,12.78,13.23,14.21,14.86)
                    amount=((1.6,1.2,.8) if not f else
                            (42+5.2*f,68+4*f,36+1.8*f))[k]
                    # Keep the index straight for a moment after the other
                    # fingers start to release.
                    if not f: close=_pulse(v,12.47,12.99,14.68,15.13)
                else:
                    close=_pulse(v,13.12,13.56,13.97,14.55)
                    amount=(19+3*f,25+3*f,12+2*f)[k]
                relaxed=blendvec(base[key],(sign*(3+k),0 if k else (f-1.5)*7,0),open_palm)
                pose[key]=blendvec(relaxed,(sign*amount,base[key][1],0),close)
        thumb=_pulse(u,13.02,13.52,14.19,14.92)
        offset(side+"_Thumb1",(sign*9,-6,sign*7),thumb)
        offset(side+"_Thumb2",(sign*10,4,0),thumb)
        offset(side+"_Thumb3",(sign*8,0,0),thumb)
    return pose

def author_gaze(stage):
    # Solve one pass against the actual USD hierarchy, after the head, arms
    # and wrist tracks compose. Repeat it over all six passes in the file.
    for i in range(2):
        root=stage.GetPrimAtPath(f"/World/{BOTS}/Technician_{i+1:02d}")
        joints={p.GetName():p for p in Usd.PrimRange(root) if p.IsA(UsdGeom.Xform)}
        offset=OFFSET+i*STAGGER
        frames=[_gaze(joints,UsdGeom.XformCache(Usd.TimeCode(f)),(f/FPS+offset)%PASS)
                for f in range(PASS*FPS+1)]
        for name in frames[0]:
            keys=sparse_track([f[name] for f in frames],.035)
            repeat_track(joints[name].GetAttribute("xformOp:rotateXYZ"),keys,0.,frames[0][name])

def _gaze(joints,cache,u):
    def at(name,x=0.,y=0.,z=0.):
        return cache.GetLocalToWorldTransform(joints[name]).Transform(Gf.Vec3d(x,y,z))
    eyes={}
    head=cache.GetLocalToWorldTransform(joints["Head"]).GetInverse()
    # Both eyes fixate the same point in 3D. Alternate between the raised
    # hand and the indicator on the forearm. The near point adds vergence.
    target=at("L_Wrist",z=-.077)
    panel=_pulse(u,13.18,13.32,14.04,14.22)
    target+=(at("L_Elbow",z=-.19)-target)*panel
    interest=_pulse(u,11.66,11.83,14.45,14.74)
    # Anticipate the hand entering view. Looking straight at it while it is
    # still down by the hip would pin both eyes at their mechanical limits.
    acquire=ease(12.41,12.92,u)
    glance=_pulse(u,4.04,4.15,5.29,5.42)
    glance2=_pulse(u,9.64,9.78,10.69,10.82)
    for side,sign in (("L",1),("R",-1)):
        delta=head.TransformDir(target-at(side+"_Gaze"))
        yaw=degrees(atan2(delta[1],delta[0]))
        pitch=-degrees(atan2(delta[2],hypot(delta[0],delta[1])))
        # Respect the optical travel available inside the eyelid opening.
        free=(0,1.3*sin(u*pi/2)-5*glance+3*glance2,
              2.1*sin(u*pi)-1.45*sign+11*glance-9*glance2)
        lead=(0,3.7+1.9*sin((u-11.8)*4.7),12.6-1.45*sign)
        locked=blendvec(lead,(0,max(-11,min(15,pitch)),max(-18,min(20,yaw))),acquire)
        eyes[side+"_Gaze"]=Gf.Vec3f(*blendvec(free,locked,interest))
        blink=sum(_pulse(u,t,t+.067,t+.083,t+.194) for t in (1.24,4.95,8.4,11.34,15.39))
        eyes[side+"_Shutter"]=Gf.Vec3f(0,61*blink,0)
    return eyes

# Shot clocks are seconds in Camera 06. Each key holds (time, source phase,
# speed). Cubic Hermite interpolation keeps velocity continuous at every cue.
# All shots use the same authored USD motion, including the original 0.6 s walking
# stagger. Their final pose is held so a user can examine it or replay it.
_TAKES=(
    ((0.,7.52,.837),(4.35,11.05,.78),(6.55,12.24,.36),
     (8.95,12.91,.185),(12.8,13.48,.107),(14.4,13.60,0.)),
    ((0.,7.52,.837),(4.12,10.96,.83),(4.92,11.36,0.)),
    ((0.,11.25,.52),(2.25,12.32,.38),(4.65,13.04,.215),(8.25,13.60,0.)),
    ((0.,12.69,.155),(3.7,13.21,.136),(7.25,13.60,0.)),
)

def _shot(mode,seconds):
    keys=_TAKES[mode]
    t=max(0.,min(seconds,keys[-1][0]))
    for (a,x,r),(b,y,s) in zip(keys,keys[1:]):
        if t<=b:
            d=b-a
            u=(t-a)/d
            phase=x+(y-x)*u*u*(3-2*u)+d*u*(1-u)*((1-u)*r-u*s)
            break
    # Keep both frames showing the whole stride in Walk. In the guided
    # inspection keep the left frame on the action and the right on the hand.
    waist=0. if mode==1 else ease(10.98,12.72,phase) if mode==0 else 1.
    detail=1. if mode==3 else ease(12.86,13.43,phase) if mode==0 else 0.
    return phase,waist,(detail if mode==3 else 0.,detail)


def _readout(cache,j):
    # The last index phalanx is 28.27 mm long and ends in an ellipsoid.
    # Include the end pad. The opposite point is the center of the inboard
    # forearm lens, 91 mm from the elbow axis. Both are in the same USD frame.
    index=cache.GetLocalToWorldTransform(j["R_Index3"])
    cap=cache.GetLocalToWorldTransform(j["L_Elbow"])
    return (index.Transform(Gf.Vec3d(0.,0.,-.03553)),cap.Transform(Gf.Vec3d(0.,-.091,-.152)))

def _reach_adjustment(j,cache):
    # Damped least squares, in degrees. Rotate the shoulder, hinge and wrist
    # around their real local axes. No link is translated or scaled.
    links=["R_Shoulder","R_Elbow","R_Wrist"]
    rot=[j[k].GetAttribute("xformOp:rotateXYZ").Get(cache.GetTime()) for k in links]
    origin=cache.GetLocalToWorldTransform(j["Thorax"])
    goal=cache.GetLocalToWorldTransform(j["L_Elbow"]).Transform(Gf.Vec3d(0.,-.111,-.152))
    target=origin.GetInverse().Transform(goal)
    tip=_readout(cache,j)[0]
    chain=[j[k].GetAttribute("xformOp:translate").Get() for k in links]
    local=cache.GetLocalToWorldTransform(j["R_Wrist"]).GetInverse().Transform(tip)
    s,e,w=rot
    # roll/pitch/yaw, elbow pitch, wrist roll/pitch/yaw
    values=[*s,e[1],*w]
    def forward(q):
        v=local
        for shift,angles in zip(reversed(chain),(q[4:],(0.,q[3],0.),q[:3])):
            for axis,angle in zip((Gf.Vec3d.XAxis(),Gf.Vec3d.YAxis(),Gf.Vec3d.ZAxis()),angles):
                if angle:v=Gf.Rotation(axis,angle).TransformDir(v)
            v+=shift
        return v
    for _ in range(7):
        pos=forward(values)
        error=target-pos
        if error.GetLength()<.00002:break
        deriv=[]
        for n in range(7):
            test=values[:]
            test[n]+=.05
            deriv.append((forward(test)-pos)/.05)
        a=Gf.Matrix3d(.0000007)
        for v in deriv:
            a+=Gf.Matrix3d(*(v[r]*v[c] for r in range(3) for c in range(3)))
        step=a.GetInverse()*error
        for n,v in enumerate(deriv):
            values[n]+=max(-6.,min(6.,Gf.Dot(v,step)))
    return (Gf.Vec3f(*values[:3]),Gf.Vec3f(0.,values[3],0.),Gf.Vec3f(*values[4:]))

def _lead(phase):
    # Let the second operator settle into the same inspection hold, keeping
    # the original independent footfalls during the walk.
    return STAGGER-.48*ease(11.42,13.35,phase)

def _inspection_tracks(stage,cameras):
    # This layer is private to the replay. The habitat stage and all authored
    # USD keys remain untouched. Only sample the range used by these takes.
    first=int((min(keys[0][1] for keys in _TAKES)-OFFSET)*FPS)-2
    last=math.ceil((max(keys[-1][1] for keys in _TAKES)-OFFSET)*FPS)+2
    frames=range(first,last+1)
    for i,cam in enumerate(cameras):
        joints=cam.joints
        reach=[joints[k].GetAttribute("xformOp:rotateXYZ")
               for k in ("R_Shoulder","R_Elbow","R_Wrist")]
        attrs=([a for j in joints.values() for a in j.GetAttributes()
                if a.GetName().startswith("xformOp:") and a.GetNumTimeSamples()] if i else reach)
        tracks={a:[] for a in attrs}
        for f in frames:
            u=f/FPS+OFFSET
            lead=_lead(u) if i else 0.
            source=f+(lead-i*STAGGER)*FPS
            for a in attrs:tracks[a].append(a.Get(source))
            weight=ease(13.13,13.55,u+lead)
            if weight:
                cache=UsdGeom.XformCache(Usd.TimeCode(source))
                correction=_reach_adjustment(joints,cache)
                for a,end in zip(reach,correction):
                    v=tracks[a][-1]
                    tracks[a][-1]=v+(end-v)*weight
        with Sdf.ChangeBlock():
            for attr,values in tracks.items():
                for f,value in zip(frames,values):attr.Set(value,f)

    # The inboard lens center is the reference. A small illuminated dot makes
    # the exact aiming point legible without obscuring the fingertip.
    for cam in cameras:
        elbow=cam.joints["L_Elbow"]
        aim=UsdGeom.Sphere.Define(stage,elbow.GetPath().AppendChild("ReachTarget"))
        aim.CreateRadiusAttr(.006)
        aim.AddTranslateOp().Set(Gf.Vec3d(0.,-.091,-.152))
        bind(aim,UsdShade.Material.Get(stage,"/World/Looks/Ice"))



class _TechnicianCamera:
    """A real USD camera. Track the animated eye sockets, wrist and fingertips."""
    def __init__(self,stage,index):
        self.index=index
        self.root=stage.GetPrimAtPath(f"/World/{BOTS}/Technician_{index+1:02d}")
        self.joints={p.GetName():p for p in Usd.PrimRange(self.root) if p.IsA(UsdGeom.Xform)}
        self.cam=UsdGeom.Camera.Define(stage,f"/ARES_Camera_06/Technician_{index+1:02d}")
        self.transform=self.cam.AddTransformOp()
        self.cam.CreateHorizontalApertureAttr(32.)
        self.aperture=self.cam.CreateVerticalApertureAttr()
        self.focal=self.cam.CreateFocalLengthAttr()
        self.clip=self.cam.CreateClippingRangeAttr()
        self.focus=self.cam.CreateFocusDistanceAttr()

    def track(self,cache,u,aspect,waist,detail):
        def at(name,x=0.,y=0.,z=0.):
            return cache.GetLocalToWorldTransform(self.joints[name]).Transform(Gf.Vec3d(x,y,z))
        body=cache.GetLocalToWorldTransform(self.root)
        # Track from the apron. Both lenses look back toward the habitat.
        # A level horizon and pelvis-independent height avoid step-induced
        # camera shake. The dolly does not follow the instantaneous head yaw.
        aspect=max(.22,aspect)
        def mix(a,b,f):return a+(b-a)*f
        def fit(vertical,horizontal):return max(vertical,horizontal/aspect)
        start_yaw=-pi/2+(.61 if not self.index else -.51)
        finish_yaw=-pi/2+(-.12 if not self.index else .13)
        yaw=mix(start_yaw,finish_yaw,ease(11.51,13.05,u))
        origin=body.ExtractTranslation()
        walk=origin+Gf.Vec3d(.09 if not self.index else -.09,0.,1.10)
        high=ease(12.26,13.18,u)
        chest=origin+Gf.Vec3d(.08,-.18,1.49+.178*high)
        aim=mix(walk,chest,waist)
        span=mix(fit(2.66,1.75),fit(1.85-.48*high,1.48-.18*high),waist)
        tilt=mix(.285,.092,waist)
        if detail>0.:
            # Stabilize on the metacarpals. The tip is deliberately free to
            # move in the frame so the extension and curl remain visible.
            grip=at("R_Middle1")*.46+at("R_Thumb2")*.20+at("R_Index3")*.34
            panel=at("L_Elbow",y=-.091,z=-.152)
            center=grip+(panel-grip)*(.40*ease(13.20,13.57,u))
            aim=mix(aim,center,detail)
            yaw=mix(yaw,-pi/2+(.065 if not self.index else -.26),detail)
            span=mix(span,fit(.4,.449),detail)
            tilt=mix(tilt,.125 if not self.index else -.072,detail)
        # Use a single dolly with a minimum distance for the close lens.
        # Keep a generous foreground margin for fingers and boot tips.
        dist=max(.97,1.73*span)
        eye=aim+Gf.Vec3d(dist*cos(yaw),dist*sin(yaw),tilt)
        length=(eye-aim).GetLength()
        with Sdf.ChangeBlock():
            self.transform.Set(Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse())
            self.clip.Set(Gf.Vec2f(max(.04,dist-mix(.64,.88,waist)),220.))
            self.aperture.Set(32./aspect)
            self.focal.Set(32.*length/(aspect*span))
            self.focus.Set(length)

# Renderer choices only apply to the current ARES session. No global Kit
# preferences, camera transforms or main timeline edits are persisted here.
_CAMERAS = (("01  Habitat overview", "/World/RenderCam"),
            ("02  Hydroponics", "/World/Cameras/Cam02_Hydroponics"),
            ("03  Construction", "/World/Cameras/Cam03_Gantry"),
            ("04  Rover POV", "/World/Autonomous_Rovers/Rover_01/Cam04_RoverPOV"),
            ("05  Solar grid", "/World/Cameras/Cam05_SolarGrid"))
_RTX = {"/rtx/rendermode":"PathTracing",
        "/rtx/pathtracing/spp":1, "/rtx/pathtracing/totalSpp":96,
        "/rtx/pathtracing/maxBounces":4, "/rtx/pathtracing/optixDenoiser/enabled":True}

# The original habitat stays on disk as authored. The native animation layers
# are mounted in the ARES session only. No browser or Python animation loop
# per robot is needed. RTX interpolates native time samples between the keys.
_SWARM_DIR=HERE/"ARES_RTX"/"Swarm"
_FIELD=_SWARM_DIR/"Field.usdc"
_FUSION=_SWARM_DIR/"Fusion.usdc"
_ROLE_ORDER="DDABCABCAABCBCAAABCAABCA"
_ZONE="/World/Construction/Cameras/"
_SECONDS=84.
_CORE_START=12.
_LENGTHS=(26.4,4.92,8.25,7.25,12.)

def _fusion_shot(camera,cache,seconds,aspect):
    mid=ease(1.8,4.8,seconds)*(1-ease(9.44,11.72,seconds))
    macro=(.95 if camera.index else .267)*mid
    origin=cache.GetLocalToWorldTransform(camera.root).ExtractTranslation()
    aim=origin+Gf.Vec3d(-.065*macro,-.31-.329*macro,1.56-.242*macro)
    aspect=max(.22,aspect)
    span=max(1.73-1.032*macro,(1.485-.652*macro)/aspect)
    dist=span*1.435
    angle=(1 if camera.index else -1)*(.115+.19*mid)
    eye=aim+Gf.Vec3d(dist*sin(angle),-dist*cos(angle),dist*(.129+macro*.679))
    length=(eye-aim).GetLength()
    with Sdf.ChangeBlock():
        camera.transform.Set(Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse())
        camera.clip.Set(Gf.Vec2f(.084,220.))
        camera.aperture.Set(32./aspect)
        camera.focal.Set(32.*length/(aspect*span))
        camera.focus.Set(length)
    tip=_readout(cache,camera.joints)[0]
    seam=cache.GetLocalToWorldTransform(camera.joints['Seam']).ExtractTranslation()
    return round((tip-seam).GetLength()*1000)

_LANDING_FILE=HERE/"ARES_RTX"/"FirstLanding"/"FirstLanding.usdc"
_LANDING_CAM="/Mission00/FlightCamera"

class _LandingAudio:
    """One private PCM stream on Windows. Scrubbing and mute never touch the system mixer."""
    def __init__(self):
        self.enabled=True
        self.device=None
        self.failed=False
        self.playing=False
        self.header=None
        self.offset=0.
        self.check_at=0.

    @staticmethod
    def _ok(result):
        if result:raise OSError(f'waveOut returned {result}')

    def open(self):
        import ctypes as ct
        import struct, wave
        pcm=_LANDING_FILE.with_name('Mission00.wav')
        with wave.open(str(pcm),'rb') as w:
            ch,width,self.rate,self.frames=w.getparams()[:4]
            if (ch,width)!=(2,2):raise ValueError('Mission 00 needs stereo PCM16')
            self.samples=ct.create_string_buffer(w.readframes(self.frames))
        # WAVEHDR uses pointer-size DWORD_PTR fields on Win64.
        class Header(ct.Structure):
            _fields_=[('data',ct.c_void_p),('size',ct.c_uint32),('used',ct.c_uint32),
                ('user',ct.c_size_t),('flags',ct.c_uint32),('loops',ct.c_uint32),
                ('next',ct.c_void_p),('reserved',ct.c_size_t)]
        self.ct=ct
        self.Header=Header
        self.api=ct.WinDLL('winmm')
        handle=ct.c_void_p()
        fmt=struct.pack('<HHIIHHH',1,2,self.rate,self.rate*4,4,16,0)
        self._ok(self.api.waveOutOpen(ct.byref(handle),-1,fmt,0,0,0))
        self.device=handle

    def position(self):
        if not self.playing:return self.offset
        # MMTIME can report samples, bytes or milliseconds.
        pos=(self.ct.c_uint32*3)(2,0,0)
        self._ok(self.api.waveOutGetPosition(self.device,self.ct.byref(pos),self.ct.sizeof(pos)))
        return self.offset+pos[1]/{1:1000.,2:self.rate,4:4*self.rate}[pos[0]]

    def stop(self):
        if self.header is not None:
            self.api.waveOutReset(self.device)
            self.api.waveOutUnprepareHeader(self.device,self.ct.byref(self.header),self.ct.sizeof(self.header))
            self.header=None
        self.playing=False

    def close(self):
        self.stop()
        if self.device:
            self.api.waveOutClose(self.device)
            self.device=None
        self.samples=None

    def sync(self,t,running,jump=False):
        if not running or not self.enabled or self.failed:
            self.stop()
            self.offset=t
            return
        try:
            now=time.perf_counter()
            if self.playing and not jump and now<self.check_at:return
            self.check_at=now+.38
            if self.playing and abs(self.position()-t)<(.032 if jump else .155):return
            self.stop()
            if not self.device:self.open()
            start=max(0,int(t*self.rate))
            if start>=self.frames:return
            self.offset=start/self.rate
            ct=self.ct
            header=self.Header(ct.addressof(self.samples)+4*start,4*(self.frames-start))
            self._ok(self.api.waveOutPrepareHeader(self.device,ct.byref(header),ct.sizeof(header)))
            self.header=header
            self._ok(self.api.waveOutWrite(self.device,ct.byref(header),ct.sizeof(header)))
            self.playing=True
        except Exception as error:
            self.close()
            self.failed=True
            print(f'[ARES] Mission 00 audio unavailable. {error}')

class _FirstLanding:
    """Play authored 3D tracks in the main RTX viewport. Keep /World in place."""
    def __init__(self,swarm):
        self.s=swarm
        self.active=self.syncing=False
        self.elapsed=0.
        self.unveil=0.
        self.overlay=None
        self.old_camera=None
        self.stage=swarm.stage
        self.root=self.stage.GetPrimAtPath('/Mission00')
        self.cues=json.loads(self.root.GetAttribute('ares:phases').Get())
        self.end=self.root.GetAttribute('ares:duration').Get()
        self.activation=tuple(self.root.GetAttribute('ares:activation').Get() or ())
        self.audio=_LandingAudio()
        self.orbit_cam=None
        self.cutaway=False
        self.shells=None
        self.director=UsdGeom.Camera.Get(self.stage,_LANDING_CAM)
        self.orbit_path='/Mission00/InspectionCamera'
        self.set_scene(False)

    def set_scene(self,enabled):
        with Usd.EditContext(self.stage,Usd.EditTarget(self.s.layer)):
            world=UsdGeom.Imageable(self.stage.GetPrimAtPath('/World')).GetVisibilityAttr()
            movie=UsdGeom.Imageable(self.root).GetVisibilityAttr()
            with Sdf.ChangeBlock():
                if enabled:world.Set('invisible')
                else:world.Clear()
                movie.Set('inherited' if enabled else 'invisible')

    def build(self,host):
        import omni.ui as ui
        self.host=host
        with ui.VStack(visible=False) as overlay:
            self.overlay=overlay
            ui.Spacer(height=44)
            with ui.HStack(height=53):
                ui.Spacer(width=14)
                with ui.ZStack(width=325):
                    ui.Rectangle(style={"background_color":0xef251509,"border_radius":6})
                    with ui.VStack(spacing=1):
                        ui.Spacer(height=4)
                        ui.Label("    MISSION 00     /     The First Landing",height=22,style={"font_size":16,"color":0xff80bcff})
                        self.region=ui.Label("",height=19,style={"font_size":13,"color":0xffede1d0})
                        ui.Spacer(height=5)
                ui.Spacer()
                with ui.ZStack(width=253,height=40,visible=False) as inspect:
                    self.inspection=inspect
                    ui.Rectangle(style={"background_color":0xef251509,"border_radius":6})
                    with ui.HStack(spacing=5,height=32):
                        ui.Spacer(width=4)
                        ui.Label("360°",width=32,style={"font_size":13,"color":0xffd8ed7f})
                        self.orbit=ui.FloatSlider(min=-180.,max=180.,step=1.,format="%.0f",
                            tooltip="Turn around the current assembly, even while paused",
                            style={"background_color":0xff4b3628,"secondary_color":0xff5fbcf5,"border_radius":3})
                        self.orbit.model.add_value_changed_fn(self.turn_camera)
                        self.reset_angle=ui.Button("Reset view",width=93,style=self.s.btn,
                            clicked_fn=lambda:self.orbit.model.set_value(0.))
                        ui.Spacer(width=3)
                ui.Spacer(width=14)
            ui.Spacer()
            with ui.HStack(height=123):
                ui.Spacer()
                with ui.ZStack(width=608):
                    ui.Rectangle(style={"background_color":0xf426180a,"border_radius":7,"border_color":0x99726041,"border_width":1})
                    with ui.VStack(spacing=3):
                        ui.Spacer(height=4)
                        with ui.HStack(height=22):
                            ui.Spacer(width=14)
                            self.title=ui.Label("",style={"font_size":17,"color":0xfffbf4ea})
                            self.clock=ui.Label("",width=139,alignment=ui.Alignment.RIGHT_CENTER,style={"font_size":14,"color":0xffd8ed7f})
                            ui.Spacer(width=14)
                        with ui.HStack(height=18):
                            ui.Spacer(width=14)
                            self.note=ui.Label("",style={"font_size":13,"color":0xffe5d2bd})
                        with ui.HStack(height=14):
                            ui.Spacer(width=13)
                            self.scrub=ui.FloatSlider(min=0.,max=self.end,step=.1,format=" ",height=14,
                                tooltip="Seek anywhere in the first landing",
                                style={"background_color":0xff4b3628,"secondary_color":0xff5fbcf5,"border_radius":3})
                            self.scrub.model.add_value_changed_fn(self.drag)
                            ui.Spacer(width=13)
                        with ui.HStack(height=29,spacing=6):
                            ui.Spacer(width=7)
                            self.pause=ui.Button("Pause",width=80,style=self.s.btn,clicked_fn=self.toggle)
                            ui.Button("Replay",width=76,style=self.s.btn,clicked_fn=self.play)
                            self.next_button=ui.Button("Next phase",width=101,style=self.s.btn,clicked_fn=self.next)
                            self.sound_button=ui.Button("Mute",width=84,style=self.s.btn,clicked_fn=self.toggle_sound,
                                                        tooltip="Switch mission sound on or off")
                            ui.Spacer()
                            ui.Button("Back",width=63,style=self.s.btn,clicked_fn=self.cancel,
                                      tooltip="Return without resetting construction")
                            ui.Button("Skip to swarm",width=137,style=self.s.lit,clicked_fn=self.finish,
                                      tooltip="Start construction with the current workforce")
                            ui.Spacer(width=7)
                        ui.Spacer(height=4)
                ui.Spacer()
            ui.Spacer(height=18)
        with ui.ZStack(visible=False) as cover:
            self.cover=cover
            self.plate=ui.Rectangle()
            self.word=ui.Label("Swarm construction",alignment=ui.Alignment.CENTER,style={"font_size":31})
        self.alpha=-1

    def fade(self,a):
        k=round(255*max(0.,min(1.,a)))
        if k==self.alpha:return
        self.alpha=k
        self.cover.visible=k>0
        if k>0:
            self.plate.set_style({"background_color":(k<<24)|0x231508})
            self.word.set_style({"font_size":31,"color":(k<<24)|0xfff7e9})

    def play(self,*_):
        s=self.s
        s.walk.leave()
        if not self.active:
            self.old_camera=str(self.host.api.camera_path)
            self.previous=s.running or s.timeline.is_playing()
            state=getattr(builtins,_SLOT,None)
            crew=state.get('crew') if state else None
            self.paired=bool(crew and crew.window and crew.window.visible)
            s.run(False)
            self.active=True
            self.set_scene(True)
        self.unveil=0.
        self.host.standard.visible=False
        self.overlay.visible=True
        self.host.choose(_LANDING_CAM)
        s.running=True
        self.interval=s.last=None
        self.seek(0.)
        s.drawn=s.tick

    def toggle(self):
        self.s.running=not self.s.running
        self.interval=self.s.last=None
        self.audio.sync(self.elapsed,self.s.running,True)
        self.draw()

    def toggle_sound(self):
        self.audio.enabled=self.audio.failed or not self.audio.enabled
        self.audio.failed=False
        self.audio.sync(self.elapsed,self.s.running and self.active,True)
        self.draw()

    def turn_camera(self,*_):
        if not self.active:return
        import math
        visible=self.elapsed>=75.5
        self.inspection.visible=visible
        angle=self.orbit.model.get_value_as_float()
        if not visible and angle:
            self.orbit.model.set_value(0.)
            return
        if not angle and self.orbit_cam is None:return
        cut=False
        with Usd.EditContext(self.stage,Usd.EditTarget(self.s.layer)):
            if angle:
                if self.orbit_cam is None:
                    self.orbit_cam=UsdGeom.Camera.Define(self.stage,self.orbit_path)
                # Evaluate the exact USD lens and look-at distance for the current frame.
                frame=Usd.TimeCode(self.elapsed*self.stage.GetTimeCodesPerSecond())
                camera=self.director.GetCamera(frame)
                up=Gf.Vec3d(0,0,1)
                matrix=camera.transform
                forward=matrix.TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized()
                aim=matrix.ExtractTranslation()+forward*camera.focusDistance
                offset=Gf.Rotation(up,angle).TransformDir(matrix.ExtractTranslation()-aim)
                k=math.sin(math.radians(angle)*.5)**2
                offset[2]+=k*max(0.,.68*math.hypot(offset[0],offset[1])-offset[2])
                if offset[1]>0. and aim[1]<-11.82 and aim[1]+offset[1]>-11.78:
                    factor=(-11.78-aim[1])/offset[1]
                    offset[0]*=factor
                    offset[1]*=factor
                    offset[2]=max(offset[2],2.77*k)
                eye=aim+offset
                cut=self.elapsed>121.42 and min(eye[1],aim[1])<-39.97 and offset[1]<.62*abs(offset[0])+.24
                camera.focalLength*=offset.GetLength()/max(.01,camera.focusDistance)
                camera.focusDistance=offset.GetLength()
                camera.transform=Gf.Matrix4d(1.).SetLookAt(eye,aim,up).GetInverse()
                self.orbit_cam.SetFromCamera(camera,Usd.TimeCode.Default())
            if cut!=self.cutaway:
                if self.shells is None:
                    self.shells=[UsdGeom.Imageable(pr).GetVisibilityAttr() for pr in Usd.PrimRange(self.root)
                                 if pr.GetName().startswith("FreightShell_")]
                with Sdf.ChangeBlock():
                    for attribute in self.shells:
                        if cut:attribute.Set("invisible")
                        else:attribute.Clear()
                self.cutaway=cut
                self.reset_angle.text="Cutaway · reset" if cut else "Reset view"
        path=self.orbit_path if angle else _LANDING_CAM
        if str(self.host.api.camera_path)!=path:self.host.api.camera_path=path

    def cue(self):
        return max(i for i,v in enumerate(self.cues) if v[0]<=self.elapsed)

    def next(self):
        i=self.cue()+1
        if i<len(self.cues):self.seek(self.cues[i][0])

    def drag(self,model):
        if not self.syncing and self.active:self.seek(model.get_value_as_float())

    def draw(self):
        i=self.cue()
        _,name,where,note=self.cues[i]
        if self.elapsed>=62.7:
            n=sum(sec<=self.elapsed for sec in self.activation)
            where+=f"     |     {n:02d} / 12 ONLINE"
        sound='Retry audio' if self.audio.failed else ('Mute' if self.audio.enabled else 'Sound on')
        if self.sound_button.text!=sound:self.sound_button.text=sound
        def stamp(t):return f"{int(t)//60:02d}:{int(t)%60:02d}"
        for widget,value in ((self.pause,'Pause' if self.s.running else 'Resume'),
                    (self.title,f"{i+1:02d} / {len(self.cues):02d}     {name}"),(self.region,'     '+where),
                    (self.note,note),(self.clock,stamp(self.elapsed)+'   /   '+stamp(self.end))):
            if widget.text!=value:widget.text=value
        self.next_button.enabled=i<len(self.cues)-1
        self.syncing=True
        try:self.scrub.model.set_value(self.elapsed)
        finally:self.syncing=False
        self.fade(ease(self.end-1.15,self.end-.13,self.elapsed) if self.s.running else 0.)

    def seek(self,t,*,tick=False):
        self.elapsed=max(0.,min(t,self.end))
        if self.elapsed>=self.end:
            self.finish()
            return
        s=self.s
        s.timeline.set_current_time(self.elapsed)
        s.timeline.commit()
        s.last_seek=s.timeline.get_current_time()
        self.turn_camera()
        self.audio.sync(self.elapsed,s.running and self.active,not tick)
        self.draw()

    def leave(self):
        if not self.active:return
        self.orbit.model.set_value(0.)
        self.audio.close()
        self.active=False
        self.set_scene(False)
        self.overlay.visible=False
        self.host.standard.visible=True
        self.fade(0.)
        s=self.s
        s.running=self.previous
        s.last=None
        s.pending=True
        s.timeline.set_current_time(s.t)
        s.timeline.commit()
        s.last_seek=s.timeline.get_current_time()

    def cancel(self):
        self.leave()
        self.host.choose(self.old_camera if self.stage.GetPrimAtPath(self.old_camera) else '/World/RenderCam')
        if self.paired:show_crew()

    def finish(self):
        self.leave()
        self.s.focus(0)
        self.s.replay()
        self.unveil=1.22
        self.fade(1.)

    def advance(self,now):
        s=self.s
        if s.timeline.is_playing():
            s.timeline.pause()
            s.timeline.commit()
            s.running=True
            s.last=None
        if s.running and (s.tick!=s.drawn or s.frame_ref is None):
            s.drawn=s.tick
            if s.last is not None:
                dt=min(1./16,max(0.,now-s.last))
                self.interval=dt if self.interval is None else .76*self.interval+.24*dt
                self.seek(self.elapsed+self.interval,tick=True)
            if self.active:s.last=now

    def reveal(self,now):
        if self.unveil<=0.:return
        last=getattr(self,'last_fade',now-.01)
        self.unveil=max(0.,self.unveil-max(0.,min(.04,now-last)))
        self.last_fade=now
        self.fade(ease(0.,.92,self.unveil))



_WORK_LAYER=_SWARM_DIR/"WorkAreas.usdc"
_WORK_CAM=_ZONE+"Work/"

class _WorkAreas:
    """Inspect one operation without advancing or resetting the construction clock."""
    labels=("Wall","Spire","Bio-pods")
    names=("Regolith wall","Solar spire","Bio-pod airlock")
    views=("Guide","Crew","Hands")
    cuts=(0.,6.,12.,17.,24.)
    tasks=(
        (("Grip","Collect a printed block","Both hands close around the handles. Hydraulic jaws carry the block's weight."),
         ("Transfer","Move to the wall","The lift clears the rover bed and slides the block along the transfer rails."),
         ("Seat","Interlock the course","The crew lowers the block onto the two alignment keys in the course below."),
         ("Weld","Fuse the joint","The left hand braces the block while the right wrist laser seals the lower seam.")),
        (("Capture","Grip the mirror frame","The engineers grip both handles to keep their fingers off the mirror surface."),
         ("Hoist","Raise the carriage","The platform rises by one tier as the engineers level each solar concentrator."),
         ("Align","Dock the mirror","Both hands guide the hexagonal frame onto the rack as the docking gap closes."),
         ("Lock","Secure the central hub","The right hand turns the lock 90 degrees. Six lights confirm the connection.")),
        (("Pick up","Lift the cartridge","Both hands grip the side handles and lift the cartridge clear of its cradle."),
         ("Align","Line up the ports","The technician guides the cartridge over the open inlet on the oxygen manifold."),
         ("Seal","Seat the cartridge","The cartridge slides into the lower socket. The upper coupling seals it in place."),
         ("Test","Open the flow valve","The right hand turns the valve as the technician watches the fill gauge.")),
        (("Check","Inspect the console","The support technician checks the status of the nearby workstations."),
         ("Select","Select the channel","The left hand holds the rail while the right hand grips the selector."),
         ("Adjust","Set the control","The technician turns the selector to the operating mark."),
         ("Confirm","Check the setting","The latch seats and the indicator lights confirm the setting.")))
    def __init__(self,swarm):
        self.s=swarm
        self.active=self.syncing=False
        self.overlay=self.layer=None
        self.elapsed=0.
        self.zone=self.shot=0
        self.unit=3
        self.tour=False
        self.screen_action=None
        self.shade=0

    def play_button(self,width):
        import omni.ui as ui
        return ui.Button("Play All",width=width,style=self.s.lit,clicked_fn=self.play_all,
                         tooltip="Full-screen tour  /  Wall, Spire, Bio-pods  /  72 seconds")

    def shortcuts(self):
        import omni.ui as ui
        for j,name in enumerate(self.labels):
            ui.Spacer(width=5)
            ui.Button(name,width=(68,68,86)[j],style=self.s.btn,
                      clicked_fn=lambda z=j:self.open(z),tooltip="Walkthrough  /  "+self.names[j])
        ui.Spacer(width=5)
        self.play_button(91)

    def build(self,host):
        import omni.ui as ui
        self.host=host
        self.zones,self.numbers,self.shots,self.steps,self.pins=[],[],[],[],[]
        card={"background_color":0xf523160b,"border_radius":7,
              "border_width":1,"border_color":0x99594536}
        ivory={"font_size":15,"color":0xfff8f1e8}
        teal={"font_size":14,"color":0xffe8d775}
        soft={"font_size":14,"color":0xffebded0}
        self.selected=[{"Button":{"background_color":color,"border_radius":4},
                        "Button:hovered":{"background_color":0xffecfaff},
                        "Button.Label":{"color":0xff1f130b,"font_size":14}}
                       for color in (0xff77b7ff,0xff59dcff,0xffadeda1)]
        with ui.ZStack(visible=False) as self.overlay:
            # Cover only the rendered scene during the two camera handoffs.
            self.dip=ui.Rectangle(visible=False,opaque_for_mouse_events=False)
            with ui.ZStack() as self.markers:
                for i in range(10):
                    # Placer stretches its immediate child to the viewport.
                    # Constrain the interactive hit area to the ID badge.
                    with ui.Placer(stable_size=True,draggable=False,visible=False) as tag:
                        with ui.VStack():
                            with ui.HStack(height=23):
                                pin=ui.Button("",width=32,opaque_for_mouse_events=True,style=self.s.btn,clicked_fn=lambda k=i:self.pick(k))
                                ui.Spacer()
                            ui.Spacer()
                    self.pins.append((tag,pin))
            with ui.VStack():
                ui.Spacer(height=42)
                with ui.HStack(height=75):
                    ui.Spacer(width=12)
                    with ui.ZStack(width=610,opaque_for_mouse_events=True):
                        ui.Rectangle(style=card)
                        with ui.VStack(spacing=4):
                            ui.Spacer(height=3)
                            with ui.HStack(height=29,spacing=5):
                                ui.Spacer(width=6)
                                self.title=ui.Label("",style=ivory)
                                for i,name in enumerate(self.labels):
                                    self.zones.append(ui.Button(name,width=(69,69,88)[i],style=self.s.btn,
                                        clicked_fn=lambda k=i:self.open(k),tooltip=self.names[i]+" walkthrough"))
                                ui.Spacer(width=3)
                                ui.Button("Site cam",width=73,style=self.s.btn,
                                          clicked_fn=lambda:self.host.choose(_ZONE+self.s.shots[self.zone+1]),
                                          tooltip="Return to this area's original construction camera")
                                ui.Button("Core",width=57,style=self.s.btn,clicked_fn=lambda:self.exit(4),
                                          tooltip="Open Camera 06 for the two command units")
                                ui.Button("Swarm",width=75,style=self.s.btn,clicked_fn=lambda:self.exit(0),
                                          tooltip="Return to your construction progress")
                                ui.Spacer(width=6)
                            with ui.HStack(height=25,spacing=5):
                                ui.Spacer(width=6)
                                self.unit_label=ui.Label("",width=105,style=teal)
                                for i in range(10):
                                    self.numbers.append(ui.Button("",width=40,style=self.s.btn,
                                        clicked_fn=lambda k=i:self.pick(k)))
                                ui.Spacer()
                                self.hint=ui.Label("",width=0,style=soft,alignment=ui.Alignment.RIGHT_CENTER)
                                ui.Spacer(width=6)
                            ui.Spacer(height=3)
                    ui.Spacer()
                ui.Spacer()
                with ui.HStack(height=145):
                    ui.Spacer()
                    with ui.ZStack(width=610,opaque_for_mouse_events=True):
                        ui.Rectangle(style=card)
                        with ui.VStack(spacing=4):
                            ui.Spacer(height=3)
                            with ui.HStack(height=19):
                                ui.Spacer(width=12)
                                self.cue=ui.Label("",style=ivory)
                                self.reading=ui.Label("",width=139,style=teal,alignment=ui.Alignment.RIGHT_CENTER,
                                    tooltip="Simulated measurements from the selected unit's work cycle")
                                self.clock=ui.Label("",width=105,style=soft,alignment=ui.Alignment.RIGHT_CENTER)
                                ui.Spacer(width=12)
                            with ui.HStack(height=20):
                                ui.Spacer(width=12)
                                self.note=ui.Label("",style=soft)
                                ui.Spacer(width=12)
                            with ui.HStack(height=25,spacing=5):
                                ui.Spacer(width=6)
                                for i in range(4):
                                    self.steps.append(ui.Button("",style=self.s.btn,
                                        clicked_fn=lambda k=i:self.start(k)))
                                ui.Spacer(width=6)
                            with ui.HStack(height=13):
                                ui.Spacer(width=11)
                                self.scrub=ui.FloatSlider(min=0.,max=self.cuts[-1],step=.02,format=" ",
                                    tooltip="Drag to pause and inspect this operation",
                                    style={"background_color":0xff504132,"secondary_color":0xffd5c868,"border_radius":3})
                                self.scrub.model.add_value_changed_fn(self.drag)
                                ui.Spacer(width=11)
                            with ui.HStack(height=30,spacing=5):
                                ui.Spacer(width=6)
                                self.play_button(88)
                                for i,label in enumerate(self.views):
                                    self.shots.append(ui.Button(label,style=self.s.btn,clicked_fn=lambda k=i:self.camera(k),
                                        tooltip=("Follow the assembly","Select a numbered robot in the crew",
                                                 "Follow the hands and tool contact")[i]))
                                ui.Spacer(width=6)
                                self.pause=ui.Button("Pause",style=self.s.btn,clicked_fn=self.toggle)
                                ui.Button("Replay",style=self.s.btn,clicked_fn=self.replay,
                                          tooltip="Restart the 24-second guided operation for this unit")
                                ui.Spacer(width=6)
                            ui.Spacer(height=3)
                    ui.Spacer()
                ui.Spacer(height=14)

    def _present(self,crew):
        import omni.appwindow
        from omni.kit.actions.core import get_action_registry
        window=omni.appwindow.get_default_app_window()
        full=window.is_fullscreen()
        hidden=self.host.settings.get("/app/window/hideUi")
        # Camera 06 owns a borderless window with a floating dual-view panel.
        # Hand it to the main viewport without resizing the swapchain twice.
        inherited=bool(crew and crew.fullscreen_owner)
        if crew and crew.window:
            crew.fullscreen_owner=None
            crew.window.visible=False
        if self.host.settings.get("/app/window/displayModeLock") or (full and not inherited):
            action=None if hidden else "toggle_ui"
        elif hidden:
            if not full:
                window.set_fullscreen(True)
                self.screen_action="window"
            return
        else:
            action="toggle_fullscreen"
        if action:
            get_action_registry().execute_action("omni.kit.ui.actions",action,True)
            self.screen_action=action

    def restore_screen(self):
        action,self.screen_action=self.screen_action,None
        if not action:return
        import omni.appwindow
        from omni.kit.actions.core import get_action_registry
        window=omni.appwindow.get_default_app_window()
        if action=="window":
            if window.is_fullscreen():window.set_fullscreen(False)
        elif self.host.settings.get("/app/window/hideUi"):
            get_action_registry().execute_action("omni.kit.ui.actions",action,False)

    def play_all(self,*_):
        self.open(0,tour=True)

    def open(self,zone,*,tour=False):
        s=self.s
        if not self.active:
            # The regular build layer remains composed. The stronger clip
            # replaces just the moving operators, workpieces and tools.
            if self.layer is None:
                self.layer=Sdf.Layer.FindOrOpen(_WORK_LAYER.as_posix())
            if not self.layer:raise RuntimeError("Missing ARES_RTX/Swarm/WorkAreas.usdc")
            s.landing.leave()
            s.landing.unveil=0.
            s.landing.fade(0.)
            self.native=s.timeline.is_playing()
            self.previous=s.running
            s.run(False)
            state=getattr(builtins,_SLOT,None)
            crew=state.get("crew") if state else None
            self._present(crew)
            s.layer.subLayerPaths.insert(0,self.layer.identifier)
            self.active=True
            self.host.standard.visible=False
            self.overlay.visible=True
        elif not self.host.settings.get("/app/window/hideUi"):
            # A user can leave full screen with F11 and start another tour.
            self._present(None)
        self.tour=tour
        self._section(zone)

    def _section(self,zone):
        s=self.s
        self.zone=zone
        self.ids=[i+1 for i,role in enumerate(_ROLE_ORDER[:s.units]) if role=="ABC"[zone]]
        self.tint=self.selected[zone]
        self.title.text=(f'{zone+1} / {len(self.labels)}    {self.labels[zone]}' if self.tour
                         else f'{"ABC"[zone]}   /   {self.names[zone]}')
        for i,b in enumerate(self.zones):b.set_style(self.tint if i==zone else s.btn)
        self.tracks=[s.stage.GetPrimAtPath(_WORK_CAM+f'Unit{u:02d}/Guide') for u in self.ids]
        self.pin_tracks=[p.GetAttribute('ares:pin') for p in self.tracks]
        # The two command benches share the bio-pod apron. Their cyan
        # markers open the existing dual feed without changing squad sizes.
        self.command=[]
        if zone==2:
            self.command=[p for root in s.apron[:2] for p in Usd.PrimRange(root)
                          if p.IsA(UsdGeom.Xform) and p.GetName()=='Head']
            camera=UsdGeom.Camera.Get(s.stage,_WORK_CAM+'Crew2').GetCamera(0.).frustum
            self.project=camera.ComputeViewMatrix()*camera.ComputeProjectionMatrix()
        self.unit=(16,13,12)[zone]
        self.replay()

    def leave(self):
        if not self.active:return
        s=self.s
        self.active=False
        self.tour=False
        self.overlay.visible=False
        self.host.standard.visible=True
        self.host.api.camera_path=_ZONE+"Swarm"
        self.tracks=self.pin_tracks=self.command=[]
        self.metric=None
        s.layer.subLayerPaths.remove(self.layer.identifier)
        s.running=self.previous
        s.drawn=s.tick
        s.last=None
        s.pending=False
        s.timeline.set_current_time(s.t)
        if self.native:s.timeline.play()
        s.timeline.commit()
        s.last_seek=s.timeline.get_current_time()
        s.choose(_ZONE+"Swarm")
        self.restore_screen()

    def exit(self,zone):
        if zone==4:return self.to_crew(True)
        self.leave()

    def to_crew(self,build=False):
        # Never retire the instancer layer, resize the swapchain and wake two
        # suspended RTX targets in the same frame. First return to the main
        # view and give Hydra time to present the restored site.
        import omni.kit.app
        s=self.s
        self.leave()
        start=s.tick
        async def present():
            app=omni.kit.app.get_app()
            for i in range(90):
                await app.next_update_async()
                state=getattr(builtins,_SLOT,None)
                if not state or state.get("swarm") is not s or self.active or s.landing.active:return
                if str(self.host.api.camera_path)!=_ZONE+"Swarm":return
                if i>=10 and (s.frame_ref is None or s.tick-start>=5):break
            if build:s.focus(4)
            else:show_crew()
        return asyncio.ensure_future(present())

    def camera(self,shot):
        self.shot=shot
        unit=self.ids.index(self.unit)
        self.metric=self.tracks[unit].GetAttribute('ares:metric')
        support=self.unit>16
        self.unit_label.text=('Support' if support else 'Unit')+f'   {self.unit:02d}'
        self.actions=self.tasks[3 if support else self.zone]
        for i,(b,(tag,pin)) in enumerate(zip(self.numbers,self.pins)):
            b.visible=i<len(self.ids)
            tag.visible=b.visible and shot==1
            if b.visible:
                u=self.ids[i]
                for button in (b,pin):
                    button.text=f'{u:02d}'
                    button.tooltip=('Support console' if u>16 else self.names[self.zone])+f'  /  Unit {u:02d}'
                    button.set_style(self.tint if u==self.unit else self.s.btn)
        for i in range(len(self.command)):
            tag,pin=self.pins[len(self.ids)+i]
            tag.visible=shot==1
            pin.text=f'0{i+1}'
            pin.tooltip="Command  /  Open the two fusion-core benches"
            pin.set_style(self.s.lit)
        self.markers.visible=shot==1
        self.hint.text=("" if len(self.ids)>6 else "Pick a badge to follow" if shot==1 else "Select a unit")
        for i,b in enumerate(self.shots):b.set_style(self.s.lit if i==shot else self.s.btn)
        name="Follow" if shot==0 and self.picked else self.views[shot]
        path=_WORK_CAM+(f'Crew{self.zone}' if shot==1 else f'Unit{self.unit:02d}/{name}')
        self.host.api.camera_path=path
        self.step=-1
        self.s.last=None
        self.draw()

    def pick(self,k):
        if not self.active:return
        if k>=len(self.ids):
            if k<len(self.ids)+len(self.command):self.exit(4)
            return
        self.unit=self.ids[k]
        self.picked=True
        self.camera(2 if self.shot==2 else 0)

    def position_pins(self,frame):
        # The viewport fits its render texture inside a resizable Kit panel.
        # Project the baked head targets through the same letterbox.
        w,h=self.overlay.computed_width,self.overlay.computed_height
        if w<=0 or h<=0:return
        rw,rh=self.host.api.resolution
        aspect=rw/max(1,rh)
        dx,dy=min(w,h*aspect),min(h,w/max(.01,aspect))
        used=[]
        points=[track.Get(frame) for track in self.pin_tracks]
        if self.command:
            cache=UsdGeom.XformCache(Usd.TimeCode(frame))
            for head in self.command:
                p=cache.GetLocalToWorldTransform(head).ExtractTranslation()+Gf.Vec3d(0.,0.,.246)
                x,y,_=self.project.Transform(p)
                points.append((.5+.5*x,.5-.5*y))
        for (tag,_),(u,v) in zip(self.pins,points):
            x=w*.5+(u-.5)*dx
            y=h*.5+(v-.5)*dy-14
            y=min(h-175,max(133 if x<650 else 58,y))
            while y>154 and any(abs(x-a)<35 and abs(y-b)<24 for a,b in used):
                y-=25
            used.append((x,y))
            tag.offset_x=round(x-16)
            tag.offset_y=round(y-12)

    def replay(self):
        self.picked=False
        self.elapsed=0.
        self.camera(0)
        self.start(0)

    def start(self,i):
        self.s.running=True
        self.s.last=None
        self.s.drawn=self.s.tick
        self.interval=None
        self.seek(self.cuts[i])

    def toggle(self):
        if self.elapsed>=self.cuts[-1]:
            if self._has_next():
                self._section(self.zone+1)
                return
            self.replay()
            return
        self.s.running=not self.s.running
        self.interval=self.s.last=None
        self.draw()

    def drag(self,model):
        if self.active and not self.syncing:
            self.s.running=False
            self.s.last=None
            self.seek(model.get_value_as_float())

    def _has_next(self):
        return self.tour and self.zone+1<len(self.labels)

    def _transition(self,t):
        # A short eased dip masks the camera change without pausing RTX.
        # Leave paused frames unobscured for manual inspection.
        edge=self.cuts[-1]-t if self._has_next() else 1.
        if self.tour and self.zone:edge=min(t,edge)
        u=min(1.,max(0.,(.40-edge)/.32)) if self.s.running else 0.
        shade=round(255*u*u*(3.-2.*u))
        if shade!=self.shade:
            self.shade=shade
            self.dip.visible=shade>0
            if shade:self.dip.set_style({"background_color":(shade<<24)|0x231508})


    def draw(self):
        t=self.elapsed
        self._transition(t)
        frame=t*self.s.stage.GetTimeCodesPerSecond()
        step=min(3,bisect.bisect_right(self.cuts,t)-1)
        if self.step!=step:
            self.step=step
            self.cue.text=f'{self.unit:02d}   /   {self.actions[step][1]}'
            self.note.text=self.actions[step][2]
            for i,b in enumerate(self.steps):
                b.text=f'0{i+1}    {self.actions[i][0]}'
                b.set_style(self.tint if step==i else self.s.btn)
        for widget,value in ((self.reading,self.metric.Get(frame) or ""),
                             (self.clock,f'{self.zone*24+t:04.1f} / 72 s' if self.tour else f'{t:04.1f} / 24 s'),
                             (self.pause,'Pause' if self.s.running else 'Next' if t>=24 and self._has_next()
                              else 'Restart' if t>=24 else 'Resume')):
            if widget.text!=value:widget.text=value
        self.syncing=True
        try:self.scrub.model.set_value(t)
        finally:self.syncing=False
        if self.shot==1:self.position_pins(frame)

    def seek(self,t):
        self.elapsed=max(0.,min(t,self.cuts[-1]))
        s=self.s
        if self.elapsed>=self.cuts[-1] and not self._has_next():s.running=False
        s.timeline.set_current_time(self.elapsed)
        s.timeline.commit()
        s.last_seek=s.timeline.get_current_time()
        self.draw()

    def advance(self,now):
        s=self.s
        if s.timeline.is_playing():
            s.timeline.pause()
            s.timeline.commit()
            s.running=True
            s.last=None
        if s.running and (s.tick!=s.drawn or s.frame_ref is None):
            s.drawn=s.tick
            # Keep a single live USD layer and a single playback clock for
            # all three shots. Only advance after the viewport presents.
            if self._has_next() and self.elapsed>=self.cuts[-1]:
                self._section(self.zone+1)
                return
            if s.last is not None:
                dt=min(1./16,max(0.,now-s.last))
                self.interval=dt if self.interval is None else .75*self.interval+.25*dt
                self.seek(self.elapsed+self.interval)
            s.last=now
        elif not s.running:
            t=s.timeline.get_current_time()
            if s.last_seek is not None and abs(t-s.last_seek)>.001:self.seek(t)
            elif self.shot==1:self.position_pins(self.elapsed*s.stage.GetTimeCodesPerSecond())


class _Swarm:
    """Control one native USD clock. Retain Kit's normal Play and scrubbing."""
    def __init__(self,stage,timeline):
        self.stage,self.timeline=stage,timeline
        self.layer=Sdf.Layer.CreateAnonymous('ares_construction.usda')
        self.layer.timeCodesPerSecond=self.layer.framesPerSecond=FPS
        self.layer.subLayerPaths=[_FIELD.as_posix(),_LANDING_FILE.as_posix()]
        stage.GetSessionLayer().subLayerPaths.insert(0,self.layer.identifier)
        self.host=None
        self.running=False
        self.on_site=False
        self.pending=False
        self.t=min(_SECONDS,max(0.,timeline.get_current_time()))
        self.units=16
        self.speed=1.45
        self.last=self.stamp=None
        self.tick=self.drawn=0
        self.frame_ref=None
        self.last_seek=None
        self.original_time=timeline.get_current_time()
        self.title=self.finance=self.bar=self.go=self.deploy=self.summary=None
        self.zone_buttons=[]
        self.crew=stage.GetPrimAtPath('/World/'+BOTS)
        self.ops=stage.GetDefaultPrim().GetAttribute('annual_opex_aed')
        self.apron=[stage.GetPrimAtPath(f'/World/{BOTS}/Technician_{i:02d}') for i in range(1,25)]
        self.shots=('Swarm','Builders','Spire','BioPods')
        self.zone=0
        self.motion_size=None
        self.landing=_FirstLanding(self)
        self.walk=_WorkAreas(self)
        self.configure(16)

    def configure(self,n):
        n=max(16,min(24,int(n)))
        self.units=n
        self.speed=1+(n-6)*PLAN['speedPerUnit']
        self.squads=[_ROLE_ORDER[:n].count(code) for code in 'ABCD']
        with Usd.EditContext(self.stage,Usd.EditTarget(self.layer)):
            for k,prim in enumerate(self.apron[16:],16):
                UsdGeom.Imageable(prim).GetVisibilityAttr().Set('inherited' if k<n else 'invisible')
            self.crew.GetAttribute('units').Set(n)
            self.crew.GetAttribute('ares:constructionSpeed').Set(self.speed)
            # Match the web scenario. Incremental licensing is attributed
            # to the robotic subsystem. All other subsystem values stand.
            self.crew.GetAttribute(FIELDS[3]).Set(1e6*(4.5+PLAN['earth']*(self.speed-1)))
            self.ops.Set(1e6*(OPS+PLAN['fleetOps']*(n-2)))
        self.cap=self.income=0.
        for name in ACCOUNTS:
            p=self.stage.GetPrimAtPath('/World/'+name)
            self.cap+=p.GetAttribute(FIELDS[0]).Get()*p.GetAttribute('units').Get()
            self.income+=p.GetAttribute(FIELDS[3]).Get()
        net=self.income-self.ops.Get()
        self.years=f'{self.cap/net:.2f} yr' if net>0 else 'n/a'
        self.refresh(True)

    def build(self,host):
        import omni.ui as ui
        self.host=host
        self.original_camera=str(host.api.camera_path) if host.api else None
        if host.api:self.frame_ref=host.api.subscribe_to_frame_change(self.new_frame)
        self.btn={"Button":{"background_color":0xff483626,"border_radius":4},
                  "Button:hovered":{"background_color":0xff76573c},
                  "Button:pressed":{"background_color":0xff966836},
                  "Button.Label":{"color":0xfffff3da,"font_size":13}}
        self.lit={"Button":{"background_color":0xffe8d775,"border_radius":4},
                  "Button:hovered":{"background_color":0xffffefab},
                  "Button.Label":{"color":0xff201810,"font_size":13}}
        with ui.HStack(height=5):
            ui.Spacer(width=12)
            with ui.ZStack(width=436,height=139) as card:
                self.card=card
                ui.Rectangle(style={"background_color":0xf224160a,"border_radius":6,
                     "border_color":0x996c5540,"border_width":1})
                with ui.VStack(spacing=4):
                    ui.Spacer(height=2)
                    with ui.HStack(height=18):
                        ui.Spacer(width=10)
                        self.title=ui.Label('',style={"color":0xfffff1df,"font_size":14})
                        self.summary=ui.Label('',width=145,alignment=ui.Alignment.RIGHT_CENTER,
                                        style={"color":0xffd9f783,"font_size":14})
                        ui.Spacer(width=10)
                    with ui.HStack(height=5):
                        ui.Spacer(width=10)
                        with ui.ZStack():
                            ui.Rectangle(style={"background_color":0xff534232,"border_radius":2})
                            self.bar=ui.Rectangle(width=1,style={"background_color":0xffb3ed51,"border_radius":2})
                        ui.Spacer(width=10)
                    with ui.HStack(height=23,spacing=4):
                        ui.Spacer(width=5)
                        for i,name in enumerate(('All','A  Wall','B  Spire','C  Bio-pods','D  Core')):
                            self.zone_buttons.append(ui.Button(name,clicked_fn=lambda k=i:self.focus(k),
                                width=(45,80,82,109,85)[i],style=self.btn,
                                tooltip=('Swarm overview','Regolith wall and pressure arch','Solar-thermal mirror array',
                                         'Bio-pod installation and manifold checks','Dual fusion-core assembly')[i]))
                        ui.Spacer(width=4)
                    with ui.HStack(height=27,spacing=4):
                        ui.Spacer(width=5)
                        ui.Button('Reset / Replay Construction',width=189,style=self.btn,clicked_fn=self.replay)
                        self.deploy=ui.Button('Deploy Full 24-Humanoid Swarm',width=224,style=self.lit,clicked_fn=self.full)
                        ui.Spacer()
                    with ui.HStack(height=24,spacing=4):
                        ui.Spacer(width=5)
                        self.go=ui.Button("Play",width=65,style=self.btn,clicked_fn=self.toggle)
                        ui.Button("-",width=24,style=self.btn,clicked_fn=lambda:self.configure(self.units-1),tooltip="Remove one unit, minimum 16")
                        ui.Button("+",width=24,style=self.btn,clicked_fn=lambda:self.configure(self.units+1),tooltip="Add one unit, maximum 24")
                        self.finance=ui.Label("",style={"color":0xffefe4d1,"font_size":13},
                            tooltip="Illustrative CapEx and simple payback. Licensing revenue scales with build speed.")
                        ui.Spacer(width=4)
                    ui.Spacer(height=2)
            ui.Spacer()
        with ui.HStack(height=26) as mini:
            self.mini=mini
            ui.Spacer(width=12)
            self.open_button=ui.Button("Swarm construction",width=278,style=self.btn,clicked_fn=self.show)
            ui.Spacer()
        ui.Spacer(height=5)
        with ui.HStack(height=28):
            ui.Spacer(width=12)
            ui.Button("Mission 00  -  The First Landing",width=278,style=self.lit,clicked_fn=self.landing.play,
                      tooltip="Earth launch, ARES-01 survey and cargo delivery")
            ui.Spacer(width=6)
            self.walk.play_button(152)
            ui.Spacer()
        self.refresh(True)

    def new_frame(self,*_):
        self.tick+=1

    def refresh(self,force=False):
        if self.title is None:return
        import omni.ui as ui
        percent=min(100,int(self.t*100/_SECONDS+.00001))
        stamp=(percent,int(10*self.t),self.units,self.running,self.timeline.is_playing(),self.on_site,self.zone)
        if not force and stamp==self.stamp:return
        self.stamp=stamp
        self.card.visible=self.on_site
        self.mini.visible=not self.on_site
        self.title.text=f'HABITAT ASSEMBLY   {percent:3d}%   /   TIER {min(8,int(self.t/10.5)+1)}/8'
        self.summary.text=f'{self.units} HUMANOIDS'
        self.bar.width=ui.Percent(max(.12,100*self.t/_SECONDS))
        self.finance.text=f'{self.speed:.2f}x   |   CapEx  AED {self.cap/1e6:.1f}M   |   Payback  {self.years}'
        self.deploy.text='24 deployed   /   Replay' if self.units==24 else 'Deploy Full 24-Humanoid Swarm'
        self.go.text='Replay' if percent==100 else 'Pause' if self.running or self.timeline.is_playing() else 'Play'
        self.open_button.text=f'Swarm construction   /   {percent}%    /    {self.units} units'
        if force:
            for i,b in enumerate(self.zone_buttons):
                b.set_style(self.lit if i==self.zone else self.btn)
                if i:b.text=('','A  Wall','B  Spire','C  Bio-pods','D  Core')[i]+'  '+str(self.squads[i-1])

    def choose(self,path):
        self.on_site=path.startswith(_ZONE)
        if self.on_site:self.zone=self.shots.index(path.split('/')[-1])
        self.refresh(True)

    def focus(self,k):
        if k in (1,2,3):
            self.walk.open(k-1)
            return
        if k==4:
            show_crew()
            state=getattr(builtins,_SLOT)
            crew=state.get("crew")
            if crew and crew.ready:crew.select(4)
            elif crew:crew.start_task=True
            return
        self.host.choose(_ZONE+self.shots[k])

    def show(self,*_):
        self.focus(0)
        if self.t<_SECONDS and not self.timeline.is_playing():self.run(True)

    def run(self,enabled):
        if self.timeline.is_playing():
            self.timeline.pause()
            self.timeline.commit()
            self.t=min(_SECONDS,self.timeline.get_current_time())
        self.running=enabled
        self.drawn=self.tick
        self.last=None
        self.refresh(True)

    def toggle(self):
        if self.t>=_SECONDS:self.replay()
        else:self.run(not (self.running or self.timeline.is_playing()))

    def replay(self):
        self.run(True)
        self.t=0.
        self.pending=True
        self.refresh(True)

    def full(self):
        restart=self.units==24 or self.t>=_SECONDS
        self.configure(24)
        if restart:self.replay()
        else:self.run(True)

    def initial(self):
        if self.timeline.is_playing():return
        self.t=.68*_SECONDS
        self.pending=True
        self.advance(False)
        self.refresh(True)

    def advance(self,paired):
        now=time.perf_counter()
        if self.walk.active:
            self.walk.advance(now)
            return
        if self.landing.active:
            self.landing.advance(now)
            return
        self.landing.reveal(now)
        native=self.timeline.is_playing()
        if native:
            self.t=min(_SECONDS,max(0.,self.timeline.get_current_time()))
            self.pending=self.running=False
            self.last=None
        elif self.running and (paired or self.tick!=self.drawn or self.frame_ref is None):
            self.drawn=self.tick
            if self.last is not None:
                # No jumps after shader compilation, a resize or minimization.
                dt=max(0.,min(1./16,now-self.last))
                self.t=min(_SECONDS,self.t+self.speed*dt)
                if self.t>=_SECONDS:self.running=False
                self.pending=True
            self.last=now
        elif not self.running and not self.pending:
            self.t=min(_SECONDS,max(0.,self.timeline.get_current_time()))
        if not paired and self.pending:
            self.timeline.set_current_time(self.t)
            self.timeline.commit()
            self.last_seek=self.timeline.get_current_time()
            self.pending=False
        self.refresh()

    def budget(self,moving):
        # Supersample the worksite at 900p in motion and resolve at the
        # user's original size on hold. Never resize a custom render target.
        api=self.host.api if self.host else None
        if not api or api.fill_frame:return
        if moving and (self.on_site or self.landing.active or self.walk.active):
            if self.motion_size is None and tuple(api.resolution)==(1920,1080):
                self.motion_size=tuple(api.resolution)
                api.resolution=(1600,900)
        elif self.motion_size is not None:
            if tuple(api.resolution)==(1600,900):api.resolution=self.motion_size
            self.motion_size=None

    def destroy(self):
        self.frame_ref=None
        self.landing.audio.close()
        import omni.usd
        attached=omni.usd.get_context().get_stage()==self.stage
        if attached and self.last_seek is not None and not self.timeline.is_playing() and abs(self.last_seek-self.timeline.get_current_time())<.001:
            self.timeline.set_current_time(self.original_time)
            self.timeline.commit()
        session=self.stage.GetSessionLayer()
        if self.layer.identifier in session.subLayerPaths:session.subLayerPaths.remove(self.layer.identifier)
        self.host=None


class _FlightHUD:
    def __init__(self,stage,swarm):
        self.swarm=swarm
        import carb
        import omni.ui as ui
        from omni.kit.viewport.utility import get_active_viewport_window
        from omni.kit.menu.utils import add_menu_items,MenuItemDescription
        self.stage=stage
        self.settings=carb.settings.get_settings()
        self.saved={key:self.settings.get(key) for key in _RTX}
        self.window=get_active_viewport_window()
        self.api=self.window.viewport_api if self.window else None
        self.original=self.api.render_mode if self.api else None
        # Suppress only the photographic obstructions in the main ARES
        # viewport. Preserve all original values for detach and stage change.
        # The Isaac 5.1 default 720p render target visibly softens the lattice
        # and stencils in a large viewport. Preserve user-defined sizes.
        self.viewport_size=None
        self.transport_state=None
        self.quality_before=self.settings.get("/rtx/post/dlss/execMode")
        if self.api and not self.api.fill_frame and tuple(self.api.resolution)==(1280,720):
            self.viewport_size=(1280,720)
            self.api.resolution=(1920,1080)
        self.guides={}
        if self.api:
            keys=["/app/viewport/show/lights","/app/viewport/show/camera"]
            keys.extend(f"/persistent/app/viewport/{self.api.id}/{guide}/visible"
                        for guide in ("guide/grid","scene/lights","scene/cameras"))
            self.guides={key:self.settings.get(key) for key in keys}
            for key in keys:self.settings.set_bool(key,False)
        self.lines=[]
        self.last=-1.
        self.hud=None
        for key,value in _RTX.items(): self.settings.set(key,value)
        if self.api:
            self.api.render_mode="PathTracing"
            self.hud=self.window.get_frame("ARES-DXB | Flight telemetry")
            with self.hud:
                with ui.ZStack():
                    with ui.VStack() as self.standard:
                        ui.Spacer(height=44)
                        self.strip("scene",self.api)
                        ui.Spacer(height=5)
                        swarm.build(self)
                        ui.Spacer()
                        self.strip("crew",self.api)
                        ui.Spacer(height=16)
                    swarm.landing.build(self)
                    swarm.walk.build(self)
        self.members={p.GetName():p for p in stage.GetPrimAtPath("/World/"+BOTS).GetChildren()
                      if p.GetName().startswith("Technician_")}
        self.fingers=[]
        for root in swarm.apron[:2]:
            for p in Usd.PrimRange(root):
                if p.GetName().endswith(("Thumb3","Index3","Middle3","Ring3","Little3")):
                    self.fingers.append(p.GetAttribute("xformOp:rotateXYZ"))
        items=[MenuItemDescription(name=label,onclick_fn=lambda *_,p=path:self.choose(p))
               for label,path in _CAMERAS]
        items.append(MenuItemDescription(name="06  Dual technician close-up",onclick_fn=lambda *_:show_crew()))
        items.append(MenuItemDescription(name="Swarm construction",onclick_fn=swarm.show))
        items.append(MenuItemDescription(name="Play All - Wall, Spire, Bio-pods",onclick_fn=swarm.walk.play_all))
        for i,label in enumerate(swarm.walk.labels):
            items.append(MenuItemDescription(name=label+" walkthrough",onclick_fn=lambda *_,z=i:swarm.walk.open(z)))
        items.append(MenuItemDescription(name="Mission 00 - The First Landing",onclick_fn=swarm.landing.play))
        self.menu=[MenuItemDescription(name="ARES cameras",sub_menu=items)]
        add_menu_items(self.menu,"Window")
        self.refresh()

    def transport(self,moving,paired):
        # A renderer transition is expensive. Do it once per transport change.
        # Camera 06 has its own motion/hold controller for the shared renderer.
        state="crew" if paired else "motion" if moving else "still"
        if state==self.transport_state or not self.api:return
        prev=self.transport_state
        self.transport_state=state
        dlss="/rtx/post/dlss/execMode"
        spp="/rtx/pathtracing/spp"
        if prev=="motion" and self.settings.get(dlss)==2 and self.quality_before is not None:
            self.settings.set_int(dlss,self.quality_before)
        if prev=="still" and self.settings.get(spp)==4:
            self.settings.set_int(spp,_RTX[spp])
        if paired:return
        if moving:
            self.quality_before=self.settings.get(dlss)
            if self.quality_before is not None:self.settings.set_int(dlss,2)  # DLSS Quality
            if self.api.render_mode!="RealTimePathTracing":self.api.render_mode="RealTimePathTracing"
        else:
            if self.api.render_mode!="PathTracing":self.api.render_mode="PathTracing"
            if self.settings.get(spp)==_RTX[spp]:self.settings.set_int(spp,4)

    def strip(self,role,api):
        import omni.ui as ui
        with ui.HStack(height=26):
            ui.Spacer(width=12)
            with ui.ZStack(width=436 if role=="crew" else 416,height=26):
                ui.Rectangle(style={"background_color":0xe322160a,"border_radius":5,
                                    "border_color":0x925f5243,"border_width":1})
                label=ui.Label("",alignment=ui.Alignment.CENTER,
                    style={"color":0xffefe0c8 if role=="scene" else 0xffd9f783,"font_size":13})
                self.lines.append((role,api,label))
            ui.Spacer()

    def choose(self,path):
        self.swarm.walk.leave()
        state=getattr(builtins,_SLOT,None)
        if state and state.get("crew") and state["crew"].window:
            state["crew"].window.visible=False
        if self.api and self.stage.GetPrimAtPath(path):
            if path!=_LANDING_CAM:self.swarm.landing.leave()
            self.api.camera_path=path
            self.swarm.choose(path)

    def refresh(self):
        now=time.perf_counter()
        if now-self.last<.45: return
        self.last=now
        gravity=UsdPhysics.Scene.Get(self.stage,"/World/Mars_Physics").GetGravityMagnitudeAttr().Get()
        rec=self.stage.GetPrimAtPath("/World/"+BIO).GetAttribute(FIELDS[2]).Get()
        active=sum(bool(p) and p.IsActive() and UsdGeom.Imageable(p).ComputeVisibility()!="invisible"
                   for p in self.members.values())
        ok=bool(self.members) and len(self.fingers)==20 and len(self.members)==24 and all(a and a.GetNumTimeSamples()>0 for a in self.fingers)
        status="OK" if ok else "CHECK"
        for role,api,label in self.lines:
            mode=api.render_mode or self.settings.get("/rtx/rendermode")
            title={"PathTracing":"RTX Path Tracing","RealTimePathTracing":"RTX Real-Time 2.0",
                   "RaytracedLighting":"RTX Real-Time"}.get(mode,str(mode))
            msg=(f"SCENE: ares_dxb_2050.usd  |  {title}  |  GRAVITY: {gravity:.2f} m/s²"
                 if role=="scene" else f"HUMANOIDS: {active} ACTIVE  |  FINGER ARTICULATION: {status}  |  O2 RECOVERY: {rec:g}%")
            if label.text!=msg:label.text=msg

    def destroy(self):
        from omni.kit.menu.utils import remove_menu_items
        remove_menu_items(self.menu,"Window")
        self.swarm.walk.restore_screen()
        self.transport(False,True)
        self.swarm.budget(False)
        # A temporary camera cannot remain bound after its overlay goes away.
        if self.api and str(self.api.camera_path).startswith((_ZONE,"/Mission00/")):
            old=self.swarm.original_camera
            self.api.camera_path=old if old and old.startswith('/') and self.stage.GetPrimAtPath(old) and not old.startswith(_ZONE) else "/World/RenderCam"
        if self.api and self.viewport_size and not self.api.fill_frame and tuple(self.api.resolution)==(1920,1080):
            self.api.resolution=self.viewport_size
        self.lines.clear()
        if self.hud:self.hud.clear()
        if self.api and self.original and self.api.render_mode in ("PathTracing","RealTimePathTracing"):
            self.api.render_mode=self.original
        for k,v in self.guides.items():
            if self.settings.get(k) is False:
                if v is None:self.settings.destroy_item(k)
                else:self.settings.set(k,v)
        for k,v in self.saved.items():
            if self.settings.get(k)==_RTX[k]:
                if v is None:self.settings.destroy_item(k)
                else:self.settings.set(k,v)
        self.stage=self.api=self.window=self.hud=None

class _CrewReplay:
    """One independent Kit timeline shared by two native RTX viewports."""
    title="ARES-DXB 2050   |   Camera 06   -   Humanoids"
    labels=("Full demo","Walk","Gesture","Fingers","Build Task")
    motion_scale=.78

    def __init__(self):
        self.start_task=False
        self.name=f"ARES_Crew_{id(self):x}"
        self.views=[]
        self.buttons=[]
        self.cameras=[]
        self.context=self.timeline=self.window=self.menu=None
        self.mode=0
        self.elapsed=0.
        self.finished=False
        self.drawn=(5,5)
        self.playing=True
        self.active=None
        self.last=None
        self.interval=None
        self.refining=False
        self.main_view=None
        self.main_timeline=None
        self.suspended=False
        self.frames=[0,0]
        self.frame_refs=[]
        self.live=True
        self.realtime=False
        self.hud=getattr(builtins,_SLOT)["flight"]
        self.dlss_before=None
        if self.hud.settings.get("/rtx-transient/post/dlss/supported") and self.hud.settings.get("/rtx/post/aa/op")==3:
            self.motion_scale=.90
        # Optional local diagnostics report delivered RTX frames, not UI ticks.
        self.report_at=time.perf_counter()+5 if os.getenv("ARES_CAMERA_STATS")=="1" else None
        self.fullscreen_owner=None
        self.layout_size=None
        self.hold_since=None
        self.views_idle=False
        self.closed=False
        self.ready=False

    async def open(self,source):
        import omni.timeline
        import omni.usd
        from omni.kit.viewport.utility import get_active_viewport
        from omni.kit.menu.utils import add_menu_items,MenuItemDescription
        self.main_timeline=omni.timeline.get_timeline_interface()
        self.main_view=get_active_viewport()
        self.context=omni.usd.create_context(self.name)
        self.timeline=omni.timeline.get_timeline_interface(self.name)
        self.context.set_timeline(self.name)
        ok,reason=await self.context.new_stage_async()
        if self.closed: return
        if not ok: raise RuntimeError(str(reason))
        stage=self.context.get_stage()
        stage.GetRootLayer().subLayerPaths=[_FUSION.as_posix(),STAGE_FILE.as_posix()]
        UsdGeom.SetStageMetersPerUnit(stage,1)
        UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
        stage.SetTimeCodesPerSecond(FPS)
        stage.SetStartTimeCode(0)
        stage.SetEndTimeCode(FPS*DURATION)
        self.timeline.set_time_codes_per_second(FPS)
        self.timeline.set_start_time(0.)
        self.timeline.set_end_time(DURATION)
        # Broad cool fill for the face and small joints in the sunset shadows.
        fill=UsdLux.DistantLight.Define(stage,"/ARES_Camera_06/Softbox")
        fill.CreateAngleAttr(28.)
        fill.CreateIntensityAttr(820.)
        fill.CreateColorAttr(Gf.Vec3f(.72,.87,1.))
        fill.AddRotateXYZOp().Set(Gf.Vec3f(65,-16,9))
        # Counter the large difference in exposure on the two walking lanes.
        key=UsdLux.DistantLight.Get(stage,"/World/Sunset")
        key.GetIntensityAttr().Set(1620.)
        key.GetColorAttr().Set(Gf.Vec3f(1.,.88,.79))
        key.GetAngleAttr().Set(11.)
        bounce=UsdLux.DistantLight.Define(stage,"/ARES_Camera_06/Bounce")
        bounce.CreateAngleAttr(48.)
        bounce.CreateIntensityAttr(420.)
        bounce.CreateColorAttr(Gf.Vec3f(.69,.85,1.))
        bounce.AddRotateXYZOp().Set(Gf.Vec3f(0,76,12))
        self.cameras=[_TechnicianCamera(stage,i) for i in range(2)]
        # The original reach correction and fusion keys are baked together.
        self._sample((1.,1.))
        self._build()
        self.menu=[MenuItemDescription(name="ARES Camera 06 - Humanoids",onclick_fn=self.show)]
        add_menu_items(self.menu,"Window")
        self.show()
        self.ready=True
        if self.start_task:self.select(4)
        self._draw()

    def _delivered(self,index):
        def tick(*_):self.frames[index]+=1
        return tick

    def _build(self):
        import omni.ui as ui
        from omni.kit.widget.viewport import ViewportWidget
        self.window=ui.Window(self.title,visible=False)
        # A cached UI frame would keep the first texture when the robots move.
        self.window.raster_policy=self.window.frame.raster_policy=ui.RasterPolicy.NEVER
        self.window.frame.set_style({
            "Rectangle":{"background_color":0xff22170f},
            "Label":{"color":0xfff7eee5,"font_size":16},
            "Button":{"background_color":0xff493524,"border_radius":5,"margin":1},
            "Button:hovered":{"background_color":0xff69543e},
            "Button:pressed":{"background_color":0xff866346},
            "Button.Label":{"font_size":16,"color":0xfff9f5ea}})
        with self.window.frame:
            with ui.ZStack():
                ui.Rectangle()
                with ui.VStack(spacing=0):
                    with ui.HStack(height=51,spacing=8):
                        ui.Spacer(width=10)
                        ui.Label("CAM 06",width=76,style={"color":0xff5bdafa,"font_size":17})
                        ui.Label("Command   /   Fusion core",style={"font_size":16})
                        with ui.VStack(width=114):
                            ui.Spacer()
                            self.mission_button=ui.Button("Mission 00",height=34,clicked_fn=self.hud.swarm.landing.play,
                                   tooltip="The First Landing  |  Earth to Mars, survey, cargo and swarm",style=self.hud.swarm.lit)
                            ui.Spacer()
                        with ui.VStack(width=99):
                            ui.Spacer()
                            self.swarm_button=ui.Button("Swarm",height=34,clicked_fn=self.hud.swarm.show,
                                 tooltip="Return to all four construction squads and the live worksite",
                                 style=self.hud.swarm.lit)
                            ui.Spacer()
                        with ui.VStack(width=126):
                            ui.Spacer()
                            self.live_button=ui.Button("RTX Live  On",height=34,clicked_fn=self.toggle_live,
                                tooltip="RTX Real-Time 2.0 for motion. Switch off for path tracing. Pause to refine a still.")
                            ui.Spacer()
                        for i,label in enumerate(self.labels):
                            with ui.VStack(width=(96,69,82,78,103)[i]):
                                ui.Spacer()
                                self.buttons.append(ui.Button(label,height=34,
                                                    clicked_fn=lambda mode=i:self.select(mode)))
                                ui.Spacer()
                        with ui.VStack(width=75):
                            ui.Spacer()
                            ui.Button("Replay",height=34,clicked_fn=lambda:self.select(self.mode))
                            ui.Spacer()
                        with ui.VStack(width=83):
                            ui.Spacer()
                            self.pause=ui.Button("Pause",height=34,clicked_fn=self.toggle)
                            ui.Spacer()
                        ui.Spacer(width=10)
                    with ui.ZStack(height=35):
                        ui.Rectangle(style={"background_color":0xff352618})
                        with ui.HStack(spacing=8):
                            ui.Spacer(width=11)
                            self.step=ui.Label("",width=151,style={"color":0xffd9f783,"font_size":15})
                            self.cue=ui.Label("",style={"color":0xfff4e9dd,"font_size":16})
                            self.range_text=ui.Label("",width=342,alignment=ui.Alignment.RIGHT_CENTER,
                                style={"color":0xffefe0c8,"font_size":14})
                            ui.Spacer(width=13)
                    with ui.HStack(spacing=3):
                        for i,cam in enumerate(self.cameras):
                            with ui.ZStack():
                                self.views.append(ViewportWidget(usd_context_name=self.name,
                                    hydra_engine_options={"is_async":False,"is_async_low_latency":False},
                                    camera_path=str(cam.cam.GetPath()),resolution="fill_frame"))
                                api=self.views[-1].viewport_api
                                api.resolution_scale=self.motion_scale
                                self.frame_refs.append(api.subscribe_to_frame_change(self._delivered(i)))
                                with ui.VStack():
                                    ui.Spacer(height=12)
                                    with ui.HStack(height=29):
                                        ui.Spacer(width=12)
                                        with ui.ZStack(width=134):
                                            ui.Rectangle(style={"background_color":0xe423180e,"border_radius":4})
                                            ui.Label(f"Technician  0{i+1}",alignment=ui.Alignment.CENTER,
                                                     style={"font_size":15})
                                        ui.Spacer()
                                        if not i:
                                            self.hud.swarm.walk.shortcuts()
                                            ui.Spacer(width=12)
                                    ui.Spacer()
                    with ui.ZStack(height=3):
                        ui.Rectangle(style={"background_color":0xff56412a})
                        self.progress=ui.Rectangle(width=1,style={"background_color":0xff5bdafa})
                    with ui.HStack(height=32):
                        self.hud.strip("scene",self.views[0].viewport_api)
                        self.hud.strip("crew",self.views[1].viewport_api)
                        self.build_text=ui.Label("",width=245,alignment=ui.Alignment.CENTER,
                                    style={"color":0xffd9f783,"font_size":14})
        self.window.set_visibility_changed_fn(self._visibility)

    def toggle_live(self):
        self.live=not self.live
        self.live_button.text="RTX Live  On" if self.live else "RTX Live  Off"
        self.live_button.set_style({"Button":{"background_color":0xff685227 if self.live else 0xff493524}})

    def _quality(self,active):
        # RTX settings are shared by viewports. Restore the prior AA setting
        # on pause/hide, and avoid repeated switches on focus changes.
        settings=self.hud.settings
        spp="/rtx/pathtracing/spp"
        if not self.playing and self.window.visible and not self.closed:
            if not self.refining and settings.get(spp)==_RTX[spp]:
                settings.set_int(spp,4)
                self.refining=True
        elif self.refining:
            if settings.get(spp)==4:settings.set_int(spp,_RTX[spp])
            self.refining=False
        realtime=active and self.live
        if realtime==self.realtime:return
        # Avoid restarting the DLSS pass on camera cuts. Only change the
        # upscaler preset for moving ARES shots and restore it on exit.
        key="/rtx/post/dlss/execMode"
        if realtime:
            if settings.get("/rtx-transient/post/dlss/supported") and settings.get("/rtx/post/aa/op")==3:
                self.dlss_before=settings.get(key)
                self.motion_scale=.90
                settings.set_int(key,2)
        elif self.dlss_before is not None:
            if settings.get(key)==2:settings.set_int(key,self.dlss_before)
            self.dlss_before=None
        mode="RealTimePathTracing" if realtime else "PathTracing"
        for view in self.views:
            api=view.viewport_api
            api.resolution_scale=self.motion_scale if realtime else 1.
            if api.render_mode!=mode:api.render_mode=mode
        self.realtime=realtime
        # Wait for a fresh frame from both lenses after the renderer changes.
        self.drawn=tuple(max(old,new) for old,new in zip(self.drawn,self.frames))
        self.last=None


    def _set_budget(self,active):
        # Never suspend a different renderer or a viewport the user disabled.
        # This is scoped to the foreground replay and never writes USD settings.

        if self.suspended==active: return

        if active:
            v=self.main_view
            try:
                if not v or v.usd_context_name or not v.updates_enabled: return
                v.updates_enabled=False
            except ReferenceError:
                self.main_view=None
                return
            self.suspended=True
            # Preserve the RTX light transport settings in the replay.
        else:

            self.suspended=False
            try:
                self.main_view.updates_enabled=True
            except ReferenceError:
                self.main_view=None

    def _set_idle(self,idle):
        if idle==self.views_idle: return
        for view in self.views: view.viewport_api.updates_enabled=not idle
        self.views_idle=idle

    def _fit_panel(self):
        # Kit reports workspace coordinates in UI points, including the menu.
        # The swapchain can resize several updates after entering fullscreen.
        import omni.ui as ui
        from omni.kit.mainwindow import get_main_window
        width=ui.Workspace.get_main_window_width()
        height=ui.Workspace.get_main_window_height()
        main=get_main_window()
        menu=main.get_main_menu_bar() if main else None
        top=max(24.,menu.computed_height) if menu and menu.visible else 0.
        size=(width,height,top)
        if size==self.layout_size or width<=0 or height<=top or self.window.docked:return
        self.layout_size=size
        self.window.position_x,self.window.position_y=0.,top
        self.window.width,self.window.height=width,height-top

    def _restore_window(self):
        app_window=self.fullscreen_owner
        self.fullscreen_owner=self.layout_size=None
        if app_window and app_window.is_fullscreen():
            app_window.set_fullscreen(False)

    def _visibility(self,visible):
        self.last=self.hold_since=None
        if not visible:
            self._quality(False)
            self._set_budget(False)
            self._restore_window()
        self._set_idle(not visible)

    def show(self,*_):
        if self.hud.swarm.walk.active:return self.hud.swarm.walk.to_crew()
        if self.window:
            # The F11 action also hides custom panels. Change only the native
            # window mode, once on entry, and leave the other cameras alone.
            import omni.appwindow
            app_window=omni.appwindow.get_default_app_window()
            if (app_window and not app_window.is_fullscreen()
                    and not self.hud.settings.get("/app/window/displayModeLock")):
                app_window.set_fullscreen(True)
                self.fullscreen_owner=app_window
            self.layout_size=None
            self.window.visible=True
            self._fit_panel()
            self.window.focus()

    def select(self,mode):
        self.mode=mode
        self.elapsed=0.
        self.finished=False
        self.playing=True
        self.pause.text="Pause"
        self.pause.enabled=True
        self.last=self.hold_since=None
        self._set_idle(False)
        self._draw()

    def toggle(self):
        if self.finished:
            self.select(self.mode)
            return
        self.playing=not self.playing
        self.pause.text="Pause" if self.playing else "Resume"
        self.last=self.hold_since=None
        self._set_idle(False)

    def _sample(self,aspects):
        core=self.mode==4 or (self.mode==0 and self.elapsed>=14.4)
        if core:
            seconds=self.elapsed-(14.4 if self.mode==0 else 0.)
            t=_CORE_START+seconds
        else:
            phase,waist,close=_shot(self.mode,self.elapsed)
            t=phase-OFFSET
        self.timeline.set_current_time(t)
        # This is the private replay timeline on Kit's main thread. Commit the
        # seek before sampling so the HUD and lenses use the same USD pose.
        self.timeline.commit()
        cache=UsdGeom.XformCache(Usd.TimeCode(self.timeline.get_current_time()*FPS))
        if core:
            self.gaps=[_fusion_shot(cam,cache,seconds,aspects[i]) for i,cam in enumerate(self.cameras)]
            return
        for i,cam in enumerate(self.cameras):
            cam.track(cache,phase+i*_lead(phase),aspects[i],waist,close[i])
        self.gaps=[round((tip-goal).GetLength()*1000) for tip,goal in
                   (_readout(cache,cam.joints) for cam in self.cameras)]

    def _draw(self):
        import omni.ui as ui
        self.sizes=tuple(view.viewport_api.resolution for view in self.views)
        self._sample([w/h if w>1 and h>1 else 1. for w,h in self.sizes])
        duration=_LENGTHS[self.mode]
        self.progress.width=ui.Percent(100*self.elapsed/duration)
        cue=self.mode or (1 if self.elapsed<4.35 else 2 if self.elapsed<8.95 else 3 if self.elapsed<14.4 else 4)
        caption=("Compare footfalls and opposing arm swings.",
                 "Follow each technician's gaze to the raised forearm.",
                 "Align the index finger with the forearm beacon.","")[cue-1]
        label=(f"{cue:02d} / 04   " if self.mode==0 else "")+self.labels[cue].upper()
        metric="TIP TO TARGET"
        if cue==4:
            t=self.elapsed-(14.4 if self.mode==0 else 0.)
            metric="TIP TO SEAM"
            if t<2.52:caption="Calibrate the hologram and align the two core cartridges."
            elif t<5.36:caption="Seat the fusion cartridges and lock the retaining clamps."
            elif t<9.77:
                label=f"LASER   /   {round(38+5*sin(5*t))} W"
                caption="Weld the regolith joints and trace the microcircuits."
            else:
                a,b,c,d=self.hud.swarm.squads
                caption=f"Power-up signal sent   /   A  {a} builders     B  {b} solar     C  {c} bio-pods"
            if self.finished:label="CORE ONLINE"
        elif self.finished:
            caption=("End of walk. Replay the stride or select Gesture." if cue==1 else
                     "The aim is to stop 20 mm from the target on the left forearm.")
            if cue!=1 and self.gaps==[20,20]:
                caption="Both fingertips are 20 mm from the centers of their targets."
        info=f"{metric}     01   {self.gaps[0]:4d} mm       02   {self.gaps[1]:4d} mm"
        if self.range_text.text!=info:self.range_text.text=info
        if self.cue.text!=caption:self.cue.text=caption
        if self.step.text!=label:self.step.text=label
        if self.active!=self.mode:
            self.active=self.mode
            for n,b in enumerate(self.buttons):
                chosen=n==self.mode
                b.set_style({"Button":{"background_color":0xff5bdafa if chosen else 0xff493524},
                             "Button:hovered":{"background_color":0xff92e8ff if chosen else 0xff69543e},
                             "Button.Label":{"color":0xff20170d if chosen else 0xfff9f5ea}})

    def update(self):
        if not self.ready or not self.window.visible:return
        self._fit_panel()
        swarm=self.hud.swarm
        msg=f"HABITAT  {int(100*swarm.t/_SECONDS+1e-5)}%     |     {swarm.units} UNITS"
        if self.build_text.text!=msg:self.build_text.text=msg
        now=time.perf_counter()
        # Hold only the obscured background render, never the main clock. Changing
        # UI focus must never restart the denoiser or swap a renderer mid-shot.
        self._set_budget(not self.views_idle and (self.window.focused or (self.layout_size and not self.window.docked and self.window.width>=self.layout_size[0]-2)))
        self._quality(self.playing and self.window.visible)
        if self.playing:
            if self.report_at is not None and now>=self.report_at:
                rates=[round(v.viewport_api.frame_info.get("fps",0),1) for v in self.views]
                print("ARES Camera 06",self.labels[self.active],"RTX FPS",rates,
                      "background held",self.suspended)
                self.report_at=now+4
            # Do not run the clock while the renderer is compiling or repeat a
            # source step on every UI tick. Both lenses advance on one clock.
            if any(cur<=prev for cur,prev in zip(self.frames,self.drawn)):
                return
            self.drawn=tuple(self.frames)
            if self.last is not None:
                dt=min(1./18,max(0.,now-self.last))
                self.interval=dt if self.interval is None else .7*self.interval+.3*dt
                self.elapsed+=self.interval
            else:self.interval=None
            self.last=now
            duration=_LENGTHS[self.mode]
            if self.elapsed>=duration:
                self.elapsed=duration
                self.playing=False
                self.finished=True
                self.pause.text="Hold"
                self.pause.enabled=False
                self.hold_since=None
        else:
            if self.sizes==tuple(v.viewport_api.resolution for v in self.views):
                if self.hold_since is None:
                    self.hold_since=now
                    self.held_frames=tuple(self.frames)
                count=27 if self.refining else 99
                if all(cur-start>=count for cur,start in zip(self.frames,self.held_frames)):
                    self._set_idle(True)
                return
            self.hold_since=None
            self._set_idle(False)
        self._draw()

    def destroy(self):
        import omni.timeline
        import omni.usd
        if self.closed: return
        self.closed=True
        self.ready=False
        self._quality(False)
        self._set_budget(False)
        self._restore_window()
        self.frame_refs.clear()
        self.main_view=self.main_timeline=None
        if self.menu:
            from omni.kit.menu.utils import remove_menu_items
            remove_menu_items(self.menu,"Window")
            self.menu=None
        if self.window:
            self.window.set_visibility_changed_fn(None)
            for v in self.views: v.destroy()
            self.views.clear()
            self.window.destroy()
            self.window=None
            self.buttons.clear()
            self.progress=self.pause=self.cue=self.range_text=self.step=self.live_button=None
        self.cameras.clear()
        if self.context:
            if self.context.get_stage(): self.context.close_stage()
            omni.usd.destroy_context(self.name)
            self.context=None
        if self.timeline:
            self.timeline=None
            omni.timeline.destroy_timeline(self.name)

def show_crew():
    """Open or restore the dockable Camera 06 panel in the current ARES session."""
    import omni.usd
    state=getattr(builtins,_SLOT,None)
    if not state: raise RuntimeError("Call attach_live() on the ARES stage first.")
    if state["swarm"].walk.active:return state["swarm"].walk.to_crew()
    if state["swarm"].landing.active:
        state["swarm"].landing.leave()
        state["flight"].choose("/World/RenderCam")
    if state.get("crew"):
        state["crew"].show()
        return state["opening"]
    crew=state["crew"]=_CrewReplay()
    async def build():
        try:
            await crew.open(omni.usd.get_context().get_stage())
        except Exception:
            state["crew"]=None
            crew.destroy()
            raise
    state["opening"]=asyncio.ensure_future(build())
    return state["opening"]


# The private session sublayer never overwrites the user's authored transforms.
# A persistent reference survives Script Editor namespace changes and re-runs.
_SLOT="_ares_dxb_2050_subscription"

def stop_live():
    state=getattr(builtins,_SLOT,None)
    if state is None: return
    state["subscription"]=None
    if state.get("opening") and not state["opening"].done():
        state["opening"].cancel()
    if state.get("crew"):
        state["crew"].destroy()
    if state.get("flight"):state["flight"].destroy()
    if state.get("swarm"):state["swarm"].destroy()
    layer,session=state["layer"],state["session"]
    if layer.identifier in session.subLayerPaths:
        session.subLayerPaths.remove(layer.identifier)
    delattr(builtins,_SLOT)

def attach_live(show_panel=True):
    import omni.kit.app
    import omni.timeline
    import omni.usd
    context=omni.usd.get_context()
    stage=context.get_stage()
    if not stage or not stage.GetPrimAtPath("/World/"+ROVERS+"/Rover_01"):
        raise RuntimeError("Open ARES_DXB_2050_Habitat.usda before attaching.")
    stop_live()
    session=stage.GetSessionLayer()
    layer=Sdf.Layer.CreateAnonymous("ares_motion.usda")
    timeline=omni.timeline.get_timeline_interface()
    bindings=[]
    for p in recipe():
        # The timeline samples the articulated child joints directly.
        if not p.motion or p.motion[0] in ("layer","joint"): continue
        prim=stage.GetPrimAtPath("/World/"+p.path)
        if not prim: continue
        move=prim.GetAttribute("xformOp:translate") if p.motion[0] in ("bot","rover","head","tip") else None
        turn=prim.GetAttribute("xformOp:rotateY" if p.motion[0]=="wheel" else "xformOp:rotateZ")
        # Do not replace an authored track with session-layer defaults every
        # frame. That put the wheels and their suspension on different clocks.
        if move and move.GetNumTimeSamples():move=None
        if turn and turn.GetNumTimeSamples():turn=None
        if move or turn:bindings.append((p,move,turn))
    if bindings:session.subLayerPaths.insert(0,layer.identifier)
    state=dict(layer=layer,session=session,subscription=None,active=False)
    state["swarm"]=swarm=_Swarm(stage,timeline)
    setattr(builtins,_SLOT,state)
    try:
        state["flight"]=_FlightHUD(stage,swarm)
    except Exception:
        stop_live()
        raise
    def update(event):
        if context.get_stage()!=stage:
            if getattr(builtins,_SLOT,None) is state: stop_live()
            return
        crew=state.get("crew")
        paired=bool(crew and crew.ready and crew.window.visible)
        moving=timeline.is_playing()
        swarm.advance(paired)
        swarm.budget((moving or swarm.running) and not paired)
        state["flight"].transport(moving or swarm.running or swarm.landing.active,paired)
        if crew:crew.update()
        state["flight"].refresh()
        if not bindings:return
        if not moving:
            if state["active"]:
                layer.Clear()
                state["active"]=False
            return
        state["active"]=True
        t=timeline.get_current_time()%DURATION
        with Usd.EditContext(stage, Usd.EditTarget(layer)):
            for p,move,turn in bindings:
                pos,angle=motion(p,t)
                if move: move.Set(Gf.Vec3d(*pos))
                if turn: turn.Set(angle)
    stream=omni.kit.app.get_app().get_update_event_stream()
    state["subscription"]=stream.create_subscription_to_pop(update,name="ARES-DXB 2050 | Kinematic patrol")
    if show_panel:
        swarm.initial()
        show_crew()
    print_space_venture_roi_report(stage)
    return state["subscription"]

def launch_in_kit():
    import omni.usd
    import omni.kit.app
    async def open_scene():
        if not STAGE_FILE.exists(): generate()
        ok,reason=await omni.usd.get_context().open_stage_async(str(STAGE_FILE))
        if not ok: raise RuntimeError(str(reason))
        await omni.kit.app.get_app().next_update_async()
        attach_live(show_panel=False)
        getattr(builtins,_SLOT)["swarm"].initial()
        try:
            from omni.kit.viewport.utility import get_active_viewport
            viewport=get_active_viewport()
            if viewport: viewport.camera_path="/World/RenderCam"
        except ImportError:
            pass
        await show_crew()
        print("ARES-DXB 2050 ready. Camera 06 is live. Choose Mission 00 for the first landing or Swarm for construction.")
    return asyncio.ensure_future(open_scene())

if __name__=="__main__":
    if "omni.kit.app" in sys.modules:
        launch_in_kit()
    else:
        parser=argparse.ArgumentParser(description=TITLE)
        parser.add_argument("--sync-web",action="store_true",help="Also refresh the embedded project model")
        generate(parser.parse_args().sync_web)
