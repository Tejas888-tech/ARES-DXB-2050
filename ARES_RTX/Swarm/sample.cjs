// Offline authoring tool only. Isaac playback uses the baked USD layers directly.
// Sample the rig, poses and cell geometry from this project's own standalone page.
// No browser, CDN, npm packages, network calls or intermediate assets at runtime.
const fs=require('fs'),path=require('path');
const dir=process.argv[2],root=path.resolve(__dirname,'../..');
const html=fs.readFileSync(path.join(root,'index.html'),'utf8').replaceAll('\r','');
const piece=(a,b)=>{const start=html.indexOf(a),end=html.indexOf(b,start+1);if(start<0||end<0)throw Error(a);return html.slice(start,end)};
const script=id=>piece('id="'+id+'"','</script>').replace(/^[^>]*>/,'');
const D=JSON.parse(script('ares-scene')),T={};
new Function('exports','module',script('three-bundle'))(T,{exports:T});
const walkthrough=process.argv.includes('--walkthroughs');
const api=[
piece(' function geom(points,idx,colors){',' // Concentric eroded'),
piece(' function androidGeometry(near){',' const figures='),
piece(' const roleOrder=',' function assignCrews()').replace(/zoneButtons=.*;/,'zoneButtons=[];'),
piece(' function dockTravel(){',' const hardMat='),
piece(' const downAxis=', ' function trackCore('),
piece('// Ease the patrol around the two work aprons',' // Engrave the two wheel paths').split('const trackLen=')[0]
];
// Sample the same solver, targets, lift rails and lenses as the web twin.
api.push(piece(' const tour={zone:', ' const shots='),
    'const cuts=[0,6,12,17,24]; const touring=i=>tour.zone===i;',
    piece(' function cycleTime(k){',' function tourRoster('),
    piece(' function workCamera(aspect){',' function dockTravel(){'));
// Keep each item's identity as more blocks and mirrors enter the scene.
let sid=0;
api[4]=api[4].replace(/(yard|b)\.(part|bar|point)\(/g,(_,b,m)=>b+'.'+m+'('+(++sid)+',')
 .replace('if(tour.operator!==a)return;', '')
 .replace('tour.metric=metric','a.view={eye:tour.eye,metric}')
 .replace('function serviceTour(team,k,a,t){','function serviceTour(team,k,a,t){yard.cell="Extra"+(androids.indexOf(a)+1);')
 .replace('k++)tourTasks[team](k,people[stations[team][k]],cycleTime(k));',
          'k++){yard.cell=team+"_"+k;tourTasks[team](k,people[stations[team][k]],cycleTime(k));}')
 .replace('fn(k,people[','yard.cell=team+"_"+k;fn(k,people[')
 .replace('trailer();lanes(0,6,mason);','trailer();lanes(0,6,mason);yard.cell="Wall";')
 .replace('function spire(){','function spire(){yard.cell="Tower";')
 .replace('function support(team,k,a){','function support(team,k,a){yard.cell="Extra"+(androids.indexOf(a)+1);')
 .replace('const actual=high||cam.position.distanceToSquared(a.base.position)<135||mode===13+a.squad;', 'const actual=true;');
const source='('+bake.toString().replace('/* ARES SOURCE */',()=>api.join('\n'))+')';
new Function('T','D','fs','path','dir','root','walkthrough',source+'(T,D,fs,path,dir,root,walkthrough);')(T,D,fs,path,dir,root,walkthrough);
function bake(T,D,fs,path,dir,root,walkthrough){
 const V=(...a)=>new T.Vector3(...a),Q=(...a)=>new T.Quaternion(...a),C=h=>new T.Color(h);
 const tau=Math.PI*2,{sin,cos,max,min,abs,pow,floor,sqrt}=Math,up=V(0,0,1);
 const clamp=(v,a,b)=>min(b,max(a,v)),mix=(a,b,f)=>a+(b-a)*f;
 const smooth=(a,b,t)=>{const f=clamp((t-a)/(b-a),0,1);return f*f*(3-2*f)};
 const primitives={box:new T.BoxGeometry(1,1,1)},cam=new T.PerspectiveCamera(),mode=-1,CREW_CAM=5;
 const links=D.groups.filter(p=>p.motion?.[0]==='joint'&&p.path.includes('Technician_01/'));
 const crewParts=links.map(p=>p.motion[2]);
 const androids=Array.from({length:24},()=>{
   const base=new T.Group(),paths=new Map(),bone={};
   for(const p of links){
     const j=new T.Bone();j.name=p.motion[2];j.position.set(...p.pos);
     (paths.get(p.path.substring(0,p.path.lastIndexOf('/')))||base).add(j);
     bone[j.name]=j;paths.set(p.path,j);
   }
   return {base,bone,head:bone.Head,headOffset:bone.Head.position.clone(),indicator:{},models:[{},{}],decals:[]};
 });
 const xyz=V(),rot=Q(),sca=V(),ang=new T.Euler(),qTmp=Q(),eTmp=new T.Euler(),mx=new T.Matrix4(),dv=V();
 const saveJSON=(name,data)=>fs.writeFileSync(path.join(dir,name+'.json'),JSON.stringify(data));
 const pack=(v,q,s)=>[v.x,v.y,v.z,q.x,q.y,q.z,q.w,s.x,s.y,s.z];
 let frame=0,groupFrames;
 class Kit {
   constructor(group){this.group=group;this.cell='Wall'}
   begin(){this.basis=null;this.ids=new Map()}
   end(){}
   part(id,key,x,y,z,l,w,h,color,rx=0,ry=0,rz=0){
     const proto=(key==='%v'?':v':key)+'_'+color.toString(16).padStart(6,'0');
     const ident=this.cell+'_'+id+'_'+proto;
     const j=this.ids.get(ident)||0;this.ids.set(ident,j+1);
     const name=ident+'_'+j;
     let objects=groupFrames.get(this.cell);
     if(!objects)groupFrames.set(this.cell,objects=new Map());
     let o=objects.get(name);
     if(!o)objects.set(name,o={proto,samples:[],end:-1});
     if(rx?.isQuaternion)rot.copy(rx);else rot.setFromEuler(ang.set(rx,ry,rz,'ZYX'));
     xyz.set(x,y,z);sca.set(l,w,h);
     if(this.basis)mx.compose(xyz,rot,sca).premultiply(this.basis).decompose(xyz,rot,sca);
     const row=pack(xyz,rot,sca);
     if(o.end!==frame-1 || !o.last || row.some((v,j)=>abs(o.last[j]-v)>.000008)){
       if(o.last&&o.end>o.samples.at(-1)[0])o.samples.push([o.end,o.last]);
       if(o.last&&o.end<frame-1)o.samples.push([o.end+1,null]);
       o.samples.push([frame,row]);o.last=row;
     }
     o.end=frame;
   }
   bar(id,x,y,z,X,Y,Z,r,c,k='c'){
     const v=dv.set(X-x,Y-y,Z-z),d=v.length();if(d<.00001)return;
     this.part(id,k,(x+X)/2,(y+Y)/2,(z+Z)/2,r,r,d,c,qTmp.setFromUnitVectors(up,v.normalize()));
   }
   point(id,x,y,z,r,c){r=min(.055,r*.084);this.part(id,'+s',x,y,z,r,r,r,c)}
   weld(a,d,t,f=1,micro=false,c=blue){
     if(f<.03)return;
     const r=(micro?.0046:.015)*f;
     this.bar(900,a.x,a.y,a.z,d.x,d.y,d.z,r,0xe1ffff,'+c');
     this.bar(901,a.x,a.y,a.z,d.x,d.y,d.z,r*1.63,c,'~c');
     this.point(902,d.x,d.y,d.z,r*36,c);
     for(let j=0;j<(micro?17:7);j++){
       const p=(j*.618+t*(2.2+j%4*.36))%1,theta=j*2.41+floor(t*2.2+j*.618)*.92;
       const v=p*f*(micro?.105:.254),x=cos(theta)*v,y=sin(theta)*v,z=v*(1.3+.17*(j%4)-1.15*p);
       this.bar(910+j,d.x+x*.69,d.y+y*.69,d.z+z*.69,d.x+x,d.y+y,d.z+z,micro?.0017:.006,j%2?0xff9626:0xffebac,'+c');
     }
   }
 }
 const yard=new Kit(null);
 /* ARES SOURCE */
 // Allow a rover's track width on both sides of the parked trailer.
 for(const p of D.route){
   const w=1-smooth(-5,6,p[0]), z=1-smooth(-30.4,-26.1,p[1]);
   p[0]-=2.4*(1-smooth(-19,-16,p[0]))*(1-smooth(-26,-20,p[1]));
   p[1]=mix(p[1],min(p[1],-33.5),w*z);
 }
 for(let i=1;i<D.route.length;i++)D.dist[i]=D.dist[i-1]+Math.hypot(D.route[i][0]-D.route[i-1][0],D.route[i][1]-D.route[i-1][1]);
 for(let i=0;i<24;i++){
   const a=androids[i],j='ABCD'.indexOf(roleOrder[i]);a.squad=j;a.slot=work.task[j].length;work.task[j].push(a);
 }
 const assets={parts:{},links:{},roles:roleOrder,patrol:D.route,dist:D.dist,duration:D.duration,names:crewParts};
 for(const [k,g] of Object.entries(factoryGeo)){
   assets.parts[k]={p:Array.from(g.attributes.position.array),n:Array.from(g.attributes.normal.array),idx:g.index?Array.from(g.index.array):Array.from({length:g.attributes.position.count},(_,i)=>i)};
 }
 for(const [type,g] of androidGeometry(walkthrough)){
   const ar=g.attributes,skin=ar.skinIndex.array,index=g.index.array;
   const packs=crewParts.map(k=>(assets.links[k]??={})[type]={p:[],n:[],idx:[],c:[],base:-1});
   for(let i=0;i<ar.position.count;i++){
     const o=packs[skin[4*i]];if(o.base<0)o.base=i;
     for(const [attr,dst] of [['position','p'],['normal','n'],['color','c']]){
       const v=ar[attr];o[dst].push(v.getX(i),v.getY(i),v.getZ(i));
     }
   }
   for(const n of index){const o=packs[skin[n*4]];o.idx.push(n-o.base)}
 }
 saveJSON('geometry',assets);
 console.log('Joints',links.length,'triangles',Object.values(assets.links).flatMap(p=>Object.values(p)).reduce((s,p)=>s+p.idx.length/3,0));
 const put=(fd,arr)=>fs.writeSync(fd,Buffer.from(arr.buffer,arr.byteOffset,arr.byteLength));
 function clip(name,sec,hz,main){
   const n=hz*sec+1,scene={hz,n,sections:[]};
   if(walkthrough)scene.views=androids.slice(2).map(a=>({
      zone:a.squad,slot:a.slot,lenses:[[],[],[],[]],metrics:[],pins:[]
   }));
   const fd=fs.openSync(path.join(dir,name+'.bin'),'w');
   groupFrames=new Map();
   for(frame=0;frame<n;frame++){
     const t=frame/hz;
     work.phase=min(8,t/10.5);work.t=t;work.hold=max(0,t-84);
     if(main){
       yard.begin();yard.cell='Wall';stats.pods=0;
       if(walkthrough){
          tour.time=t;
          tour.zone=0;wall();
          tour.zone=1;spire();
          tour.zone=2;lanes(2,4,pods);
        }else{wall();spire();lanes(2,4,pods)}
       for(const [team,limit] of [[0,6],[1,4],[2,4]]){
         const jobs=work.task[team];
         for(let j=limit;j<jobs.length;j++){
            if(walkthrough){tour.zone=team;serviceTour(team,j-limit,jobs[j],cycleTime(j))}
            else support(team,j-limit,jobs[j]);
          }
       }
       yard.end();
       const buffer=[];
       for(const a of androids.slice(2)){
         const points=[],quats=[];
          if(walkthrough){
            const v=scene.views[androids.indexOf(a)-2];
            tour.operator=a;tour.zone=a.squad;tour.slot=a.slot;tour.eye=a.view.eye;
            v.metrics.push(a.view.metric);
            // Allow room for the two slim Kit control strips.
            for(let shot=0;shot<4;shot++){
              // A picked unit skips the opening establishing shot.
              tour.shot=shot%3;tour.locked=shot===3;
              const [eye,at,fov]=workCamera(1.6);
              const aperture=2*Math.atan(Math.tan(fov*Math.PI/360)*(shot===1?1.24:1.21))*180/Math.PI;
              v.lenses[shot].push([...eye.toArray(),...at.toArray(),aperture]);
              if(shot===1){
                cam.position.copy(eye);cam.up.copy(up);cam.lookAt(at);cam.aspect=16/9;cam.fov=aperture;
                cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
                const head=V().setFromMatrixPosition(a.bone.Head.matrixWorld);
                head.z+=.246;head.project(cam);
                v.pins.push([.5+.5*head.x,.5-.5*head.y])
              }
            }
          }
         for(const key of crewParts){
           a.bone[key].matrixWorld.decompose(xyz,rot,sca);
           points.push(...xyz.toArray());quats.push(...rot.toArray());
         }
         buffer.push(...points,...quats);
       }
       put(fd,new Float32Array(buffer));
       if(!walkthrough)put(fd,new Float32Array([dockTravel()]));
     }
     if(walkthrough)continue;
     for(const [i,a] of androids.slice(0,2).entries()){
       benches[i].kit.cell='Core0'+(i+1);
       buildCore(i,main?t+i*1.9:t,main);
       const data=[...a.base.position.toArray(),a.base.rotation.z,...benches[i].localAim.toArray(),...a.bone.Pelvis.position.toArray()];
       for(const key of crewParts)data.push(...a.bone[key].quaternion.toArray());
       put(fd,new Float32Array(data));
     }
   }
   for(const [cell,group] of groupFrames){
     const sets=[[],[],[]];
     for(const o of group.values()){
       let type=o.samples.length===1?(o.samples[0][0]===0&&o.end===n-1?0:1):2;
       if(o.samples.some(x=>!x[1]))type=2;
       sets[type].push(o);
     }
     sets.forEach((objs,type)=>{
       if(!objs.length)return;
       scene.sections.push({cell,type,names:objs.map(o=>o.proto)});
       const tags=['Static','Switch','Motion'];
       console.log(name,cell,tags[type],objs.length);
       // Store turns as unit quaternions, followed by dimensions. Use a tiny
       // nonzero scale for unseated components so RTX sees a stable instance set.
       let previous=null;
       for(let f=0;f<(type?n:1);f++){
         const row=new Float32Array(objs.length*10);
         objs.forEach((o,i)=>{
           o.step??=0;
           while(o.step<o.samples.length-1&&o.samples[o.step+1][0]<=f)o.step++;
           const [first,sample]=o.samples[o.step],on=sample&&first<=f&&o.end>=f;
           const s=sample||o.samples[o.step+1]?.[1]||o.last;
           const p=3*i,r=3*objs.length+4*i,d=7*objs.length+3*i;
           for(let k=0;k<3;k++){row[p+k]=s[k];row[d+k]=on?max(.00001,s[k+7]):.00001}
           let dot=0;if(previous)for(let k=0;k<4;k++)dot+=previous[r+k]*s[3+k];
           for(let k=0;k<4;k++)row[r+k]=s[3+k]*(dot<0?-1:1);
         });
         put(fd,type===1&&f>0?row.subarray(7*objs.length):row);
         previous=row;
       }
     });
   }
   fs.closeSync(fd);saveJSON(name,scene);
 }
 if(walkthrough){clip('WorkAreas',24,30,true);return}
 clip('Fusion',12,30,false);
 clip('Field',96,12,true);
}
