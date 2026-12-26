// Numimals (21.12.2026): z čísla sa nakreslí zviera, vyfarbí sa, číslo sa rozsvieti, zviera ožije, stránka sa zotrie (slučka).
// Všetko je čistá funkcia času t; obraz 1080x1920, zvuk sa robí v prehliadači (OfflineAudioContext), nič sa neplatí.
const C=document.getElementById('c'),X=C.getContext('2d'),W=1080,H=1920;
const INK='#1b1b22',ACC='#FF6B00';
const COL={ink:INK,acc:ACC,blue:'#2b7fc4',green:'#3f9b4a',brown:'#8a5a2b',pink:'#e4577f',red:'#d93a2f'};
const cl=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2,
  outB=t=>{const c=1.7;return 1+(c+1)*Math.pow(t-1,3)+c*Math.pow(t-1,2)},ph=(t,a,b)=>cl((t-a)/(b-a));
const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');document.body.appendChild(svg);
function mk(d){const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',d);svg.appendChild(p);return {p2:new Path2D(d),el:p,len:p.getTotalLength()}}
let A,O,TL,TOTAL,FIT,K;
const PAPERS={cream:'#FFF7E8',white:'#FFFFFF',mint:'#F1FAF4',sky:'#F2F7FF',rose:'#FFF3F3',sand:'#FBF3E2'};

function setup(animal,opts){
 A=animal;O=Object.assign({paper:'cream',lines:'lined',seed:1},opts||{});
 const [x0,y0,x1,y1]=A.box,bw=x1-x0,bh=y1-y0,s=Math.min(940/bw,1020/bh);
 FIT={s,tx:540-(x0+bw/2)*s,ty:1010-(y0+bh/2)*s};
 A.items.forEach(it=>Object.assign(it,mk(it.d)));(A.fills||[]).forEach(f=>f.p2=new Path2D(f.d));
 // časová os
 TL=[];let t=-.45;const nums=A.items.filter(i=>i.k==='num'),rest=A.items.filter(i=>i.k!=='num');
 const nl=nums.reduce((a,i)=>a+i.len,0);
 for(const it of nums){const d=Math.max(.3,1.35*it.len/nl);TL.push({it,t0:t,t1:t+d});t+=d+.05}
 K={numEnd:t};const rot=nums.find(i=>i.rot);
 if(rot){K.rot0=t+.35;K.rot1=t+1.05;t=K.rot1+.25}else t+=.85;
 K.parts0=t;let n=0;const eyeAt=A.eyeAt!=null?A.eyeAt:2;
 for(const it of rest){const d=cl(it.len/650,.35,1.25);TL.push({it,t0:t,t1:t+d});t+=d+.17;n++;
  if(n===eyeAt&&A.eyes&&A.eyes.length){K.eye=t;t+=.4}}
 if(K.eye==null){K.eye=t;t+=.4}
 K.fill0=t+.15;K.fill1=K.fill0+.8;K.glow0=K.fill1+.2;K.glow1=K.glow0+1.3;K.cap=K.fill1;
 K.alive0=K.glow0+.9;K.erase0=K.alive0+Math.max(5.6,15.2-K.alive0);K.erase1=K.erase0+.8;TOTAL=K.erase1+.15;
 return {T:TOTAL,K}}

function paper(){X.fillStyle=PAPERS[O.paper]||O.paper;X.fillRect(0,0,W,H);
 if(O.lines==='lined'){X.strokeStyle='rgba(120,160,210,.2)';X.lineWidth=2;for(let y=380;y<1560;y+=60){X.beginPath();X.moveTo(60,y);X.lineTo(1020,y);X.stroke()}
  X.strokeStyle='rgba(230,90,90,.28)';X.beginPath();X.moveTo(120,340);X.lineTo(120,1580);X.stroke()}
 else if(O.lines==='grid'){X.strokeStyle='rgba(120,160,210,.16)';X.lineWidth=2;for(let y=380;y<1560;y+=54){X.beginPath();X.moveTo(60,y);X.lineTo(1020,y);X.stroke()}for(let x=60;x<1030;x+=54){X.beginPath();X.moveTo(x,380);X.lineTo(x,1550);X.stroke()}}
 else if(O.lines==='dots'){X.fillStyle='rgba(120,140,170,.25)';for(let y=390;y<1560;y+=50)for(let x=70;x<1020;x+=50){X.beginPath();X.arc(x,y,3,0,7);X.fill()}}}
function pen(x,y){X.save();X.translate(x,y);X.rotate(.42);X.shadowColor='rgba(0,0,0,.25)';X.shadowBlur=18;X.shadowOffsetX=10;X.shadowOffsetY=14;
 X.fillStyle='#222';X.beginPath();X.moveTo(0,0);X.lineTo(-11,-34);X.lineTo(11,-34);X.closePath();X.fill();
 X.fillStyle='#e8e8ea';X.fillRect(-16,-62,32,30);X.fillStyle=ACC;X.fillRect(-20,-330,40,272);
 X.fillStyle='#c94f00';X.fillRect(-20,-330,40,22);X.fillStyle='rgba(255,255,255,.35)';X.fillRect(-12,-300,7,230);X.restore()}
function caption(txt,sc=1){X.save();X.translate(W/2,250);X.scale(sc,sc);X.font="800 124px 'Avenir Next','Inter','Arial Rounded MT Bold',sans-serif";
 X.textAlign='center';X.textBaseline='middle';let w=X.measureText(txt).width;if(w>980){const f=980/w;X.scale(f,f)}
 X.lineWidth=18;X.strokeStyle='#fff';X.lineJoin='round';X.strokeText(txt,0,0);X.fillStyle=INK;X.fillText(txt,0,0);X.restore()}
// telo zvieraťa (bez prostredia) sa pri ožívaní hýbe; skupiny (chvost, krídla) sa kývu okolo svojho bodu
function bodyT(t){const a=t>K.alive0&&t<K.erase1?t-K.alive0:0;if(!a)return null;const r=cl(a/.6),m=(A.alive||{}).move||'bob',p=(A.alive||{}).piv||[(A.box[0]+A.box[2])/2,A.box[3]];
 if(m==='hop'){const h=Math.abs(Math.sin(a*3.2))*60*r;return {dx:0,dy:-h,rot:0,sx:1,sy:1+.04*Math.sin(a*6.4),p}}
 if(m==='sway')return {dx:0,dy:0,rot:Math.sin(a*2.6)*.07*r,sx:1,sy:1,p};
 if(m==='breathe'){const k=1+.035*Math.sin(a*3.4)*r;return {dx:0,dy:0,rot:0,sx:k,sy:k,p}}
 if(m==='fly')return {dx:Math.sin(a*1.3)*40*r,dy:Math.sin(a*2.6)*30*r,rot:Math.sin(a*1.3)*.05,sx:1,sy:1,p};
 if(m==='walk')return {dx:Math.sin(a*1.6)*50*r,dy:-Math.abs(Math.sin(a*6.4))*10*r,rot:0,sx:1,sy:1,p};
 if(m==='wiggle')return {dx:0,dy:0,rot:Math.sin(a*7)*.04*r,sx:1,sy:1,p};
 return {dx:0,dy:Math.sin(a*2.4)*12*r,rot:Math.sin(a*2.4-.6)*.015*r,sx:1,sy:1,p}}
function applyT(bt){if(!bt)return;X.translate(bt.p[0]+bt.dx,bt.p[1]+bt.dy);X.rotate(bt.rot);X.scale(bt.sx,bt.sy);X.translate(-bt.p[0],-bt.p[1])}
function partT(g,t){const a=t>K.alive0&&t<K.erase1?t-K.alive0:0;if(!a||!g)return;const pt=((A.alive||{}).parts||[]).find(q=>q.g===g);if(!pt)return;
 const w=Math.sin(a*(pt.sp||6)+(pt.ph||0))*cl(a/.5);X.translate(pt.piv[0],pt.piv[1]);if(pt.flap)X.scale(1-pt.flap*Math.abs(w),1);else if(pt.flapY)X.scale(1,1-pt.flapY*Math.abs(w));else X.rotate(w*(pt.amp||12)*Math.PI/180);X.translate(-pt.piv[0],-pt.piv[1])}
function numT(it,t){if(!it.rot)return;const q=K.rot0!=null?ease(ph(t,K.rot0,K.rot1)):1;X.translate(it.piv[0],it.piv[1]);X.rotate(it.rot*Math.PI/180*q);X.translate(-it.piv[0],-it.piv[1])}
// bledé číslo pod fixkou: prvá snímka (a koniec slučky) nesmie byť prázdny papier (26.12.2026)
function ghost(){X.save();X.translate(FIT.tx,FIT.ty);X.scale(FIT.s,FIT.s);for(const it of A.items)if(it.k==='num')
 strokeIt(it,1,'rgba(27,27,34,.16)',(it.w||15)*1.25/Math.sqrt(FIT.s));X.restore()}
function strokeIt(it,p,col,w){if(p<=0)return;X.save();X.strokeStyle=col;X.lineWidth=w;X.lineCap='round';X.lineJoin='round';X.setLineDash([it.len*p,it.len+10]);X.stroke(it.p2);X.restore()}
function ptOf(it,p,t){const q=it.el.getPointAtLength(it.len*p);let x=q.x,y=q.y;
 if(it.rot&&K.rot0!=null&&t>K.rot0){const a=it.rot*Math.PI/180*ease(ph(t,K.rot0,K.rot1)),dx=x-it.piv[0],dy=y-it.piv[1];x=it.piv[0]+dx*Math.cos(a)-dy*Math.sin(a);y=it.piv[1]+dx*Math.sin(a)+dy*Math.cos(a)}
 return [x*FIT.s+FIT.tx,y*FIT.s+FIT.ty]}
function fx(t){const a=t>K.alive0&&t<K.erase1?t-K.alive0:0,f=(A.alive||{}).fx;if(!a||!f)return;const c=A.fxAt||[(A.box[0]+A.box[2])/2,A.box[3]];
 X.save();if(f==='ripples'){for(let k=0;k<3;k++){const r=(a*.55+k/3)%1;X.globalAlpha=(1-r)*.5;X.strokeStyle='#4aa3df';X.lineWidth=5/FIT.s;X.beginPath();X.ellipse(c[0],c[1],180+r*300,20+r*36,0,0,7);X.stroke()}}
 else{for(let k=0;k<6;k++){const r=(a*.45+k/6)%1,x=c[0]+Math.sin(k*2.3+a)*120,y=c[1]-r*420;X.globalAlpha=Math.sin(r*Math.PI)*.85;X.save();X.translate(x,y);X.scale(1.2+r,1.2+r);
  if(f==='hearts'){X.fillStyle='#ff5d8f';X.beginPath();X.moveTo(0,8);X.bezierCurveTo(-18,-6,-8,-20,0,-10);X.bezierCurveTo(8,-20,18,-6,0,8);X.fill()}
  else if(f==='bubbles'){X.strokeStyle='#4aa3df';X.lineWidth=3;X.beginPath();X.arc(0,0,9,0,7);X.stroke()}
  else if(f==='notes'){X.fillStyle=INK;X.font='bold 34px sans-serif';X.fillText('\u266A',-10,10)}
  else if(f==='zzz'){X.fillStyle='#5470c6';X.font='bold 34px sans-serif';X.fillText('z',-10,10)}
  else if(f==='sparkle'){X.fillStyle='#ffc21a';X.beginPath();for(let i=0;i<8;i++){const rr=i%2?4:13,aa=i*Math.PI/4;X.lineTo(Math.cos(aa)*rr,Math.sin(aa)*rr)}X.fill()}
  X.restore()}}
 X.restore()}
function frame(t){
 paper();if(t<K.numEnd)ghost();X.save();X.translate(FIT.tx,FIT.ty);X.scale(FIT.s,FIT.s);
 const bt=bodyT(t),fp=ease(ph(t,K.fill0,K.fill1)),clipY=(1500-fp*1300-FIT.ty)/FIT.s;
 const wipe=()=>{X.beginPath();X.rect(-5000,clipY,20000,20000);X.clip()};
 const fills=A.fills||[];
 // výplne prostredia za zvieraťom
 if(fp>0){X.save();wipe();for(const f of fills)if(f.env==='back'){X.fillStyle=f.c;X.fill(f.p2)}X.restore()}
 fx(t);
 let penAt=null;
 X.save();applyT(bt);
 if(fp>0){X.save();wipe();for(const f of fills)if(!f.env){X.save();partT(f.g,t);X.fillStyle=f.c;X.fill(f.p2);X.restore()}X.restore()}
 const glow=t>K.glow0&&t<K.glow1+.6?Math.sin(Math.PI*ph(t,K.glow0,K.glow1+.6)):0;
 for(const r of TL){if(r.it.k==='env'||t<r.t0)continue;const it=r.it,p=ease(ph(t,r.t0,r.t1));
  X.save();if(it.k==='num')numT(it,t);partT(it.g,t);
  let col=COL[it.c]||it.c||INK;const w=(it.w||15)/Math.sqrt(FIT.s);
  if(it.k==='num'&&glow>.05){strokeIt(it,1,'rgba(255,107,0,'+(.35*glow)+')',w+34*glow/FIT.s);col=ACC}
  strokeIt(it,p,col,w);X.restore();if(t<r.t1)penAt=ptOf(it,p,t)}
 if(t>K.eye){const e=outB(ph(t,K.eye,K.eye+.3));let bl=1;const a=t>K.alive0?t-K.alive0:0;if(a){const q=a%2.6;if(q>2.35)bl=Math.abs(Math.cos((q-2.35)/.25*Math.PI))}
  for(const [x,y,r,g] of A.eyes||[]){X.save();partT(g,t);X.translate(x,y);X.scale(e,e*Math.max(.12,bl));X.fillStyle=INK;X.beginPath();X.arc(0,0,r||11,0,7);X.fill();
   X.fillStyle='#fff';X.beginPath();X.arc((r||11)*.3,-(r||11)*.35,(r||11)*.33,0,7);X.fill();X.restore()}
  if(t<K.eye+.35&&A.eyes&&A.eyes[0])penAt=[A.eyes[0][0]*FIT.s+FIT.tx,A.eyes[0][1]*FIT.s+FIT.ty]}
 X.restore();
 // prostredie vpredu (voda, tráva) sa nehýbe so zvieraťom
 if(fp>0){X.save();wipe();const a=t>K.alive0?t-K.alive0:0;X.translate(0,a?Math.sin(a*2.4+1)*4:0);for(const f of fills)if(f.env==='front'){X.fillStyle=f.c;X.fill(f.p2)}X.restore()}
 for(const r of TL){if(r.it.k!=='env'||t<r.t0)continue;const p=ease(ph(t,r.t0,r.t1)),a=t>K.alive0&&t<K.erase1?t-K.alive0:0;
  X.save();X.translate(a?Math.sin(a*1.6+r.t0)*12:0,0);strokeIt(r.it,p,COL[r.it.c]||r.it.c||COL.blue,(r.it.w||12)/Math.sqrt(FIT.s));X.restore();if(t<r.t1)penAt=ptOf(r.it,p,t)}
 X.restore();
 // fixka: počas kreslenia, medzi ťahmi sa presúva
 const pEnd=K.fill0+.05;
 if(t<pEnd){let xy=penAt;if(!xy){const nxt=TL.find(r=>r.t0>t),prv=[...TL].reverse().find(r=>r.t1<=t);
   const a=prv?ptOf(prv.it,1,t):[900,1500],b=nxt?ptOf(nxt.it,0,t):(K.eye>t&&A.eyes&&A.eyes[0]?[A.eyes[0][0]*FIT.s+FIT.tx,A.eyes[0][1]*FIT.s+FIT.ty]:[1150,1700]);
   const t0=prv?prv.t1:.15,t1=nxt?nxt.t0:(K.eye>t?K.eye:pEnd),q=ease(ph(t,t0,t1));xy=[a[0]+(b[0]-a[0])*q,a[1]+(b[1]-a[1])*q-Math.sin(q*Math.PI)*60]}
  X.save();X.globalAlpha=Math.min(1,ph(pEnd,t,t+.25)||cl((pEnd-t)/.25));pen(xy[0],xy[1]);X.restore()}
 // titulok hore
 const q=A.num+' \u2192 ?',ans=A.num+' = '+A.name;
 if(t<K.cap||t>K.erase1-.05)caption(q,1+(t>K.numEnd&&t<K.parts0?.05*Math.sin(t*9):0));else caption(ans,outB(ph(t,K.cap,K.cap+.45)));
 if(t>K.erase0){const e=ease(ph(t,K.erase0,K.erase1));X.save();X.beginPath();X.rect(0,0,W,H*e);X.clip();paper();ghost();caption(q);X.restore()}
}

// ---------- zvuk (zadarmo, v prehliadači) ----------
function rng(s){return ()=>{s=(s*16807)%2147483647;return (s-1)/2147483646}}
async function makeAudio(){
 const sr=44100,T=TOTAL,ac=new OfflineAudioContext(2,Math.ceil(sr*T),sr),R=rng(O.seed*7919+13);
 const master=ac.createGain();master.gain.value=.8;master.connect(ac.destination);
 const comp=ac.createDynamicsCompressor();comp.threshold.value=-14;comp.ratio.value=4;comp.connect(master);
 const mus=ac.createGain();mus.gain.value=.55;mus.connect(comp);const sfx=ac.createGain();sfx.gain.value=.9;sfx.connect(comp);
 const nb=ac.createBuffer(1,sr*2,sr),nd=nb.getChannelData(0);for(let i=0;i<nd.length;i++)nd[i]=Math.random()*2-1;
 function note(f,t,d,type,vol,dst,dec){const o=ac.createOscillator(),g=ac.createGain();o.type=type;o.frequency.value=f;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(vol,t+.006);
  g.gain.exponentialRampToValueAtTime(.0008,t+d*(dec||1));o.connect(g);g.connect(dst);o.start(t);o.stop(t+d*(dec||1)+.05)}
 function noise(t,d,f,q,vol,dst,curve){const s=ac.createBufferSource();s.buffer=nb;s.loop=true;const b=ac.createBiquadFilter();b.type='bandpass';b.frequency.value=f;b.Q.value=q;
  const g=ac.createGain();g.gain.setValueAtTime(0,t);if(curve)g.gain.setValueCurveAtTime(curve.map(v=>v*vol),t,d);else{g.gain.linearRampToValueAtTime(vol,t+.01);g.gain.exponentialRampToValueAtTime(.001,t+d)}
  s.connect(b);b.connect(g);g.connect(dst);s.start(t,R()*1.5);s.stop(t+d+.05);return b}
 // hudba: 6 tóniny x 4 postupy x tempo podľa seed
 const roots=[261.63,293.66,329.63,349.23,392,220],root=roots[Math.floor(R()*roots.length)],bpm=108+Math.floor(R()*18),b=60/bpm;
 const progs=[[0,7,9,5],[0,5,7,7],[0,9,5,7],[0,4,5,7]],pr=progs[Math.floor(R()*progs.length)],maj=[0,2,4,5,7,9,11,12,14,16];
 const tri=deg=>{const f=x=>root*Math.pow(2,x/12);const m={0:[0,4,7],2:[2,5,9],4:[4,7,11],5:[5,9,12],7:[7,11,14],9:[9,12,16]}[deg]||[0,4,7];return m.map(f)};
 const mel=[];for(let i=0;i<16;i++)mel.push(R()<.3?null:maj[Math.floor(R()*8)]);
 const end=T-.5;let k=0;for(let t=0;t<end;t+=b/2,k++){const ch=tri(pr[Math.floor(k/8)%4]);
  note(ch[k%3]*2,t,.32,'triangle',.11,mus);if(k%8===0||k%8===5)note(ch[0]*.5,t,.5,'sine',.32,mus);
  if(k%4===0){const o=ac.createOscillator(),g=ac.createGain();o.frequency.setValueAtTime(120,t);o.frequency.exponentialRampToValueAtTime(45,t+.12);g.gain.setValueAtTime(.55,t);g.gain.exponentialRampToValueAtTime(.001,t+.18);o.connect(g);g.connect(mus);o.start(t);o.stop(t+.2)}
  if(k%2===1)noise(t,.04,9000,.7,.05,mus);if(k%4===2)noise(t,.09,2500,.6,.12,mus);
  const m=mel[k%16];if(m!=null&&k%2===0)note(root*2*Math.pow(2,m/12),t,.45,'sine',.12,mus,1.2)}
 // fixka: škrabanie pri každom ťahu
 for(const r of TL){const at=Math.max(0,r.t0),d=r.t1-at;if(d<.05)continue;const n=Math.max(8,Math.round(d*60)),cv=new Float32Array(n);for(let i=0;i<n;i++){const x=i/(n-1);cv[i]=(.55+.45*Math.abs(Math.sin(x*d*2*Math.PI*7)))*Math.min(1,x*8,(1-x)*10)}
  noise(at,d,3600,.7,.5,sfx,cv)}
 if(K.rot0!=null)noise(K.rot0,K.rot1-K.rot0,1200,.8,.3,sfx,new Float32Array([0,.8,1,.4,0]));
 note(900,K.eye,.12,'sine',.3,sfx);note(1800,K.eye,.06,'sine',.12,sfx);
 [1046.5,1318.5,1568,2093].forEach((f,i)=>note(f,K.cap+i*.07,.8,'sine',.16,sfx));
 const mv=(A.alive||{}).move,a0=K.alive0;
 if((A.alive||{}).fx==='ripples')noise(a0,.7,900,.5,.35,sfx,new Float32Array([0,1,.6,.3,0]));
 if(mv==='hop')for(let i=0;i<5;i++){const t=a0+.49+i*.98;const o=ac.createOscillator(),g=ac.createGain();o.frequency.setValueAtTime(220,t);o.frequency.exponentialRampToValueAtTime(520,t+.15);g.gain.setValueAtTime(.18,t);g.gain.exponentialRampToValueAtTime(.001,t+.2);o.connect(g);g.connect(sfx);o.start(t);o.stop(t+.22)}
 else for(let i=0;i<4;i++)note(600+i*90,a0+.1+i*.09,.1,'sine',.12,sfx);
 noise(K.erase0,.8,2500,.5,.35,sfx,new Float32Array([0,.7,1,.5,0]));
 const buf=await ac.startRendering();
 const L=buf.getChannelData(0),Rr=buf.getChannelData(1),N=L.length,dv=new DataView(new ArrayBuffer(44+N*4));
 const ws=(o,s)=>{for(let i=0;i<s.length;i++)dv.setUint8(o+i,s.charCodeAt(i))};
 ws(0,'RIFF');dv.setUint32(4,36+N*4,true);ws(8,'WAVEfmt ');dv.setUint32(16,16,true);dv.setUint16(20,1,true);dv.setUint16(22,2,true);dv.setUint32(24,sr,true);dv.setUint32(28,sr*4,true);dv.setUint16(32,4,true);dv.setUint16(34,16,true);ws(36,'data');dv.setUint32(40,N*4,true);
 for(let i=0;i<N;i++){dv.setInt16(44+i*4,Math.max(-1,Math.min(1,L[i]))*32767,true);dv.setInt16(46+i*4,Math.max(-1,Math.min(1,Rr[i]))*32767,true)}
 const u=new Uint8Array(dv.buffer);let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)}
