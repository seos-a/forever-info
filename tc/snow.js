(function(){
// Christmas Day only, by the visitor's own clock, every year; never for those who ask their device for less motion
var d=new Date(); if(d.getMonth()!==11||d.getDate()!==25) return;
if(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches) return;
function start(){
  var c=document.createElement("canvas"), g=c.getContext("2d"), W, H, R, F=[], last=0;
  c.id="snow"; c.setAttribute("aria-hidden","true"); document.body.appendChild(c);
  function flake(top){ var z=Math.random();   // z: how near, so larger, faster and brighter
    return {x:Math.random()*W, y:top?-6:Math.random()*H, r:.9+z*2, v:22+z*42, a:.35+z*.5, s:6+Math.random()*16, p:Math.random()*6.3}; }
  function size(){ var w=innerWidth, h=innerHeight; if(w===W&&h===H) return;
    W=w; H=h; R=Math.min(devicePixelRatio||1,1.5); c.width=W*R; c.height=H*R;
    var n=Math.min(240,Math.round(W*H/(W<=820?9000:11000))); F.length=Math.min(F.length,n); while(F.length<n) F.push(flake()); }
  function draw(t){ requestAnimationFrame(draw);
    if(t-last<30) return;   // about 30 frames a second is plenty
    var k=Math.min((t-last)/1000,.1); last=t; g.setTransform(R,0,0,R,0,0); g.clearRect(0,0,W,H); g.fillStyle="#fff";
    for(var i=0;i<F.length;i++){ var f=F[i]; f.y+=f.v*k; f.p+=k*.9; if(f.y>H+6||f.x>W+20) f=F[i]=flake(true);
      g.globalAlpha=f.a; g.beginPath(); g.arc(f.x+Math.sin(f.p)*f.s,f.y,f.r,0,6.3); g.fill(); } }
  size(); addEventListener("resize",size); requestAnimationFrame(draw);
}
if(document.body) start(); else document.addEventListener("DOMContentLoaded",start);
})();
