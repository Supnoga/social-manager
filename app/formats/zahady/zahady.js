// Formát „záhady za 30 s“ (Nobodunnit): knižnica scén kreslených kódom.
// Vstup: SPEC = {T, words:[{w,s,e}], sents:[{s,e,scene:{type,...}}], title}. Kreslí frame(t) na plátno 1080x1920.
const W=1080,H=1920,cv=document.getElementById('c');let g=cv.getContext('2d');
const S=Math.sin,C=Math.cos,PI=Math.PI,INK='#1d1a2b',LW=7,AMBER='#f2a53a',RED='#d63b3b',PAPER='#e4d6b4';
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),E=p=>1-Math.pow(1-cl(p),3),EB=p=>{p=cl(p);const c=2.2;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const WORDS=SPEC.words,SN=SPEC.sents,TOTAL=SPEC.T;
const norm=s=>String(s||'').toLowerCase().replace(/[^a-z0-9]/g,'');
const wAt=(w,after=0)=>{const x=WORDS.find(o=>o.s>=after-0.05&&norm(o.w).startsWith(norm(w)));return x?x.s:after};
let seed=7;const R=()=>{seed=(seed*16807)%2147483647;return seed/2147483647};
function hash(s){let h=7;for(const c of String(s))h=(h*31+c.charCodeAt(0))%1e6;return h}
// ---------- kresliace pomôcky ----------
function poly(p,f,lw=LW){g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath();if(f){g.fillStyle=f;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.lineJoin='round';g.stroke()}}
function rr(x,y,w,h,r,f,lw=LW){g.beginPath();g.roundRect(x,y,w,h,r);if(f){g.fillStyle=f;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.stroke()}}
function circ(x,y,r,f,lw=LW){g.beginPath();g.arc(x,y,Math.max(.1,r),0,PI*2);if(f){g.fillStyle=f;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.stroke()}}
function line(x1,y1,x2,y2,w,col=INK){g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.lineCap='round';g.lineWidth=w;g.strokeStyle=col;g.stroke()}
function limb(x,y,a,len,w,col){const x2=x+S(a)*len,y2=y+C(a)*len;line(x,y,x2,y2,w+LW*2,INK);line(x,y,x2,y2,w,col);return[x2,y2]}
function fit(s,px,maxw){g.font=`900 ${px}px "Arial Black",Inter,sans-serif`;const w=g.measureText(s).width;return w>maxw?px*maxw/w:px}
function txt(s,x,y,px,o={}){s=String(s);if(o.max)px=fit(s,px,o.max);g.save();g.font=`${o.w||900} ${px}px "Arial Black",Inter,sans-serif`;g.textAlign=o.al||'center';g.textBaseline='middle';g.globalAlpha*=o.a??1;
 if(o.st!==0){g.lineJoin='round';g.lineWidth=o.st??px*.18;g.strokeStyle=o.sc||'#05060c';g.strokeText(s,x,y)}g.fillStyle=o.c||'#fff';g.fillText(s,x,y);g.restore()}
function sky(a,b){const q=g.createLinearGradient(0,0,0,H);q.addColorStop(0,a);q.addColorStop(1,b);g.fillStyle=q;g.fillRect(0,0,W,H)}
function glow(x,y,r,rgb,a){g.save();g.globalCompositeOperation='lighter';const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,`rgba(${rgb},${a})`);q.addColorStop(1,`rgba(${rgb},0)`);g.fillStyle=q;g.fillRect(x-r,y-r,2*r,2*r);g.restore()}
function fog(t,y,a=.25){for(let i=0;i<6;i++){const x=((i*260+t*30)%1500)-200;g.fillStyle=`rgba(170,180,210,${a*.5})`;g.beginPath();g.ellipse(x,y+S(i)*40,320,60,0,0,PI*2);g.fill()}}
function off(w,h,fn){const c=document.createElement('canvas');c.width=w;c.height=h;const o=g;g=c.getContext('2d');try{fn()}finally{g=o}return c}
// ---------- postavy ----------
function guy(o){const s=o.s||1;g.save();g.translate(o.x,o.y);g.scale(s*(o.flip?-1:1),s);g.translate(0,-(o.bob||0));
 const hipY=-150,shY=-300,skin=o.skin||'#f0c4a0',pc=o.pants||'#3b4a6b',sh=o.shirt||'#8c2f39';
 const leg=(a,k)=>{const[kx,ky]=limb(a>0?8:-8,hipY,a,80,30,pc);const[fx,fy]=limb(kx,ky,a+(k||0),75,28,pc);rr(fx-8,fy-14,52,26,12,o.shoe||'#2a2a2a',5)};
 leg(o.lR||0,o.kR);g.save();g.translate(0,hipY);g.rotate(o.lean||0);g.translate(0,-hipY);
 const arm=(a,f,side)=>{const[ex,ey]=limb(side*28,shY+22,a,70,26,sh);const[hx,hy]=limb(ex,ey,a+(f||0),62,24,sh);circ(hx,hy,17,skin,5);return[hx,hy]};
 arm(o.aR??.2,o.fR??-.3,1);poly([[-46,hipY+10],[46,hipY+10],[52,shY+20],[34,shY],[-34,shY],[-52,shY+20]],sh);
 if(o.skirt){poly([[-46,-205],[46,-205],[86+S((o.t||0)*7)*14,-70],[-86+S((o.t||0)*7+1)*14,-70]],o.skirt);poly([[-40,-170],[40,-170],[30,-100],[-30,-100]],'#e9e1cf',4)}
 const hy=shY-62;g.save();g.translate(0,hy+40);g.rotate(o.look||0);g.translate(0,-hy-40);rr(-14,shY-24,28,30,8,skin,5);circ(0,hy,58,skin);
 if(o.hat){rr(-70,hy-40,140,18,8,'#22202c',5);rr(-46,hy-100,92,66,12,'#22202c',5)}else{g.beginPath();g.arc(0,hy-6,60,PI*1.05,PI*1.95);g.lineWidth=26;g.strokeStyle=o.hair||'#3a2418';g.stroke()}
 const blink=((o.t||0)*.9+(o.seed||0))%3.2<.12;if(blink){line(12,hy-4,30,hy-4,6);line(-20,hy-4,-2,hy-4,6)}else{circ(21,hy-4,7,INK,0);circ(-11,hy-4,7,INK,0)}
 if(o.mood==='sad'){g.beginPath();g.arc(10,hy+40,14,PI*1.15,PI*1.85);g.lineWidth=6;g.strokeStyle=INK;g.stroke()}else{g.beginPath();g.ellipse(12,hy+26,8,11,0,0,PI*2);g.fillStyle=INK;g.fill()}
 g.restore();const fh=arm(o.aL??-.2,o.fL??-.3,-1);if(o.tool)o.tool(fh[0],fh[1]);g.restore();leg(o.lL||0,o.kL);g.restore()}
function pose(act,t){const p=t*PI*2;if(act==='dance')return{aL:-2.6+S(p*1.1)*.5,fL:-.4+S(p*2.2)*.4,aR:2.5+S(p*1.1+1)*.5,fR:.4,lL:S(p*1.1)*.6,kL:-.4*Math.max(0,S(p*1.1)),lR:-S(p*1.1)*.45,kR:-.4*Math.max(0,-S(p*1.1)),bob:Math.abs(S(p*1.1))*26,lean:S(p*.55)*.12,look:S(p)*.15};
 if(act==='walk'||act==='run'){const k=act==='run'?1.8:1;return{lL:S(p*k)*.55,lR:-S(p*k)*.55,kR:-.3*Math.max(0,-C(p*k)),aL:-S(p*k)*.6,aR:S(p*k)*.6,fL:-.5,fR:-.5,bob:Math.abs(S(p*k))*10,lean:act==='run'?.15:0}}
 if(act==='look')return{aL:-.2,aR:.3,fR:-2.2,look:S(t*1.3)*.25};return{aL:-.15,aR:.15,fL:-.2,fR:-.2,look:S(t*.8)*.08}}
function person(kind,x,y,s,t,act='stand',seedv=0){const P=pose(act,t);const w=kind==='woman';
 guy({x,y,s,t,...P,shirt:w?'#8c2f39':['#2f4f6b','#4b3b6b','#3f5a3a','#6b4a3a'][seedv%4],pants:w?'#8c2f39':'#2a2a33',skirt:w?'#5d2230':null,hat:kind==='man'&&seedv%2==0,hair:['#3a2418','#7a5230','#1d1a1a'][seedv%3],seed:seedv,mood:P.sad?'sad':''})}
function shade(x,y,s,t,ph,col='#120f1c',act='dance'){const p=t*PI*2*(1+ph*.3)+ph*7,mv=act==='dance'?1:.15,b=Math.abs(S(p))*14*mv;g.save();g.translate(x,y-b*s);g.scale(s,s);g.fillStyle=col;g.strokeStyle=col;g.lineCap='round';
 g.lineWidth=18;g.beginPath();g.moveTo(-8,-90);g.lineTo(-18+S(p)*22*mv,0);g.moveTo(8,-90);g.lineTo(18-S(p)*22*mv,0);g.stroke();g.beginPath();g.moveTo(-34,-100);g.lineTo(34,-100);g.lineTo(22,-190);g.lineTo(-22,-190);g.fill();
 g.lineWidth=14;g.beginPath();if(act==='dance'){g.moveTo(-18,-180);g.lineTo(-50+S(p)*16,-250-C(p)*20);g.moveTo(18,-180);g.lineTo(50-S(p+1)*16,-250+C(p)*20)}else{g.moveTo(-22,-180);g.lineTo(-30,-110);g.moveTo(22,-180);g.lineTo(30,-110)}g.stroke();g.beginPath();g.arc(0,-222,28,0,PI*2);g.fill();g.restore()}
// ---------- prostredia (kreslené raz) ----------
function house(x,y,w,h,col){poly([[x,y],[x+w,y],[x+w,y-h],[x+w/2,y-h-w*.55],[x,y-h]],col,6);g.save();g.globalAlpha=.55;for(let i=1;i<4;i++)line(x,y-h*i/4,x+w,y-h*i/4,6,'#2b1f1a');line(x+w*.2,y,x+w*.2,y-h,6,'#2b1f1a');line(x+w*.8,y,x+w*.8,y-h,6,'#2b1f1a');g.restore();
 for(let r=0;r<3;r++)for(let c=0;c<2;c++)rr(x+w*.28+c*w*.28,y-h+40+r*h/3.2,w*.16,h*.14,4,'#1a1626',4)}
function stars(n,ymax){for(let i=0;i<n;i++){g.fillStyle=`rgba(255,255,255,${.3+R()*.5})`;g.fillRect(R()*W,R()*ymax,3,3)}}
const LOOK=(window.SPEC&&window.SPEC.look)|0,MOODS=[null,'#1f6f7a','#7a4a1c','#5a2a86','#7a1f2c','#2f6b3a'];
const BG={};const GROUND={town:1200,forest:1250,snow:1250,mountains:1250,desert:1260,sea:1150,city:1230,field:1260,coast:1230,house:1260,museum:1300,space:2000,sky:2000};
function bg(set){if(BG[set])return BG[set];seed=hash(set);BG[set]=off(W,H,()=>{
 if(set==='town'){sky('#0b1022','#262a44');g.fillStyle='#151a30';g.beginPath();g.moveTo(430,1000);g.lineTo(430,600);g.lineTo(470,560);g.lineTo(505,180);g.lineTo(540,560);g.lineTo(580,600);g.lineTo(580,1000);g.fill();stars(40,700);
  house(-60,1250,300,560,'#6b4a3a');house(180,1230,220,420,'#7a5a42');house(700,1230,220,440,'#5e4636');house(880,1250,300,580,'#8a6a4a');g.fillStyle='#2a2634';g.fillRect(0,1200,W,720);
  for(let r=0;r<14;r++)for(let c=0;c<14;c++){const yy=1215+r*r*4.2+r*14,ww=40+r*9;rr(c*ww*1.08-((r%2)*ww/2),yy,ww,10+r*2.4,5,'#363144',0)}}
 else if(set==='forest'){sky('#070d14','#1a2a2a');stars(30,500);for(let l=0;l<3;l++)for(let i=0;i<9;i++){const x=i*140-40+l*50+R()*40,h=700+R()*300-l*120,c=['#0d1a1a','#132424','#1a2e2c'][l];poly([[x,1250],[x+70,1250-h],[x+140,1250]],c,0);g.fillStyle='#0c0f10';g.fillRect(x+62,1200,16,60)}g.fillStyle='#141a18';g.fillRect(0,1250,W,670)}
 else if(set==='snow'||set==='mountains'){sky('#0d1530','#3a4a6e');stars(50,600);poly([[-100,1250],[260,520],[520,1250]],'#5a6a8a',0);poly([[300,1250],[700,380],[1180,1250]],'#4a5a7a',0);poly([[260,520],[330,660],[200,660]],'#e8eef8',0);poly([[700,380],[790,560],[610,560]],'#e8eef8',0);g.fillStyle='#dfe6f2';g.fillRect(0,1250,W,670);for(let i=0;i<30;i++){g.fillStyle='rgba(160,175,205,.5)';g.beginPath();g.ellipse(R()*W,1300+R()*600,90,14,0,0,PI*2);g.fill()}}
 else if(set==='desert'){sky('#1a1030','#7a4a5a');circ(800,420,90,'#f2e6c8',0);stars(40,600);for(let i=0;i<3;i++){g.fillStyle=['#8a5a3e','#a06a46','#b8805a'][i];g.beginPath();g.moveTo(0,1100+i*90);for(let x=0;x<=W;x+=40)g.lineTo(x,1100+i*90-S(x*.005+i*2)*70);g.lineTo(W,H);g.lineTo(0,H);g.fill()}}
 else if(set==='sea'||set==='coast'){sky('#070b1c','#22304e');stars(50,700);circ(900,190,60,'#e9e7f5',0);g.fillStyle='#0d1830';g.fillRect(0,1150,W,770);
  if(set==='coast'){poly([[-20,1150],[-20,700],[260,760],[380,1150]],'#2a2a33',6);rr(120,420,90,330,6,'#e9e1cf');rr(110,390,110,50,8,'#b5342f');rr(130,330,70,60,6,'#f6d36b')}}
 else if(set==='city'){sky('#060914','#1c2340');stars(30,500);for(let i=0;i<11;i++){const x=i*100-10,h=350+R()*600;rr(x,1230-h,92,h,2,'#121626',0);for(let r=0;r<h/70-1;r++)for(let c=0;c<3;c++)if(R()>.45){g.fillStyle='rgba(255,200,110,.75)';g.fillRect(x+14+c*26,1230-h+30+r*70,14,22)}}g.fillStyle='#1d1f2a';g.fillRect(0,1230,W,690)}
 else if(set==='field'||set==='house'){sky('#0a0f1e','#2a3048');stars(40,700);circ(260,380,60,'#e9e7f5',0);g.fillStyle='#1e2a1e';g.fillRect(0,1260,W,660);
  poly([[480,1260],[480,900],[680,760],[880,900],[880,1260]],'#5e4636');poly([[440,910],[680,720],[920,910]],'#3a2a22');rr(640,1120,80,140,6,'#2a1d16');rr(530,970,80,80,6,'#f2c46b');rr(750,970,80,80,6,'#1a1626');line(380,1260,380,1000,10,'#2a1d16')}
 else if(set==='museum'){sky('#14101c','#2a2030');for(let i=0;i<4;i++){rr(60+i*260,560,200,260,6,'#6b5a3a',10);rr(80+i*260,580,160,220,4,i==1?'#14101c':'#3a4a5a',0)}g.fillStyle='#3a2e28';g.fillRect(0,1300,W,620);for(let i=0;i<12;i++)line(i*100,1300,i*100-300,H,4,'rgba(0,0,0,.3)')}
 else if(set==='space'){sky('#02030a','#0a0f24');stars(220,H);g.save();g.globalAlpha=.25;g.fillStyle='#4a3a7a';g.beginPath();g.ellipse(540,800,520,180,-.5,0,PI*2);g.fill();g.restore()}
 else {sky('#0a1430','#3a5078');stars(20,500)}
 const m=MOODS[LOOK%MOODS.length];if(m){g.save();g.globalCompositeOperation='color';g.globalAlpha=.62;g.fillStyle=m;g.fillRect(0,0,W,H);g.restore()}   // nálada príbehu (28.12.2026)
});return BG[set]}
function setOf(sc){const s=sc&&sc.set;return BG_OK.includes(s)?s:'town'}
const BG_OK=['town','forest','snow','mountains','desert','sea','city','field','coast','house','museum','space','sky'];
function windows(set,t){if(set!=='town')return;[[24,730],[108,730],[242,850],[762,830],[964,710],[1048,710]].forEach(([x,y],i)=>{const f=.7+.3*S(t*3+i*2.1);g.fillStyle=`rgba(255,${170+i*5},80,${.85*f})`;g.fillRect(x,y,i<4?34:46,i<4?54:76)})}
function waves(t,y){for(let r=0;r<7;r++){g.beginPath();const yy=y+30+r*95;for(let x=-20;x<=W+20;x+=20)g.lineTo(x,yy+S(x*.015+t*1.6+r)*12);g.lineWidth=6;g.strokeStyle=r%2?'#1d2c4e':'#2a3d66';g.stroke()}}
function backdrop(set,t,z=1){g.save();g.translate(W/2,1200);g.scale(z,z);g.translate(-W/2,-1200);g.drawImage(bg(set),0,0);windows(set,t);if(set==='sea'||set==='coast')waves(t,1150);if(set==='coast'){const a=t*1.4;g.save();g.globalAlpha=.25;g.fillStyle='#fff6c0';g.beginPath();g.moveTo(165,360);g.lineTo(165+C(a)*900,360+S(a)*120-60);g.lineTo(165+C(a)*900,360+S(a)*120+60);g.fill();g.restore()}g.restore()}
// ---------- titulky a nápisy ----------
function caption(t){const i=WORDS.findIndex(w=>t>=w.s&&t<w.e+.2);if(i<0)return;let si=SN.findIndex(s=>WORDS[i].s>=s.s-.01&&WORDS[i].s<=s.e+.01);if(si<0)si=0;
 const a=WORDS.findIndex(w=>w.s>=SN[si].s-.01);let b=WORDS.findIndex(w=>w.s>SN[si].e+.01);if(b<0)b=WORDS.length;const st=a+((i-a)-((i-a)%2));
 const ws=WORDS.slice(st,Math.min(st+2,b)),s=ws.map(w=>w.w.replace(/[.,:;!"]/g,'')).join(' ').toUpperCase(),hot=ws.some(w=>w.hot);
 const p=E((t-WORDS[st].s)/.12);g.save();g.translate(W/2,1470);g.scale(.85+.15*p,.85+.15*p);txt(s,0,0,hot?82:74,{c:hot?AMBER:'#fff',st:16,max:960});g.restore()}
function tag(s,t,t0,y=330){if(!s||t<t0)return;const a=E((t-t0)/.3);g.save();g.globalAlpha=a;g.font='800 44px Inter,"Arial Black",sans-serif';const w=Math.min(980,g.measureText(String(s)).width+80);rr(W/2-w/2,y-44,w,88,14,'rgba(10,10,20,.75)',0);txt(String(s).toUpperCase(),W/2,y,44,{c:'#e9e1cf',st:0,w:800,max:940});g.restore()}
function bigNum(s,y=330,px=120){txt(s,W/2,y,px,{c:AMBER,st:18,max:980})}
// ---------- ikony teórií ----------
const ICON={bread:()=>{rr(-110,-40,220,110,50,'#c58a4a',6);for(let i=0;i<7;i++)circ(-80+i*28,-10+(i%3)*28,9,'#1d1418',0)},
 mind:()=>{circ(0,0,80,'#d6b38f',6);for(let i=0;i<3;i++){g.beginPath();g.moveTo(-60+i*40,-110);g.lineTo(-40+i*40,-140);g.lineTo(-60+i*40,-170);g.lineWidth=8;g.strokeStyle=AMBER;g.stroke()}},
 curse:t=>{rr(-22,-10,44,110,6,'#e9e1cf',5);g.fillStyle=AMBER;g.beginPath();g.ellipse(0,-30+S(t*12)*3,14,26,0,0,PI*2);g.fill();g.fillStyle='rgba(0,0,0,.85)';g.beginPath();g.moveTo(-110,-120);g.lineTo(-80,-60);g.lineTo(-60,-110);g.fill();g.beginPath();g.moveTo(110,-120);g.lineTo(80,-60);g.lineTo(60,-110);g.fill()},
 alien:()=>{g.fillStyle='#8fd18a';g.beginPath();g.ellipse(0,0,70,95,0,0,PI*2);g.fill();g.fillStyle=INK;g.beginPath();g.ellipse(-28,-10,20,30,.4,0,PI*2);g.fill();g.beginPath();g.ellipse(28,-10,20,30,-.4,0,PI*2);g.fill()},
 storm:t=>{circ(-40,-40,50,'#8a94a8',0);circ(30,-50,60,'#8a94a8',0);circ(80,-20,40,'#8a94a8',0);poly([[0,0],[-30,70],[0,70],[-20,130],[40,40],[10,40],[30,0]],AMBER,4)},
 wave:t=>{for(let k=0;k<3;k++){g.beginPath();for(let x=-120;x<=120;x+=8)g.lineTo(x,-40+k*40+S(x*.05+t*6+k)*20);g.lineWidth=8;g.strokeStyle='#5aa3db';g.stroke()}},
 fire:t=>{poly([[-60,90],[-70,10],[-30,-40],[-20,20],[0,-110+S(t*14)*8],[30,10],[50,-30],[70,90]],'#ff7a2e',5);poly([[-30,90],[0,0],[30,90]],'#ffd23f',0)},
 money:()=>{rr(-100,-50,200,110,10,'#6fae6a',6);circ(0,5,30,'#4e8a4a',5);txt('$',0,8,48,{c:'#e9f5e0',st:0})},
 ice:()=>{poly([[-90,60],[-60,-80],[10,-110],[80,-60],[90,60]],'#bfe6f5',6);line(-40,-40,10,40,5,'#fff')},
 gas:t=>{for(let i=0;i<4;i++){const p=(t*.5+i/4)%1;circ(-40+i*28,60-p*140,20+p*30,`rgba(170,200,120,${.8-p*.7})`,0)}},
 animal:()=>{g.fillStyle='#6b4a3a';g.beginPath();g.ellipse(0,20,100,55,0,0,PI*2);g.fill();circ(90,-30,38,'#6b4a3a',0);line(-60,60,-60,110,14,'#6b4a3a');line(60,60,60,110,14,'#6b4a3a')},
 person:()=>{circ(0,-60,40,'#120f1c',0);poly([[-60,90],[-50,-10],[50,-10],[60,90]],'#120f1c',0);g.fillStyle='#120f1c';g.fillRect(-60,-110,120,16);g.fillRect(-38,-150,76,44)},
 ship:()=>{poly([[-120,10],[120,10],[90,70],[-90,70]],'#3a2a22');line(0,10,0,-130,8,'#3a2a22');poly([[6,-120],[90,-20],[6,-20]],'#e9e1cf',4)},
 ghost:t=>{g.fillStyle='rgba(230,235,250,.9)';g.beginPath();g.arc(0,-30+S(t*3)*6,70,PI,0);g.lineTo(70,70);for(let i=0;i<5;i++)g.lineTo(70-i*35-17,50+(i%2)*20);g.lineTo(-70,70);g.fill();circ(-25,-40,10,INK,0);circ(25,-40,10,INK,0)},
 poison:()=>{rr(-40,-60,80,140,14,'#7ab37a',6);rr(-20,-100,40,44,6,'#5a4a3a',5);circ(0,20,22,'#e9e1cf',0);line(-12,10,12,30,5);line(12,10,-12,30,5)},
 eye:t=>{g.fillStyle='#e9e1cf';g.beginPath();g.ellipse(0,0,110,60,0,0,PI*2);g.fill();circ(S(t*2)*30,0,38,'#3a6a9a',0);circ(S(t*2)*30,0,16,INK,0)},
 bomb:t=>{circ(0,20,70,'#2a2a33',6);line(40,-40,70,-80,8,'#8a6a4a');glow(72,-84,40,'255,190,80',.8)},
 radio:t=>{rr(-100,-40,200,110,14,'#6b4a3a',6);circ(-45,15,28,'#2a1d16',4);for(let k=1;k<4;k++){g.beginPath();g.arc(60,-60,k*24+((t*40)%24),-1.2,-.2);g.lineWidth=6;g.strokeStyle=AMBER;g.stroke()}},
 hoax:()=>{rr(-90,-90,180,180,12,'#e9e1cf',6);txt('FAKE',0,0,52,{c:RED,st:0})},
 q:()=>txt('?',0,0,200,{c:AMBER,st:12})};
function icon(k,t){(ICON[k]||ICON.q)(t)}
// ---------- scény ----------
// Každá: (sc, t = čas videa, lt = čas od začiatku scény, i = index vety)
const SC={};
SC.place=(sc,t,lt,i)=>{const set=setOf(sc);backdrop(set,t,1.1+lt*.014);const gy=Math.min(GROUND[set]||1250,1500)+200;
 if(set!=='space'&&set!=='sky')fog(t,(GROUND[set]||1250)-40,.28);const act=sc.act||'stand',kind=sc.figure||'none';
 if(kind==='group'){for(let k=0;k<5;k++)shade(220+k*160,gy+(k%2)*40,1.1,t,k*.6,'#120f1c',act==='dance'?'dance':'stand')}
 else if(kind==='woman'||kind==='man'){let x=540,a=1;if(act==='walk'||act==='run'){x=200+lt*(act==='run'?260:140)}if(act==='vanish'){a=1-E((lt-1)/1.2)}g.save();g.globalAlpha=a;person(kind,x,gy,1.3,t,act==='vanish'?'walk':act,i);g.restore();if(act==='vanish')fog(t,gy-150,.5)}
 tag(sc.tag,t,SN[i].s+.3)};
SC.days=(sc,t,lt,i)=>{const set=setOf(sc);g.drawImage(bg(set),0,0);const dur=Math.max(1,SN[i].e-SN[i].s),n=Math.max(1,Math.min(99,+sc.n||7)),cyc=lt/dur*n,a=cyc*PI*2;
 const day=Math.max(0,-S(a-PI/2));g.save();g.globalAlpha=day*.5;g.fillStyle='#ffcf7a';g.fillRect(0,0,W,1200);g.restore();circ(540+C(a-PI/2)*520,760+S(a-PI/2)*520,day>.1?60:46,day>.1?'#ffd46b':'#e9e7f5',0);windows(set,t);fog(t,1180,.25);
 if(sc.figure==='woman'||sc.figure==='man')person(sc.figure,540,1420,1.3,t,sc.act||'stand',i);tag((sc.label||'DAY')+' '+Math.min(n,1+Math.floor(cyc)),t,0)};
SC.count=(sc,t,lt,i)=>{const set=setOf(sc);backdrop(set,t,1.05);fog(t,1180,.3);const n=Math.max(1,+sc.n||10),dur=Math.max(.8,SN[i].e-SN[i].s-.3),c=Math.round(n*E(lt/dur));
 if(sc.people!==false){const m=Math.min(30,Math.round(30*E(lt/dur)));for(let k=m-1;k>=0;k--){const ring=k<10?0:k<20?1:2,ang=k*2.4;shade(540+C(ang)*(220+ring*110)*(k%2?1:-1)*.95,1330+ring*70+S(ang)*30,.9+ring*.18,t,k*.37,'#120f1c',sc.act||'dance')}}
 bigNum(c.toLocaleString('en-US')+(sc.plus&&c>=n?'+':''),330,130);tag(sc.label,t,SN[i].s+.2,470)};
SC.document=(sc,t,lt,i)=>{sky('#141022','#1d1830');const p=EB(lt/.5);g.save();g.translate(W/2,900);g.scale(p,p);g.rotate(-.04);rr(-330,-430,660,860,18,PAPER);
 for(let k=0;k<11;k++)line(-250,-300+k*55,250-((k*37)%120),-300+k*55,10,'rgba(80,60,40,.45)');txt(sc.head||'REPORT',0,-370,36,{c:'#4a3424',st:0,max:600});
 const sp=E((lt-.6)/.3);if(sp>0&&sc.stamp){g.save();g.translate(140,300);g.rotate(-.3);g.scale(2-sp,2-sp);g.globalAlpha=sp;rr(-150,-55,300,110,12,null,0);g.lineWidth=10;g.strokeStyle=RED;g.stroke();txt(sc.stamp,0,0,44,{c:RED,st:0,max:270});g.restore()}g.restore()};
SC.cipher=(sc,t,lt,i)=>{sky('#141022','#1d1830');g.save();g.translate(W/2,880);g.rotate(.03);rr(-380,-420,760,840,14,PAPER);const s=String(sc.text||'?#Δ7Ψ§ΞΦ').slice(0,60);const n=Math.floor(lt*14);
 g.font='700 64px Georgia,serif';g.fillStyle='#3a2a1a';g.textAlign='left';let x=-320,y=-300;for(let k=0;k<Math.min(n,s.length);k++){g.fillText(s[k],x,y);x+=g.measureText(s[k]).width+6;if(x>300){x=-320;y+=100}}
 g.restore();glow(540,880,500,'255,170,80',.08);tag(sc.label,t,SN[i].s+.2)};
SC.signal=(sc,t,lt,i)=>{sky('#03060a','#08121a');rr(90,560,900,620,30,'#0b1a14',10);for(let k=0;k<9;k++)line(90,560+k*69,990,560+k*69,2,'rgba(80,200,140,.2)');
 g.beginPath();const spike=E((lt-.8)/.4);for(let x=0;x<=900;x+=4){const c=Math.exp(-Math.pow((x-560)/40,2))*spike*240;g.lineTo(90+x,870+S(x*.15+t*20)*(14+R()*8)-c)}g.lineWidth=6;g.strokeStyle='#5cf2a0';g.stroke();
 glow(650,700,200,'92,242,160',.3*spike);if(spike>.5)txt(sc.label||'?',W/2,430,120,{c:AMBER,st:18,a:spike,max:900})};
SC.ship=(sc,t,lt,i)=>{backdrop('sea',t,1.05);fog(t,1100,.4);const st=sc.state||'drift',x=540+(st==='sail'?S(lt*.3)*60:0);g.save();g.translate(x,1150+S(t*1.6)*8);g.rotate(S(t*1.1)*.03);
 poly([[-330,-60],[330,-60],[270,60],[-280,60]],'#3a2a22');line(-140,-60,-140,-560,12,'#2a1d16');line(120,-60,120,-480,12,'#2a1d16');
 const torn=st!=='sail';poly([[-130,-540],[torn?60:90,-470],[torn?-40:70,-200],[-130,-160]],'#d8cfb8',5);poly([[130,-460],[torn?260:300,-380],[torn?200:260,-160],[130,-130]],'#d8cfb8',5);
 if(st==='sail')for(let k=0;k<3;k++)shade(-200+k*90,-60,.5,t,k,'#120f1c','stand');g.restore();if(st!=='sail')glow(540,900,300,'190,200,230',.08);tag(sc.tag,t,SN[i].s+.3)};
SC.plane=(sc,t,lt,i)=>{sky('#0a1430','#4a6088');for(let k=0;k<6;k++){g.fillStyle='rgba(220,228,240,.85)';g.beginPath();g.ellipse(((k*300+t*-40)%1500+1500)%1500-200,600+k*180,260,70,0,0,PI*2);g.fill()}
 const x=-200+lt*260,a=sc.state==='vanish'?1-E((lt-1.5)/1):1;g.save();g.globalAlpha=a;g.translate(x,900-lt*20);g.rotate(-.05);rr(-140,-24,280,48,24,'#c9cfd8');poly([[-30,-10],[40,-10],[0,-130]],'#a9b0ba',5);poly([[-30,10],[40,10],[0,130]],'#a9b0ba',5);poly([[-140,-10],[-110,-10],[-150,-70]],'#a9b0ba',5);g.restore();
 for(let k=1;k<4&&a>.1;k++){g.beginPath();g.arc(x+150,900-lt*20,k*40+((t*80)%40),-.6,.6);g.lineWidth=5;g.strokeStyle=`rgba(242,165,58,${a})`;g.stroke()}tag(sc.tag,t,SN[i].s+.3)};
const SHAPES={disc:()=>{circ(0,0,170,'#b08a4a');for(let k=0;k<3;k++){g.beginPath();g.arc(0,0,40+k*45,0,PI*2);g.lineWidth=4;g.strokeStyle='#6b4a2a';g.stroke()}},
 sphere:()=>{const q=g.createRadialGradient(-50,-50,10,0,0,170);q.addColorStop(0,'#d8d8d8');q.addColorStop(1,'#5a5a64');g.fillStyle=q;g.beginPath();g.arc(0,0,170,0,PI*2);g.fill()},
 box:()=>{poly([[-150,-80],[150,-80],[150,150],[-150,150]],'#6b4a3a');poly([[-150,-80],[-90,-140],[210,-140],[150,-80]],'#8a6a4a');poly([[150,-80],[210,-140],[210,90],[150,150]],'#4a3226')},
 mask:()=>{g.fillStyle='#9aa0a8';g.beginPath();g.ellipse(0,0,140,180,0,0,PI*2);g.fill();g.fillStyle=INK;g.fillRect(-90,-50,60,24);g.fillRect(30,-50,60,24)},
 book:()=>{rr(-170,-130,340,240,10,'#5a3a2a');rr(-160,-120,160,220,6,PAPER,4);rr(0,-120,160,220,6,PAPER,4);for(let k=0;k<6;k++){line(-140,-90+k*32,-20,-90+k*32,5,'rgba(80,60,40,.5)');line(20,-90+k*32,140,-90+k*32,5,'rgba(80,60,40,.5)')}},
 gear:t=>{g.save();g.rotate(t*.3);for(let k=0;k<12;k++){g.save();g.rotate(k*PI/6);rr(-22,-190,44,50,6,'#8a7a4a',5);g.restore()}circ(0,0,150,'#8a7a4a');circ(0,0,50,'#3a3424');g.restore()},
 cup:()=>{poly([[-110,-120],[110,-120],[70,60],[-70,60]],'#c84a6a');rr(-20,60,40,70,4,'#c84a6a');rr(-90,130,180,30,10,'#c84a6a')},
 stone:()=>{poly([[-150,120],[-170,-40],[-60,-150],[90,-130],[170,0],[130,130]],'#7a7a82');line(-60,-40,40,10,6,'#4a4a52');line(-20,40,80,-60,6,'#4a4a52')},
 sword:()=>{g.save();g.rotate(-.6);rr(-16,-260,32,360,8,'#c8ccd4');rr(-80,90,160,26,8,'#8a6a2a');rr(-14,116,28,90,8,'#5a3a2a');g.restore()},
 map:()=>{poly([[-190,-140],[190,-120],[170,150],[-180,140]],PAPER);g.setLineDash([16,14]);line(-120,90,-20,-20,6,RED);line(-20,-20,110,-60,6,RED);g.setLineDash([]);txt('X',120,-60,70,{c:RED,st:0})},
 coin:()=>{circ(0,0,150,'#e2b44a');circ(0,0,110,null,6);txt('?',0,6,140,{c:'#a07a20',st:0})},
 scroll:()=>{rr(-190,-90,380,180,10,'#c9a060');circ(-190,0,90,'#a8804a');circ(190,0,90,'#a8804a')},
 statue:()=>{rr(-90,40,180,140,6,'#7a7a82');circ(0,-110,70,'#9a9aa2');poly([[-80,40],[-60,-50],[60,-50],[80,40]],'#9a9aa2')},
 frame:()=>{rr(-180,-220,360,440,6,'#b08a3a',14);rr(-150,-190,300,380,2,'#14101c',0);txt('?',0,0,160,{c:'#3a3040',st:0})}};
SC.object=(sc,t,lt,i)=>{sky('#0b0d1a','#1c1a2c');g.save();g.globalAlpha=.25;g.fillStyle='#fff6d8';g.beginPath();g.moveTo(480,0);g.lineTo(600,0);g.lineTo(800,1300);g.lineTo(280,1300);g.fill();g.restore();
 rr(330,1150,420,300,10,'#3a3446');const p=EB(lt/.5);g.save();g.translate(540,880+S(t*1.5)*10);g.scale(p*1.2,p*1.2);(SHAPES[sc.shape]||SHAPES.box)(t);g.restore();glow(540,880,380,'255,220,160',.15);tag(sc.label,t,SN[i].s+.3)};
SC.room=(sc,t,lt,i)=>{sky('#1a1410','#2a2018');g.fillStyle='#3a2e24';g.fillRect(0,1150,W,770);rr(150,540,300,360,10,'#0d1a2a',12);line(300,540,300,900,8,INK);line(150,720,450,720,8,INK);
 const z=1.05+lt*.02;g.save();g.translate(540,1200);g.scale(z,z);g.translate(-540,-1200);rr(150,1080,780,60,8,'#6b4a3a');line(200,1140,200,1450,16,'#4a3226');line(880,1140,880,1450,16,'#4a3226');
 for(let k=0;k<3;k++){g.fillStyle='#e9e1cf';g.beginPath();g.ellipse(300+k*230,1070,80,22,0,0,PI*2);g.fill();g.stroke()}rr(470,980,60,80,10,'#e9e1cf');for(let k=0;k<3;k++){const p=(t*.4+k/3)%1;circ(500+S(p*8)*12,970-p*160,10+p*14,`rgba(230,230,240,${.5*(1-p)})`,0)}
 rr(760,860,60,200,8,'#8a6a4a');glow(790,860,160,'255,190,90',.4+.1*S(t*9));rr(700,1150,140,30,6,'#4a3226');line(700,1180,690,1400,12,'#4a3226');line(840,1180,850,1400,12,'#4a3226');line(840,1150,880,900,12,'#4a3226');g.restore();tag(sc.tag,t,SN[i].s+.3)};
SC.footprints=(sc,t,lt,i)=>{const set=sc.set==='desert'?'desert':'snow';g.drawImage(bg(set),0,0);fog(t,1250,.3);const n=Math.min(12,Math.floor(lt*5));
 for(let k=0;k<n;k++){const y=1880-k*55,x=540+(k%2?40:-40)+S(k*.5)*30,s=1-k*.05;g.fillStyle=set==='snow'?'rgba(80,95,130,.6)':'rgba(90,50,30,.6)';g.beginPath();g.ellipse(x,y,18*s,32*s,0,0,PI*2);g.fill()}
 if(n>=12)txt('?',540,1150,160,{c:AMBER,st:14,a:E((lt-2.4)/.4)});tag(sc.tag,t,SN[i].s+.3)};
SC.silhouette=(sc,t,lt,i)=>{const set=setOf(sc)==='town'?'city':setOf(sc);g.drawImage(bg(set),0,0);fog(t,1200,.35);line(780,1500,780,700,14,'#2a2a33');rr(730,680,100,40,8,'#2a2a33');
 glow(780,730,380,'255,200,120',.35+.05*S(t*7));g.save();g.globalAlpha=.25;g.fillStyle='#ffe0a0';g.beginPath();g.moveTo(760,720);g.lineTo(800,720);g.lineTo(980,1500);g.lineTo(560,1500);g.fill();g.restore();
 const a=E(lt/.8);g.save();g.globalAlpha=a;g.translate(760,1500);g.scale(1.6,1.6);ICON.person();g.restore();tag(sc.tag,t,SN[i].s+.3)};
SC.clock=(sc,t,lt,i)=>{sky('#0e0c16','#1c1828');const p=EB(lt/.4);g.save();g.translate(540,900);g.scale(p,p);circ(0,0,300,'#d9c08a',14);circ(0,0,260,'#f2ead6',6);for(let k=0;k<12;k++){g.save();g.rotate(k*PI/6);rr(-6,-245,12,36,4,INK,0);g.restore()}
 const [hh,mm]=String(sc.time||'12:00').split(':').map(Number),f=E(lt/1.5),m=((mm||0)/60)*PI*2*f+lt*.0,h=(((hh||0)%12)/12+(mm||0)/720)*PI*2*f;g.save();g.rotate(h);rr(-9,-150,18,160,8,INK,0);g.restore();g.save();g.rotate(m);rr(-6,-220,12,230,6,INK,0);g.restore();circ(0,0,16,RED,0);g.restore();tag(sc.label,t,SN[i].s+.2,330)};
SC.theories=(sc,t,lt,i)=>{g.fillStyle='#3b2a1f';g.fillRect(0,0,W,H);for(let k=0;k<30;k++){g.fillStyle=`rgba(0,0,0,${.06+(k*7%5)*.01})`;g.fillRect(0,k*64,W,30)}
 const it=(sc.items||[]).slice(0,3),P=[[300,560,-.08],[780,900,.06],[330,1260,.04]],dur=SN[i].e-SN[i].s,T=it.map((x,k)=>{const w=String(x.label||'').split(/\s+/)[0];const tw=w?wAt(w,SN[i].s-.1):0;return tw>SN[i].s-.2&&tw<SN[i].e?tw:SN[i].s+k*dur/Math.max(1,it.length)});
 g.lineWidth=6;g.strokeStyle=RED;g.beginPath();let on=0;for(let k=0;k<it.length;k++)if(t>T[k]+.2){on?g.lineTo(P[k][0],P[k][1]-215):g.moveTo(P[k][0],P[k][1]-215);on++}if(on>1)g.stroke();
 it.forEach((x,k)=>{if(t<T[k])return;const p=EB((t-T[k])/.35);g.save();g.translate(P[k][0],P[k][1]);g.rotate(P[k][2]);g.scale(p,p);rr(-190,-230,380,460,10,'#eee3c8',0);rr(-160,-200,320,300,6,'#1c1a26',0);g.save();g.translate(0,-50);icon(x.icon,t);g.restore();txt(String(x.label||'?').toUpperCase(),0,170,46,{c:'#2b1f1a',st:0,max:330});circ(0,-215,16,RED,4);g.restore()});glow(540,900,600,'255,170,80',.12)};
SC.question=(sc,t,lt,i)=>{sky('#0b0d1a','#17172a');const z=1+lt*.02;g.save();g.translate(W/2,900);g.scale(z,z);g.rotate(-.03);rr(-400,-520,800,1000,16,PAPER);for(let k=0;k<14;k++)line(-320,-420+k*55,320-((k*41)%140),-420+k*55,10,'rgba(80,60,40,.4)');
 const tq=Math.max(SN[i].s,wAt('nobody',SN[i].s)),q=EB((t-tq)/.4);if(q>0){g.save();g.translate(0,-40);g.scale(q,q);g.rotate(.12);txt('?',0,0,520,{c:RED,st:26,sc:'#4a1010'});g.restore()}g.restore();
 const ttl=String(SPEC.title||'').toUpperCase();if(ttl&&t>SN[i].e-1.4){const a=E((t-(SN[i].e-1.4))/.3),ws=ttl.split(' '),h=Math.ceil(ws.length/2);g.save();g.globalAlpha=a;txt(ws.slice(0,h).join(' '),W/2,300,96,{c:AMBER,max:960});if(ws.length>1)txt(ws.slice(h).join(' '),W/2,410,110,{c:'#fff',max:960});g.restore()}};
SC.number=(sc,t,lt,i)=>{const set=setOf(sc);backdrop(set,t,1.08);g.fillStyle='rgba(5,6,12,.45)';g.fillRect(0,0,W,H);const n=+sc.n||0,dur=Math.max(.8,SN[i].e-SN[i].s-.3),c=Math.round(n*E(lt/dur));
 const p=EB(lt/.4);g.save();g.translate(W/2,860);g.scale(p,p);txt(c.toLocaleString('en-US')+(sc.suffix||''),0,0,220,{c:AMBER,st:24,max:980});g.restore();txt(String(sc.label||'').toUpperCase(),W/2,1060,64,{max:960})};
// ---------- zostava snímky ----------
const GRAIN=off(540,960,()=>{const d=g.createImageData(540,960);for(let k=0;k<d.data.length;k+=4){const v=R()*255;d.data[k]=d.data[k+1]=d.data[k+2]=v;d.data[k+3]=22}g.putImageData(d,0,0)});
function scene(k,t){const sc=SN[k].scene||{},st=k?SN[k].s-.12:0;(SC[sc.type]||SC.place)(sc,t,t-st,k);if(sc.mood==='worse'){const lt=t-st;g.save();g.globalCompositeOperation='multiply';g.fillStyle=`rgba(200,40,40,${.45*E(lt/.4)})`;g.fillRect(0,0,W,H);g.restore()}}
function frame(t){g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;let k=0;for(let i=0;i<SN.length;i++)if(t>=SN[i].s-.12)k=i;const st=k?SN[k].s-.12:0;
 const sh=(SN[k].scene||{}).mood==='worse'?8*Math.exp(-(t-st)*1.2):0;g.save();g.translate(S(t*60)*sh,C(t*47)*sh);scene(k,t);g.restore();
 const lp=E((t-(TOTAL-.45))/.45);if(lp>0&&k===SN.length-1){g.save();g.globalAlpha=lp;scene(0,0);g.restore()}   // slučka na začiatok
 const dt=t-st;if(k&&dt<.18){g.fillStyle=`rgba(5,6,12,${1-dt/.18})`;g.fillRect(0,0,W,H)}
 const v=g.createRadialGradient(W/2,H/2,H*.28,W/2,H/2,H*.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,0,.6)');g.fillStyle=v;g.fillRect(0,0,W,H);
 g.save();g.globalCompositeOperation='overlay';g.drawImage(GRAIN,-(Math.floor(t*24)*37)%200,-(Math.floor(t*24)*53)%300,W+200,H+300);g.restore();caption(t)}
const FPS=SPEC.fps||30;window.TOTAL_FRAMES=Math.round(TOTAL*FPS);
window.renderFrame=i=>{frame(i/FPS);return cv.toDataURL('image/jpeg',.9)};
window.READY=true;
