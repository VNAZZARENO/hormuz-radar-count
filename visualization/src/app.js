const D=JSON.parse(document.getElementById('data').textContent),CLIP=new URLSearchParams(location.search).has('clip'),CALM=matchMedia('(prefers-reduced-motion: reduce)').matches;
const INK='#f4f5f7',DIM='#98a0b3',KEY='#f2e94e',RAD='#4ea1ff',AIS='#e9742b',LINE='#2b3145',PANEL='#0c0f18';
const $=s=>document.querySelector(s),clamp=(v,a=0,b=1)=>v<a?a:v>b?b:v,ease=t=>1-(1-clamp(t))**3,smooth=(a,b,t)=>{t=clamp((t-a)/(b-a));return t*t*(3-2*t)};
const F=(w,p)=>`${w} ${p}px Inter,sans-serif`,MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const dateOf=s=>{const[y,m,d]=s.slice(0,10).split('-');return`${+d} ${MON[m-1]} ${y}`};
// sea to hull: dark blue-grey to white, lightness rises all the way
const STOPS=[[0,5,7,12],[.25,13,20,33],[.45,33,46,66],[.65,84,101,124],[.85,190,203,216],[1,255,255,255]],LUT=new Uint8Array(768);
for(let i=0;i<256;i++){const u=i/255;let j=1;while(STOPS[j][0]<u)j++;const a=STOPS[j-1],b=STOPS[j],f=(u-a[0])/(b[0]-a[0]);for(let c=1;c<4;c++)LUT[i*3+c-1]=a[c]+(b[c]-a[c])*f}
const cache=new Map();
async function picture(i){if(cache.has(i))return cache.get(i);const p=(async()=>{const im=new Image();im.src='data:image/webp;base64,'+D.views[i].s;await im.decode();
 const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(im,0,0);const d=g.getImageData(0,0,c.width,c.height),p=d.data;
 for(let k=0;k<p.length;k+=4){const v=p[k]*3;p[k]=LUT[v];p[k+1]=LUT[v+1];p[k+2]=LUT[v+2]}g.putImageData(d,0,0);return c})();cache.set(i,p);if(cache.size>14&&!CLIP)cache.delete(cache.keys().next().value);return p}
function text(c,s,x,y,f,col=INK,al='left',halo=0){c.font=f;c.textAlign=al;if(halo){c.lineJoin='round';c.strokeStyle='rgba(7,9,15,.82)';c.lineWidth=halo;c.strokeText(s,x,y)}c.fillStyle=col;c.fillText(s,x,y);return c.measureText(s).width}
function setup(cv,h){const r=Math.min(2,devicePixelRatio||1),w=cv.clientWidth;h=h||w;if(cv.width!==Math.round(w*r)||cv.height!==Math.round(h*r)){cv.width=w*r;cv.height=h*r}cv.style.height=h+'px';const c=cv.getContext('2d');c.setTransform(r,0,0,r,0,0);c.clearRect(0,0,w,h);return[c,w,h]}
// one radar view, u = px of a 1080 panel. k = share of the ships lit so far
const SIZE=D.side;
function view(c,im,v,x,y,s,u,k,alpha=1){c.save();c.globalAlpha=alpha;c.beginPath();c.rect(x,y,s,s);c.clip();c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';c.drawImage(im,x,y,s,s);
 const mv=v.ships.filter(q=>!q[3]),n=mv.length,t=k*(n+1.2);
 c.strokeStyle='rgba(152,160,179,.75)';c.lineWidth=1.4*u;for(const q of v.ships)if(q[3]){c.beginPath();c.arc(x+q[0]*s,y+q[1]*s,7*u,0,7);c.stroke()}
 mv.forEach((q,i)=>{const a=t-i;if(a<=0)return;const e=ease(a/1.2),r=(13+22*(1-e))*u;c.beginPath();c.arc(x+q[0]*s,y+q[1]*s,r,0,7);c.lineWidth=6*u;c.strokeStyle='rgba(7,9,15,.55)';c.stroke();c.lineWidth=3.2*u;c.strokeStyle=RAD;c.stroke()});
 c.restore();return Math.min(n,Math.floor(Math.max(0,t)))}
function place(c,x,y,s,u,big){for(const[n,a,b,al]of D.places)text(c,n,x+a*s,y+b*s,F(500,(big?21:15)*u),'rgba(244,245,247,.82)',al||'left',4*u)}
function shade(c,x,y,w,h){c.fillStyle='rgba(7,9,15,.78)';c.fillRect(x,y,w,h)}
// flow curves. r = plot box, m0..m1 months shown (fractional), top = axis maximum, upto = months drawn
function curves(c,r,m0,m1,top,upto,u,o={}){const[x,y,w,h]=r,M=D.months,X=i=>x+(i+.5-m0)/(m1-m0)*w,Y=v=>y+h-v/top*h;
 c.lineWidth=1*u;c.strokeStyle=LINE;c.fillStyle=DIM;const st=top>70?25:top>30?10:5;
 for(let v=0;v<=top+.01;v+=st){c.beginPath();c.moveTo(x,Y(v));c.lineTo(x+w,Y(v));c.stroke();text(c,String(v),x-10*u,Y(v)+5*u,F(400,o.fs*u),DIM,'right')}
 const wide=(m1-m0)<16;for(let i=Math.ceil(m0);i<m1;i++){const[yr,mo]=M[i].m.split('-');if(wide?true:mo==='01'){const px=wide?X(i):X(i-.5);if(!wide){c.beginPath();c.moveTo(px,y);c.lineTo(px,y+h);c.stroke()}
   text(c,wide?MON[mo-1]:yr,wide?px:px+w/(m1-m0)*6,y+h+(o.fs+12)*u,F(400,o.fs*u),DIM,'center')}}
 c.save();c.beginPath();c.rect(x-2*u,y-20*u,w+4*u,h+24*u);c.clip();
 const iw=M.findIndex(q=>q.m==='2026-03');if(iw>=m0-.5){c.setLineDash([6*u,6*u]);c.strokeStyle='#5a627a';c.beginPath();c.moveTo(X(iw-.5),y-14*u);c.lineTo(X(iw-.5),y+h);c.stroke();c.setLineDash([])}
 const n=Math.min(M.length,upto),full=Math.floor(n),fr=n-full;
 const pt=(k,i)=>[X(i),Y(M[i][k])],path=k=>{c.beginPath();let on=false;for(let i=0;i<full;i++){if(M[i][k]==null){on=false;continue}c[on?'lineTo':'moveTo'](...pt(k,i));on=true}if(on&&fr>0&&full<M.length&&M[full][k]!=null){const a=pt(k,full-1),b=pt(k,full);c.lineTo(a[0]+(b[0]-a[0])*fr,a[1]+(b[1]-a[1])*fr)}};
 c.fillStyle='rgba(78,161,255,.2)';c.beginPath();const L=[];for(let i=0;i<full;i++)if(M[i].lo!=null)L.push(i);L.forEach((i,j)=>c[j?'lineTo':'moveTo'](X(i),Y(M[i].hi)));L.reverse().forEach(i=>c.lineTo(X(i),Y(Math.max(0,M[i].lo))));c.fill();
 c.lineJoin=c.lineCap='round';for(const[k,col]of[['ais',AIS],['radar',RAD]]){path(k);c.strokeStyle=PANEL;c.lineWidth=(o.lw+3)*u;c.stroke();path(k);c.strokeStyle=col;c.lineWidth=o.lw*u;c.stroke()}
 c.restore();return{X,Y}}
function legend(c,x,y,u,fs){for(const[n,col]of[['Radar',RAD],['AIS signals',AIS]]){c.fillStyle=col;c.fillRect(x,y-fs*.38*u,22*u,4*u);x+=30*u;x+=text(c,n,x,y,F(500,fs*u))+26*u}}
function title(c,W,u,parts,y){c.font=F(600,46*u);let w=0;for(const[s]of parts)w+=c.measureText(s).width;let x=(W-w)/2;for(const[s,k]of parts)x+=text(c,s,x,y,F(600,46*u),k?KEY:INK)}
let A=0,B=0,imA,imB;
// the square panel, t from 0 to 1
function scene(c,W,t){const u=W/1080,foot=118*u;c.fillStyle='#07090f';c.fillRect(0,0,W,W);const s=W-foot,ox=foot/2;
 const cut=[.29,.565,.975],x=.025;
 const shot=(im,v,k,al)=>{c.save();c.globalAlpha=al;c.beginPath();c.rect(0,0,W,s);c.clip();const z=W,cy=(z-s)*.5/z,q0={...v,ships:v.ships.filter(b=>b[1]>cy+.01&&b[1]<1-cy-.01)};const n=view(c,im,q0,0,-(z-s)*.5,z,u,k,al);c.globalAlpha=al;place(c,0,-(z-s)*.5,z,u,1);
  shade(c,24*u,24*u,452*u,204*u);text(c,String(n),46*u,118*u,F(600,96*u));text(c,'large ships under way',46*u,160*u,F(500,27*u));text(c,`${dateOf(v.t)}, one radar image`,46*u,197*u,F(400,24*u),DIM);
  const q=smooth(.8,1,k);if(q>0){c.globalAlpha=al*q;shade(c,W-404*u,24*u,380*u,128*u);const a=text(c,String(v.ais),W-382*u,96*u,F(600,62*u));text(c,'ships crossed that day,',W-382*u+a+14*u,70*u,F(500,20*u));text(c,'by their own signals',W-382*u+a+14*u,96*u,F(500,20*u));text(c,'AIS count, IMF PortWatch',W-382*u,133*u,F(400,20*u),DIM)}
  c.restore()};
 const a0=t<.5?1:0,inB=smooth(cut[0]-x,cut[0],t),inC=smooth(cut[1]-x,cut[1],t),back=smooth(cut[2],1,t);
 if(t<cut[0])shot(imA,D.views[A],clamp((t-.01)/.19),1);
 if(t>cut[0]-x&&t<cut[1])shot(imB,D.views[B],clamp((t-cut[0]-.01)/.15),inB);
 if(t>cut[1]-x){c.save();c.globalAlpha=inC;c.fillStyle=PANEL;c.fillRect(0,0,W,s);const q=t-cut[1],dr=smooth(0,.12,q)*D.months.length,zo=smooth(.135,.19,q),i0=D.months.findIndex(m=>m.m==='2026-03'),n=D.months.length;
  const m0=zo*(i0-1),top=150+(D.ztop-150)*zo;curves(c,[84*u,270*u,W-130*u,s-346*u],m0,n,top,dr,u,{fs:24,lw:6});
  const k=smooth(.185,.215,q);const kt=1-smooth(.155,.185,q);c.globalAlpha=inC*kt;if(kt>0){text(c,'Ships through Hormuz per day',46*u,92*u,F(600,46*u));text(c,'Monthly averages, 2024 to 2026',46*u,136*u,F(400,26*u),DIM)}
  c.globalAlpha=inC*k;if(k>0){const w=text(c,D.txt.ratio+' times',46*u,112*u,F(600,96*u),KEY);text(c,'as many ships on radar as on AIS since March 2026',46*u,160*u,F(500,27*u));text(c,`95% range ${D.txt.ci}. Same ratio before the war: ${D.txt.before}`,W-46*u,212*u,F(400,24*u),DIM,'right');text(c,'Shaded: 90% range by month',W-46*u,112*u,F(400,24*u),DIM,'right')}
  c.globalAlpha=inC;legend(c,46*u,212*u,u,26);c.restore()}
 if(back>0)shot(imA,D.views[A],0,back);
 c.fillStyle='#07090f';c.fillRect(0,s,W,foot);title(c,W,u,[['Radar sees the ships that ',0],['go dark',1]],W-44*u)}
window.renderFrame=t=>{const cv=$(CLIP?'#clip':'#panel');if(CLIP){cv.width=cv.height=1080;scene(cv.getContext('2d'),1080,t)}else{const[c,w]=setup(cv);scene(c,w,t)}};
async function boot(){await Promise.all([400,500,600].map(w=>document.fonts.load(F(w,20))));A=D.before;B=D.after;[imA,imB]=await Promise.all([picture(A),picture(B)]);
 if(CLIP){document.body.classList.add('clip');renderFrame(0);window.READY=true;return}
 page();window.READY=true}
function page(){
 const tip=$('#tip'),show=(e,h)=>{tip.innerHTML=h;tip.style.display='block';const r=tip.getBoundingClientRect();tip.style.left=clamp(e.clientX+14,8,innerWidth-r.width-8)+'px';tip.style.top=clamp(e.clientY-r.height-12,8,innerHeight)+'px'},hide=()=>tip.style.display='none';
 // 1. the strait on a chosen day
 const cv=$('#panel'),sl=$('#day'),btn=$('#play');let i=D.after,k=1,run=0,raf=0;sl.max=D.views.length-1;
 async function draw(){const v=D.views[i],im=await picture(i);if(v!==D.views[i])return;const[c,w]=setup(cv),u=w/1080*(w<600?1.7:1);const n=view(c,im,v,0,0,w,u,k);place(c,0,0,w,u);
  $('#n').textContent=n;$('#when').textContent=dateOf(v.t);$('#aisn').textContent=v.ais==null?'not yet published':v.ais;$('#rest').textContent=v.ships.filter(q=>q[3]).length;sl.value=i;sl.setAttribute('aria-valuetext',dateOf(v.t))}
 function light(){if(CALM){k=1;draw();return}cancelAnimationFrame(raf);const t0=performance.now();(function f(t){k=clamp((t-t0)/1100);draw();if(k<1)raf=requestAnimationFrame(f);else if(run)run=setTimeout(()=>{i=(i+1)%D.views.length;if(!i){stop();i=D.views.length-1;return}light()},650)})(t0)}
 function stop(){clearTimeout(run);run=0;cancelAnimationFrame(raf);k=1;btn.textContent='Play';draw()}
 btn.onclick=()=>{if(run){stop();return}run=1;btn.textContent='Pause';if(i>=D.views.length-1)i=0;light()};
 sl.oninput=()=>{if(run){clearTimeout(run);run=0;btn.textContent='Play'}cancelAnimationFrame(raf);i=+sl.value;k=1;draw()};
 for(const[id,x]of[['#gob',D.before],['#goa',D.after]])$(id).onclick=()=>{if(run)stop();i=x;light()};
 cv.onpointermove=e=>{const b=cv.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height;let m=null,q=.022;for(const s of D.views[i].ships){const d=Math.hypot(s[0]-x,s[1]-y);if(d<q){q=d;m=s}}m?show(e,`${m[3]?'At rest':'Under way'}, about ${Math.round(m[2]/10)*10} m long`):hide()};cv.onpointerleave=hide;
 // 2. monthly flows
 const fl=$('#flow');let zoom=0,g=null;const small=()=>fl.clientWidth<600;
 function flow(){const[c,w,h]=setup(fl,small()?340:420),n=D.months.length,i0=D.months.findIndex(m=>m.m==='2026-03');const m0=zoom?i0-1:0,r=[40,26,w-48,h-66];g={r,m0,n,...curves(c,r,m0,n,zoom?D.ztop:150,n,1,{fs:small()?12:14,lw:2.4})}}
 document.querySelectorAll('[data-z]').forEach(b=>b.onclick=()=>{zoom=+b.dataset.z;document.querySelectorAll('[data-z]').forEach(q=>q.setAttribute('aria-pressed',q===b));flow()});
 fl.onpointermove=e=>{const b=fl.getBoundingClientRect(),j=clamp(Math.floor(g.m0+(e.clientX-b.left-g.r[0])/g.r[2]*(g.n-g.m0)),0,g.n-1),m=D.months[j];flow();const c=fl.getContext('2d');c.strokeStyle='#5a627a';c.lineWidth=1;c.beginPath();c.moveTo(g.X(j),g.r[1]);c.lineTo(g.X(j),g.r[1]+g.r[3]);c.stroke();
  for(const[q,col]of[['ais',AIS],['radar',RAD]])if(m[q]!=null){c.beginPath();c.arc(g.X(j),g.Y(m[q]),5,0,7);c.fillStyle=col;c.fill();c.lineWidth=2;c.strokeStyle=PANEL;c.stroke()}
  const[y,mo]=m.m.split('-');show(e,`<b>${MON[mo-1]} ${y}</b><br>Radar ${m.radar==null?'no image':m.radar.toFixed(0)+' a day ('+Math.max(0,m.lo).toFixed(0)+' to '+m.hi.toFixed(0)+')'}<br>AIS ${m.ais.toFixed(1)} a day`)};fl.onpointerleave=()=>{hide();flow()};
 // 3. where the ships sail
 function trace(id,key){const el=$(id),[c,w]=setup(el),b=atob(D.dens[key]),a=new Uint16Array(Uint8Array.from(b,q=>q.charCodeAt(0)).buffer);const u=w/560;
  c.fillStyle='#0c0f18';c.fillRect(0,0,w,w);if(landC)c.drawImage(landC,0,0,w,w);c.globalCompositeOperation='lighter';c.fillStyle='rgba(78,161,255,.62)';const r=Math.max(1.3,1.9*u);for(let i=0;i<a.length;i+=2){c.beginPath();c.arc(a[i]/65535*w,a[i+1]/65535*w,r,0,7);c.fill()}c.globalCompositeOperation='source-over';place(c,0,0,w,u*1.0)}
 let landC=null;const im=new Image();im.src='data:image/png;base64,'+D.land;im.decode().then(()=>{landC=im;trace('#tb','before');trace('#ta','after')});
 // 4. anchorages
 const fj=$('#fuj');let G=null;function anchor(j=-1){const[c,w,h]=setup(fj,small()?260:300),P=D.fuj,r=[40,14,w-48,h-46],t0=Date.UTC(2024,0,1),t1=Date.UTC(2027,0,1),X=t=>r[0]+(t-t0)/(t1-t0)*r[2],top=D.ftop,Y=v=>r[1]+r[3]-v/top*r[3];G={P,X};
  for(let v=0;v<=top;v+=50){c.strokeStyle=LINE;c.lineWidth=1;c.beginPath();c.moveTo(r[0],Y(v));c.lineTo(r[0]+r[2],Y(v));c.stroke();text(c,String(v),r[0]-8,Y(v)+4,F(400,small()?12:14),DIM,'right')}
  for(const y of[2024,2025,2026])text(c,String(y),X(Date.UTC(y,6,1)),h-10,F(400,small()?12:14),DIM,'center');const wx=X(Date.UTC(2026,2,1));c.setLineDash([6,6]);c.strokeStyle='#5a627a';c.beginPath();c.moveTo(wx,r[1]);c.lineTo(wx,r[1]+r[3]);c.stroke();c.setLineDash([]);
  P.forEach((q,i)=>{c.beginPath();c.arc(X(q[0]),Y(q[1]),i===j?6:3.2,0,7);c.fillStyle=RAD;c.globalAlpha=i===j?1:.75;c.fill();c.globalAlpha=1})}
 fj.onpointermove=e=>{const x=e.clientX-fj.getBoundingClientRect().left;let j=0,q=1e9;G.P.forEach((p,i)=>{const d=Math.abs(G.X(p[0])-x);if(d<q){q=d;j=i}});anchor(j);const p=G.P[j];show(e,`<b>${dateOf(new Date(p[0]).toISOString())}</b><br>${p[1]} large ships at anchor`)};fj.onpointerleave=()=>{hide();anchor()};
 const all=()=>{draw();flow();anchor();if(landC){trace('#tb','before');trace('#ta','after')}};draw();flow();anchor();let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(all,80)})}
boot();
