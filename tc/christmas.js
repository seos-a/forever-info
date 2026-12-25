(function(){
// Christmas Day only, by the visitor's own clock, every year: lights along the two iron bars and falling snow (no
// snow for those who ask their device for less motion)
var d=new Date(); if(d.getMonth()!==11||d.getDate()!==25) return;
var still=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;
function start(){ document.querySelectorAll(".of-iron").forEach(lights); if(!still) snow(); }

// ---- the lights: a cord waving along the bar with bulbs on it, drawn as an old GIF would be (owner, Dec 25, 2026:
// "slightly lower quality, like a 2005 site"): whole pixels, a few flat colours, a speckled glow. The bulbs are a cartoon's
// (owner, same day: "peanuts" style): fat, outlined in black, pointing every way, their glow steady, no blinking ----
var COLORS=[["#ff9a2e","#ffe2b8"],["#4a9cff","#d0e6ff"],["#ff3b2a","#ffc8c0"],["#ffe04a","#fffbd0"],["#35e066","#c8ffd6"]];   // the bulb, its shine (the owner's pick over the cartoon's own four)
function bulb(k,a){   // one bulb, 52x52, its foot on the cord at (26,26); a: which way it points (0 down, clockwise)
  var N=52, c=document.createElement("canvas"), g=c.getContext("2d"), s=Math.sin(a), o=Math.cos(a), M=[], x, y; c.width=c.height=N;
  function at(x,y){ return x<0||y<0||x>=N||y>=N?0:M[y*N+x]; }
  for(y=0;y<N;y++) for(x=0;x<N;x++){
    var dx=x-26, dy=y-26, u=dx*o+dy*s, v=dy*o-dx*s, t=(v-3.5)/13,
      w=t<0||t>1?-1:t<.4?2.4+2.4*Math.sin(t/.4*Math.PI/2):4.8*Math.pow(Math.cos((t-.4)/.6*Math.PI/2),.7);
    M.push(Math.abs(u)<=w?(u<-.8&&u>-3.2&&v>6.5&&v<10.5?3:2):v>=0&&v<3.6&&Math.abs(u)<=1.3?1:0); }
  for(y=0;y<N;y++) for(x=0;x<N;x++){
    var m=at(x,y), f="", e=Math.hypot(x-26+s*9.5,y-26-o*9.5);
    if(m) f=m===3?k[1]:m===2?k[0]:"#2c6b3c";
    else if(at(x-1,y)||at(x+1,y)||at(x,y-1)||at(x,y+1)) f="#000";
    else if(e<10.5) f=k[0]+"5c"; else if(e<14&&(x+y)%2) f=k[0]+"48";
    if(f){ g.fillStyle=f; g.fillRect(x,y,1,1); } }
  return c; }
var ART={};
function art(k,a){ var n=((Math.round(a/Math.PI*12)%24)+24)%24, i=k+"|"+n; return ART[i]=ART[i]||bulb(COLORS[k],n*Math.PI/12); }   // 24 directions
function lights(bar){
  var top=bar.classList.contains("t"), up=24, H=top?104:62, c=document.createElement("canvas"), g=c.getContext("2d"), W=0, key="", wire, B;
  c.className="xmas"; c.setAttribute("aria-hidden","true"); c.style.top=-up+"px"; bar.appendChild(c);
  // what stands on the top bar (the Sims page's role box, the search box): [left, right], their slanted ends included
  function boxes(){ var l=bar.getBoundingClientRect().left, Z=[]; if(!top) return Z;
    [[".rr-top",11,23],[".of-search",0,0]].forEach(function(b){ var e=document.querySelector(b[0]), r=e&&e.getBoundingClientRect();
      if(r&&r.width) Z.push([Math.round(r.left-l-b[1])-9,Math.round(r.right-l+b[2])+9]); });
    return Z.sort(function(a,b){ return a[0]-b[0]; }); }
  function size(){ var w=bar.clientWidth, Z, k; if(!w) return; Z=boxes(); k=w+"|"+Z; if(k===key) return;
    key=k; W=w; c.width=W; c.height=H;
    var s=top?7:23, rnd=function(){ s=(s*16807)%2147483647; return (s%10000)/10000; }, i, P=[], x=-40;   // the same string on every visit
    for(i=0;i<5;i++) rnd();
    // the cord's points, smoothly joined: between the boxes up to the bar's top edge and down again, under a box a
    // shallow line below its foot, so no bulb hangs behind it
    function low(){ return top?37+rnd()*6:8+rnd()*3; }
    function free(a,b){ var n=2*Math.round((b-a)/(top?150:120)), j; if(b-a>=56) n=Math.max(n,2);
      for(j=1;j<n;j++) P.push([a+(b-a)*j/n+(n>2?(rnd()-.5)*22:0), j%2?(top?2+rnd()*3:rnd()*2):low()]); }
    P.push([x,low()]);
    Z.forEach(function(z){ var j, n=Math.max(2,Math.round((z[1]-z[0])/55)); if(z[0]>x) free(x,z[0]);
      for(j=0;j<=n;j++) P.push([z[0]+(z[1]-z[0])*j/n,j%2?43:41]); x=z[1]; });
    if(W+40>x){ free(x,W+40); P.push([W+40,low()]); }
    wire=[]; for(i=0;i<P.length-1;i++) for(var a=P[i],b=P[i+1],q=a[0];q<b[0];q+=.5) wire.push([q,up+a[1]+(b[1]-a[1])*(1-Math.cos(Math.PI*(q-a[0])/(b[0]-a[0])))/2]);
    // the bulbs point out from the cord, now to one side, now to the other, each a little its own way; one that would
    // reach behind a box, or up into the page over the bottom bar, points down instead
    B=[]; var run=0, next=8, n=0, SIDE=[0,1,0,0,1,0,1];
    for(i=1;i<wire.length;i++){ var p=wire[i], o=wire[i-1]; run+=Math.hypot(p[0]-o[0],p[1]-o[1]); if(run<next) continue;
      var th=Math.atan2(p[1]-o[1],p[0]-o[0])+(rnd()-.5)*1.1, a=th+(SIDE[n%7]?Math.PI:0), tx=p[0]-Math.sin(a)*17, ty=p[1]-up+Math.cos(a)*17;
      var under=Z.some(function(z){ return p[0]>z[0]-4&&p[0]<z[1]+4||tx>z[0]-4&&tx<z[1]+4; });
      if(top?under&&ty<46:ty<-9) a=(n%2?1:-1)*(.25+rnd()*.7);
      B.push([Math.round(p[0]),Math.round(p[1]),n++%COLORS.length,a]); next=run+54+rnd()*12; }   // well apart: twice as many looked busy (owner)
    paint(); }
  function paint(){
    g.clearRect(0,0,W,H);
    g.fillStyle="#000"; wire.forEach(function(p){ g.fillRect(Math.round(p[0])-1,Math.round(p[1])-1,4,4); });
    wire.forEach(function(p,j){ g.fillStyle=j%12<5?"#3f8f4f":"#155226"; g.fillRect(Math.round(p[0]),Math.round(p[1]),2,2); });   // two greens, as a twisted cord
    B.forEach(function(b){ g.drawImage(art(b[2],b[3]),b[0]-26,b[1]-26); }); }
  size(); new ResizeObserver(size).observe(bar); setInterval(size,1000);   // the boxes can come or move after the bar
}

// ---- the snow ----
function snow(){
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
