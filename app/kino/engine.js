// Štýl „kino“ (3.12.2026): celé video je kresba na plátne 1080x1920, všetko je čistá funkcia času t (sekundy).
// Obraz píše AI pre každú vetu hlasu (pole SHOTS), toto jadro dodá kameru v neustálom pohybe, strihy, titulky a hotové diely.
const cv=document.getElementById('c'),g=cv.getContext('2d'),W=cv.width,H=cv.height,WIDE=W>H,ERRS=[];
// rozloženie: na výšku 1080x1920 (titulky y=1500), na šírku 1920x1080 (titulky y=950)
const CAPY=WIDE?950:1500,SAFEB=WIDE?850:1350,FLOOR=WIDE?800:1330,MIDY=WIDE?450:860;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),lerp=(a,b,p)=>a+(b-a)*p;
const E=p=>{p=cl(p);return 1-Math.pow(1-p,3)},EI=p=>{p=cl(p);return p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2};
const EB=p=>{p=cl(p);const c=1.70158*1.4;return 1+(c+1)*Math.pow(p-1,3)+c*Math.pow(p-1,2)};
const ph=(t,a,b)=>cl((t-a)/(b-a));
const rnd=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const tri=(v,m)=>{v=((v%(2*m))+2*m)%(2*m);return v<m?v:2*m-v};
const F=(px,w=800)=>`${w} ${px}px ${window.FONT||'Inter'}, "Inter Display", "Helvetica Neue", Arial, sans-serif`;
// Nápisy sa kreslia až po zábere, navrchu a vždy celé v obraze (kamera ich nikdy neodreže).
let DEFER=null;
function label(cx,cy,hw,hh,fn){const al=g.globalAlpha;if(!DEFER){g.save();g.translate(cx,cy);fn();g.restore();return}DEFER.push({m:g.getTransform(),cx,cy,hw,hh,fn,al})}
function flushLabels(){const q=DEFER||[],put=[];DEFER=null;q.forEach(o=>{const m=o.m,sx=m.a*o.cx+m.c*o.cy+m.e,sy=m.b*o.cx+m.d*o.cy+m.f,k=Math.hypot(m.a,m.b);let hw=o.hw*k,hh=o.hh*k,f=1;if(hw>W/2-24){f=(W/2-24)/hw;hw*=f;hh*=f}
 const top=hh+(WIDE?40:70),bot=Math.max(top,SAFEB-hh),x=cl(sx,hw+24,W-hw-24);let y=cl(sy,top,bot);
 // dva nápisy sa nikdy neprekryjú: neskorší uhne pod (alebo nad) skorší
 for(let n=0;n<4;n++){const c=put.find(r=>Math.abs(r.x-x)<r.hw+hw&&Math.abs(r.y-y)<r.hh+hh);if(!c)break;const dn=c.y+c.hh+hh+12,up=c.y-c.hh-hh-12;y=dn<=bot?dn:up>=top?up:y;if(y!=dn&&y!=up)break}
 put.push({x,y,hw,hh});g.save();g.setTransform(m.a*f,m.b*f,m.c*f,m.d*f,x,y);g.globalAlpha=o.al;try{o.fn()}catch(e){}g.restore()})}
// 22.12.2026: čitateľnosť nápisov sa stráži tu (AI dávala čierny text s čiernym obrysom, tmavú farbu na tmavú tabuľku)
const COLC={};function rgbOf(c){c=String(c);if(COLC[c])return COLC[c];if(typeof c!='string'||!CSS.supports('color',c))return COLC[c]=[255,255,255];const o=g.fillStyle;g.fillStyle='#fff';g.fillStyle=c;const v=String(g.fillStyle);g.fillStyle=o;
 const m=v[0]=='#'?[1,3,5].map(k=>parseInt(v.substr(k,2),16)):(v.match(/[\d.]+/g)||[255,255,255]).slice(0,3).map(Number);return COLC[c]=m}
function lumOf(c){const v=(Array.isArray(c)?c:rgbOf(c)).map(x=>{x/=255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)});return .2126*v[0]+.7152*v[1]+.0722*v[2]}
function contrast(a,b){a=lumOf(a);b=lumOf(b);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}
function mixc(a,b,p){a=rgbOf(a);b=rgbOf(b);return `rgb(${a.map((v,i)=>Math.round(lerp(v,b[i],p))).join(',')})`}
function readable(c,bg,min=4.5){let r=c;const to=lumOf(bg)<.18?'#fff':'#000';for(let k=1;k<=8&&contrast(r,bg)<min;k++)r=mixc(c,to,k/8);return r}
let THUMBFN=null,NOTXT=0,NUMLOG=null,INCNT=0;
function txt(s,x,y,px,o={}){if(NOTXT)return;s=String(s);if(NUMLOG&&!INCNT)NUMLOG.push(s);g.save();g.font=F(px,o.w||900);const mw=o.max||W-80;let tw=g.measureText(s).width;if(tw>mw){px*=mw/tw;tw=mw}g.restore();
 const al=o.al||'center',cx=al=='left'?x+tw/2:al=='right'?x-tw/2:x;label(cx,y,tw/2+px*.1,px*.62,()=>{g.font=F(px,o.w||900);g.textAlign='center';g.textBaseline='middle';g.globalAlpha*=o.a==null?1:o.a;
  if(o.st!==0){g.lineJoin='round';g.lineWidth=o.st||px*.16;const fc=o.c||'#fff';g.strokeStyle=o.sc&&contrast(o.sc,fc)>=3?o.sc:contrast('#000',fc)>=3?'#000':'#fff';g.strokeText(s,0,0)}g.fillStyle=o.c||'#fff';g.fillText(s,0,0)})}
function glow(x,y,r,col,a=1){if(!(r>0)||!(a>0))return;if(typeof col!='string'||!CSS.supports('color',col))col='rgba(255,255,255,.6)';const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,col);q.addColorStop(1,'rgba(0,0,0,0)');g.save();g.globalAlpha*=cl(a);g.globalCompositeOperation='lighter';g.fillStyle=q;g.fillRect(x-r,y-r,r*2,r*2);g.restore()}
function rr(x,y,w,h,r){g.beginPath();g.roundRect(x,y,w,h,Math.max(0,r))}
// prechody znesú aj nepresný zápis od AI (len farby bez pozícií, zlá farba): video kvôli tomu nespadne
function _stops(q,stops){stops=Array.isArray(stops)?stops:[];stops.forEach((s,i)=>{let p=Array.isArray(s)?s[0]:i/Math.max(1,stops.length-1),c=Array.isArray(s)?s[1]:s;try{q.addColorStop(cl(+p||0),String(c))}catch(e){}});return q}
function vgrad(y0,y1,stops){return _stops(g.createLinearGradient(0,y0,0,y1),stops)}
function hgrad(x0,x1,stops){return _stops(g.createLinearGradient(x0,0,x1,0),stops)}
function arrow(x0,y0,x1,y1,w,col){const a=Math.atan2(y1-y0,x1-x0),L=Math.hypot(x1-x0,y1-y0);if(L<w*1.7)return;g.save();g.translate(x0,y0);g.rotate(a);g.fillStyle=col;g.beginPath();
 g.moveTo(0,-w/2);g.lineTo(L-w*1.6,-w/2);g.lineTo(L-w*1.6,-w*1.3);g.lineTo(L,0);g.lineTo(L-w*1.6,w*1.3);g.lineTo(L-w*1.6,w/2);g.lineTo(0,w/2);g.closePath();g.fill();g.restore()}
function vignette(a=.55){const q=g.createRadialGradient(W/2,H/2,H*.35,W/2,H/2,H*.75);q.addColorStop(0,'rgba(0,0,0,0)');q.addColorStop(1,`rgba(0,0,0,${a})`);g.fillStyle=q;g.fillRect(0,0,W,H)}
function shake(t,amp){g.translate(Math.sin(t*61)*amp,Math.cos(t*53)*amp)}
// ---- nápisy
function stamp(s,x,y,px,col,p,rot=-.04){if(!(p>0)||NOTXT)return;s=String(s);if(NUMLOG)NUMLOG.push(s);g.save();g.font=F(px,900);let w=g.measureText(s).width+px*.7;if(w>W-80){px*=(W-80)/w;w=W-80}g.restore();
 label(x,y,w/2+px*.1,px*.8,()=>{g.rotate(rot);const k=1+.9*(1-EB(p));g.scale(k,k);g.globalAlpha*=cl(p*3);g.font=F(px,900);col=readable(col,'#1c1c1c',5.5);g.fillStyle='rgba(14,16,20,.9)';rr(-w/2,-px*.72,w,px*1.44,px*.22);g.fill();g.strokeStyle=col;g.lineWidth=px*.09;g.stroke();
  g.textAlign='center';g.textBaseline='middle';g.fillStyle=col;g.fillText(s,0,px*.04)})}
function counter(t,t0,t1,from,to,x,y,px,o={}){if(t<t0-.1||NOTXT)return;if(NUMLOG)NUMLOG.push((o.dec?(+to).toFixed(o.dec):String(Math.round(to))));INCNT++;try{_counter(t,t0,t1,from,to,x,y,px,o)}finally{INCNT--}}
function _counter(t,t0,t1,from,to,x,y,px,o={}){const p=ph(t,t0,t1),v=lerp(from,to,E(p)),dec=o.dec||0,s=(o.pre||'')+(dec?v.toFixed(dec):Math.round(v).toLocaleString('en-US'))+(o.suf||'');
 g.save();g.translate(x,y);const k=(.7+.3*EB(ph(t,t0-.1,t0+.15)))*(1+.05*Math.sin(t*30)*ph(t,t1,t1+.1)*(1-ph(t,t1+.1,t1+.6)));g.scale(k,k);if(o.glow)glow(0,0,px*2,o.glow,.5);txt(s,0,0,px,{c:o.c||'#fff',st:px*.14,max:o.max||980});g.restore()}
// ---- prostredia (kresli ako prvé v zábere; presahujú okraje, aby kamera nikdy neukázala prázdno)
function bgSky(t,night=1){g.fillStyle=night?vgrad(0,H,[[0,'#05070d'],[.45,'#0b1524'],[.62,'#14263a'],[1,'#05080c']]):vgrad(0,H,[[0,'#2a6fb5'],[.6,'#8fc3ea'],[1,'#d9ecf7']]);g.fillRect(-200,-200,W+400,H+400);
 if(night)for(let i=0;i<80;i++){const a=.25+.5*Math.abs(Math.sin(t*1.3+i));g.fillStyle=`rgba(255,255,255,${a*.6})`;g.fillRect(rnd(i)*W,rnd(i+99)*H*.55,2+rnd(i+5)*2,2+rnd(i+5)*2)}
 else for(let i=0;i<5;i++)cloud(((rnd(i)*(W+320)+t*14*(1+rnd(i+1)))%(W+420))-200,H*.1+rnd(i+2)*H*.26,120+rnd(i+3)*80,t,.5,10,i*20)}
function bgRoom(t,floorY=FLOOR,warm=0){g.fillStyle=vgrad(0,H,[[0,'#0a1018'],[.6,warm?'#1f1009':'#0f1a28'],[1,'#050607']]);g.fillRect(-200,-200,W+400,H+400);
 g.strokeStyle='rgba(255,255,255,.055)';g.lineWidth=3;for(let i=-2;i<W/135+3;i++){g.beginPath();g.moveTo(i*135-40,-200);g.lineTo(i*135-40,floorY);g.stroke()}for(let k=0;k<13;k++){const y=floorY-k*135;g.beginPath();g.moveTo(-200,y);g.lineTo(W+200,y);g.stroke()}
 g.fillStyle=vgrad(floorY,floorY+700,[[0,'#2b3138'],[.04,'#1b2026'],[1,'#0a0c0f']]);g.fillRect(-200,floorY,W+400,H);g.fillStyle='rgba(255,255,255,.3)';g.fillRect(-200,floorY,W+400,3);dust(t)}
function bgDark(t,tint='#0f1a28'){g.fillStyle=vgrad(0,H,[[0,'#0a1018'],[.6,tint],[1,'#050607']]);g.fillRect(-200,-200,W+400,H+400);dust(t)}
function bgGrid(t,col='rgba(120,190,255,.10)'){g.fillStyle=vgrad(0,H,[[0,'#07101c'],[1,'#04070c']]);g.fillRect(-200,-200,W+400,H+400);g.strokeStyle=col;g.lineWidth=2;const o=(t*20)%90;
 for(let i=-3;i<W/90+4;i++){g.beginPath();g.moveTo(i*90+o,-200);g.lineTo(i*90+o,H+200);g.stroke()}for(let k=-3;k<H/90+4;k++){g.beginPath();g.moveTo(-200,k*90+o);g.lineTo(W+200,k*90+o);g.stroke()}}
function bgSpace(t){g.fillStyle='#03040a';g.fillRect(-200,-200,W+400,H+400);for(let i=0;i<160;i++){const z=.3+rnd(i+7),x=((rnd(i)*(W+320)-t*12*z)%(W+320)+W+320)%(W+320)-160,a=.3+.6*Math.abs(Math.sin(t*(.5+rnd(i))+i));g.fillStyle=`rgba(255,255,255,${a})`;g.fillRect(x,rnd(i+3)*H,1.5+z*2,1.5+z*2)}
 glow(W*.76,H*.22,620,'rgba(90,60,200,.25)');glow(W*.18,H*.68,700,'rgba(30,110,200,.2)')}
function dust(t){for(let i=0;i<26;i++){const l=((t*.05*(1+rnd(i))+rnd(i+1))%1);g.fillStyle=`rgba(255,255,255,${.12*Math.sin(l*Math.PI)})`;g.beginPath();g.arc(rnd(i+2)*W,H-l*H,2+rnd(i+3)*3,0,7);g.fill()}}
function ground(y,t,o={}){g.fillStyle=vgrad(y,H,[[0,o.top||'#4f5962'],[.05,o.mid||'#353d44'],[1,o.low||'#15191d']]);g.fillRect(-200,y,W+400,H);g.save();g.beginPath();g.rect(-200,y,W+400,H);g.clip();g.strokeStyle='rgba(255,255,255,.07)';g.lineWidth=3;
 for(let i=-12;i<=12;i++){g.beginPath();g.moveTo(W/2+i*60,y);g.lineTo(W/2+i*330,H+200);g.stroke()}for(let k=0;k<7;k++){const yy=y+Math.pow(k/7,1.7)*(H-y)+8;g.beginPath();g.moveTo(-200,yy);g.lineTo(W+200,yy);g.stroke()}
 if(o.heat>0){g.globalCompositeOperation='lighter';const hx=o.hx||W/2,q=g.createRadialGradient(hx,y+12,0,hx,y+12,700*o.heat);q.addColorStop(0,`rgba(255,235,190,${cl(o.heat)})`);q.addColorStop(.25,`rgba(255,130,40,${.8*cl(o.heat)})`);q.addColorStop(1,'rgba(255,60,0,0)');g.translate(hx,y+12);g.scale(1,.42);g.translate(-hx,-y-12);g.fillStyle=q;g.fillRect(-600,-800,W+1200,3600)}
 g.restore();g.fillStyle='rgba(255,255,255,.35)';g.fillRect(-200,y-1,W+400,3)}
function water(y,t,h=300){g.fillStyle=vgrad(y,y+h,[[0,'#0d2236'],[1,'#06101a']]);g.fillRect(-200,y,W+400,h);g.strokeStyle='rgba(160,200,235,.18)';g.lineWidth=3;
 for(let i=0;i<h/16;i++){const yy=y+10+i*16,o=((t*30*(1+i*.2)+rnd(i)*400)%400);for(let k=-1;k<W/400+2;k++){g.beginPath();g.moveTo(k*400+o,yy);g.lineTo(k*400+o+60+i*8,yy);g.stroke()}}}
// ---- efekty
function cloud(x,y,r,t,a=1,n=26,seed=0){for(let i=0;i<n;i++){const an=rnd(i+seed)*6.28+t*.25*(rnd(i+seed+3)-.5),d=r*.62*Math.sqrt(rnd(i+seed+9)),r2=r*(.34+.3*rnd(i+seed+5))*(1+.06*Math.sin(t*2+i)),yy=y+Math.sin(an)*d*.8;
  if(!(r2>0)||!(a>0))continue;const cx=x+Math.cos(an)*d,R2=r2*1.4,lo=yy>y+r*.15,c=lo?'196,212,230':'246,250,255',q=g.createRadialGradient(cx,yy,0,cx,yy,R2);q.addColorStop(0,`rgba(${c},${.62*cl(a)})`);q.addColorStop(.55,`rgba(${c},${.42*cl(a)})`);q.addColorStop(1,`rgba(${c},0)`);g.fillStyle=q;g.fillRect(cx-R2,yy-R2,R2*2,R2*2)}}
function smoke(x,y,t,n=18,sp=300,r=120,a=.22,dir=0){for(let i=0;i<n;i++){const l=((t*(.18+rnd(i)*.2)+rnd(i+1))%1),d=dir||(rnd(i+2)<.5?-1:1),px=x+d*l*sp*(1+rnd(i+3)),py=y-l*l*r*1.4-rnd(i+4)*20;
  const q=g.createRadialGradient(px,py,0,px,py,r*(.5+l));q.addColorStop(0,`rgba(190,200,210,${a*(1-l)})`);q.addColorStop(1,'rgba(190,200,210,0)');g.fillStyle=q;g.fillRect(px-r*2,py-r*2,r*4,r*4)}}
function embers(x,y,w,t,n=40,col='255,170,70'){g.save();g.globalCompositeOperation='lighter';for(let i=0;i<n;i++){const l=((t*(.25+rnd(i)*.4)+rnd(i+1))%1),px=x+(rnd(i+2)-.5)*w+Math.sin(t*2+i)*30*l,py=y-l*(500+rnd(i+3)*500);
  g.fillStyle=`rgba(${col},${(1-l)*.9})`;g.beginPath();g.arc(px,py,2+rnd(i+4)*4,0,7);g.fill()}g.restore()}
function flame(x,y,w,h,t,blue=0){g.save();g.globalCompositeOperation='lighter';for(let i=0;i<7;i++){const xx=x+(i-3)*w/7,hh=h*(.6+.4*Math.sin(t*11+i*2.1))*(1-Math.abs(i-3)/5);g.fillStyle=vgrad(y-hh,y,[[0,'rgba(255,230,120,0)'],[.5,'rgba(255,150,30,.8)'],[1,blue?'rgba(80,140,255,.9)':'rgba(255,60,10,.9)']]);
  g.beginPath();g.moveTo(xx-w/9,y);g.quadraticCurveTo(xx,y-hh*1.7,xx+w/9,y);g.fill()}g.restore()}
function plume(x,y0,y1,w,t,hot=1,seed=0){g.save();g.globalCompositeOperation='lighter';for(let k=0;k<3;k++){const ww=w*(1.5-k*.45)*(1+.06*Math.sin(t*31+k+seed)),q=g.createLinearGradient(0,y0,0,y1);
  const c=hot?['rgba(255,244,214,','rgba(255,150,40,.75)','rgba(255,70,10,.35)']:['rgba(190,225,255,','rgba(120,180,255,.3)','rgba(80,140,255,.12)'];q.addColorStop(0,c[0]+(k==2?1:.5)+')');q.addColorStop(.5,c[1]);q.addColorStop(1,c[2]);g.fillStyle=q;
  g.beginPath();g.moveTo(x-ww*.32,y0);g.lineTo(x+ww*.32,y0);g.lineTo(x+ww*.62+Math.sin(t*23+k)*6,y1);g.lineTo(x-ww*.62+Math.sin(t*19+k)*6,y1);g.closePath();g.fill()}g.restore()}
function splash(x,y,r,t,a=1){glow(x,y,r,'rgba(255,170,60,.9)',a);glow(x,y,r*.45,'rgba(255,250,220,1)',a);g.save();g.globalCompositeOperation='lighter';
 for(let i=0;i<46;i++){const life=((t*(.7+rnd(i)*.8)+rnd(i+7))%1),dir=rnd(i+3)<.5?-1:1,px=x+dir*life*r*(1.2+rnd(i+11)*1.6),py=y-Math.sin(life*Math.PI)*r*(.1+rnd(i+13)*.35);
  g.fillStyle=`rgba(255,${150+rnd(i)*90|0},60,${(1-life)*cl(a)})`;g.beginPath();g.arc(px,py,3+rnd(i+17)*5,0,7);g.fill()}g.restore()}
function burst(x,y,r,p,col='#fff',n=12){if(p<=0||p>=1)return;g.save();g.strokeStyle=col;g.lineWidth=8;g.lineCap='round';g.globalAlpha=1-p;for(let i=0;i<n;i++){const a=i/n*6.283,r0=r*(.4+.6*E(p)),r1=r0+r*.35;g.beginPath();g.moveTo(x+Math.cos(a)*r0,y+Math.sin(a)*r0);g.lineTo(x+Math.cos(a)*r1,y+Math.sin(a)*r1);g.stroke()}g.restore()}
function speedLines(t,a=.35,dir=0){g.save();g.strokeStyle=`rgba(255,255,255,${a})`;g.lineWidth=4;for(let i=0;i<34;i++){const l=((t*(1.5+rnd(i))+rnd(i+1))%1),y=rnd(i+2)*H,x=dir?W-l*(W+400):l*(W+400)-200;g.beginPath();g.moveTo(x,y);g.lineTo(x+(dir?1:-1)*(120+rnd(i+3)*200),y);g.stroke()}g.restore()}
function lightning(x0,y0,x1,y1,t,col='#ffe36b',w=10){g.save();g.strokeStyle=col;g.lineWidth=w;g.lineJoin='round';g.shadowColor=col;g.shadowBlur=30;g.beginPath();g.moveTo(x0,y0);const f=Math.floor(t*14);for(let i=1;i<8;i++){const p=i/8;g.lineTo(lerp(x0,x1,p)+(rnd(i+f*3.3)-.5)*90,lerp(y0,y1,p))}g.lineTo(x1,y1);g.stroke();g.restore()}
// ---- diely
function mol(x,y,r,col='#bfe4ff',a=1){g.save();g.globalAlpha*=a;g.fillStyle=col;g.beginPath();g.arc(x,y,r,0,7);g.fill();g.fillStyle='rgba(255,255,255,.8)';g.beginPath();g.arc(x-r*.3,y-r*.3,r*.3,0,7);g.fill();g.restore()}
function drop(x,y,r,col='#3fb4ff',a=1){g.save();g.globalAlpha*=a;g.fillStyle=col;g.beginPath();g.moveTo(x,y-r*1.7);g.bezierCurveTo(x+r*1.3,y-r*.2,x+r,y+r,x,y+r);g.bezierCurveTo(x-r,y+r,x-r*1.3,y-r*.2,x,y-r*1.7);g.fill();
 g.fillStyle='rgba(255,255,255,.7)';g.beginPath();g.ellipse(x-r*.35,y+r*.1,r*.16,r*.32,.5,0,7);g.fill();g.restore()}
function person(x,y,h,t,col='#e7c21f'){g.save();g.translate(x,y);const s=h/120;g.scale(s,s);g.fillStyle='#161a1d';g.fillRect(-12,-52,10,52);g.fillRect(4,-52,10,52);g.fillStyle=col;rr(-16,-98,34,50,6);g.fill();
 g.fillStyle='#d9b08c';g.beginPath();g.arc(1,-110,11,0,7);g.fill();g.strokeStyle=col;g.lineWidth=8;g.lineCap='round';g.beginPath();g.moveTo(16,-90);g.lineTo(34,-112-6*Math.sin(t*5));g.stroke();g.beginPath();g.moveTo(-14,-90);g.lineTo(-30,-70);g.stroke();g.restore()}
function gauge(x,y,r,v,o={}){v=cl(v);g.save();g.translate(x,y);g.lineWidth=r*.16;g.lineCap='round';g.strokeStyle='rgba(255,255,255,.15)';g.beginPath();g.arc(0,0,r,Math.PI*.8,Math.PI*2.2);g.stroke();
 g.strokeStyle=o.c||(v>.75?'#ff4a2a':v>.45?'#ffb14a':'#8BC34A');g.beginPath();g.arc(0,0,r,Math.PI*.8,Math.PI*(.8+1.4*v));g.stroke();const a=Math.PI*(.8+1.4*v);g.strokeStyle='#fff';g.lineWidth=r*.07;g.beginPath();g.moveTo(0,0);g.lineTo(Math.cos(a)*r*.82,Math.sin(a)*r*.82);g.stroke();
 g.fillStyle='#fff';g.beginPath();g.arc(0,0,r*.1,0,7);g.fill();if(o.label)txt(o.label,0,r*.55,r*.26,{st:r*.05,max:r*1.6});g.restore()}
function thermo(x,y0,y1,v,o={}){v=cl(v);g.fillStyle='rgba(255,255,255,.1)';rr(x-26,y1-30,52,y0-y1+60,26);g.fill();const yy=lerp(y0,y1,v);g.fillStyle=vgrad(y1,y0,[[0,'#fff3c4'],[.5,'#ff8a1f'],[1,'#c0260a']]);rr(x-18,yy,36,y0-yy+22,18);g.fill();
 (o.marks||[]).forEach(([mv,s])=>{const my=lerp(y0,y1,mv);g.fillStyle='#fff';g.fillRect(x-70,my-3,44,6);txt(s,x-84,my,44,{al:'right',st:10,a:v>=mv-.01?1:.45})})}
function vbar(x,base,w,h,col0,col1,label,val){if(h<=0)return;g.fillStyle=vgrad(base-h,base,[[0,col0],[1,col1]]);rr(x-w/2,base-h,w,h,Math.min(16,h/2));g.fill();if(val!=null)txt(val,x,base-h-64,84,{c:col0,st:16,max:w*2.2});if(label)txt(label,x,base+56,52,{c:'rgba(255,255,255,.85)',st:9,max:w*2.2})}
function box3(x,y,w,h,col,d=40){g.fillStyle=col;g.fillRect(x,y,w,h);g.fillStyle='rgba(255,255,255,.18)';g.beginPath();g.moveTo(x,y);g.lineTo(x+d,y-d);g.lineTo(x+w+d,y-d);g.lineTo(x+w,y);g.closePath();g.fill();g.fillStyle='rgba(0,0,0,.3)';g.beginPath();g.moveTo(x+w,y);g.lineTo(x+w+d,y-d);g.lineTo(x+w+d,y+h-d);g.lineTo(x+w,y+h);g.closePath();g.fill()}
function wheel(x,y,r,a,col='#2a3138'){g.save();g.translate(x,y);g.fillStyle=col;g.strokeStyle='#c9d3db';g.lineWidth=r*.07;g.beginPath();g.arc(0,0,r,0,7);g.fill();g.stroke();g.rotate(a);for(let i=0;i<4;i++){g.rotate(Math.PI/2);g.fillStyle='rgba(255,255,255,.22)';g.fillRect(-r*.05,0,r*.1,r*.9)}g.fillStyle='#c9d3db';g.beginPath();g.arc(0,0,r*.14,0,7);g.fill();g.restore()}
// ---- titulky: 1–3 slová, veľké, práve hovorené slovo farbou kanála
function chunks(words){const out=[];let cur=[];words.forEach((w,i)=>{cur.push(w);const end=/[.,:?!…]$/.test(w.w),nx=words[i+1];
 if(cur.length>=(WIDE?5:2)||end||(nx&&nx.s-w.e>.25)||cur.map(x=>x.w).join(' ').length>(WIDE?26:13)){out.push(cur);cur=[]}});if(cur.length)out.push(cur);
 return out.map((c,i)=>({w:c,s:c[0].s,e:(out[i+1]?out[i+1][0].s:c[c.length-1].e+.4)}))}
let CH=null;
// recept 6.12.: práve hovorené slovo musí mať kontrast aspoň 4,5:1 voči čiernemu obrysu, inak žltá
function capColor(c){const m=String(c||'').match(/^#?([0-9a-f]{6})$/i);if(!m)return '#FFD60A';const v=[0,2,4].map(k=>{const x=parseInt(m[1].substr(k,2),16)/255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)}),L=.2126*v[0]+.7152*v[1]+.0722*v[2];return (L+.05)/.05>=4.5?'#'+m[1]:'#FFD60A'}
function captions(t,words,acc,y=CAPY){CH=CH||chunks(words);const c=CH.find(c=>t>=c.s-.03&&t<c.e);if(!c)return;
 g.save();let px=WIDE?74:76;g.font=F(px,900);const str=c.w.map(x=>x.w.toUpperCase()),MW=WIDE?W-180:780;let tw=g.measureText(str.join(' ')).width;if(tw>MW){px*=MW/tw;g.font=F(px,900);tw=g.measureText(str.join(' ')).width}
 g.translate(W/2,y);let x=-tw/2;const hot=capColor(acc);const sp=g.measureText(' ').width;
 str.forEach((s,i)=>{const w=g.measureText(s).width,on=t>=c.w[i].s-.03,cur=on&&(i==c.w.length-1||t<c.w[i+1].s-.03);g.lineJoin='round';g.lineWidth=px*.2;g.strokeStyle='#000';g.textAlign='center';g.textBaseline='middle';
  g.strokeText(s,x+w/2,0);g.fillStyle=cur?hot:on?'#fff':'rgba(255,255,255,.55)';g.fillText(s,x+w/2,0);x+=w+sp});g.restore()}
function capStrip(y=CAPY){const h=WIDE?110:170;g.fillStyle=vgrad(y-h,y+h,[[0,'rgba(0,0,0,0)'],[.5,'rgba(0,0,0,.5)'],[1,'rgba(0,0,0,0)']]);g.fillRect(0,y-h,W,h*2)}
function bar(t,total,acc){g.fillStyle='rgba(255,255,255,.12)';g.fillRect(0,H-10,W,10);g.fillStyle=acc;g.fillRect(0,H-10,W*cl(t/total),10)}
function grain(t){g.save();g.globalAlpha=.05;const f=Math.floor(t*24);for(let i=0;i<260;i++){g.fillStyle=rnd(i+f*.37)<.5?'#fff':'#000';g.fillRect(rnd(i*3.1+f)*W,rnd(i*7.7+f)*H,2,2)}g.restore()}
// ---- kamera: nikdy nestojí. Každý záber priletí iným spôsobom, stále sa pomaly približuje a každých ~1,4 s „skočí“ bližšie (strih v zábere).
function runShots(t,shots){let i=shots.findIndex(s=>t<s.b);if(i<0)i=shots.length-1;const s=shots[i],lt=t-s.a,d=Math.max(.2,s.b-s.a),fx=s.fx||W/2,fy=s.fy||MIDY;
 const p=ph(t,s.a,s.a+.28),e=1-E(p),out=i<shots.length-1?Math.pow(ph(t,s.b-.2,s.b),2):0,mode=i==0?-1:i%4;
 // 6.12.2026: dlhší záber sa sám „prestrihne“ na iný uhol (bližšie a bokom, potom späť), aby sa obraz menil najneskôr každých ~2,5 s
 const sg=subCuts(s.a,Math.min(s.b,TOTAL),i),si=sg.length?sg.filter(x=>t>=x).length:0,st=si?sg[si-1]:s.a,e2=si?1-E(ph(t,st,st+.22)):0,ZS=[1,1.3,1.1,1.38,1.16],side=si%2?1:-1;
 const n=0,punch=0;   // recept 6.12.: pravidelné skoky každých 1,4 s zrušené (metronóm)
 let k=(s.z||1)*(1+.045*lt/d+punch)*(1+.24*out)*ZS[si%5]*(1+.1*e2),tx=Math.sin(t*.9)*6+(n%2?1:-1)*punch*(WIDE?260:160)+(si?side*(WIDE?150:90)*(ZS[si%5]-1)*2+side*e2*90:0),ty=Math.cos(t*.7)*6-(si?(ZS[si%5]-1)*(WIDE?60:120):0);
 if(i==0)k*=1+.2*(1-E(ph(t,0,.5)));
 if(typeof CALMI!='undefined'&&i===CALMI)tx+=lerp(-110,110,EI(lt/d));   // recept 9.12.: jeden pokojný záber bez strihu, kamera plynule letí   // 5.12.: prvá polsekunda nikdy nestojí (rýchly odjazd kamery), tam sa divák rozhoduje
 if(mode==0)k*=1+.16*e;else if(mode==1)tx+=e*160;else if(mode==2)ty+=e*160;else if(mode==3)k*=1-.1*e;
 // 22.12.2026: kamera ostane vždy vnútri kresby (posun aj natočenie sa obmedzia podľa priblíženia), inak boli na kraji čierne pruhy
 const rot=Math.sin(t*.7)*.005+(mode==1?e*.03:0),mx=Math.abs(rot)*Math.max(fy,H-fy)*1.1+2,my=Math.abs(rot)*Math.max(fx,W-fx)*1.1+2;k=Math.max(k,1.03,1+2*mx/W,1+2*my/H);
 {const lim=(v,f,S,m)=>{const lo=-(k-1)*(S-f)+m,hi=(k-1)*f-m;return lo<=hi?cl(v,lo,hi):(lo+hi)/2};tx=lim(tx,fx,W,mx);ty=lim(ty,fy,H,my)}
 g.save();g.translate(fx+tx,fy+ty);g.scale(k,k);g.rotate(rot);g.translate(-fx,-fy);
 DEFER=[];try{s.draw(lt,d,t)}catch(err){try{g.setTransform(1,0,0,1,0,0);fallback(i,lt,d,t)}catch(e2){}const m='shot '+(i+1)+' at '+t.toFixed(2)+'s: '+err.message;if(ERRS.length<12&&!ERRS.includes(m))ERRS.push(m)}
 g.restore();g.globalAlpha=1;g.globalCompositeOperation='source-over';g.setLineDash([]);g.shadowBlur=0;underfill();flushLabels();if(i>0&&p<1&&i%4==1){g.save();g.globalAlpha=(1-p)*.5;speedLines(t*3,.5,i%2);g.restore()}   // pohybový prechod len na ~25 % strihov
 return i}
// 22.12.2026: namiesto bielych svetelných fľakov cez každý záber (bokeh, zrušené) sa doplnia miesta, ktoré kresba nechala prázdne:
// farba najbližšieho okraja kresby sa pretiahne ďalej, takže nikde neostane čierny pás.
let UFC=null;function underfill(){try{const w=27,h=WIDE?15:48;if(!UFC){const c=document.createElement('canvas');c.width=w;c.height=h;UFC=c.getContext('2d',{willReadFrequently:true})}
 UFC.clearRect(0,0,w,h);UFC.drawImage(cv,0,0,w,h);const im=UFC.getImageData(0,0,w,h),q=im.data,ok=[];let miss=0;for(let i=0;i<w*h;i++){ok[i]=q[i*4+3]>=250;if(!ok[i])miss++}
 if(miss&&miss<w*h){let left=miss;for(let n=0;n<w+h&&left;n++){const nx=ok.slice();for(let y=0;y<h;y++)for(let x=0;x<w;x++){const i=y*w+x;if(ok[i])continue;let r=0,G=0,b=0,c=0;[[x,y-1],[x,y+1],[x-1,y],[x+1,y]].forEach(([X,Y])=>{const j=Y*w+X;if(X>=0&&Y>=0&&X<w&&Y<h&&ok[j]){r+=q[j*4];G+=q[j*4+1];b+=q[j*4+2];c++}});if(c){q[i*4]=r/c;q[i*4+1]=G/c;q[i*4+2]=b/c;q[i*4+3]=255;nx[i]=true;left--}}for(let i=0;i<ok.length;i++)ok[i]=nx[i]}
  UFC.putImageData(im,0,0);g.save();g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='destination-over';g.imageSmoothingEnabled=true;g.drawImage(UFC.canvas,0,0,W,H);g.restore()}}catch(e){}
 g.save();g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='destination-over';g.fillStyle='#000';g.fillRect(0,0,W,H);g.restore()}
// náhradný záber (keď kresba od AI spadne): kľúčové slová vety ako veľký pohyblivý nápis, nikdy prázdny obraz
function fallback(i,lt,d,t){bgGrid(t);const s=SHOTS[i],ws=WORDS.filter(w=>w.s>=s.a-.05&&w.s<s.b).filter(w=>w.w.replace(/\W/g,'').length>3||/\d/.test(w.w)).slice(0,4);glow(W/2,MIDY,500,ACC,.25+.1*Math.sin(t*3));
 ws.forEach((w,k)=>{const p=ph(lt,w.s-s.a,w.s-s.a+.25);if(p>0)txt(w.w.replace(/[.,:;!?]/g,'').toUpperCase(),W/2+(k%2?60:-60)*(1-E(p)),MIDY-(ws.length-1)*(WIDE?70:95)+k*(WIDE?140:190),WIDE?120:170,{c:k%2?ACC:'#fff',st:26,a:p})})}
let SHOTS=[],ACC='#FF6B00',LOGO=null,HOOKTXT='';
// časy strihov vnútri záberu (rovnaký výpočet je v kino.py sub_cuts kvôli zvuku strihu)
function subCuts(a,b,i){if(WIDE)return[];if(typeof SUBC!='undefined'&&SUBC&&i!=null&&SUBC[i])return SUBC[i];const o=[];let s=a;if(a<.05&&b-a>1.8){o.push(1.1);s=1.1}const d=b-s;if(d>3.1){const n=Math.ceil(d/2.5);for(let k=1;k<n;k++)o.push(s+k*d/n)}return o}
// háčik (5.12.2026): 2-4 slová hore v prvých ~1,8 s (AI ich dá ako const HOOK). Kreslí sa ako prvý nápis, ostatné nápisy mu uhnú.
function hook(t){if(!HOOKTXT||WIDE||NOTXT||t>2)return;const p=ph(t,0,.16),a=1-ph(t,1.7,2);if(a<=0)return;const m=g.getTransform();g.setTransform(1,0,0,1,0,0);const al=g.globalAlpha;g.globalAlpha=a;
 stamp(HOOKTXT,W/2,300,118,'#fff',Math.max(.35,p),-.025);g.globalAlpha=al;g.setTransform(m)}
// Pohyb v záberoch (5.12.2026, kontrola bez AI): kresba záberu bez kamery a titulkov v krokoch 0,4 s, koľko obrazu sa zmenilo.
// Vráti {číslo záberu od 1: dôvod} pre zábery i0..i1-1, kde obraz stojí (na začiatku, alebo dlhšie ako ~1,6 s v kuse).
const NUMW={zero:0,one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12,thirteen:13,fourteen:14,fifteen:15,sixteen:16,seventeen:17,eighteen:18,nineteen:19,twenty:20,thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90,hundred:100,thousand:1e3,million:1e6,billion:1e9,half:.5,double:2,twice:2,triple:3,dozen:12,quarter:.25};
// čísla, ktoré hlas vo videu povie (číslice aj anglické slová, „5 million“ = 5 000 000, „twenty-five“ = 25)
function spokenNums(){const S=new Set(),add=v=>{if(isFinite(v)){S.add(String(+(+v).toFixed(4)));if(v>0&&v<1)S.add(String(+(v*100).toFixed(2)))}},ws=WORDS.map(w=>String(w.w).toLowerCase());
 ws.forEach((w,i)=>{const nx=(ws[i+1]||'').replace(/[^a-z]/g,''),ds=w.match(/\d[\d.,]*/g)||[];ds.forEach(x=>{const v=parseFloat(x.replace(/,(?=\d{3})/g,'').replace(/[.,]$/,'').replace(',','.'));add(v);const m=/[\d.]k\b/.test(w)?1e3:/[\d.]m\b/.test(w)?1e6:NUMW[nx]>=100?NUMW[nx]:0;if(m)add(v*m)});
  w.split(/[^a-z]+/).filter(Boolean).forEach((p,j,a)=>{const v=NUMW[p];if(v==null)return;add(v);const q=NUMW[a[j+1]]??NUMW[nx];if(v>=20&&v<100&&q>0&&q<10)add(v+q);if(v<100&&q>=100){add(v*q)}})});return S}
function badNums(list,S){const bad=[];list.forEach(s=>{(String(s).match(/\d[\d.,\s]*\d|\d/g)||[]).forEach(x=>{const c=x.replace(/[\s,](?=\d{3}\b)/g,'').replace(/\s/g,'').replace(',','.'),v=parseFloat(c);if(!isFinite(v)||(Math.abs(v)<10&&Number.isInteger(v)))return;
  if(!S.has(String(+v.toFixed(4)))&&!bad.includes(x.trim()))bad.push(x.trim())})});return bad}
window.kinoMotion=(i0,i1)=>{const SP=spokenNums(),out={},w=54,h=WIDE?30:96,c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d',{willReadFrequently:true}),y1=Math.round(h*(WIDE?.78:.7));
 const snap=(s,lt,d)=>{g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.fillStyle='#000';g.fillRect(0,0,W,H);g.save();DEFER=[];try{s.draw(lt,d,s.a+lt)}catch(e){}g.restore();g.globalAlpha=1;g.globalCompositeOperation='source-over';try{flushLabels()}catch(e){DEFER=null}
  x.drawImage(cv,0,0,w,h);return x.getImageData(0,0,w,y1).data};
 const diff=(a,b)=>{let n=0;for(let k=0;k<a.length;k+=4)if(Math.abs(a[k]-b[k])+Math.abs(a[k+1]-b[k+1])+Math.abs(a[k+2]-b[k+2])>60)n++;return n/(a.length/4)};
 for(let i=i0;i<Math.min(i1,SHOTS.length);i++){const s=SHOTS[i],d=Math.max(.2,Math.min(s.b,TOTAL)-s.a);if(s.fb||d<.9)continue;let prev=snap(s,.03,d),run=0,worst=0,from=0,first=null,T=.03;
  for(let lt=.43;lt<d-.02;lt+=.4){const cur=snap(s,lt,d),f=diff(prev,cur);if(first===null)first=f;if(f<.02){if(!run)from=T;run+=lt-T;if(run>worst)worst=run}else run=0;prev=cur;T=lt}
  const why=[];if(i==0&&first!==null&&first<.05)why.push('the FIRST shot of the video must grab the eye: almost nothing moves in the first 0.4 s (let the hero already be in fast motion at 0.0 s: flying in, falling, spinning, growing)');
  if(worst>=1.55)why.push('the picture stands still for '+worst.toFixed(1)+' s (from about '+from.toFixed(1)+' s): add a new event every second (things enter, break, fill, count, change colour) and keep the hero itself moving');
  NUMLOG=[];snap(s,Math.max(.03,d-.06),d);const bn=badNums(NUMLOG,SP).slice(0,3);NUMLOG=null;   // len čísla na konci záberu: počítadlá už dobehli
  if(bn.length)why.push('it shows the number '+bn.map(x=>'"'+x+'"').join(', ')+' that the voice never says: show only numbers the voice says in this video, with exactly the same value');
  if(window.MOTDBG)window.MOTDBG.push([i+1,first,worst]);if(why.length)out[i-i0+1]=why.join('; ')}
 frame(0);return out};
function frame(t){if(g.reset)g.reset();g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';if(!SHOTS.length){g.fillStyle='#000';g.fillRect(0,0,W,H);return}g.clearRect(0,0,W,H);
 runShots(t,SHOTS);vignette(.3);tone();if(!WIDE)capStrip();if(!window.NOCAP&&!WIDE)captions(t,WORDS,ACC);grain(t);if(LOGO)try{g.globalAlpha=.95;g.drawImage(LOGO,36,WIDE?30:60,LOGO.width*((WIDE?70:96)/LOGO.height),WIDE?70:96);g.globalAlpha=1}catch(e){}}
// recept 9.12.2026: obraz nesmie byť presvetlený (cieľ jas 85-130, 58 % videí malo nad 140). Zmeria zmenšenú snímku a stlmí celý obraz
// rovnako (farby ostanú), len keď je priemerný jas nad hranicou. Bez AI, čistá funkcia snímky.
let TONEC=null;function tone(){if(window.NOTONE)return;try{if(!TONEC){const c=document.createElement('canvas');c.width=24;c.height=42;TONEC=c.getContext('2d',{willReadFrequently:true})}
 TONEC.drawImage(cv,0,0,24,42);const q=TONEC.getImageData(0,0,24,42).data;let y=0,y2=0;for(let k=0;k<q.length;k+=4){y+=.299*q[k]+.587*q[k+1]+.114*q[k+2];y2+=(.299*q[k]*q[k]+.587*q[k+1]*q[k+1]+.114*q[k+2]*q[k+2])/255}y/=q.length/4;y2/=q.length/4;
 // 22.12.2026: stlmí sa násobením obrazu samým sebou (biela ostane biela, farby zosýtejú), nie šedou vrstvou, ktorá robila závoj
 const LIM=window.TONELIM||128;if(y<=LIM||y-y2<1)return;const v=cl((y-LIM)/(y-y2),0,.7);g.save();g.setTransform(1,0,0,1,0,0);g.globalAlpha=v;g.globalCompositeOperation='multiply';g.drawImage(cv,0,0);g.restore()}catch(e){}}
// ---- skutočné obrázky a presné modely strojov (recept 9.12.2026, kino_lib.py) ----
let PICIMG={},MODELWIN=null;const MODELS={};
async function kinoAssets(){const src=typeof PICSRC!='undefined'?PICSRC:{};const ps=Object.keys(src).map(k=>new Promise(r=>{const im=new Image();im.onload=()=>{PICIMG[k]=im;r()};im.onerror=()=>r();im.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(src[k])}));
 if(typeof MODELDOC=='string'){try{const f=document.createElement('iframe');f.style.cssText='position:absolute;left:-4000px;top:0;width:1100px;height:800px;border:0';document.body.append(f);const d=f.contentDocument;d.open();d.write(MODELDOC);d.close();
  for(let k=0;k<200&&!(f.contentWindow&&f.contentWindow.READY);k++)await new Promise(r=>setTimeout(r,25));if(f.contentWindow&&f.contentWindow.MODEL)MODELWIN=f.contentWindow}catch(e){}}
 await Promise.all(ps)}
// pic(meno,x,y,šírka,{rot,flip,a}): farebná kresba skutočnej veci, x,y = stred spodku
function pic(name,x,y,size,o={}){const im=PICIMG[name];if(!im||!(size>0))return;const h=size*((im.naturalHeight||im.height||1)/(im.naturalWidth||im.width||1));g.save();g.translate(x,y);if(o.rot)g.rotate(o.rot);if(o.flip)g.scale(-1,1);if(o.a!=null)g.globalAlpha*=cl(o.a);g.drawImage(im,-size/2,-h,size,h);g.restore()}
// model(meno,x,y,šírka,t): presný pohyblivý model stroja (prierez), x,y = stred spodku
function model(name,x,y,w,t){if(!MODELWIN||!(w>0))return;let M=MODELS[name];if(M===undefined){try{M=MODELWIN.MODEL(name)}catch(e){M=null}MODELS[name]=M}if(!M)return;try{M.u(t,()=>1)}catch(e){}const c=M.c;if(!c||!c.width)return;
 const h=w*c.height/c.width;g.save();g.shadowColor='rgba(0,0,0,.35)';g.shadowBlur=30;g.shadowOffsetY=12;g.drawImage(c,x-w/2,y-h,w,h);g.restore()}
window.renderAt=frame;window.ovl=()=>({bad:ERRS.slice(),zones:{}});
// náhľad: záber bez titulkov + veľký krátky text
// Náhľad: vlastná kresba THUMB od AI (jedna veľká vec vpravo), inak záber bez nápisov; text veľký vľavo, posledný riadok na pruhu vo farbe kanála.
window.thumbMode=(i,text)=>{window.NOCAP=1;NOTXT=1;let ok=0;if(THUMBFN){try{g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.clearRect(0,0,W,H);g.save();THUMBFN();g.restore();ok=1}catch(e){try{g.restore()}catch(_){}}}
 if(!ok){const s=SHOTS[Math.min(i||0,SHOTS.length-1)];frame(s?s.a+(s.b-s.a)*.72:1)}NOTXT=0;window.NOCAP=0;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;if(!text)return;
 const ws=String(text).toUpperCase().split(/\s+/).filter(Boolean),ls=[],mx=WIDE?11:12;let c='';ws.forEach(w=>{if((c+' '+w).trim().length>mx&&c){ls.push(c);c=w}else c=(c+' '+w).trim()});if(c)ls.push(c);const L=ls.slice(0,3);
 if(WIDE){g.fillStyle=hgrad(0,W*.62,[[0,'rgba(0,0,0,.82)'],[.55,'rgba(0,0,0,.55)'],[1,'rgba(0,0,0,0)']]);g.fillRect(0,0,W*.62,H);const px=L.length>2?170:200,lh=px*1.12,y0=H/2-(L.length-1)*lh/2,mw=W*.5;
  L.forEach((l,k)=>{const y=y0+k*lh,last=k==L.length-1&&L.length>1;if(last){g.save();g.font=F(px,900);const tw=Math.min(mw,g.measureText(l).width);g.restore();g.save();g.translate(70+tw/2+20,y);g.rotate(-.02);g.fillStyle=ACC;rr(-tw/2-30,-px*.56,tw+60,px*1.1,22);g.fill();g.restore();txt(l,90,y,px,{c:'#0b0b0b',st:0,max:mw,al:'left'})}
   else txt(l,90,y,px,{c:'#fff',st:px*.2,max:mw,al:'left'})})}
 else L.forEach((l,k)=>txt(l,W/2,1480+k*150,150,{c:k%2?ACC:'#fff',st:30,max:W-100}))};
