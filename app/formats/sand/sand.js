import * as THREE from './three.module.js';
const W=1080,H=1920,FPS=30;
const D0=window.DATA||{};const N=D0.slices||8,X0=-2.2,X1=2.2,HT=1.8,D=2.3,SL=(X1-X0)/N; // bochník piesku
const PER=2.35,T0=1.0,TOTAL_T=T0+N*PER+1.6;window.TOTAL=Math.round(TOTAL_T*FPS);
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setSize(W,H);r.setPixelRatio(1);r.domElement.id='gl';document.getElementById('c')?.remove();r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFSoftShadowMap;
r.outputColorSpace=THREE.SRGBColorSpace;r.toneMapping=THREE.NoToneMapping;document.body.appendChild(r.domElement);
const sc=new THREE.Scene();sc.background=new THREE.Color((D0.world||['#2a1f3d'])[0]);
const cam=new THREE.PerspectiveCamera(36,W/H,.1,100);
sc.add(new THREE.HemisphereLight('#fff6fb','#c9a9bb',1.1));
const L=new THREE.DirectionalLight('#ffffff',1.9);L.position.set(7,8,3);L.castShadow=true;L.shadow.mapSize.set(2048,2048);Object.assign(L.shadow.camera,{left:-7,right:7,top:7,bottom:-7});L.shadow.radius=6;L.shadow.bias=-.0005;sc.add(L);
// stôl
const tbl=new THREE.Mesh(new THREE.PlaneGeometry(40,40),new THREE.MeshStandardMaterial({color:(D0.world||[0,'#3a2d52'])[1],roughness:.85}));tbl.rotation.x=-Math.PI/2;tbl.receiveShadow=true;sc.add(tbl);
// zrnitosť
let s0=(D0.seed|0)%2147483646+1;const rnd=()=>{s0=(s0*16807)%2147483647;return s0/2147483647};
const LAYERS=D0.layers||['#ff5c9a','#ffc233','#33d1a0','#3aa8ff','#9b6bff','#ff7a3d'];
function grain(ctx,w,h,amt){const im=ctx.getImageData(0,0,w,h),d=im.data;for(let i=0;i<d.length;i+=4){const n=(rnd()-.5)*amt;d[i]+=n;d[i+1]+=n;d[i+2]+=n}ctx.putImageData(im,0,0)}
const HEART=D0.hcol||'#e8153c',HEART2=D0.hcol2||'#ff4d6d',SHAPE=D0.shape||'heart';
function shapePath(ctx,cx,cy,s){if(SHAPE==='heart')return heartPath(ctx,cx,cy,s);ctx.beginPath();if(SHAPE==='circle'){ctx.arc(cx,cy,s*.8,0,7)}else if(SHAPE==='diamond'){ctx.moveTo(cx,cy-s);ctx.lineTo(cx+s*.75,cy);ctx.lineTo(cx,cy+s);ctx.lineTo(cx-s*.75,cy)}else if(SHAPE==='star'){for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,r=i%2?s*.42:s;ctx.lineTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r)}}else{ctx.font=`900 ${s*2}px Arial Black, sans-serif`;ctx.textAlign='center';ctx.textBaseline='middle';ctx.rect(0,0,0,0);ctx._letter=[SHAPE,cx,cy]}ctx.closePath()}
function fillShape(ctx,cx,cy,s,col){shapePath(ctx,cx,cy,s);if(ctx._letter){ctx.fillStyle=col;ctx.fillText(ctx._letter[0],cx,cy+s*.08);ctx._letter=null}else{ctx.fillStyle=col;ctx.fill()}}
function heartPath(ctx,cx,cy,s){ctx.beginPath();ctx.moveTo(cx,cy+s*.9);ctx.bezierCurveTo(cx-s*1.5,cy-s*.1,cx-s*.9,cy-s*1.15,cx,cy-s*.45);ctx.bezierCurveTo(cx+s*.9,cy-s*1.15,cx+s*1.5,cy-s*.1,cx,cy+s*.9);ctx.closePath()}
function faceTex(x,isCut){ // textúra plochy (šírka D, výška HT) v pozícii x
 const w=512,h=Math.round(512*HT/D),c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');
 const n=LAYERS.length,PT=isCut||D0.pat==='check'?D0.pat:0;if(PT==='rings'){for(let i=0;i<n*2;i++){g.fillStyle=LAYERS[(n*2-1-i)%n];g.beginPath();g.ellipse(w/2,h/2,w*.78*(1-i/(n*2)),h*.86*(1-i/(n*2)),0,0,7);if(!i)g.rect(0,0,w,h);g.fill()}}else if(PT==='swirl'){const m=n*2;for(let i=0;i<m;i++){g.fillStyle=LAYERS[i%n];g.beginPath();g.moveTo(w/2,h/2);for(let q=0;q<=40;q++){const R=q/40*w,a=i/m*6.2832+q*.06;g.lineTo(w/2+R*Math.cos(a),h/2+R*Math.sin(a))}for(let q=40;q>=0;q--){const R=q/40*w,a=(i+1.03)/m*6.2832+q*.06;g.lineTo(w/2+R*Math.cos(a),h/2+R*Math.sin(a))}g.fill()}}else if(PT==='stripes'){for(let i=0;i<n*2;i++){g.fillStyle=LAYERS[i%n];g.save();g.translate(w/2,h/2);g.rotate(.6);g.fillRect(-w+i*w/n,-w,w/n+1,2*w);g.restore()}}else if(PT==='check'){for(let y=0;y<5;y++)for(let x=0;x<6;x++){g.fillStyle=LAYERS[(x+y*2)%n];g.fillRect(x*w/6,y*h/5,w/6+1,h/5+1)}}else{g.fillStyle=LAYERS[0];g.fillRect(0,0,w,h);for(let i=1;i<n;i++){g.fillStyle=LAYERS[i];const y0=h-(i+1)*h/n;g.beginPath();g.moveTo(-5,-5);g.lineTo(-5,y0+h/n);for(let k=0;k<=32;k++)g.lineTo(k*w/32,y0+h/n+Math.sin(k*.7+i*2)*5);g.lineTo(w+5,-5);g.fill()}}
 if(isCut){const u=(x-0)/2.0;const s=1-u*u;if(s>0){const sz=Math.sqrt(s)*h*.34;fillShape(g,w/2,h*.5,sz,HEART);fillShape(g,w/2,h*.5,sz*.82,HEART2)}}
 grain(g,w,h,isCut?46:40);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t}
const bumpC=document.createElement('canvas');bumpC.width=bumpC.height=512;{const g=bumpC.getContext('2d');g.fillStyle='#808080';g.fillRect(0,0,512,512);grain(g,512,512,160)}
const bump=new THREE.CanvasTexture(bumpC);bump.wrapS=bump.wrapT=THREE.RepeatWrapping;bump.repeat.set(3,3);
const topC=document.createElement('canvas');topC.width=topC.height=256;{const g=topC.getContext('2d');g.fillStyle=LAYERS.at(-1);g.fillRect(0,0,256,256);grain(g,256,256,40)}
const topT=new THREE.CanvasTexture(topC);topT.colorSpace=THREE.SRGBColorSpace;
const M=(map)=>new THREE.MeshStandardMaterial({map,bumpMap:bump,bumpScale:.9,roughness:1});
const sideT=faceTex(0,false);
const slices=[];const LOAF=D0.loaf||'block';
function section(){const q=new THREE.Shape(),w=D/2;if(LOAF==='log'){q.absellipse(0,HT/2,w*.86,HT/2,0,Math.PI*2)}else if(LOAF==='dome'){q.moveTo(w,0);q.lineTo(w,HT*.25);q.absellipse(0,HT*.25,w,HT*.8,0,Math.PI);q.lineTo(-w,0)}else if(LOAF==='heart'){const a=HT*1.08;q.moveTo(0,0);q.bezierCurveTo(-w*1.7,a*.5,-w*1.05,a*1.22,0,a*.78);q.bezierCurveTo(w*1.05,a*1.22,w*1.7,a*.5,0,0)}else if(LOAF==='house'){q.moveTo(-w*.85,0);q.lineTo(w*.85,0);q.lineTo(w*.85,HT*.55);q.lineTo(0,HT*1.15);q.lineTo(-w*.85,HT*.55)}else if(LOAF==='star'){for(let i=0;i<10;i++){const a=-Math.PI/2+Math.PI/5+i*Math.PI/5,R=i%2?.62:1.12;q[i?'lineTo':'moveTo'](Math.cos(a)*R*w*.98,HT*.5+Math.sin(a)*R*HT*.6)}}else{for(let i=0;i<6;i++){const a=i*Math.PI/3;q[i?'lineTo':'moveTo'](Math.cos(a)*w,HT/2+Math.sin(a)*HT*.577)}}q.closePath();return q}
function loafGeo(){const g=new THREE.ExtrudeGeometry(section(),{depth:SL,bevelEnabled:false,curveSegments:28});g.rotateY(Math.PI/2);const pos=g.attributes.position,uv=g.attributes.uv,cap=g.groups[0].count,all=pos.count;for(let k=0;k<all;k++){if(k<cap)uv.setXY(k,.5+pos.getZ(k)/D*(k<cap/2?1:-1),pos.getY(k)/(HT*1.1));else uv.setXY(k,pos.getX(k)/SL,Math.min(1,Math.max(0,pos.getY(k)/(HT*1.1))))}g.clearGroups();g.addGroup(0,cap/2,1);g.addGroup(cap/2,cap/2,0);g.addGroup(cap,all-cap,4);let my=9;for(let k=0;k<all;k++)my=Math.min(my,pos.getY(k));g.translate(0,-my,0);return g}
for(let i=0;i<N;i++){const a=X0+i*SL,b=a+SL;const geo=LOAF==='block'?new THREE.BoxGeometry(SL,HT,D):loafGeo();if(LOAF==='block')geo.translate(SL/2,HT/2,0); // pivot na ľavej spodnej hrane
 // pravý koniec bochníka (+x) je pivot pre pád: posunieme geometriu tak, aby pivot bol na pravej spodnej hrane
 geo.translate(-SL,0,0);
 const mats=[M(i==N-1?sideT:faceTex(b,true)),M(i==0?sideT:faceTex(a,true)),M(topT),M(topT),M(D0.pat==='rings'?topT:sideT),M(sideT)];
 const m=new THREE.Mesh(geo,mats);m.position.set(b,0,0);m.castShadow=m.receiveShadow=true;sc.add(m);slices.push(m)}
// nôž
const knife=new THREE.Group();{const blade=new THREE.Mesh(new THREE.BoxGeometry(.03,1.5,3.0),new THREE.MeshStandardMaterial({color:'#8d99a6',metalness:.9,roughness:.3}));blade.position.y=.75;blade.castShadow=true;knife.add(blade);
 const handle=new THREE.Mesh(new THREE.BoxGeometry(.12,.32,1.6),new THREE.MeshStandardMaterial({color:'#2b2b3a',roughness:.5}));handle.position.set(0,1.2,2.2);knife.add(handle)}
knife.rotation.x=0;sc.add(knife);
sc.environment=null;{const pm=new THREE.PMREMGenerator(r);const es=new THREE.Scene();es.background=new THREE.Color('#ffffff');const env=new THREE.Mesh(new THREE.SphereGeometry(10),new THREE.MeshBasicMaterial({color:'#ffe9f2',side:THREE.BackSide}));es.add(env);const b2=new THREE.Mesh(new THREE.BoxGeometry(2,8,1),new THREE.MeshBasicMaterial({color:'#ffffff'}));b2.position.set(5,2,0);es.add(b2);sc.environment=pm.fromScene(es).texture}
// omrvinky
const CR=900;const crumbs=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(.035,0),new THREE.MeshStandardMaterial({roughness:1,color:'#ffffff'}),CR);crumbs.castShadow=true;sc.add(crumbs);
const cd=[];for(let k=0;k<CR;k++){const i=Math.floor(k/(CR/N));const cut=X0+(N-1-i)*SL+SL;cd.push({i,x:cut+(rnd()-.5)*.08,z:(rnd()-.5)*D*.95,t:T0+i*PER+.15+rnd()*.7,vx:(rnd()-.2)*.9,vz:(rnd()-.5)*.4,vy:rnd()*.5,col:new THREE.Color(LAYERS[Math.floor(rnd()*LAYERS.length)]),s:.6+rnd()*1.2})}
cd.forEach((c,k)=>crumbs.setColorAt(k,c.col));
const dm=new THREE.Object3D();
const ease=p=>p<0?0:p>1?1:p*p*(3-2*p),ei=p=>p<0?0:p>1?1:p*p*p;
window.EVENTS=[];const OV=document.createElement('canvas');OV.width=W;OV.height=H;
for(let j=0;j<N;j++){const t=T0+j*PER;EVENTS.push({k:'cut',t:t+.05,d:1.0},{k:'tock',t:t+1.05},{k:'fall',t:t+1.75})}
window.renderFrame=(f)=>{const t=f/FPS;
 // nôž: rez j-tého zprava
 const j=Math.min(N-1,Math.max(0,Math.floor((t-T0)/PER))),lt=t-T0-j*PER;const cutX=X0+(N-1-j)*SL;
 let ky=3.2;if(t>=T0&&j<N){if(lt<1.05)ky=2.6-2.6*ease(lt/1.05)*1.0+0.0;else if(lt<1.55)ky=0+3.2*ease((lt-1.05)/.5);}
 if(t<T0)ky=3.2-.6*ease(t/T0);if(t>T0+N*PER-.2)ky=3.2;
 knife.position.set(cutX,Math.max(0,ky)-0.0,0);knife.visible=t<T0+(N-1)*PER+1.6;
 // posledný kus (j=N-1) neodrezávame — rez j oddelí slice index N-1-j... reže na ľavej hrane slice N-1-j
 for(let i=0;i<N;i++){const m=slices[i];const jj=N-1-i;const ft=t-(T0+jj*PER+1.55);
   if(i===0){m.rotation.z=0;continue}
   if(ft>0){const p=ft/.55;const rot=-Math.PI/2*Math.min(1,ei(p));m.rotation.z=rot;// pád doprava okolo pravej spodnej hrany
     const bounce=p>1?Math.sin(Math.min(1,(p-1)/.4)*Math.PI)*.05:0;m.position.y=bounce;
     const sl=ease((ft-.9)/.7);m.position.x=X0+(i+1)*SL+sl*(HT+.4)*0+ sl*0 + (p>=1?0:0);
     m.position.z=-ease((ft-.9)/.6)*0;m.visible=ft<PER*1.0+1.6||i===1;
     // posun odrezaného kúsku dozadu, aby nezavadzal
     m.position.z=-ease((ft-1.0)/.8)*3.4*(i>1?1:0);m.position.x+=ease((ft-1.0)/.8)*(i>1?0:0)}
   else{m.rotation.z=0;m.position.y=0;m.position.z=0;
     // stlačenie počas rezu
     if(jj===j&&lt>0&&lt<1.1){m.scale.y=1-.015*Math.sin(lt/1.1*Math.PI)}else m.scale.y=1}}
 // omrvinky
 cd.forEach((c,k)=>{const dt=t-c.t;if(dt<0){dm.position.set(0,-5,0);dm.scale.setScalar(.001)}else{const tt=Math.min(dt,0.9);let y=HT+.02+c.vy*tt-4.9*tt*tt;let x=c.x+c.vx*Math.min(dt,.9)*.6,z=c.z+c.vz*Math.min(dt,.9)*.6;
   if(y<0.03)y=0.03; // na stole
   // omrvinka patrí k odrezanému kúsku: keď kúsok odchádza dozadu, ide s ním
   const ft=t-(T0+c.i*PER+1.55);if(ft>1.0&&c.i<N-2){z-=ease((ft-1.0)/.8)*3.4}
   dm.position.set(x,y,z);dm.scale.setScalar(c.s);dm.rotation.set(k,k*2,0)}dm.updateMatrix();crumbs.setMatrixAt(k,dm.matrix)});crumbs.instanceMatrix.needsUpdate=true;
 // kamera: pomaly sa približuje, sleduje rez
 const p=t/TOTAL_T;const tx=THREE.MathUtils.lerp(0.8,-1.2,ease(p));if(D0.cam===1){cam.position.set(9.2-1.6*ease(p),4.1,8.2-1.6*ease(p));cam.lookAt(tx*.7,1.1,0)}else if(D0.cam===2){cam.position.set(tx*.5+1.6,9.6-1.8*ease(p),7.6-1.2*ease(p));cam.lookAt(tx*.6,.6,-.3)}else if(D0.cam===3){const a=.25+.55*Math.sin(p*3.1);cam.position.set(tx*.4+11*Math.sin(a),5.2,11*Math.cos(a));cam.lookAt(tx*.5,1.4,0)}else{cam.position.set(tx*.5+3.2,6.6-1.4*ease(p),11.5-2.5*ease(p));cam.lookAt(tx*.6,1.9-.5*ease(p),0)}
 r.render(sc,cam);const o=OV.getContext('2d');o.drawImage(r.domElement,0,0);if(t<2.6&&D0.hook){const a=Math.min(1,(2.6-t)/.4);o.save();o.globalAlpha=a;o.font='900 92px "Arial Black", sans-serif';o.textAlign='center';o.lineJoin='round';o.lineWidth=16;o.strokeStyle='#000';o.strokeText(D0.hook,W/2,330);o.fillStyle='#fff';o.fillText(D0.hook,W/2,330);o.restore()}return OV.toDataURL('image/jpeg',.9)};window.T=TOTAL_T;
window.READY=true;
