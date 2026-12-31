// Mission 00. Edit field recordings into a deterministic 24 kHz stereo PCM timeline.
// Attribution, source links and recording context are in SOURCES.md.
const fs=require('node:fs'),path=require('node:path');
if(process.argv[2]==='--pack'){
 const page=path.resolve(__dirname,'../../index.html');
 const html=fs.readFileSync(page,'utf8'),tag='id="m00Audio" hidden preload="auto" src="data:audio/mpeg;base64,';
 const start=html.indexOf(tag)+tag.length,end=html.indexOf('"',start);
 if(start<tag.length||end<start)throw Error('Missing Mission 00 audio');
 const payload=fs.readFileSync(process.argv[3]).toString('base64');
 if(payload!==html.slice(start,end))fs.writeFileSync(page,html.slice(0,start)+payload+html.slice(end));
 console.log('Mission 00 audio embedded');process.exit(0)
}
const rate=24000,duration=216,N=duration*rate,cache=new Map();
const L=new Float32Array(N),R=new Float32Array(N);
const {sqrt,max,min,sin,exp,PI,tanh,abs}=Math;
let seed=287064,events=0;
const random=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
const range=(a,b)=>a+(b-a)*random(),choose=arr=>arr[Math.floor(random()*arr.length)];
const smooth=x=>(x=min(1,max(0,x)),x*x*(3-2*x));
function track(key){
 if(cache.has(key))return cache.get(key);
 const w=fs.readFileSync(path.join(__dirname,'AudioSources','Field',key+'.wav'));
 let p=12;
 while(p+8<w.length&&w.toString('ascii',p,p+4)!=='data'){
   const size=w.readUInt32LE(p+4);p+=8+size+(size%2);
 }
 if(w.readUInt16LE(20)!==1||w.readUInt16LE(22)!==1||w.readUInt32LE(24)!==rate||w.readUInt16LE(34)!==16||p+8>=w.length)throw Error('Requires 24 kHz mono PCM16 '+key);
 const a=new Int16Array(w.buffer,w.byteOffset+p+8,w.readUInt32LE(p+4)/2);
 // A fixed ~780 Hz tone is common to all the Sol 16 microphone excerpts.
 // Reject it before speed changes so the mechanical contact transients survive.
 if(key.startsWith('sol')){
   const wf=2*PI*780/rate,coef=2*Math.cos(wf),q=sin(wf)/21;
   let x1=0,x2=0,y1=0,y2=0;
   for(let k=0;k<a.length;k++){
     const x=a[k],y=(x-coef*x1+x2+coef*y1-(1-q)*y2)/(1+q);
     x2=x1;x1=x;y2=y1;y1=y;a[k]=Math.round(y)
   }
 }
 cache.set(key,a);return a
}
// Each edit has its own source position, speed, short attack/release, stereo position
// and bandwidth. A low-pass pair rolls off thin, distant Mars sounds. No loop beds.
function place(key,t,offset,len,level,pan=0,speed=1,hz=4700,attack=.017,tail=.045,motion=0,cut=45){
 const a=track(key),at=Math.round(t*rate),n=Math.min(Math.floor(len*rate),N-at);
 const temp=new Float32Array(n),hp=1-exp(-2*PI*cut/rate),lp=1-exp(-2*PI*hz/rate);
 const start=offset*rate,fin=1/max(1,attack*rate),fout=1/max(1,tail*rate);
 if(at<0||start<0||start+n*speed>=a.length||t<21&&t+len>10)throw Error('Invalid edit '+[key,t,offset,len,speed]);
 let low=0,b=0,c=0,peak=0,energy=0;
 for(let j=0;j<n;j++){
   const pos=start+speed*j,k=Math.floor(pos),v=a[k]+(a[k+1]-a[k])*(pos-k);
   if(j===0)low=v;
   low+=hp*(v-low);b+=lp*(v-low-b);c+=lp*(b-c);
   const x=c*smooth(j*fin)*smooth((n-j-1)*fout);
   temp[j]=x;energy+=x*x;peak=max(peak,abs(x))
 }
 const mul=level/max(.001,sqrt(energy/n),peak/5.8);
 for(let j=0;j<n;j++){
   const v=temp[j]*mul,p=max(-.96,min(.96,pan+motion*smooth(j/n)));
   L[j+at]+=v*sqrt(1-p);R[j+at]+=v*sqrt(1+p)
 }
 events++
}
const click=(t,g,p,slow=1)=>place('fx8',t-.055,choose([3,5,8,10,12,15,19,21,23,24])-.099,.315,g,p,range(.67,.97)*slow,3180,.009,.079);
function latch(t,g,p){
 place('fx9',t-.19,.215,.972,g,p,range(.68,.94),2510,.033,.16);
 click(t+.104,g*.6,p,.87)
}
function motor(t,n,g,p,mode=0){
 const speed=mode?range(.51,.88):range(.44,.86);
 const start=mode?choose([.025,3.43,7.87,9.67,11.13,12.85]):choose([.09,4.12,13.46,21.77,24.71,33.1,43.5,54.8,60.43,67.25]);
 place(mode?'fx7':'fx6',t,start,n,g,p,speed,mode?2070:2850,min(.183,.21*n),min(.276,.26*n))
}
function air(t,g,p){
 place('fx3',t-.14,.215,1.35,g,p,range(.57,.96),1910,.061,.43)
}
function actuator(t,n,g,p,mode=1){
 click(t+.023,.79*g,p,.8);motor(t+.019,n-.04,g,p,mode);
 latch(t+n-.063,g*1.28,p)
}
const grit=[1.1,1.7,2.2,2.8,3.35,3.9,4.5,5,5.6,6.15,6.65,7.2,7.75,8.25,8.8,9.4,9.9,10.45,11,11.55,12.1,12.6,13.1,13.7,14.15];
function steps(t,time,count,g,p,deck=0){
 for(let i=0;i<count;i++){
   const u=(i+.48)/count,b=t+(u*.69+.31*(Math.acos(1-2*u)/PI))*time;
   const a=p+.067*(i%2?1:-1),v=g*range(.66,1.23);
   if(i<deck)place('fx9',b-.21,.281,.426,1.07*v,a,range(.51,.78),1120,.052,.132);
   else place('fx5',b-.096,choose(grit)-.15,.398,v,a,range(.71,1),1720,.019,.101);
   if(i%3!==2)click(b+.019,v*.25,a,.6)
 }
}
const wheel=['sol142','sol254','sol380','sol548','sol776'];
function roll(t,len,g,p,src,move=0){
 place(wheel[src],t,range(.43,4.1),len,g,p,range(.85,1.11),1150,.27,.41,move,66);
 click(t+len-.073,g*.9,p+move,.59)
}
function secure(t,n,g,p,bit){
 const rate=range(.72,.96);
 place('fx1',t,bit===2?2.96-rate*n:range(.022,1.29),n,.79*g,p,rate,2360,.074,.113);
 place('ratchet',t+.065,choose([.22,2.18,3.15,4.24,6.93,12.96,13.94,14.95]),n-.05,g*.6,p,range(.74,1.15),3420,.03,.068);
 click(t+n,g*1.15,p)
}
// Shoreline launch perspective. The IFT-3 source is half-speed footage.
// Restore its time scale, crossfade into the two NASA launch recordings and fade at the air/vacuum cut.
place('fx2',0,.22,2.8,.031,-.18,.9,5200,.098,1.09);
place('sdo',.02,1.7,6.1,.107,-.156,.98,5690,.61,1.68,.228,26);
place('ift3',.38,1.31,7.93,.121,.113,2,8120,1.57,1.98,-.257,32);
place('lift',1.15,3.14,8.8,.14,-.06,1,8420,1.03,2.81,.194,24);
// External cruise 10–21 s has no sound. No ship interior or radio feed is implied.
place('fx2',21.17,.29,4.9,.015,.09,.666,1230,1.88,.52,-.22);
place('sdo',21.42,11,4.81,.042,-.14,.8,473,1.94,1.25,.33);
air(26.05,.023,.14);
place('cloth',26.2,.178,4.94,.026,-.18,1.05,1780,.09,1.53,.36,85);
latch(28.11,.026,-.15);air(31.28,.021,.29);click(31.49,.028,-.1);
function landing(t0,t1,i,g,p){
 const len=t1-t0;
 place(i%2?'lift':'sdo',t0,range(.3,10.34),len+.126,g,p,range(.64,.92),range(440,815),.37*len,.24,-.11,32);
 place('fx2',t1-2.98,.2,3.24,g*.32,p*.6,.896,1320,.84,.61,.05);
 place('fx9',t1-.27,.287,1.56,g*.87,p,.41,980,.16,.51);
 place('fx5',t1-.14,range(1,11.76),2.04,.22*g,p-.15,.71,936,.17,1.26,.29)
}
landing(31.88,38.48,0,.089,.06);
landing(57.44,62.14,1,.061,-.47);
landing(60.27,64.97,2,.065,.43);
for(let i=0;i<3;i++)landing(112.87+1.196*i,118.91+1.196*i,3+i,.04+i*.004,.49-i*.45);
// Perseverance wind takes. Allow stillness between gusts, keeping detail audible.
for(const [at,src,dur,off,level,p] of [[35.97,'gust',9.36,3.66,.013,-.3],[47.08,'wind',10.88,14,.022,.34],[63.8,'gust',7.66,7.41,.011,-.1],
 [73.4,'wind',10.75,27.32,.017,-.23],[92.84,'wind',5.13,16.22,.008,.12],[102.11,'gust',12.34,2.22,.019,.31],
 [118.37,'wind',5.46,12.06,.012,.13],[132.08,'wind',9.94,.62,.015,.26],[153.66,'gust',9.58,5.73,.012,-.12],
 [164.35,'wind',6.63,26.21,.013,-.4],[178.9,'wind',8.65,19.22,.016,-.13],[200.58,'gust',13.89,1.46,.016,.29]])
 place(src,at,off,dur,level,p,1,1640,2.34,2.51,-1.65*p,28);
actuator(39.28,1.9,.029,-.075);
roll(41.56,8.04,.036,-.13,0,.31);
for(const t of [43.13,43.67,44.48,45.3])click(t,.017,.08,.65);
for(const [k,t] of [49.34,51.26,53.54,55.71].entries())motor(t,range(.87,1.48),.018,k%2?.21:-.21,k%2);
for(let i=0;i<2;i++){
 const p=i?.39:-.37,open=62.46+2.83*i;
 air(open,.018,p);actuator(open,1.9,.024,p);
 latch(67.77+.39*i,.028,p);motor(68.37+.31*i,.89,.015,p,0);
 actuator(69.74+.038*i,.97,.021,p);
 steps(70.78+.47*i,4.06,8,.032,p,5);
 steps(74.87+.41*i,5.96,10,.014,p)
}
// Kit 03.
roll(73.62,3.8,.023,-.39,1);
actuator(76.51,2.17,.029,-.11);
roll(77.81,3.48,.033,-.51,3,.89);
latch(81.3,.031,.29);
for(const [n,[a,b,c,d]] of [[82.84,85.2,85.14,86.66],[87.43,90.65,90.61,92.25],[93.81,96.57,96.46,97.86],[98.44,99.13,99.1,100.36]].entries()){
 actuator(a,b-a,.024,-.17,n%2);secure(c,d-c,.048,-.24,n);
 secure(c+.127,(d-c)*.93,.022,.28,(n+1)%4)
}
motor(100.37,1.49,.017,-.1);actuator(101.86,1.18,.021,.1);
steps(103.14,6.31,8,.036,-.06,1);
for(let k=0;k<3;k++)steps(109.6+.21*k,8.49,[29,20,14][k],.013,(k-1)*.4);
// Three supply ships touch down with nine carriers. Two distinct dispatches.
// Mix near the middle kit, soften and stagger the others across the sound field.
for(let j=0;j<3;j++){
 const p=(1-j)*.56,g=j===1?.028:.009;
 air(121.86+.017*j,g,p);
 actuator(121.82+.023*j,1.92,g,p,1);
 actuator(123.09+.085*j,2.55-.073*j,g,p,0);
 actuator(167.12+.087*j,3.36-.065*j,g,p,1);
 actuator(167.21+.089*j,3.19-.046*j,g*.62,p+.15,0)
}
for(const [round,count] of [3,6].entries()){
 for(let i=0;i<count;i++){
   const p=(i/(count-1)-.5)*1.37,near=i===1,front=near?.029:.008;
   const depart=(round?171:126)+i*.17,park=(round?179.65:135)+i*.205;
   const start=(round?144:187)+.36*i,lock=(round?180.85:136)+.153*i;
   roll(depart,park-depart,front,-p,(i+2+round)%5,2*p);
   air(park,front*.63,p);
   actuator(lock,round?3.33:3.46,front,p,round);
   steps(round?185.08:140.09,round?1.76:3.3,2,near?.032:.011,p);
   for(const [part,[u,d,a,b]] of [[.54,2.72,2.62,3.73],[4.18,6.96,6.85,7.88],[8.12,10.32,10.18,11.39],[11.5,11.82,11.83,12.47]].entries()){
      const close=i===[1,round?3:1,round?4:2,round?2:1][part];
      const level=close?(part===1?.029:.043):range(.004,.011);
      const where=close?.112:p;
      actuator(start+u,d-u,.58*level,where,(round+part+i)%2);
      secure(start+a,b-a,level,where,part)
   }
   latch(start+12.45,front,p);
   motor(start+12.55,1.33,front*.51,p,i%2);
   steps(start+12.97,2.97,2,front*.57,p-.082);
   click(start+14.18,.81*front,p);
   steps(start+14.21,2.71,4,.85*front,p,1);
   motor(start+17.42,3.11,front*.59,p);
   if(!round){
      roll(start+17.35,3.2,front*.66,p,(i+4)%5);
      steps(162.09+.22*i,4.75,5,front*.66,p+.12)
   }
 }
}
for(let i=0;i<12;i++){
 const col=i>>1;
 steps(207.55+.149*col+.13*(i%2),6.09-.023*col,10,i===4||i===7?.018:.007,(i/11-.5)*1.46);
}
const out=Buffer.alloc(44+4*N);
out.write('RIFF');out.writeUInt32LE(out.length-8,4);out.write('WAVEfmt ',8);out.writeUInt32LE(16,16);
out.writeUInt16LE(1,20);out.writeUInt16LE(2,22);out.writeUInt32LE(rate,24);out.writeUInt32LE(rate*4,28);
out.writeUInt16LE(4,32);out.writeUInt16LE(16,34);out.write('data',36);out.writeUInt32LE(N*4,40);
let dcL=0,dcR=0,sum=0,peak=0;
for(let i=0;i<N;i++){
 const end=i>=10*rate&&i<21*rate?0:smooth((N-1-i)/rate/.89),m=i*4+44;
 dcL+=.0035*(L[i]-dcL);dcR+=.0035*(R[i]-dcR);
 let l=.86*tanh(1.56*(L[i]-dcL))*end,r=.86*tanh(1.56*(R[i]-dcR))*end;
 peak=max(peak,Math.abs(l),Math.abs(r));sum+=l*l+r*r;
 out.writeInt16LE(Math.round(l*32767),m);out.writeInt16LE(Math.round(r*32767),m+2)
}
console.log({duration,events,peak,rms:sqrt(sum/(2*N))});
fs.writeFileSync(path.join(__dirname,'Mission00.wav'),out);
