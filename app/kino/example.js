// Example: 'A Teaspoon of Water Becomes 8 Liters' (voice 24 s). Own helpers first, then SHOTS.
const HOOK='8 LITERS?';
const BLUE='#3fb4ff';
function spoon(x,y,s,water=1,t=0){g.save();g.translate(x,y);g.scale(s,s);g.strokeStyle='#e9eef2';g.lineWidth=7;g.lineJoin='round';
 g.fillStyle=hgrad(-200,420,[[0,'#aeb8c0'],[1,'#6f7a83']]);g.beginPath();g.moveTo(120,-8);g.lineTo(470,-34);g.quadraticCurveTo(500,-20,470,-4);g.lineTo(120,24);g.closePath();g.fill();g.stroke();
 g.beginPath();g.moveTo(-150,-10);g.quadraticCurveTo(-150,110,0,110);g.quadraticCurveTo(150,110,150,-10);g.closePath();g.fill();g.stroke();
 if(water>0){g.save();g.beginPath();g.moveTo(-136,-4);g.quadraticCurveTo(-136,98,0,98);g.quadraticCurveTo(136,98,136,-4);g.closePath();g.clip();g.fillStyle=BLUE;const lv=lerp(98,-4+Math.sin(t*3)*3,water);g.fillRect(-150,lv,300,120);
  g.fillStyle='rgba(255,255,255,.5)';g.fillRect(-150,lv,300,6);g.restore()}g.restore()}
function bucket(x,y,w,h,a){g.save();g.globalAlpha=a*.16;g.fillStyle='#cfe3f5';g.beginPath();g.moveTo(x-w/2,y);g.lineTo(x-w*.38,y+h);g.lineTo(x+w*.38,y+h);g.lineTo(x+w/2,y);g.closePath();g.fill();g.globalAlpha=a;g.strokeStyle='#e9eef2';g.lineWidth=10;g.lineJoin='round';g.beginPath();g.moveTo(x-w/2,y);g.lineTo(x-w*.38,y+h);g.lineTo(x+w*.38,y+h);g.lineTo(x+w/2,y);g.stroke();
 g.beginPath();g.ellipse(x,y,w/2,26,0,0,7);g.stroke();g.lineWidth=7;g.beginPath();g.arc(x,y,w/2+6,Math.PI*1.08,Math.PI*1.92);g.stroke();g.restore()}
function pan(x,y,t,heat=1){g.save();glow(x,y+40,520,'rgba(255,70,10,.8)',heat*.8);g.fillStyle='#16181b';g.strokeStyle='#9aa4ad';g.lineWidth=7;g.beginPath();g.moveTo(x-380,y-70);g.lineTo(x-330,y+30);g.lineTo(x+330,y+30);g.lineTo(x+380,y-70);g.lineTo(x+350,y-70);g.lineTo(x+310,y+2);g.lineTo(x-310,y+2);g.lineTo(x-350,y-70);g.closePath();g.fill();g.stroke();
 g.fillStyle=hgrad(x-320,x+320,[[0,'#7a1b08'],[.5,'#ff5a1a'],[1,'#7a1b08']]);g.globalAlpha=heat*(.85+.15*Math.sin(t*8));g.fillRect(x-312,y+2,624,26);g.globalAlpha=1;
 g.fillStyle='#2a2e33';rr(x+372,y-78,330,34,17);g.fill();g.stroke();flame(x,y+150,560,150,t,1);g.fillStyle='#22262a';g.fillRect(x-330,y+150,660,26);g.restore()}
// one scene shown in two shots (second shot = same action, new camera angle)
function spoonScene(lt,t){bgHome(t,1330);const boil=ph(lt,1.2,3.0),sy=lerp(820,1150,EI(ph(lt,1.0,2.0))),ss=lerp(1.6,.8,EI(ph(lt,1.0,2.0)));
  if(boil>0){const r=lerp(60,360,E(boil));cloud(W/2,lerp(sy-80,650,E(boil)),r,t,cl(boil*2),44);for(let i=0;i<14;i++){const l=((t*.8+rnd(i))%1);glow(W/2+(rnd(i+2)-.5)*150*ss,sy-40-l*(sy-700),40+l*60,'rgba(235,244,255,.4)',(1-l)*boil)}}
  bucket(W/2,330,720,640,ph(lt,3.3,3.9));
  if(lt>.2){const fa=ph(lt,.2,.5);g.globalAlpha=fa;flame(W/2-60*ss,sy+215*ss,300*ss,150*ss,t,1);g.globalAlpha=1;glow(W/2-60*ss,sy+150*ss,260*ss,'rgba(255,120,30,.5)',fa)}spoon(W/2-60*ss,sy,ss,1-E(boil),t);
  stamp('1 TEASPOON',W/2,430,104,BLUE,ph(lt,.15,.5)*(1-ph(lt,1.25,1.5)),0);
  if(lt>1.85){const p=ph(lt,1.85,2.1);g.save();g.translate(W/2,650);const k=.7+.3*EB(p);g.scale(k,k);txt((8*E(ph(lt,1.85,2.7))).toFixed(lt<2.7?1:0).replace('.0','')+' L',0,0,250,{c:'#fff',st:34});g.restore()}
  stamp('BIG BUCKET',W/2,1090,84,ACC,ph(lt,4.3,4.6))}
function panScene(lt,t){bgHome(t,1250);g.save();const z=1.18;g.translate(W/2,1000);g.scale(z,z);g.translate(-W/2,-1000);const py=1010;pan(W/2-60,py,t,1);
  const land=2.75,hiss=ph(lt,land,land+.5),jump=lt-3.4,gone=ph(lt,4.3,5.0);let dx=W/2-60,dy,dr=50*(1-.75*gone);
  if(lt<land){dy=lerp(180,py-30,Math.pow(ph(lt,.5,land),2))}else if(jump<0){dy=py-30}else{const jt=jump%0.62,nb=Math.floor(jump/0.62);dy=py-30-(260*Math.exp(-nb*.55))*4*(jt/.62)*(1-jt/.62);dx+=Math.sin(jump*4)*90}
  if(lt>land)for(let i=0;i<16;i++){const l=((lt-land)*1.4+rnd(i))%1;glow(dx+(rnd(i+2)-.5)*120,dy-10-l*380,34+l*90,'rgba(235,244,255,.5)',(1-l)*(1-gone*.4)*cl(hiss*3))}
  if(gone<1&&lt>.45){const sq=lt>land&&lt<land+.25?1-.45*Math.sin(ph(lt,land,land+.25)*Math.PI):1;g.save();g.translate(dx,dy);g.scale(1/sq,sq);drop(0,-dr,dr,BLUE);g.restore();if(lt>land)for(let i=0;i<9;i++){const l=((lt*2.2+rnd(i))%1),a2=Math.PI*(1.15+.7*rnd(i+1));g.fillStyle=`rgba(120,200,255,${1-l})`;g.beginPath();g.arc(dx+Math.cos(a2)*l*150,py-30+Math.sin(a2)*l*130+l*l*90,5,0,7);g.fill()}}if(gone>.6)cloud(dx,dy-120,160*gone,t,1-ph(lt,5.0,5.8),14,7);
  if(lt>land&&lt<land+1.1){g.strokeStyle='#fff';g.lineWidth=7;g.lineCap='round';for(let i=0;i<10;i++){const an=Math.PI*(1.1+.8*i/9),r0=70+30*Math.sin(t*40+i),r1=r0+60;g.globalAlpha=1-ph(lt,land+.5,land+1.1);g.beginPath();g.moveTo(dx+Math.cos(an)*r0,dy-20+Math.sin(an)*r0);g.lineTo(dx+Math.cos(an)*r1,dy-20+Math.sin(an)*r1);g.stroke()}g.globalAlpha=1}
  g.restore();stamp('VERY HOT',W/2+130,1290,84,'#ff5a2a',ph(lt,1.4,1.7)*(1-ph(lt,2.6,2.8)),.04);stamp('TSSSS',W/2-200,560,120,'#fff',ph(lt,3.0,3.2)*(1-ph(lt,3.5,3.7)),-.1);stamp('GONE?',W/2,420,150,ACC,ph(lt,4.45,4.8))}
function boxScene(lt,t){bgFactory(t,1330);const pr=E(ph(lt,.9,3.6)),cx=W/2,cy=820,bw=560+pr*26*(1+.5*Math.sin(t*22)),th=38;g.save();if(pr>.5)g.translate(Math.sin(t*57)*3*pr,Math.cos(t*49)*3*pr);
  glow(cx,cy,560,'rgba(255,120,30,.55)',pr);
  g.fillStyle='rgba(210,228,245,.10)';g.fillRect(cx-bw/2,cy-bw/2,bw,bw);const sp=1+pr*2.2,n=70;for(let i=0;i<n;i++){const m=bw-40,x=cx-m/2+tri(rnd(i)*m+t*(180+rnd(i+1)*260)*sp*(rnd(i+2)<.5?-1:1),m),y=cy-m/2+tri(rnd(i+3)*m+t*(180+rnd(i+4)*260)*sp*(rnd(i+5)<.5?-1:1),m);mol(x,y,13,'#dbeeff')}
  g.strokeStyle=hgrad(cx-bw/2,cx+bw/2,[[0,'#8b97a1'],[.5,'#c9d3db'],[1,'#8b97a1']]);g.lineWidth=th;g.lineJoin='round';
  const bul=pr*34*(1+.3*Math.sin(t*22)),h2=bw/2+th/2;g.beginPath();g.moveTo(cx-h2,cy-h2);g.quadraticCurveTo(cx,cy-h2-bul,cx+h2,cy-h2);g.quadraticCurveTo(cx+h2+bul,cy,cx+h2,cy+h2);g.quadraticCurveTo(cx,cy+h2+bul,cx-h2,cy+h2);g.quadraticCurveTo(cx-h2-bul,cy,cx-h2,cy-h2);g.closePath();g.stroke();
  const ar=E(ph(lt,2.3,2.8));if(ar>0){const o=h2+40,L=110*ar+12*Math.sin(t*12);[[0,-1],[1,0],[0,1],[-1,0]].forEach(([ux,uy])=>arrow(cx+ux*o,cy+uy*o,cx+ux*(o+L),cy+uy*(o+L),40,ACC))}
  g.restore();stamp('CLOSED SPACE',W/2,250,90,'#fff',ph(lt,.25,.55)*(1-ph(lt,2.2,2.4)),0);stamp('PUSHES HARD',W/2,250,110,ACC,ph(lt,2.4,2.75),-.03)}
const SHOTS=[
 // PLACE: kitchen | THINGS: teaspoon of water over a gas flame, glass bucket | ACTION: flame on 0.2, water boils away 1.2-3.0, steam cloud grows, '8 L' pops on "8" 1.85 | LABEL: 1 TEASPOON
 {fy:700,draw(lt,d,t){spoonScene(lt,t)}},
 // same scene, camera jumps up to the bucket filling with steam | LABEL: BIG BUCKET on "big"
 {fx:540,fy:560,z:1.12,draw(lt,d,t){spoonScene(lt+3.39,t)}},
 // PLACE: blue studio | THINGS: one water cube, then a wall of 1,600 steam cubes | ACTION: camera pulls back 0.35-1.8 while counter runs to x1,600 on "1,600" | LABEL: WATER -> STEAM
 {fy:820,draw(lt,d,t){bgStudio(t,'#1c4fa0');const zo=EI(ph(lt,.35,1.8)),cell=lerp(300,21,zo),N=40,cx=W/2,cy=820;g.save();
  const vis=Math.min(N,Math.ceil(W/cell)+2);for(let r=0;r<N;r++)for(let c=0;c<N;c++){const x=cx+(c-N/2+.5)*cell,y=cy+(r-N/2+.5)*cell;if(x<-cell||x>W+cell||y<150||y>1300)continue;
   const first=r==N/2&&c==N/2,ap=first?1:cl((zo*1.3-Math.hypot(r-N/2,c-N/2)/30));if(ap<=0)continue;g.globalAlpha=ap;g.fillStyle=first?BLUE:'rgba(226,238,250,.85)';const s=cell*.82;rr(x-s/2,y-s/2,s,s,s*.18);g.fill()}
  g.restore();g.globalAlpha=1;const n=Math.round(lerp(1,1600,E(ph(lt,.38,1.75))));g.save();g.translate(W/2,1215);const k=1+.06*Math.sin(t*28)*ph(lt,1.75,1.9)*(1-ph(lt,1.9,2.4));g.scale(k,k);txt('×'+n.toLocaleString('en-US'),0,0,210,{c:ACC,st:30});g.restore();
  if(zo<.5)stamp('WATER',W/2,300,90,BLUE,ph(lt,.05,.3)*(1-ph(lt,.7,.9)),0);else stamp('STEAM',W/2,300,90,'#fff',ph(lt,1.3,1.6),0)}},
 // PLACE: kitchen | THINGS: glowing frying pan on gas flame, falling water drop | ACTION: drop lands on "pan" 2.1 | LABEL: VERY HOT
 {fy:960,draw(lt,d,t){panScene(lt,t)}},
 // same scene closer: drop hisses and jumps on "hisses", shrinks and turns to a puff on "vanishes" | LABEL: TSSSS, GONE?
 {fx:480,fy:900,z:1.25,draw(lt,d,t){panScene(lt+2.34,t)}},
 // PLACE: blue studio | THINGS: 90 molecules | ACTION: tight ball spreads over the whole frame on "took up far more room" | LABEL: SAME WATER, MORE ROOM
 {fy:820,draw(lt,d,t){bgStudio(t,'#1c4fa0');const sp=EI(ph(lt,1.1,2.4)),N=90,cx=W/2,cy=820;
  if(sp<1){g.globalAlpha=.5*(1-sp);g.strokeStyle=BLUE;g.lineWidth=6;g.setLineDash([14,12]);g.beginPath();g.arc(cx,cy,110,0,7);g.stroke();g.setLineDash([]);g.globalAlpha=1}
  for(let i=0;i<N;i++){const a0=rnd(i)*6.28,r0=100*Math.sqrt(rnd(i+1)),tx=80+rnd(i+2)*920+Math.sin(t*.9+i)*24,ty=180+rnd(i+3)*1080+Math.cos(t*.8+i*2)*24;
   const x=lerp(cx+Math.cos(a0)*r0+Math.sin(t*14+i)*3,tx,sp),y=lerp(cy+Math.sin(a0)*r0+Math.cos(t*13+i)*3,ty,sp);mol(x,y,lerp(11,15,sp),sp>.5?'#dbeeff':'#6cc4ff')}
  stamp('SAME WATER',W/2,330,104,BLUE,ph(lt,.15,.45)*(1-ph(lt,1.0,1.2)),0);stamp('MORE ROOM',W/2,1240,120,'#fff',ph(lt,2.2,2.5),-.03)}},
 // PLACE: factory hall | THINGS: sealed steel box full of bouncing molecules | ACTION: molecules speed up, walls bulge | LABEL: CLOSED SPACE
 {fy:820,draw(lt,d,t){boxScene(lt,t)}},
 // same scene closer: orange arrows push out of every wall on "pushes hard" | LABEL: PUSHES HARD
 {fx:540,fy:700,z:1.15,draw(lt,d,t){boxScene(lt+1.33,t)}},
 // PLACE: factory hall | THINGS: cylinder, piston, crank wheel | ACTION: steam pushes the piston down on "push", wheel turns | LABEL: POWER on "power"
 {fy:800,draw(lt,d,t){bgFactory(t,1330);const cx=W/2,top=340,cw=420,pp=lt<1.25?EI(ph(lt,.25,1.25)):1+(lt-1.25)*1.6,p=(1-Math.cos(pp*Math.PI))/2,py=lerp(580,900,p),wy=1160,R=120,an=Math.PI*(-.5+pp);
  glow(cx,(top+py)/2,420,'rgba(255,120,30,.6)',.6+.4*p);g.fillStyle='rgba(210,228,245,.12)';g.fillRect(cx-cw/2,top,cw,py-top);
  const m=cw-40;for(let i=0;i<46;i++){const hh=py-top-30,x=cx-m/2+tri(rnd(i)*m+t*(400+rnd(i+1)*300)*(rnd(i+2)<.5?-1:1),m),y=top+15+tri(rnd(i+3)*hh+t*(400+rnd(i+4)*300),hh);mol(x,y,12,'#dbeeff')}
  g.strokeStyle='#c9d3db';g.lineWidth=34;g.lineJoin='round';g.beginPath();g.moveTo(cx-cw/2-17,1010);g.lineTo(cx-cw/2-17,top-17);g.lineTo(cx+cw/2+17,top-17);g.lineTo(cx+cw/2+17,1010);g.stroke();
  const kx=cx+Math.cos(an)*R,ky=wy+Math.sin(an)*R;g.strokeStyle='#8b97a1';g.lineWidth=30;g.lineCap='round';g.beginPath();g.moveTo(cx,py+60);g.lineTo(kx,ky);g.stroke();
  g.fillStyle='#2a3138';g.strokeStyle='#c9d3db';g.lineWidth=10;g.beginPath();g.arc(cx,wy,R+50,0,7);g.fill();g.stroke();g.save();g.translate(cx,wy);g.rotate(an);for(let i=0;i<4;i++){g.rotate(Math.PI/2);g.fillStyle='rgba(255,255,255,.2)';g.fillRect(-8,0,16,R+40)}g.restore();
  g.fillStyle=ACC;g.beginPath();g.arc(kx,ky,26,0,7);g.fill();
  g.fillStyle=hgrad(cx-cw/2,cx+cw/2,[[0,'#6f7a83'],[.5,'#aeb8c0'],[1,'#6f7a83']]);rr(cx-cw/2+4,py,cw-8,110,12);g.fill();g.fillStyle='rgba(0,0,0,.35)';for(let i=0;i<3;i++)g.fillRect(cx-cw/2+4,py+18+i*24,cw-8,8);
  if(pp%2<1&&pp%2>.05)for(let i=0;i<3;i++)arrow(cx-120+i*120,py-150,cx-120+i*120,py-30,34,ACC);
  stamp('POWER',W/2,170,150,ACC,ph(lt,1.4,1.75),-.03)}}
];
