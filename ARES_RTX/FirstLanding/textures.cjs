// Offline ARES texture compiler. Sources are acquired at build time only.
const sharp=require('sharp'),fs=require('node:fs'),path=require('node:path');
const src=process.argv[2],out=__dirname;
const file=n=>path.join(src,n),asset=n=>path.join(out,n);
const {min,max,exp,abs,sqrt,sin,cos,pow,floor,PI}=Math;
const byte=x=>min(255,max(0,Math.round(x))),sat=x=>min(1,max(0,x));
function tex(name,w,h,fn,alpha=false){
 const channels=alpha?4:3,b=Buffer.alloc(w*h*channels);
 let index=0;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const v=fn((x+.5)/w,(y+.5)/h,x,y);
   for(let k=0;k<channels;k++)b[index++]=byte(v[k])
 }
 const pic=sharp(b,{raw:{width:w,height:h,channels}});
 return (alpha?pic.png({palette:true,colours:256,dither:.18}):pic.jpeg({quality:91,chromaSubsampling:'4:4:4'})).toFile(asset(name))
}
let seed=33415;const rnd=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
const tab=Float32Array.from({length:65536},rnd);
const s=x=>x*x*(3-2*x),curve=(x,l,h)=>s(sat((x-l)/(h-l)));
const lerp=(x,y,f)=>x+f*(y-x),at=(i,j)=>tab[(i&255)|((j&255)<<8)];
function n(x,y){
 let i=floor(x),j=floor(y),u=s(x-i),v=s(y-j);
 return lerp(lerp(at(i,j),at(i+1,j),u),lerp(at(i,j+1),at(i+1,j+1),u),v)
}
function fbm(x,y,k=7){let f=0,w=.51;for(let i=0;i<k;i++){f+=w*n(x,y);w*=.51;[x,y]=[x*1.85+y*.824+17,y*1.85-x*.824-2]}return f}
function tint(lo,mi,hi,t){return lo.map((c,k)=>t>.5?lerp(mi[k],hi[k],sat(t*2-1)):lerp(c,mi[k],sat(t*2)))}
(async()=>{
 if(src==='--pack'||src==='--check'){packDashboard();return}
 if(!src)throw Error('Provide a texture source directory, --pack or --check');
 const w=5120;
 const blue=await sharp(file('earthmap.jpg')).resize(w).removeAlpha().raw().toBuffer(),cloud=await sharp(file('cloudmap.jpg')).resize(w).greyscale().raw().toBuffer();
 await tex('BlueMarble.jpg',w,w/2,(u,v,x,y)=>{
   const a=y*w+x,i=a*3,c=cloud[a]/255,shade=cloud[a-3*w-3]/255||0;
   const sea=blue[i+2]>blue[i]*1.6?1:0,relief=1-.39*shade;
   const lit=.87+.3*(c-shade),f=min(1,1.31*c);
   return [0,1,2].map(k=>lerp(blue[i+k]*(sea?[.35,.55,.78][k]:1.03)*relief+[0,6,17][k], [254,254,255][k]*lit,f))
 });
 await sharp(file('marsmap.jpg')).resize(6144).jpeg({quality:94,chromaSubsampling:'4:4:4'}).toFile(asset('Valles.jpg'));
 await sharp(path.resolve(out,'../Regolith.png')).extract({left:80,top:80,width:2140,height:1700}).resize(1800,1800,{fit:'fill'}).modulate({saturation:.58,brightness:1.01}).jpeg({quality:92}).toFile(asset('Basalt.jpg'));
 await sharp(path.resolve(out,'../MLI.png')).tint({r:210,g:162,b:77}).modulate({brightness:1.3}).jpeg({quality:93}).toFile(asset('Blanket.jpg'));
 await tex('Ignition.png',352,768,(u,y)=>{
   const x=u*2-1,q=fbm(u*14,y*9),b=fbm(u*46,y*15);
   const core=abs(x+(.013+.16*y)*(q-.5)*2)/(.19+y*.32+.03*sin(51*y));
   const d=1-core*.67-(.31+.69*y)*y+((q-.5)*.96+(b-.5)*.58)*(.28+1.5*y);
   const v=curve(d,-.18,.62)*(.68+.3*q+.11*b)+.15*exp(-2*core*core);
   const c=tint([143,52,18],[255,156,65],[255,255,247],v*1.16);
   return [...c,255*curve(d,-.36,.29)*curve(y,1,.76)*curve(y,0,.025)*curve(abs(x),1,.72)]
 },true);
 await tex('Plasma.png',896,416,(u,y)=>{
   const a=fbm(u*38+4,y*8),b=fbm(u*145,y*24);
   const e=.68*a+.32*b,fade=pow(1-y,1.68)*(.31+1.26*e);
   return [...tint([190,48,14],[253,112,20],[255,251,230],sat(e+fade*.64-y*.7)),255*sat(fade*1.25)*curve(e+.58*(1-y),.31,.89)]
 },true);
 for(const [idx,name] of ['Steam','FireCloud','Dust'].entries()){
   await tex(name+'.png',384,384,(u,v)=>{
     let x=(u-.5)*2,y=(v-.5)*2,q=fbm(x*3+idx*5,y*3),b=fbm(x*8+q*3,y*8+q*3);
     const r=Math.hypot(x,y),d=1-r+(q-.55)*.59+(b-.5)*.48;
     let aura=curve(d,-.01,idx===2?.69:.37)*curve(r,1,.77);
     const k=sat(.34+.48*b+(q-.5)*.55-y*.34+.06*(rnd()-.5));
     const c=idx===0?tint([55,58,67],[140,145,153],[248,242,225],k):idx===1?tint([118,63,35],[241,167,102],[255,246,200],1-k*.85):tint([119,84,65],[189,135,97],[235,200,168],k);
     return [...c,aura*([239,230,148][idx])]
   },true)
 }
 await tex('Flare.png',192,192,(u,v)=>{
  const d=Math.hypot(u-.5,v-.5)*2;
  return [255,173+56*(1-d),96+82*(1-d),255*(.68*exp(-d*d*9)+.32*exp(-d*d*3))*curve(d,1,.71)]
 },true);
 await tex('Dawn.jpg',2560,1280,(u,v)=>{
    const a=cos(2*PI*u),x=sin(2*PI*u),h=1-v,t=max(0,h-.5),d=1/(t+.046);
    const b=fbm(x*d*1.5,a*d*.78),f=fbm(x*d*4.7,a*d*3.25);
    const stratus=curve(b+.27*f,.46,.88)*curve(h,.47,.555);
    const air=tint([245,196,162],[107,139,176],[20,40,73],curve(h,.45,.76));
    const clouds=tint([181,173,172],[80,94,123],[43,59,81],t*2.9+b*.43);
    return air.map((y,i)=>lerp(y,clouds[i],stratus*.8)+(.5-rnd())*5)
 });
 await tex('Gale.jpg',2560,1280,(u,v)=>{
   const x=sin(2*PI*u),a=cos(2*PI*u),h=.5-v;
   const q=fbm(26*x,3*a+h*91);
   const k=curve(h,-.032,.38);
   return tint([228,190,157],[181,139,113],[116,87,81],k).map((c,i)=>c+13*(q-.51)+19*x+3*rnd())
 });
 await tex('Insulation.jpg',1024,1024,(u,v,x,y)=>{
  const r=fbm(u*52,v*37,4);
  const h=(rnd()-.5)*22+r*17+3*cos(u*PI*438);
  return [176+h,78+.91*h,31+.71*h]
 });
 await tex('Shell.jpg',1024,1024,(u,v,x,y)=>{
   const seams=(y%256===0||x%128===0)?-39:(y%256===1||x%128===1)?7:0;
   const h=(rnd()-.5)*9+fbm(u*23,v*12,4)*17+seams;
   return [224+h,225+h,222+h]
 });
 const img='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 112" width="640" height="112"><rect width="640" height="112" fill="#102839"/><path fill="#f1be45" d="M0 0H15V112H0Z"/><path fill="#6ffaea" d="M34 94H194V98H34Z"/><text x="34" y="75" font-family="Consolas,monospace" font-weight="bold" font-size="58" fill="#edf3f6">ARES-DXB // UNIT-03</text></svg>';
 for(let n=3;n<=12;n++){
   const id=String(n).padStart(2,'0');
   await sharp(Buffer.from(img.replace('UNIT-03','UNIT-'+id))).png().toFile(asset('Unit'+id+'.png'))
 }
 console.log('Texture bake complete')
})().catch(e=>{console.error(e);process.exitCode=1})
function packDashboard(){
 const page=path.resolve(out,'../../index.html'),html=fs.readFileSync(page,'utf8');
 const tag='<script type="application/json" id="landing-materials">';
 const start=html.indexOf(tag)+tag.length,end=html.indexOf('</script>',start);
 if(start<tag.length||end<start)throw Error('Missing landing material block');
 const maps=JSON.parse(html.slice(start,end)),nl=html.includes('\r\n')?'\r\n':'\n';
 for(const name of Object.keys(maps)){
   if(!/^[A-Za-z0-9_-]+\.(jpg|png)$/.test(name))throw Error('Unexpected texture: '+name);
   const format=name.endsWith('.png')?'png':'jpeg';
   maps[name]='data:image/'+format+';base64,'+fs.readFileSync(asset(name)).toString('base64');
 }
 const packed=html.slice(0,start)+nl+JSON.stringify(maps)+nl+html.slice(end);
 if(process.argv.includes('--check')){
   if(packed!==html)throw Error('Landing texture pack has changed. Run textures.cjs --pack to update.');
   console.log('Verified '+Object.keys(maps).length+' matching maps in WebGL and USD');
 }else if(packed!==html){
   fs.writeFileSync(page,packed);
   console.log('Updated '+Object.keys(maps).length+' embedded maps');
 }
}
