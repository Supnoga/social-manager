// Formát Top 5 (21.12.2026): tabuľka 5→1 hore, každá položka ako veľký kreslený obrázok (Fluent Emoji), čísla naskakujú,
// žlté titulky po 1–2 slovách, koniec nadväzuje na začiatok (slučka). Dáta z data.json: D (scenár + časy), PICS {kľúč: svg}.
const W=1080,H=1920,cv=document.getElementById('c'),g=cv.getContext('2d');
const S=Math.sin,C=Math.cos,PI=Math.PI,INK='#1d1a2b',LW=7,GY=1330;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,p)=>a+(b-a)*p;
const E=p=>1-Math.pow(1-cl(p),3),EB=p=>{p=cl(p);const c=2.2;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const fmt=v=>Math.round(v).toLocaleString('en-US');
function rr(x,y,w,h,r,fill,lw=LW){g.beginPath();g.roundRect(x,y,w,h,r);if(fill){g.fillStyle=fill;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.stroke()}}
function circ(x,y,r,fill,lw=LW){g.beginPath();g.arc(x,y,r,0,PI*2);if(fill){g.fillStyle=fill;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.stroke()}}
function txt(s,x,y,px,o={}){g.save();g.font=`${o.w||900} ${px}px "Arial Black", Inter, sans-serif`;g.textAlign=o.al||'center';g.textBaseline='middle';
 if(o.max){const w=g.measureText(s).width;if(w>o.max){px*=o.max/w;g.font=`${o.w||900} ${px}px "Arial Black", Inter, sans-serif`}}
 g.globalAlpha*=o.a??1;g.lineJoin='round';if((o.st??px*.18)>0){g.lineWidth=o.st??px*.18;g.strokeStyle=o.sc||INK;g.strokeText(s,x,y)}g.fillStyle=o.c||'#fff';g.fillText(s,x,y);g.restore()}
function sky(a,b){const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,a);q.addColorStop(1,b);g.fillStyle=q;g.fillRect(0,0,W,H)}
const IMG={};
function pic(k,x,y,size,o={}){const im=IMG[k];if(!im)return false;const r=im.height/im.width||1,mh=o.mh||460;if(size*r>mh)size=mh/r;const h=size*r;g.save();g.translate(x,y);if(o.rot)g.rotate(o.rot);
 g.scale(o.sx||1,o.sy||1);g.globalAlpha*=o.a??1;g.drawImage(im,-size/2,-h,size,h);g.restore();return true}
function burst(x,y,r,p,col){if(p<=0||p>=1)return;g.save();g.globalAlpha=1-p;for(let i=0;i<14;i++){const a=i/14*PI*2,r0=r*(.3+p*.6),r1=r*(.5+p);g.beginPath();g.moveTo(x+C(a)*r0,y+S(a)*r0);g.lineTo(x+C(a)*r1,y+S(a)*r1);g.lineWidth=12;g.lineCap='round';g.strokeStyle=col;g.stroke()}g.restore()}

// ---------- časy ----------
const IT=D.items.slice().sort((a,b)=>b.rank-a.rank);   // 5,4,3,2,1
const T1=IT[4].t0,TEND=D.outro_t;
const LK=(D.look||0)%6;   // 28.12.2026: šesť vzhľadov (farby scén, tabuľka, pozadie), aby videá neboli rovnaké
const PALS=[null,[['#7fd6ff','#dff6ff','#3f9fd0'],['#8ee6cf','#e3fbf4','#3fa98d'],['#a9b8ff','#e6eaff','#6b7bd6'],['#ffd08f','#fff0d6','#d99a45'],['#0d2b52','#1f6aa5','#081a33']],
 [['#ff8fb8','#ffe0ec','#d14f84'],['#c79bff','#efe2ff','#8a55d1'],['#ffb37a','#ffe8d3','#d97b35'],['#ff9c9c','#ffe3e3','#cf5050'],['#5a0f3c','#c22a6e','#34071f']],
 [['#1f3b2c','#3f7a55','#12251b'],['#3a4a1c','#7f9b3a','#222c10'],['#244a4a','#4f9a92','#142b2b'],['#5a3f1c','#b07f3a','#33230f'],['#0e1f16','#2f8a4e','#07100b']],
 [['#23264a','#4a4fa3','#14162e'],['#3b1f52','#8a46b5','#21112e'],['#102f4d','#2a78b8','#0a1c2e'],['#4d1f33','#b5466f','#2c121d'],['#0a0a18','#5a3ad6','#05050c']],
 [['#ffe45c','#fff6c2','#e0b400'],['#ff9f5c','#ffe3c9','#d96b1f'],['#8fe36b','#e6fbd9','#57ab35'],['#6be0e3','#dcfafb','#35a3a6'],['#b3201c','#ff7a3d','#6b0f0d']]];
const HK=[['#2f8fd0','#0d3f66'],['#16b8a6','#0b4f4a'],['#ff6f9f','#7a1f47'],['#3f8f4f','#10301a'],['#6a4be0','#1b1147'],['#ff9a2f','#9c2f0a']][LK],DARK=LK===2||LK===3||LK===4;
const PAL=PALS[LK]||[['#ffc98a','#ffe9c7','#e0a35e'],['#a9dba0','#e4f5d9','#6fae5f'],['#ffb3a3','#ffe2d6','#d98a7a'],['#ffe08a','#fff4cf','#d9b46a'],['#3a2a5e','#7a4a8a','#2b2140']];
const ROWC=['#7d5cc4','#2f9e6a','#d9783a','#3a8fd9','#d2302c'];

// ---------- tabuľka ----------
function board(t){txt(D.board,540,170,64,{c:'#fff',max:860});
 for(const o of IT){const y=262+(o.rank-1)*92,shown=t>=o.tn-.05,hot=(t>=o.t0&&t<(o.rank==1?TEND:o.t1))||(o.rank==1&&t>=T1&&t<TEND);
  g.save();g.translate(450,y);const k=shown?1+.12*Math.max(0,1-(t-o.tn)*3):1;g.scale(k,k);
  rr(-360,-40,720,80,22,hot?'#ffd23f':DARK?'rgba(20,18,34,.82)':'rgba(255,255,255,.9)',5);circ(-318,0,32,ROWC[o.rank-1],5);txt(''+o.rank,-318,2,40,{c:'#fff',st:8});
  if(shown){txt(o.name,-270,2,44,{al:'left',c:hot||!DARK?INK:'#fff',st:0,max:o.value!=null||o.label?380:600});if(t>=o.tv)txt(valText(o,t),340,2,40,{al:'right',c:hot||!DARK?'#c0392b':'#ffd23f',st:0,max:240})}
  else{const q=(o.rank==1&&t>=T1)?(1+.15*S(t*12)):1;txt('?',-160,2,50*q,{c:'#999',st:0})}
  g.restore()}}
function valText(o,t){if(o.value==null)return o.label||'';return (o.pre||'')+fmt(o.value*E((t-o.tv)/.9))+(o.suf||'')}
function badge(o,t){if(t<o.tv||(o.value==null&&!o.label))return;const p=t-o.tv;g.save();g.translate(540,820);const k=EB(p*3.5);g.scale(k,k);
 const s=valText(o,t);g.font='900 96px "Arial Black",sans-serif';const w=Math.min(900,g.measureText(s).width+80);
 rr(-w/2,-75,w,150,50,'#fff');txt(s,0,0,96,{c:'#c0392b',st:0,max:w-60});if(D.unit)txt(D.unit,0,112,40,{c:'#fff',max:860});g.restore()}
function stamp(s,x,y,t,t0){if(t<t0)return;const k=lerp(2.2,1,E((t-t0)*5));g.save();g.translate(x,y);g.rotate(-.18);g.scale(k,k);g.globalAlpha=cl((t-t0)*6);
 g.font='900 72px "Arial Black",sans-serif';const w=g.measureText(s).width+60;g.lineWidth=12;g.strokeStyle='#d2302c';g.strokeRect(-w/2,-60,w,120);txt(s,0,4,72,{c:'#d2302c',st:0});g.restore()}

// ---------- titulky ----------
const WS=D.words,CH=[];{let cur=[];WS.forEach((w,i)=>{cur.push(i);if(cur.length===2||/[.,?!:]$/.test(w.w)){CH.push(cur);cur=[]}});if(cur.length)CH.push(cur)}
function caption(t){const c=CH.find(c=>t>=WS[c[0]].s&&t<WS[c[c.length-1]].e+.15);if(!c)return;const s=c.map(i=>WS[i].w.replace(/^["']+|[.,:!?"']+$/g,'')).join(' ').toUpperCase();
 const k=1+.08*Math.max(0,1-(t-WS[c[0]].s)*6);txt(s,540,1500,78*k,{c:'#ffd23f',st:16,max:900})}

// ---------- scény ----------
function hookScene(t,end){sky(HK[0],HK[1]);for(let i=0;i<14;i++){const q=((t*.25+i*.137)%1);circ(80+((i*173)%920),1400-q*700,6+(i%3)*4,'rgba(255,255,255,.35)',2)}
 const lt=end?t-TEND:t,x=end?lerp(1400,500,E(lt/.7)):500+S(t*1.3)*30,y=1240+S(t*2)*14;
 pic(D.hook.key,x,y,620,{rot:S(t*1.7)*.05,sy:1+.03*S(t*4)});
 if(!end&&D.hook.label){g.save();g.translate(540,820);const k=EB(t*2.5);g.scale(k,k);g.font='900 80px "Arial Black",sans-serif';const w=Math.min(900,g.measureText(D.hook.label).width+90);
  rr(-w/2,-70,w,140,50,'#fff');txt(D.hook.label,0,4,80,{c:'#1d6fa8',st:0,max:w-50});g.restore()}
 stamp('NOT IN TOP 5',540,end?1180:1140,t,end?TEND+.9:D.hook.ts)}
function deco(t){g.save();g.fillStyle='rgba(255,255,255,.13)';if(LK===1)for(let i=0;i<9;i++){g.beginPath();g.ellipse((i*271+t*40)%1300-100,700+(i*97)%500,120,42,0,0,7);g.fill()}
 else if(LK===2){for(let i=0;i<7;i++)for(let j=0;j<8;j++){g.beginPath();g.arc(j*150+(i%2)*75+t*18%150-60,740+i*92,20,0,7);g.fill()}}else if(LK===3)for(let i=0;i<12;i++){g.beginPath();g.moveTo(i*110-40,1330);g.lineTo(i*110+20,1010+(i*53)%170);g.lineTo(i*110+80,1330);g.fill()}
 else if(LK===4){g.strokeStyle='rgba(255,255,255,.16)';g.lineWidth=4;for(let i=0;i<14;i++){g.beginPath();g.moveTo(540+(i-7)*60,900);g.lineTo(540+(i-7)*260,1330);g.stroke()}}else if(LK===5){g.translate(480,1080);g.rotate(t*.15);for(let i=0;i<12;i++){g.rotate(PI/6);g.beginPath();g.moveTo(0,0);g.lineTo(-90,-1300);g.lineTo(90,-1300);g.fill()}}g.restore()}
function itemScene(o,t){const P=PAL[5-o.rank]||PAL[0];sky(P[0],P[1]);deco(t);
 if(o.rank==1){for(let i=0;i<30;i++)circ((i*317)%W,(i*211)%800+40,3,'rgba(255,255,220,.7)',0)}
 rr(-10,GY,W+20,700,0,P[2],0);g.fillStyle='rgba(0,0,0,.12)';g.beginPath();g.ellipse(480,GY+6,250,26,0,0,PI*2);g.fill();
 const lt=t-o.tn;
 if(t<o.tn){g.save();g.translate(540,1050);const k=EB((t-o.t0)*4);g.scale(k,k);txt('#'+o.rank,0,0,240,{c:'#ffd23f',st:24});g.restore();
  if(o.rank==1){const bx=540+S(t*3.1)*160+S(t*7.3)*40,by=1050+C(t*2.3)*120;pic(o.key,bx,by,90,{rot:S(t*9)*.2})}}
 else{const x=lerp(1500,480,E(lt/.55)),sz=o.rank==1?lerp(90,640,EB(lt*1.8)):620,bob=Math.abs(S(t*3.2))*18;
  pic(o.key,x,GY+8-bob,sz,{mh:o.rank==1?lerp(80,470,EB(lt*1.8)):460,rot:S(t*2.1)*.05*(1-cl(1-lt*2)),sx:1+.025*S(t*6.4),sy:1-.025*S(t*6.4)});
  burst(480,GY-230,420,lt*1.6,o.rank==1?'#ffd23f':'#fff')}
 badge(o,t)}
function frame(t){g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,W,H);
 if(t<IT[0].t0||t>=TEND)hookScene(t,t>=TEND);
 else itemScene([...IT].reverse().find(o=>t>=o.t0),t);
 board(t);caption(t);
 for(const s of [...IT.map(o=>o.rank==1?o.tn:o.t0),TEND]){const d=t-s;if(d>=0&&d<.12){g.fillStyle=`rgba(255,255,255,${.5*(1-d/.12)})`;g.fillRect(0,0,W,H)}}}
async function boot(){await Promise.all(Object.entries(PICS).map(([k,svg])=>new Promise(r=>{const im=new Image();im.onload=()=>{IMG[k]=im;r()};im.onerror=r;
 let s=svg.replace(/width="\d+" height="\d+"/,'width="512" height="512"');im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(s)})));
 try{await document.fonts.ready}catch(e){}frame(0);window.renderFrame=i=>{frame(i/(D.fps||30));return cv.toDataURL('image/jpeg',.9)};window.READY=true}
boot();
