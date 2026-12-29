// Flag Drop Race: guličky s vlajkami, vypadávanie posledných, víťaz. Fyzika aj obraz v prehliadači, deterministické podľa seedu.
const W=1080,H=1920,FPS=30,SUB=10,dt=1/FPS/SUB,SP=1.3,PI=Math.PI;
const cv=document.getElementById('c'),g=cv.getContext('2d');
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),EB=p=>{p=cl(p);const c=2.2;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
let seed=(DATA.seed|0)||7;const rnd=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296};
const CN=DATA.countries;const MANY=CN.length>40,R=CN.length>120?17:CN.length>60?21:CN.length>14?30:36,G=2300;
// všetky krajiny sveta (séria): vlajky z atlasu flags.jpg (flag-icons, MIT), 16 v riadku po 96 px
const FA=new Image();FA.src='flags.jpg';
const ORANGE='#FF6B00',WORLD=((DATA.ep|0)||(DATA.seed|0)||1)-1,
 THEME=['#FF6B00','#0098e8','#19b34a','#FF3D8f','#ffb400','#8a55ff'].map((_,i,a)=>a[(i+WORLD%6+6)%6]);
// svet podľa dielu (28.12.2026), aby po sebe idúce diely nevyzerali rovnako: farby pozadia a vzor
const SKY=[['#8fdcff','#2f8fe0','lines'],['#7fe8d6','#1b9d9a','bubbles'],['#ffc4e0','#e85c9e','dots'],['#c5f29a','#4fae4a','lines'],['#ffdc96','#f08a3c','dots'],['#cdb8ff','#7b55e0','stars'],['#ffb9a6','#e2503f','bubbles']][(WORLD%7+7)%7];
// ---------- vlajky ----------
function flag(x,n,s){
 const band=(cols,vert)=>cols.forEach((c,i)=>{x.fillStyle=c;vert?x.fillRect(-s+i*2*s/cols.length,-s,2*s/cols.length+1,2*s):x.fillRect(-s,-s+i*2*s/cols.length,2*s,2*s/cols.length+1)});
 const star=(cx,cy,r,col)=>{x.fillStyle=col;x.beginPath();for(let i=0;i<10;i++){const a=-PI/2+i*PI/5,rr=i%2?r*.42:r;x.lineTo(cx+Math.cos(a)*rr,cy+Math.sin(a)*rr)}x.fill()};
 const fill=c=>{x.fillStyle=c;x.fillRect(-s,-s,2*s,2*s)};
 const nordic=(bg,c1,c2)=>{fill(bg);x.fillStyle=c1;x.fillRect(-s*.55,-s,s*.5,2*s);x.fillRect(-s,-s*.25,2*s,s*.5);if(c2){x.fillStyle=c2;x.fillRect(-s*.44,-s,s*.28,2*s);x.fillRect(-s,-s*.14,2*s,s*.28)}};
 const disc=(bg,c,r=.5,dx=0)=>{fill(bg);x.fillStyle=c;x.beginPath();x.arc(dx*s,0,s*r,0,7);x.fill()};
 const tri=(cols,tc)=>{band(cols);x.fillStyle=tc;x.beginPath();x.moveTo(-s,-s);x.lineTo(s*.05,0);x.lineTo(-s,s);x.fill()};
 switch(n){
 case'USA':for(let i=0;i<13;i++){x.fillStyle=i%2?'#fff':'#B22234';x.fillRect(-s,-s+i*2*s/13,2*s,2*s/13+1)}x.fillStyle='#3C3B6E';x.fillRect(-s,-s,s*1.05,s*1.08);for(let r=0;r<4;r++)for(let c=0;c<4;c++)star(-s+s*.16+c*s*.25,-s+s*.17+r*s*.25,s*.07,'#fff');break;
 case'Brazil':fill('#009C3B');x.fillStyle='#FFDF00';x.beginPath();x.moveTo(0,-s*.75);x.lineTo(s*.95,0);x.lineTo(0,s*.75);x.lineTo(-s*.95,0);x.fill();x.fillStyle='#002776';x.beginPath();x.arc(0,0,s*.42,0,7);x.fill();x.strokeStyle='#fff';x.lineWidth=s*.08;x.beginPath();x.arc(-s*.1,s*.55,s*.62,-2.0,-1.0);x.stroke();break;
 case'Germany':band(['#000','#DD0000','#FFCE00']);break;
 case'France':band(['#0055A4','#fff','#EF4135'],1);break;
 case'Italy':band(['#009246','#fff','#CE2B37'],1);break;
 case'Ireland':band(['#169B62','#fff','#FF883E'],1);break;
 case'Belgium':band(['#000','#FDDA24','#EF3340'],1);break;
 case'Romania':band(['#002B7F','#FCD116','#CE1126'],1);break;
 case'Mexico':band(['#006847','#fff','#CE1126'],1);x.fillStyle='#8c5a2b';x.beginPath();x.arc(0,0,s*.18,0,7);x.fill();break;
 case'Nigeria':band(['#008751','#fff','#008751'],1);break;
 case'Spain':fill('#AA151B');x.fillStyle='#F1BF00';x.fillRect(-s,-s/2,2*s,s);x.fillStyle='#AA151B';x.fillRect(-s*.55,-s*.28,s*.32,s*.5);break;
 case'Poland':band(['#fff','#DC143C']);break;
 case'Indonesia':band(['#CE1126','#fff']);break;
 case'Ukraine':band(['#0057B7','#FFD700']);break;
 case'Netherlands':band(['#AE1C28','#fff','#21468B']);break;
 case'Austria':band(['#ED2939','#fff','#ED2939']);break;
 case'Hungary':band(['#CD2A3E','#fff','#436F4D']);break;
 case'Bulgaria':band(['#fff','#00966E','#D62612']);break;
 case'Lithuania':band(['#FDB913','#006A44','#C1272D']);break;
 case'Estonia':band(['#0072CE','#000','#fff']);break;
 case'Latvia':band(['#9E3039','#9E3039','#fff','#9E3039','#9E3039']);break;
 case'Colombia':x.fillStyle='#FCD116';x.fillRect(-s,-s,2*s,s);x.fillStyle='#003893';x.fillRect(-s,0,2*s,s/2);x.fillStyle='#CE1126';x.fillRect(-s,s/2,2*s,s/2);break;
 case'Argentina':band(['#74ACDF','#fff','#74ACDF']);disc('rgba(0,0,0,0)','#F6B40E',.18);break;
 case'Japan':disc('#fff','#BC002D');break;
 case'Bangladesh':disc('#006A4E','#F42A41',.45,-.1);break;
 case'Switzerland':fill('#DA291C');x.fillStyle='#fff';x.fillRect(-s*.14,-s*.55,s*.28,s*1.1);x.fillRect(-s*.55,-s*.14,s*1.1,s*.28);break;
 case'Denmark':nordic('#C8102E','#fff');break;
 case'Sweden':nordic('#006AA7','#FECC00');break;
 case'Finland':nordic('#fff','#003580');break;
 case'Norway':nordic('#BA0C2F','#fff','#00205B');break;
 case'Iceland':nordic('#02529C','#fff','#DC1E35');break;
 case'Greece':for(let i=0;i<9;i++){x.fillStyle=i%2?'#fff':'#0D5EAF';x.fillRect(-s,-s+i*2*s/9,2*s,2*s/9+1)}x.fillStyle='#0D5EAF';x.fillRect(-s,-s,s,s*1.1);x.fillStyle='#fff';x.fillRect(-s*.6,-s,s*.2,s*1.1);x.fillRect(-s,-s*.55,s,s*.2);break;
 case'Czechia':tri(['#fff','#D7141A'],'#11457E');break;
 case'Philippines':tri(['#0038A8','#CE1126'],'#fff');star(-s*.6,0,s*.15,'#FCD116');break;
 case'India':band(['#FF9933','#fff','#138808']);x.strokeStyle='#000080';x.lineWidth=s*.05;x.beginPath();x.arc(0,0,s*.25,0,7);x.stroke();for(let i=0;i<12;i++){x.beginPath();x.moveTo(0,0);x.lineTo(Math.cos(i*PI/6)*s*.25,Math.sin(i*PI/6)*s*.25);x.stroke()}break;
 case'Turkey':fill('#E30A17');x.fillStyle='#fff';x.beginPath();x.arc(-s*.15,0,s*.5,0,7);x.fill();x.fillStyle='#E30A17';x.beginPath();x.arc(-s*.02,0,s*.4,0,7);x.fill();star(s*.42,0,s*.22,'#fff');break;
 case'China':fill('#EE1C25');star(-s*.45,-s*.4,s*.3,'#FFFF00');[[-.05,-.7],[.1,-.45],[.1,-.15],[-.05,.05]].forEach(([a,b])=>star(a*s,b*s,s*.09,'#FFFF00'));break;
 case'Vietnam':fill('#DA251D');star(0,0,s*.5,'#FFFF00');break;
 case'Portugal':fill('#FF0000');x.fillStyle='#006600';x.fillRect(-s,-s,s*.8,2*s);x.fillStyle='#FFCC00';x.beginPath();x.arc(-s*.2,0,s*.3,0,7);x.fill();x.fillStyle='#fff';x.fillRect(-s*.32,-s*.15,s*.24,s*.3);break;
 case'Croatia':band(['#FF0000','#fff','#171796']);for(let i=0;i<4;i++)for(let j=0;j<4;j++){x.fillStyle=(i+j)%2?'#fff':'#FF0000';x.fillRect(-s*.3+i*s*.15,-s*.35+j*s*.15,s*.15,s*.15)}break;
 case'UK':fill('#012169');x.strokeStyle='#fff';x.lineWidth=s*.35;x.beginPath();x.moveTo(-s,-s);x.lineTo(s,s);x.moveTo(s,-s);x.lineTo(-s,s);x.stroke();x.strokeStyle='#C8102E';x.lineWidth=s*.12;x.stroke();x.fillStyle='#fff';x.fillRect(-s*.25,-s,s*.5,2*s);x.fillRect(-s,-s*.25,2*s,s*.5);x.fillStyle='#C8102E';x.fillRect(-s*.15,-s,s*.3,2*s);x.fillRect(-s,-s*.15,2*s,s*.3);break;
 case'Canada':band(['#D52B1E','#fff','#fff','#D52B1E'],1);x.fillStyle='#D52B1E';x.beginPath();[[0,-.45],[.1,-.25],[.3,-.3],[.22,-.05],[.35,.05],[.1,.12],[.12,.3],[0,.22],[-.12,.3],[-.1,.12],[-.35,.05],[-.22,-.05],[-.3,-.3],[-.1,-.25]].forEach(([a,b],i)=>i?x.lineTo(a*s*1.1,b*s*1.1):x.moveTo(a*s*1.1,b*s*1.1));x.fill();x.fillRect(-s*.03,s*.25,s*.06,s*.2);break;
 case'South Korea':fill('#fff');x.fillStyle='#CD2E3A';x.beginPath();x.arc(0,0,s*.4,PI,0);x.fill();x.fillStyle='#0047A0';x.beginPath();x.arc(0,0,s*.4,0,PI);x.fill();break;
 case'Australia':fill('#00008B');star(-s*.5,s*.45,s*.2,'#fff');[[.5,-.5],[.25,-.05],[.7,0],[.5,.6]].forEach(([a,b])=>star(a*s,b*s,s*.11,'#fff'));break;
 case'Egypt':band(['#CE1126','#fff','#000']);x.fillStyle='#C09300';x.beginPath();x.arc(0,0,s*.14,0,7);x.fill();break;
 case'Slovakia':band(['#fff','#0B4EA2','#EE1C25']);{const w=s*.62,h=s*.8,x0=-s*.55,y0=-s*.42;x.fillStyle='#fff';x.beginPath();x.moveTo(x0,y0);x.lineTo(x0+w,y0);x.lineTo(x0+w,y0+h*.6);x.quadraticCurveTo(x0+w,y0+h,x0+w/2,y0+h*1.05);x.quadraticCurveTo(x0,y0+h,x0,y0+h*.6);x.closePath();x.fill();
   const i=s*.05;x.fillStyle='#EE1C25';x.beginPath();x.moveTo(x0+i,y0+i);x.lineTo(x0+w-i,y0+i);x.lineTo(x0+w-i,y0+h*.58);x.quadraticCurveTo(x0+w-i,y0+h-i*1.3,x0+w/2,y0+h*1.05-i*1.6);x.quadraticCurveTo(x0+i,y0+h-i*1.3,x0+i,y0+h*.58);x.closePath();x.fill();
   x.fillStyle='#fff';const cx=x0+w/2;x.fillRect(cx-s*.04,y0+s*.12,s*.08,h*.62);x.fillRect(cx-s*.16,y0+s*.22,s*.32,s*.07);x.fillRect(cx-s*.21,y0+s*.38,s*.42,s*.08);
   x.fillStyle='#0B4EA2';x.beginPath();x.arc(cx,y0+h*.98,s*.2,PI,0);x.arc(cx-s*.17,y0+h*1.02,s*.14,PI,0);x.arc(cx+s*.17,y0+h*1.02,s*.14,PI,0);x.fill()}break;
 default:fill('#888');
 }}
const SPR={};
function sprite(i,r){const k=i+'_'+r;if(SPR[k])return SPR[k];const c=document.createElement('canvas');c.width=c.height=r*2+8;const x=c.getContext('2d');x.translate(r+4,r+4);
 x.save();x.beginPath();x.arc(0,0,r,0,7);x.clip();const f=CN[i].f;if(f!=null)x.drawImage(FA,(f%16)*96,Math.floor(f/16)*96,96,96,-r,-r,2*r,2*r);else flag(x,CN[i].n,r*1.05);x.restore();SPR[k]=c;return c}
const GL={};function gloss(r){if(GL[r])return GL[r];const c=document.createElement('canvas'),m=r+4;c.width=c.height=2*m;const x=c.getContext('2d');x.translate(m,m);x.beginPath();x.arc(0,0,r,0,7);x.clip();
 let q=x.createRadialGradient(-r*.3,-r*.35,r*.2,0,0,r*1.02);q.addColorStop(0,'rgba(0,0,30,0)');q.addColorStop(.62,'rgba(0,0,30,.06)');q.addColorStop(1,'rgba(0,0,30,.62)');x.fillStyle=q;x.fillRect(-m,-m,2*m,2*m);
 q=x.createRadialGradient(r*.25,r*.95,0,r*.25,r*.95,r*.8);q.addColorStop(0,'rgba(255,255,255,.35)');q.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=q;x.fillRect(-m,-m,2*m,2*m);
 x.save();x.translate(-r*.34,-r*.46);x.rotate(-.6);x.scale(1,.6);q=x.createRadialGradient(0,0,0,0,0,r*.42);q.addColorStop(0,'rgba(255,255,255,.98)');q.addColorStop(.45,'rgba(255,255,255,.7)');q.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=q;x.beginPath();x.arc(0,0,r*.42,0,7);x.fill();x.restore();return GL[r]=c}
function shade(x,y,r){const c=gloss(Math.max(2,Math.round(r)));g.drawImage(c,x-c.width/2,y-c.height/2)}
function ball(i,x,y,r,rot=0,a=1){g.fillStyle=`rgba(10,15,50,${.2*a})`;g.beginPath();g.arc(x+r*.3,y+r*.5,r*1.02,0,7);g.fill();g.save();g.globalAlpha=a;g.translate(x,y);g.rotate(rot);g.drawImage(sprite(i,Math.round(r)),-r-4,-r-4);g.restore();g.save();g.globalAlpha=a;shade(x,y,r);g.restore()}
function txt(s,x,y,px,o={}){g.save();g.font=`900 ${px}px "Arial Black", Inter, sans-serif`;g.textAlign=o.al||'center';g.textBaseline='middle';g.globalAlpha=o.a??1;g.lineJoin='round';g.lineWidth=o.st??px*.22;g.strokeStyle=o.sc||'#10183a';g.strokeText(s,x,y);g.fillStyle=o.c||'#fff';g.fillText(s,x,y);g.restore()}
// ---------- fyzika ----------
function seg(a,b,c,d,r=9){return{x1:a,y1:b,x2:c,y2:d,r}}
function buildTrack(k){
  const S=[],ROT=[],P=[];let y=300;
  const zig=(n,gap)=>{for(let i=0;i<n;i++){const left=i%2==0;const y0=y,y1=y+380;if(left)S.push(seg(40,y0,W-gap,y1));else S.push(seg(W-40,y0,gap,y1));y+=440}};
  const pegs=(rows)=>{for(let r=0;r<rows;r++){const off=r%2?0:85;for(let x=(MANY?115:70)+off;x<W-(MANY?115:60);x+=170)P.push({x,y,r:14});y+=150}y+=60};
  const spinners=(n)=>{for(let i=0;i<n;i++){const cx=i%2?W*.32:W*.68;ROT.push({cx,cy:y+120,L:190,w:(i%2?1:-1)*(2.2+rnd()),a0:rnd()*6});y+=330}};
  const wheels=()=>{ROT.push({cx:W*.3,cy:y+170,L:230,w:2.6,a0:0,cross:1});ROT.push({cx:W*.7,cy:y+170,L:230,w:-2.6,a0:.6,cross:1});y+=420};
  const funnel=()=>{S.push(seg(30,y,W/2-70,y+300));S.push(seg(W-30,y,W/2+70,y+300));y+=300};
  const parts=[()=>pegs(4+Math.floor(rnd()*4)),()=>zig(2+Math.floor(rnd()*2),150),()=>spinners(2+Math.floor(rnd()*2)),()=>wheels()];
  // trať: 3 náhodné diely + lievik, pri kole 0 vždy začiatok kolíkmi (rýchly štart)
  if(k===0)parts[0]();else parts[Math.floor(rnd()*4)]();
  funnel();parts[Math.floor(rnd()*4)]();parts[Math.floor(rnd()*4)]();funnel();
  if(DATA.long){for(let j=0;j<(MANY?9:4);j++){parts[Math.floor(rnd()*4)]();parts[Math.floor(rnd()*4)]();funnel()}}
  const finishY=y+40;S.push(seg(18,0,18,finishY+60,12));S.push(seg(W-18,0,W-18,finishY+60,12));
  return{S,ROT,P,finishY};
}
function closest(px,py,x1,y1,x2,y2){const dx=x2-x1,dy=y2-y1;let t=((px-x1)*dx+(py-y1)*dy)/(dx*dx+dy*dy);t=Math.max(0,Math.min(1,t));return[x1+t*dx,y1+t*dy]}
function planFor(n){const p=[];let a=n;const rounds=Math.min(5,n-1);for(let k=0;k<rounds&&a>1;k++){const left=rounds-k;const o=Math.min(a-1,Math.max(1,Math.round((a-1)*2/(left+1))));p.push(o);a-=o}return p}
const SIM={rounds:[],frames:[]};
function simulate(){let alive=CN.map((c,i)=>i);const plan=DATA.plan||planFor(CN.length);
 for(let k=0;k<plan.length&&alive.length>1;k++){const tr=buildTrack(k),need=alive.length-plan[k];
  const order=alive.slice().sort(()=>rnd()-.5),per=Math.max(2,Math.min(MANY?Math.floor((W-160)/(2*R+6))+1:8,Math.ceil(order.length/2)));
  const B=order.map((id,i)=>({id,x:80+((i%per)*(W-160)/(per-1))+rnd()*8,y:80+Math.floor(i/per)*(2*R+8),vx:(rnd()-.5)*120,vy:0,done:false}));
  const finished=[];let t=0;const f0=SIM.frames.length;
  while(true){
   for(let s=0;s<SUB;s++){t+=dt;
    for(const b of B){if(b.done)continue;b.vy+=G*dt;b.vx*=0.9995;b.x+=b.vx*dt;b.y+=b.vy*dt;if(t<0.9&&b.y>150+(b.y>230?100:0)){b.vy=Math.min(b.vy,0)}
     const hit=(cx,cy,rr,vx0,vy0)=>{const dx=b.x-cx,dy=b.y-cy,d=Math.hypot(dx,dy),m=R+rr;if(d<m&&d>1e-6){const nx=dx/d,ny=dy/d;b.x+=nx*(m-d);b.y+=ny*(m-d);
       const rvx=b.vx-vx0,rvy=b.vy-vy0,vn=rvx*nx+rvy*ny;if(vn<0){const tx=-ny,ty=nx,vt=rvx*tx+rvy*ty;const nvn=-vn*0.42,nvt=vt*0.9992;b.vx=vx0+nvn*nx+nvt*tx;b.vy=vy0+nvn*ny+nvt*ty}}};
     for(const q of tr.S){if(b.y<Math.min(q.y1,q.y2)-80||b.y>Math.max(q.y1,q.y2)+80)continue;const[cx,cy]=closest(b.x,b.y,q.x1,q.y1,q.x2,q.y2);hit(cx,cy,q.r,0,0)}
     for(const p of tr.P){if(Math.abs(b.y-p.y)>80)continue;hit(p.x,p.y,p.r,0,0)}
     for(const o of tr.ROT){if(Math.abs(b.y-o.cy)>o.L+60)continue;const arms=o.cross?2:1;for(let a=0;a<arms;a++){const ang=o.a0+o.w*t+a*PI/2;const ex=Math.cos(ang)*o.L,ey=Math.sin(ang)*o.L;const[cx,cy]=closest(b.x,b.y,o.cx-ex,o.cy-ey,o.cx+ex,o.cy+ey);hit(cx,cy,11,-o.w*(cy-o.cy),o.w*(cx-o.cx))}}
     if(b.y>tr.finishY&&finished.length<need){b.done=true;finished.push({id:b.id,t})}}
    for(let i=0;i<B.length;i++)for(let j=i+1;j<B.length;j++){const a=B[i],c=B[j];if(a.done||c.done)continue;const dx=c.x-a.x,dy=c.y-a.y,d=Math.hypot(dx,dy);if(d<2*R&&d>1e-6){const nx=dx/d,ny=dy/d,o=(2*R-d)/2;a.x-=nx*o;a.y-=ny*o;c.x+=nx*o;c.y+=ny*o;const vn=(c.vx-a.vx)*nx+(c.vy-a.vy)*ny;if(vn<0){const im=-(1.5)*vn/2;a.vx-=im*nx;a.vy-=im*ny;c.vx+=im*nx;c.vy+=im*ny}}}
    for(const b of B){if(!b.done&&Math.hypot(b.vx,b.vy)<15&&t>2){b.vx+=(rnd()-.5)*400;b.vy-=150}}}
   SIM.frames.push(B.map(b=>[b.id,Math.round(b.x),Math.round(b.y),b.done?1:0]));
   if(finished.length>=need||t>(DATA.long?(MANY?90:60):22))break}
  // pri časovom limite: dobehnuté podľa výšky
  if(finished.length<need){B.filter(b=>!b.done).sort((a,b)=>b.y-a.y).slice(0,need-finished.length).forEach(b=>{b.done=true;finished.push({id:b.id,t})})}
  const eliminated=B.filter(b=>!b.done).map(b=>b.id);
  SIM.rounds.push({track:tr,f0,f1:SIM.frames.length,finished,eliminated});alive=finished.map(f=>f.id)}
 SIM.winner=alive[0]}
// ---------- časová os ----------
const NUM=['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen','twenty'];
const nm=i=>CN[i].say||CN[i].n;
const list=ids=>ids.length>1?ids.slice(0,-1).map(nm).join(', ')+' and '+nm(ids.at(-1)):nm(ids[0]);
const EP=DATA.ep|0,SER=EP>0&&CN.length>2;
window.prepare=async()=>{await FA.decode().catch(()=>{});simulate();const L=[{id:'intro',text:SER?`Episode ${EP}. ${CN.length} countries left. One will be eliminated. Find yours!`:(NUM[CN.length]||CN.length)+' '+(DATA.who||'countries')+'. Only one survives. Find yours!'}];
 SIM.rounds.forEach((r,k)=>{if(k>0)L.push({id:'r'+k,text:k==SIM.rounds.length-1?'Final round!':'Round '+NUM[k+1]+'!'});L.push({id:'out'+k,text:list(r.eliminated)+(r.eliminated.length>1?' are out!':' is out!')})});
 L.push({id:'win',text:SER?`${CN.length-1} countries left. See you in episode ${EP+1}!`:nm(SIM.winner)+' wins! Did your country survive?'});return{lines:L,winner:CN[SIM.winner].n,order:SIM.rounds.map(r=>r.eliminated.map(i=>CN[i].n))}};
let TL=null;
window.timeline=(V)=>{V=V||{};const seg=[],at={},fx=[];let t=0;at.intro=.15;
 SIM.rounds.forEach((r,k)=>{const d=(r.f1-r.f0)/SP/FPS;seg.push({type:'race',r:k,t0:t,t1:t+d,f0:r.f0,f1:r.f1});fx.push(['whoosh',t,.8,.6]);if(k>0)at['r'+k]=t+.1;t+=d;
  const cd=Math.max(1.5,(V['out'+k]||1.6)+.35);seg.push({type:'out',r:k,t0:t,t1:t+cd,ids:r.eliminated});at['out'+k]=t+.12;r.eliminated.forEach((_,i)=>fx.push(['boom',t+i*.18,.9,1.0]));t+=cd});
 at.win=t+.15;const wd=Math.max(3.2,(V.win||2.5)+.9);seg.push({type:'win',t0:t,t1:t+wd,id:SIM.winner});fx.push(['fanfare',t,1.2],['boom',t,.6,1.2]);t+=wd;
 const cam={};SIM.rounds.forEach((r,k)=>{let c=0;const arr=[];for(let f=r.f0;f<r.f1;f++){const ys=SIM.frames[f].filter(x=>!x[3]).map(x=>x[2]).sort((a,b)=>a-b);const tgt=ys.length?(MANY?ys[0]+300:ys[0]*.35+ys.at(-1)*.65):r.track.finishY;if(f==r.f0)c=Math.max(0,tgt-760);c+=(Math.max(0,Math.min(r.track.finishY+260-1920,tgt-760))-c)*.12;arr.push(Math.round(c))}cam[k]=arr});
 TL={seg,T:t,cam};return{T:t,at,fx,frames:Math.round(t*FPS)}};
// ---------- kreslenie ----------
const BG=document.createElement('canvas');BG.width=W;BG.height=H;{const x=BG.getContext('2d');const gr=x.createLinearGradient(0,0,0,H);gr.addColorStop(0,SKY[0]);gr.addColorStop(1,SKY[1]);x.fillStyle=gr;x.fillRect(0,0,W,H);if(SKY[2]==='lines'){x.strokeStyle='rgba(255,255,255,.14)';x.lineWidth=22;for(let i=-H;i<W;i+=90){x.beginPath();x.moveTo(i,H);x.lineTo(i+H,0);x.stroke()}}else for(let i=0;i<(SKY[2]==='stars'?220:46);i++){const q=j=>{const v=Math.sin((i+1)*(j+1)*12.9898)*43758.5453;return v-Math.floor(v)};x.fillStyle=`rgba(255,255,255,${SKY[2]==='stars'?.35+q(3)*.5:.08+q(3)*.14})`;x.beginPath();x.arc(q(1)*W,q(2)*H,SKY[2]==='stars'?1.5+q(4)*3:SKY[2]==='dots'?26:14+q(4)*80,0,7);x.fill()}}
function track(k,cy,t){const tr=SIM.rounds[k].track,col=THEME[k%THEME.length];g.save();g.translate(0,-cy);g.lineCap='round';
 const L=(a,b,c,d,w,cc)=>{g.beginPath();g.moveTo(a,b);g.lineTo(c,d);g.lineWidth=w;g.strokeStyle=cc;g.stroke()};
 const dk=(h,k)=>'#'+[1,3,5].map(i=>Math.round(parseInt(h.slice(i,i+2),16)*k).toString(16).padStart(2,'0')).join(''),vis=(a,b)=>Math.max(a,b)>cy-300&&Math.min(a,b)<cy+H+300,D=16,
  bar=(a,b,c,d,r,top,side)=>{L(a+16,b+34,c+16,d+34,r*2+6,'rgba(10,15,50,.17)');for(let q=D;q>0;q-=4)L(a,b+q,c,d+q,r*2,q>12?dk(side,.78):side);L(a,b,c,d,r*2,top);L(a,b-r*.45,c,d-r*.45,Math.max(2,r*.4),'rgba(255,255,255,.75)')},
  pin=(x,y,r,top,side)=>{g.fillStyle='rgba(10,15,50,.17)';g.beginPath();g.arc(x+14,y+30,r+3,0,7);g.fill();for(let q=D;q>0;q-=4){g.fillStyle=side;g.beginPath();g.arc(x,y+q,r,0,7);g.fill()}g.fillStyle=top;g.beginPath();g.arc(x,y,r,0,7);g.fill();g.fillStyle='rgba(255,255,255,.8)';g.beginPath();g.arc(x-r*.3,y-r*.35,r*.3,0,7);g.fill()};
 for(const s of tr.S)if(vis(s.y1,s.y2))bar(s.x1,s.y1,s.x2,s.y2,s.r+3,'#ffffff','#b9c4dc');
 for(const p of tr.P)if(vis(p.y,p.y))pin(p.x,p.y,p.r+2,col,dk(col,.62));
 for(const o of tr.ROT)if(vis(o.cy-o.L,o.cy+o.L)){const arms=o.cross?2:1;for(let a=0;a<arms;a++){const ang=o.a0+o.w*t+a*PI/2,ex=Math.cos(ang)*o.L,ey=Math.sin(ang)*o.L;bar(o.cx-ex,o.cy-ey,o.cx+ex,o.cy+ey,13,col,dk(col,.62))}pin(o.cx,o.cy,22,'#fff','#b9c4dc')}
 const fy=tr.finishY;for(let i=0;i<27;i++)for(let j=0;j<2;j++){g.fillStyle=(i+j)%2?'#fff':'#111';g.fillRect(i*40,fy+j*20,40,20)}txt('FINISH',W/2,fy+90,64,{c:col});g.restore()}
function hud(k,safe,need,outN){txt(SER?'EPISODE '+EP:'ROUND '+(k+1)+'/'+SIM.rounds.length,W/2,70,64,{c:'#FFE14A'});txt(`SAFE ${safe}/${need}   ·   LAST ${outN} ${outN>1?'ARE':'IS'} OUT`,W/2,165,46)}
function roster(outSet){if(MANY)return;const n=CN.length,per=n>30?Math.ceil(n/3):n>13?Math.ceil(n/2):n,r=n>30?21:n>13?30:34,step=Math.min(86,(W-60)/per);const rows=Math.ceil(n/per);const y0=H-150-(rows-1)*40;g.fillStyle='rgba(0,0,0,.6)';g.fillRect(0,y0-70,W,140+(rows-1)*80);
 for(let i=0;i<n;i++){const row=Math.floor(i/per),c=i%per,cnt=Math.min(per,n-row*per);const x=W/2+(c-(cnt-1)/2)*step,y=y0+row*80;const o=outSet.has(i);ball(i,x,y,r,0,o?.35:1);if(o){g.save();g.strokeStyle='#ff2a2a';g.lineWidth=9;g.lineCap='round';g.beginPath();g.moveTo(x-20,y-20);g.lineTo(x+20,y+20);g.moveTo(x+20,y-20);g.lineTo(x-20,y+20);g.stroke();g.restore()}}}
function outBefore(k){const s=new Set();for(let j=0;j<k;j++)SIM.rounds[j].eliminated.forEach(i=>s.add(i));return s}
function frame(t){g.globalAlpha=1;g.globalCompositeOperation='source-over';{const gr=g.createLinearGradient(0,0,0,H);gr.addColorStop(0,SKY[0]);gr.addColorStop(1,SKY[1]);g.fillStyle=gr;g.fillRect(0,0,W,H)}g.drawImage(BG,0,0);/* plné pozadie v každej snímke: keď sa plátno BG stratí, nesmú ostať stopy */const s=TL.seg.find(x=>t>=x.t0&&t<x.t1)||TL.seg.at(-1);
 if(s.type==='race'){const k=s.r,rd=SIM.rounds[k];const fi=Math.min(s.f1-1,s.f0+Math.floor((t-s.t0)*FPS*SP)),loc=fi-s.f0;const fr=SIM.frames[fi],cy=TL.cam[k][loc];
  track(k,cy,loc/FPS);const doneN=fr.filter(b=>b[3]).length,need=rd.finished.length;
  const run=fr.filter(b=>!b[3]).sort((a,b)=>a[2]-b[2]);const danger=new Set(run.slice(0,rd.eliminated.length).map(b=>b[0]));
  for(const b of fr){if(b[3])continue;const x=b[1],y=b[2]-cy;if(y<-60||y>H+60)continue;
   if(danger.has(b[0])&&doneN>=need-3){g.strokeStyle='rgba(255,40,40,'+(.6+.4*Math.sin(t*14))+')';g.lineWidth=8;g.beginPath();g.arc(x,y,R+10,0,7);g.stroke()}
   ball(b[0],x,y,R,x/R);if(!MANY)txt(CN[b[0]].c,x,y-R-22,30,{st:7});else if(danger.has(b[0])&&doneN>=need-12)txt(CN[b[0]].n.toUpperCase(),x,y-R-24,34,{st:8,c:'#ff4a4a'})}
  hud(k,Math.min(doneN,need),need,rd.eliminated.length);roster(outBefore(k));
  if(k===0&&t<3.2){const a=cl((3.2-t)/.4);g.fillStyle=`rgba(0,0,0,${.35*a})`;g.fillRect(0,600,W,420);if(SER){txt('EPISODE '+EP,W/2,700,108,{a,c:ORANGE});txt(CN.length+' COUNTRIES LEFT',W/2,830,80,{a});}else{txt(CN.length+' '+(DATA.who||'countries').toUpperCase(),W/2,700,108,{a,c:ORANGE});txt('ONLY 1 SURVIVES',W/2,830,96,{a});}txt(DATA.sub||'Find your country!',W/2,950,58,{a,c:'#ffe14a'})}
  if(k>0&&t-s.t0<1.1){const a=cl((1.1-(t-s.t0))/.3);txt(k==SIM.rounds.length-1?'FINAL ROUND':'ROUND '+(k+1),W/2,H/2-100,130,{a,c:THEME[k%THEME.length]})}}
 else if(s.type==='out'){const k=s.r,p=t-s.t0,rd=SIM.rounds[k],fi=rd.f1-1,loc=fi-rd.f0;track(k,TL.cam[k][loc],loc/FPS);g.fillStyle='rgba(40,0,20,.6)';g.fillRect(0,0,W,H);
  txt('ELIMINATED',W/2,430,120,{c:'#ff2a2a'});const ids=s.ids,n=ids.length,cols=n>4?3:Math.min(n,2),rr=n>4?110:n>2?150:190;
  ids.forEach((id,i)=>{const row=Math.floor(i/cols),col=i%cols,cnt=Math.min(cols,n-row*cols);const x=W/2+(col-(cnt-1)/2)*(rr*2+60),y=(n>4?760:820)+row*(rr*2+140);
   const e=EB((p-i*.18)/.45);if(e<=0)return;ball(id,x,y,rr*e,0);const q=cl((p-i*.18-.35)/.2);
   if(q>0){g.save();g.globalAlpha=q;g.strokeStyle='#ff2a2a';g.lineWidth=rr*.14;g.lineCap='round';const d=rr*.6;g.beginPath();g.moveTo(x-d,y-d);g.lineTo(x+d,y+d);g.moveTo(x+d,y-d);g.lineTo(x-d,y+d);g.stroke();g.restore()}
   txt(CN[id].n.toUpperCase(),x,y+rr+50,n>4?48:64,{a:cl(e)})});roster(outBefore(k+1))}
 else if(SER){const p=t-s.t0;g.fillStyle='rgba(0,0,0,.55)';g.fillRect(0,0,W,H);txt('EPISODE '+EP+' DONE',W/2,620,104,{c:'#FFD23F'});txt((CN.length-1)+' COUNTRIES LEFT',W/2,780,80,{a:cl(p/.4)});txt('Who goes next?',W/2,920,70,{a:cl((p-.5)/.4),c:'#ffe14a'});txt('Episode '+(EP+1)+' is next',W/2,1040,58,{a:cl((p-.9)/.4)});roster(outBefore(SIM.rounds.length))}
 else{const p=t-s.t0,id=s.id;g.fillStyle='rgba(0,0,0,.3)';g.fillRect(0,0,W,H);
  g.save();g.translate(W/2,860);g.rotate(p*.4);for(let i=0;i<16;i++){g.rotate(PI/8);g.fillStyle=i%2?'rgba(255,107,0,.18)':'rgba(255,215,0,.12)';g.beginPath();g.moveTo(0,0);g.lineTo(-90,-1400);g.lineTo(90,-1400);g.fill()}g.restore();
  const e=EB(p/.6);ball(id,W/2,860,260*e,Math.sin(p*2)*.15);
  if(p>.4){const a=cl((p-.4)/.3),cy=860-320+(1-a)*-80;g.save();g.globalAlpha=a;g.fillStyle='#FFD23F';g.strokeStyle='#000';g.lineWidth=8;g.beginPath();[[-140,70],[-160,-40],[-70,10],[0,-80],[70,10],[160,-40],[140,70]].forEach(([a2,b2],i)=>i?g.lineTo(W/2+a2,cy+b2):g.moveTo(W/2+a2,cy+b2));g.closePath();g.fill();g.stroke();g.restore()}
  txt('WINNER',W/2,330,140,{c:'#FFD23F'});txt(CN[id].n.toUpperCase(),W/2,1250,120,{a:cl(p/.5)});txt('Did your country survive?',W/2,1420,62,{a:cl((p-1)/.4),c:'#ffe14a'});
  for(let i=0;i<120;i++){const sx=(i*137.5)%W,sp=300+(i*53)%400,y=((p*sp+i*97)%(H+200))-100,col=['#FF6B00','#FFD23F','#00D1FF','#FF3DA6','#B4FF39'][i%5];g.save();g.translate(sx+Math.sin(p*3+i)*40,y);g.rotate(p*5+i);g.fillStyle=col;g.fillRect(-10,-5,20,10);g.restore()}
  roster(outBefore(SIM.rounds.length))}}
window.renderFrame=i=>{frame(i/FPS);return cv.toDataURL('image/jpeg',.9)};
window.FLAGS=['USA','Brazil','Germany','France','Italy','Ireland','Belgium','Romania','Mexico','Nigeria','Spain','Poland','Indonesia','Ukraine','Netherlands','Austria','Hungary','Bulgaria','Lithuania','Estonia','Latvia','Colombia','Argentina','Japan','Bangladesh','Switzerland','Denmark','Sweden','Finland','Norway','Iceland','Greece','Czechia','Philippines','India','Turkey','China','Vietnam','Portugal','Croatia','UK','Canada','South Korea','Australia','Egypt','Slovakia'];
window.READY=true;
