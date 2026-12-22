'use strict';
// Orthographic globe. Coordinates are in the same 590 × 342 frame as the SVG fallback.
(async function globe(){
 const button=document.getElementById('flights'),motion=document.getElementById('motion');
 const canvas=button.querySelector('canvas'),ctx=canvas.getContext('2d');
 if(!ctx)return;
 let bands;
 try{
  const res=await fetch('/ui/land.json');
  if(!res.ok)return;
  bands=await res.json();
 }catch{return} // The static map remains usable offline if an asset is missing.
 const {sin,cos,PI,sqrt}=Math,rad=PI/180,tau=PI*2,R=222;
 const pins=[button.querySelector('.tun'),button.querySelector('.kor')];
 const violet='#5832d9',blue='#0667bd';
 function vector(lon,lat){
  const a=(lon-68)*rad,b=lat*rad;
  return [cos(b)*sin(a),sin(b),cos(b)*cos(a)];
 }
 const cities=[vector(10.18,36.8),vector(126.98,37.56)];
 const dots=[],grid=[];
 for(const [lat,n,...runs] of bands){
  for(let i=0;i<runs.length;i+=2){
   for(let k=runs[i];k<runs[i+1];k++)dots.push(vector(k*360/n,lat));
  }
 }
 for(let lon=-180;lon<180;lon+=15)grid.push(Array.from({length:91},(_,i)=>vector(lon,i*2-90)));
 for(let lat=-30;lat<90;lat+=15)grid.push(Array.from({length:181},(_,i)=>vector(i*2-180,lat)));
 const tilt=19*rad,cp=cos(tilt),sp=sin(tilt);
 let yawSin=0,yawCos=1;
 function project([x,y,z]){
  const depth=z*yawCos-x*yawSin;
  return [295+R*(x*yawCos+z*yawSin),252-R*(y*cp-depth*sp),y*sp+depth*cp];
 }
 function disc(x,y,r,colour){
  ctx.beginPath();ctx.arc(x,y,r,0,tau);ctx.fillStyle=colour;ctx.fill();
 }
 function stroke(colour,width){
  ctx.strokeStyle=colour;ctx.lineWidth=width;ctx.stroke();
 }
 function glow(x,y,r,colour){
  const halo=ctx.createRadialGradient(x,y,0,x,y,r);
  halo.addColorStop(0,colour+'80');halo.addColorStop(1,colour+'00');disc(x,y,r,halo);
 }
 function earth(time){
  ctx.save();
  for(const [rx,ry,tilt,speed,phase] of [[300,92,-.33,.19,2.7],[290,122,.31,-.13,.1],[241,241,0,.11,4.23]]){
   ctx.save();ctx.translate(295,252);ctx.rotate(tilt);
   ctx.beginPath();ctx.ellipse(0,0,rx,ry,0,0,tau);stroke('#8263ed40',1);
   const angle=phase+time*speed;
   disc(rx*cos(angle),ry*sin(angle),4,'#926bfc');
   ctx.restore();
  }
  ctx.setLineDash([2,6]);ctx.lineDashOffset=-time*3;
  ctx.beginPath();ctx.arc(295,252,257,0,tau);stroke('#8263ed55',1);ctx.setLineDash([]);
  const sea=ctx.createRadialGradient(241,115,16,295,252,225);
  sea.addColorStop(0,'#ffffff');sea.addColorStop(.67,'#e9e6ff');sea.addColorStop(.92,'#d2cbff');sea.addColorStop(1,'#b4a6ff');
  disc(295,252,R+1,sea);stroke('#ffffff',3);
  ctx.beginPath();
  for(const line of grid){
   let pen=false;
   for(const v of line){
    const [x,y,z]=project(v);
    if(z>0){if(pen)ctx.lineTo(x,y);else ctx.moveTo(x,y)}
    pen=z>0;
   }
  }
  stroke('#9073f948',.72);
  const land=ctx.createLinearGradient(118,54,409,334);
  land.addColorStop(0,'#7253e6');land.addColorStop(.45,'#8771fb');land.addColorStop(1,'#6749e8');
  ctx.beginPath();
  for(const v of dots){
   const [x,y,z]=project(v);
   if(z<=0||y>345)continue;
   const r=.59+1.12*sqrt(z);
   ctx.moveTo(x+r,y);ctx.arc(x,y,r,0,tau);
  }
  ctx.globalAlpha=.78-.18*amount;
  ctx.fillStyle=land;ctx.fill();ctx.globalAlpha=1;
  const fade=ctx.createLinearGradient(0,139,0,342);
  fade.addColorStop(0,'#ebe9ff00');fade.addColorStop(1,'#e9e7ffca');
  disc(295,252,R,fade);
  ctx.restore();
 }

 // Top-down swept wings, with the nose pointing along the local route tangent.
 const jet=new Path2D('M17 0 Q16 -2.5 11 -2.7 L5 -2.7 -4 -15 -7 -15 -3.5 -2.5 -11 -1.9 -14 -6 -16 -6 -15 0 -16 6 -14 6 -11 1.9 -3.5 2.5 -7 15 -4 15 5 2.7 11 2.7 Q16 2.5 17 0Z');
 function flight(from,to,height,phase,colour,amount,returning){
  const [x0,y0]=from,[x1,y1]=to,dx=x1-x0,dy=y1-y0;
  // Exact quadratic segments keep the fading trail on the same curve as the jet.
  const point=t=>[x0+dx*t,y0+dy*t-4*height*t*(1-t)];
  const slope=t=>dy-4*height*(1-2*t);
  function arc(a,b){
   const [x,y]=point(a),half=(b-a)*.5;
   ctx.beginPath();ctx.moveTo(x,y);ctx.quadraticCurveTo(x+dx*half,y+slope(a)*half,...point(b));
  }
  ctx.save();
  ctx.lineCap='round';ctx.lineJoin='round';
  arc(0,1);stroke('#fffffff0',returning?5.3:6);
  if(returning)ctx.setLineDash([3,6]);
  stroke(colour+(returning?'ba':'e2'),returning?2.2:2.5);
  ctx.setLineDash([]);
  const t=phase-.038*sin(tau*phase),[x,y]=point(t),start=Math.max(0,t-.22);
  const visibility=Math.min(1,phase*10,(1-phase)*10);
  ctx.globalAlpha=visibility;
  const trail=ctx.createLinearGradient(...point(start),x,y);
  trail.addColorStop(0,colour+'00');trail.addColorStop(1,colour);
  arc(start,t);stroke(trail,4.3);
  glow(x,y,15+amount*9,colour);
  if(amount<1){
   disc(x,y,6*(1-amount),'white');disc(x,y,3.8*(1-amount),colour);
  }
  if(amount>0){
   ctx.translate(x,y);ctx.rotate(Math.atan2(slope(t),dx));
   const scale=amount*(.71+.42*sin(PI*t))*(button.clientWidth<400?1.23:1);
   ctx.scale(scale,scale*(1-.15*cos(tau*t)));
   ctx.shadowColor='#24107355';ctx.shadowBlur=6;ctx.shadowOffsetY=3;
   ctx.lineWidth=3.8;ctx.strokeStyle='#fff';ctx.stroke(jet);
   ctx.shadowColor='transparent';ctx.fillStyle=colour;ctx.fill(jet);
   ctx.fillStyle='#ffffffbf';ctx.fillRect(9,-1.3,3,2.6);
  }
  ctx.restore();
 }
 function terminal([x,y],index,time,amount){
  const colour=index?blue:violet;
  const progress=(time*.49+index*.4)%1;
  ctx.save();ctx.globalAlpha=1-progress;
  ctx.beginPath();ctx.arc(x,y,10+progress*19,0,tau);stroke(colour+'88',1.6);
  ctx.restore();
  disc(x,y,16,colour+'25');disc(x,y,9,'white');disc(x,y,6,colour);
  pins[index].style.left=x/590*100+'%';
  pins[index].style.top=(y+15)*button.clientWidth/590+'px';
  pins[index].style.transform='translateX(-50%) translateY('+(-amount*2)+'px)';
 }
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 let paused=reduced.matches,visible=false,hover=false,focus=false,pinned=false;
 let time=0,phase=.31,amount=0,frame=0,last=null;
 function active(){return pinned||hover||focus}
 function paint(){
  const yaw=.089*sin(time*.265);
  yawSin=sin(yaw);yawCos=cos(yaw);
  ctx.clearRect(0,0,590,342);
  earth(time);
  const [a,b]=cities.map(project);
  flight(a,b,99+amount*16,phase,violet,amount,false);
  flight(b,a,70-amount*15,(phase+.18)%1,blue,amount,true);
  terminal(a,0,time,amount);terminal(b,1,time,amount);
 }
 function animate(now){
  frame=0;
  if(paused||document.hidden||!visible){last=null;return}
  const elapsed=last===null?0:now-last;
  if(last===null||elapsed>=(active()||amount>0?14:32)){
   last=now;
   const dt=Math.min(.075,elapsed/1000);
   time+=dt;
   amount=Math.max(0,Math.min(1,amount+dt*(active()?3.6:-2.6)));
   phase=(phase+dt*(.145+.106*amount))%1;
   paint();
  }
  frame=requestAnimationFrame(animate);
 }
 function sync(){
  if(frame)cancelAnimationFrame(frame);
  frame=0;last=null;
  if(!visible||document.hidden)return;
  if(paused)paint();
  else frame=requestAnimationFrame(animate);
 }
 function updateFlights(){
  button.setAttribute('aria-pressed',String(pinned));
  button.title=document.documentElement.lang==='ko'?(pinned?'항공편 미리보기 해제':'양방향 항공편 표시'):(pinned?'Release flight preview':'Show flights in both directions');
  if(paused){amount=Number(active());paint()}
 }
 function setPaused(value){
  paused=value;
  motion.classList.toggle('paused',paused);
  motion.title=document.documentElement.lang==='ko'?(paused?'지구본 애니메이션 재생':'지구본 애니메이션 일시 정지'):(paused?'Play':'Pause')+' globe animation';
  motion.setAttribute('aria-label',motion.title);
  sync();
 }
 button.addEventListener('pointerenter',e=>{if(e.pointerType!=='touch'){hover=true;updateFlights()}});
 button.addEventListener('pointerleave',()=>{hover=false;updateFlights()});
 button.addEventListener('focus',()=>{focus=button.matches(':focus-visible');updateFlights()});
 button.addEventListener('blur',()=>{focus=false;updateFlights()});
 button.addEventListener('click',()=>{pinned=!pinned;updateFlights()});
 motion.addEventListener('click',()=>setPaused(!paused));
 reduced.addEventListener('change',()=>setPaused(reduced.matches));
 document.addEventListener('visibilitychange',sync);
 new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync()}).observe(button);
 new ResizeObserver(()=>{
  if(!button.clientWidth)return;
  const scale=Math.min(2,Math.max(1.25,button.clientWidth*devicePixelRatio/590));
  canvas.width=Math.round(590*scale);canvas.height=Math.round(342*scale);
  ctx.setTransform(canvas.width/590,0,0,canvas.height/342,0,0);paint();
 }).observe(button);
 button.disabled=false;motion.hidden=false;
 document.addEventListener('synapse-language',()=>{updateFlights();setPaused(paused)});
 updateFlights();setPaused(paused);
})();
