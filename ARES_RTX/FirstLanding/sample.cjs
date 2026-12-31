// Offline bridge. Node reads only the shipped Three.js bundle and the Mission 00 factory.
// Run via author.py. No JavaScript runtime is used by Isaac Sim at playback.
'use strict';
const fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../../index.html'),'utf8');
const root=html.indexOf('id="three-bundle"'),start=html.indexOf('>',root)+1;
const T={};new Function('exports','module',html.slice(start,html.indexOf('</script>',start)))(T,{exports:T});
const factory=html.slice(html.indexOf('// BEGIN MISSION 00'),html.indexOf('// END MISSION 00'));
const ds=html.indexOf('>',html.indexOf('id="ares-scene"'))+1;
const links=JSON.parse(html.slice(ds,html.indexOf('</script>',ds))).groups.filter(p=>p.motion?.[0]==='joint'&&p.path.includes('Technician_01/'));
function rig(index,base){
 const parents=new Map(),bone={},joints=[];
 for(const p of links){
   const j=new T.Bone();j.name=p.motion[2];j.position.set(...p.pos);
   (parents.get(p.path.slice(0,p.path.lastIndexOf('/')))||base).add(j);
   bone[j.name]=j;joints.push(j);parents.set(p.path,j)
 }
 return {base,joints,bone}
}
const model=new Function(factory+'\nreturn createLanding;')()(T,rig);
const {camera,scene,cues,coat,duration}=model,dir=process.argv[2];
const lumps=fs.openSync(path.join(dir,'mesh.bin'),'w');
let offset=0;
function binary(a){const ref=[offset,a.byteLength];fs.writeSync(lumps,a);offset+=a.byteLength;return ref}
const objects=[],groups=[],paths=new Map([[scene,'/Mission00']]);
function register(node,isCamera=false){
 const name=isCamera?'FlightCamera':node.name;
 const url=(paths.get(node.parent)||'/Mission00')+'/'+name+(isCamera?'':'_'+groups.length);
 const obj={name,url,isCamera,phase:node.userData.flow,unit:node.userData.unit,joint:node.userData.flightJoint,parts:[],channels:{}};
 for(const mesh of node.children)if(mesh.isMesh){
   const {position,normal,color}=mesh.geometry.attributes;
   const idx=Int32Array.from(mesh.geometry.index.array);
   obj.parts.push({mat:mesh.name,st:mesh.geometry.attributes.uv?binary(mesh.geometry.attributes.uv.array):null,xyz:binary(position.array),n:binary(normal.array),rgb:binary(color.array),idx:binary(idx)});
 }
 paths.set(node,url);groups.push(obj);objects.push(node)
}
register(camera,true);scene.traverse(child=>{if(child.isGroup||child.userData.flightJoint)register(child)});
// Animate the gas itself in Kit. Deform the two co-axial boundaries along the
// nozzle direction, recording only intervals while the engine is firing.
function sampleJet(node,track,frame){
 for(let p=node;p;p=p.parent)if(!p.visible)return;
 const t=frame/60+track.phase;
 for(let k=0;k<track.parts.length;k++){
   const part=track.parts[k],mesh=node.children[k];
   const src=mesh.geometry.attributes.position.array,st=mesh.geometry.attributes.uv?.array;
   const positions=new Float32Array(src.length);
   for(let j=0;j<src.length/3;j++){
      const u=(st?st[j*2]:j%13/12)*2*Math.PI,d=st?1-st[j*2+1]:Math.floor(j/13)/20;
      const shear=Math.sin(21*d-7.2*t+2*u)*.133+Math.sin(52*d-19.4*t-3*u)*.076;
      const swell=1+d*shear+.111*Math.sin(33*d-11.1*t)*Math.sqrt(d);
      positions[3*j]=src[3*j]*swell+.49*d*d*Math.sin(7.1*d-4.8*t);
      positions[3*j+1]=src[3*j+1]*swell+.42*d*d*Math.cos(9.7*d-6.42*t);
      positions[3*j+2]=src[3*j+2]*(1+.22*d*shear+.037*d*Math.sin(17*t+u));
   }
   (part.wake??=[]).push([frame,binary(positions)])
 }
}
const last=new Map();
function record(i,channel,t,arr){
 const keys=(groups[i].channels[channel]??=[]),prev=keys.at(-1);
 const id=i+'_'+channel,l=last.get(id);
 if(prev&&channel==='r'&&arr.reduce((v,x,j)=>v+x*prev[j+1],0)<0)arr=arr.map(x=>-x);
 if(!arr.every(Number.isFinite))throw Error(groups[i].url+' '+channel);
 if(!prev||arr.some((x,j)=>Math.abs(prev[1+j]-x)>1e-6)){
   if(prev&&l>prev[0]&&channel!=='v')keys.push([l,...prev.slice(1)]);
   keys.push([t,...arr])
 }
 last.set(id,t)
}
const lamps=[];
const sample=(frame)=>{
 model.sample(frame/60,16/9);
 const light=model.ignition;
 if(frame<=603||frame>1950&&frame<3905)lamps.push([frame,...light.position.toArray(),light.intensity]);
 for(let i=0;i<groups.length;i++){
   const node=objects[i];
   if(groups[i].phase)sampleJet(node,groups[i],frame);
   record(i,'v',frame,[+node.visible]);
   record(i,'t',frame,node.position.toArray());
   record(i,'r',frame,node.quaternion.toArray());
   record(i,'s',frame,node.scale.toArray());
 }
 record(0,'focus',frame,[camera.position.distanceTo(camera.userData.pivot)]);
 record(0,'f',frame,[10.125/Math.tan(camera.fov*Math.PI/360)])
};
for(let f=0;f<=duration*60;f+=2){
 if([10,21,26,33].includes(f/60))sample(f-.001);
 sample(f)
}
fs.closeSync(lumps);
fs.writeFileSync(path.join(dir,'timeline.json'),JSON.stringify({coat,groups,cues,duration,activation:model.activation,maps:model.maps,lamps}));
console.log(groups.length,'transform tracks,',offset,'mesh bytes');
