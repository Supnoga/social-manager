// Would you rather... but there's a catch. Kreslené panely, obrázky z knižnice kina (Fluent Emoji, MIT).
const W=1080,H=1920,FPS=30,HT=930;
const cv=document.createElement('canvas');cv.width=W;cv.height=H;document.body.appendChild(cv);const g=cv.getContext('2d');
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),E=p=>1-Math.pow(1-cl(p),3),S=Math.sin,PI=Math.PI;
const INK='#1d1a2b',YEL='#ffe14a';
const PAL=[['#ff3b4e','#b8142a','#2f7bff','#123e9c'],['#ff7a1a','#c2410c','#16b8a6','#0b6e63'],['#e43fb8','#8e1c75','#3ccf5a','#14762a'],['#ff3b4e','#b8142a','#7b4dff','#3b1ea3']];
const D=window.DATA,QS=D.qs,P=PAL[(D.seed||0)%PAL.length];
const IMG=[];
function circ(x,y,r,f,lw=8){g.beginPath();g.arc(x,y,r,0,PI*2);if(f){g.fillStyle=f;g.fill()}if(lw){g.lineWidth=lw;g.strokeStyle=INK;g.stroke()}}
function wrap(s,px,maxW){g.font=`900 ${px}px "Arial Black",Arial,sans-serif`;const w=s.split(' '),L=[];let cur='';for(const x of w){const t=cur?cur+' '+x:x;if(g.measureText(t).width>maxW&&cur){L.push(cur);cur=x}else cur=t}if(cur)L.push(cur);return L}
function txt(s,x,y,px,o={}){s=String(s);let L=wrap(s,px,o.w||980);while(L.length>(o.max||2)&&px>40){px-=6;L=wrap(s,px,o.w||980)}
 g.save();g.globalAlpha=o.a??1;g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';const lh=px*1.08,y0=y-(L.length-1)*lh/2;
 L.forEach((l,i)=>{g.lineWidth=px*.2;g.strokeStyle=INK;g.strokeText(l,x,y0+i*lh);g.fillStyle=o.c||'#fff';g.fillText(l,x,y0+i*lh)});g.restore()}
function panel(y0,h,c1,c2,t,k){const gr=g.createLinearGradient(0,y0,0,y0+h);gr.addColorStop(0,c1);gr.addColorStop(1,c2);g.fillStyle=gr;g.fillRect(0,y0,W,h);
 g.save();g.beginPath();g.rect(0,y0,W,h);g.clip();g.translate(W/2,y0+h*.48);g.rotate(t*.15*(k?-1:1));g.fillStyle='rgba(255,255,255,.07)';
 for(let i=0;i<12;i++){g.beginPath();g.moveTo(0,0);g.arc(0,0,1400,i*PI/6,i*PI/6+PI/12);g.closePath();g.fill()}g.restore()}
function pic(im,x,y,s,rot,shake){if(!im){txt('?',x,y,300);return}g.save();g.translate(x,y);g.rotate(rot);g.drawImage(im,-s/2,-s/2,s,s);g.restore()}
function stamp(x,y,t){const p=E(t/.25),sc=2.2-1.2*p;g.save();g.translate(x,y);g.rotate(-.12);g.scale(sc,sc);g.globalAlpha=cl(t/.12);
 g.fillStyle=YEL;g.strokeStyle=INK;g.lineWidth=8;g.beginPath();g.roundRect(-150,-52,300,104,22);g.fill();g.stroke();
 g.font='900 70px "Arial Black",Arial';g.textAlign='center';g.textBaseline='middle';g.fillStyle='#e0142a';g.fillText('BUT...',0,4);g.restore()}
function sweat(x,y,t){for(let i=0;i<3;i++){const p=((t*1.6+i/3)%1);g.save();g.globalAlpha=1-p;g.translate(x+(i-1)*90,y+p*120);g.fillStyle='#8fd8ff';g.strokeStyle=INK;g.lineWidth=5;g.beginPath();g.moveTo(0,-26);g.quadraticCurveTo(22,6,0,18);g.quadraticCurveTo(-22,6,0,-26);g.fill();g.stroke();g.restore()}}
let TL=null;
window.prepare=()=>{const L=[{id:'intro',text:"Would you rather... but there's a catch!"}];
 QS.forEach((q,i)=>{L.push({id:'q'+i,text:`Would you rather ${q.a.replace(/^./,c=>c.toLowerCase())}, or ${q.b.replace(/^./,c=>c.toLowerCase())}?`});
  L.push({id:'a'+i,text:`${q.a}? ${q.ca.replace(/^./,c=>c.toUpperCase())}.`});L.push({id:'b'+i,text:`${q.b}? ${q.cb.replace(/^./,c=>c.toUpperCase())}.`})});
 L.push({id:'outro',text:'Would you still pick the same? Red or blue, tell me in the comments!'});return{lines:L}};
window.timeline=(V)=>{const d=k=>V[k]||2,at={},fx=[];let t=.15;const q=[];at.intro=t;t+=d('intro');const intro=[.15,t];t+=.3;
 QS.forEach((_,i)=>{const o={t0:t};fx.push(['whoosh',t-.05,.8]);at['q'+i]=t+.15;t+=.15+d('q'+i);o.cd=t+.1;for(let k=0;k<3;k++){fx.push(['tick',o.cd+k*.7,1.2])}
  t=o.cd+2.1;fx.push(['ding',t,.9,1568]);t+=.25;o.ca=t;fx.push(['boing',t-.08,.8]);at['a'+i]=t+.2;t+=.2+d('a'+i);o.cb=t+.2;fx.push(['boing',o.cb-.08,.8]);at['b'+i]=o.cb+.2;t=o.cb+.2+d('b'+i)+.7;o.t1=t;q.push(o)});
 const outro=[t,t+d('outro')];at.outro=t;fx.push(['ding',t,.7,1320]);const T=outro[1]+.6;TL={q,intro,outro,T};return{T,at,fx,frames:Math.round(T*FPS)}};
function frame(t){g.clearRect(0,0,W,H);const qs=TL.q;let qi=qs.findIndex(o=>t<o.t1);const outro=qi<0;if(outro)qi=qs.length-1;const o=qs[qi],q=QS[qi],lt=t-o.t0;
 const sl=qi===0?E(t/.5):E(lt/.45),cA=t>=o.ca,cB=t>=o.cb,bob=S(t*3)*14;
 g.save();g.translate(-(1-sl)*W,0);panel(0,HT,P[0],P[1],t,0);pic(IMG[qi*2],W/2,410+bob,cA?560:600,cA?S(t*14)*.08:S(t*1.7)*.05,0);if(cA){sweat(W/2,180,t-o.ca);stamp(W/2,150,t-o.ca)}g.restore();
 g.save();g.translate((1-sl)*W,0);panel(HT+60,H-HT-60,P[2],P[3],t,1);pic(IMG[qi*2+1],W/2,1520-bob,cB?560:600,cB?S(t*14)*.08:S(t*1.9)*.05,0);if(cB){sweat(W/2,1300,t-o.cb);stamp(W/2,1780,t-o.cb)}g.restore();
 g.fillStyle=INK;g.fillRect(0,HT,W,60);
 const hid=t<TL.intro[1]+.3||t>=TL.outro[0];if(!hid){
 if(cA)txt(q.ca.toUpperCase(),W/2,790,72,{c:YEL,a:E((t-o.ca)/.25)});else txt(q.a.toUpperCase(),W/2,790,76,{a:sl});
 if(cB)txt(q.cb.toUpperCase(),W/2,1150,72,{c:YEL,a:E((t-o.cb)/.25)});else txt(q.b.toUpperCase(),W/2,1150,76,{a:sl});}
 const cd=t-o.cd;let badge='OR',bc='#fff';const on=cd>=0&&cd<2.1;if(on){badge=''+(3-Math.floor(cd/.7));bc=YEL}
 const pu=on?1+.15*(1-((cd%.7)/.7)):1;g.save();g.translate(W/2,HT+30);g.scale(pu,pu);circ(0,0,92,'#111',8);
 if(on){g.beginPath();g.arc(0,0,80,-PI/2,-PI/2+PI*2*(1-cd/2.1));g.lineWidth=12;g.strokeStyle=YEL;g.stroke()}g.restore();txt(badge,W/2,HT+34,badge==='OR'?70:96,{c:bc});
 if(t<TL.intro[1]+.3){const a=cl((TL.intro[1]+.3-t)/.3);g.fillStyle=`rgba(0,0,0,${.55*a})`;g.fillRect(0,HT-260,W,580);txt('WOULD YOU RATHER',W/2,HT-130,104,{a});txt("...but there's a catch",W/2,HT+200,72,{a,c:YEL})}
 if(t>=TL.outro[0]){const p=cl((t-TL.outro[0])/.35);g.fillStyle=`rgba(0,0,0,${.6*p})`;g.fillRect(0,HT-250,W,560);txt('STILL THE SAME PICK?',W/2,HT-110,80,{a:p});txt('RED or BLUE? Comment!',W/2,HT+170,68,{a:p,c:YEL})}
 txt((qi+1)+'/'+qs.length,W-90,70,46,{a:sl});
}
window.renderFrame=i=>{frame(i/FPS);return cv.toDataURL('image/jpeg',.9)};
Promise.all(QS.flatMap(q=>[q.sa,q.sb]).map((s,i)=>new Promise(r=>{if(!s){IMG[i]=null;return r()}const im=new Image();im.onload=()=>{IMG[i]=im;r()};im.onerror=()=>{IMG[i]=null;r()};im.src='data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(s)))}))).then(()=>{window.READY=true});
