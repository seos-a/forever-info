(function(){
// Dec 15 to Jan 2, both days included, every year (owner, Dec 25, 2026): lights along the two iron bars and falling snow (no
// snow for those who ask their device for less motion). The days are US Eastern for everyone, whatever the visitor's time
// zone: always EST (UTC-5) at this time of year
function season(ms){ var d=new Date(ms-5*36e5), m=d.getUTCMonth(), n=d.getUTCDate(); return m===11&&n>=15||m===0&&n<=2; }
if(!season(Date.now())) return;
var still=window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches;
function start(){ document.querySelectorAll(".of-iron").forEach(lights); if(!still){ snow(); settle(); } }

// ---- the lights: a cord strung along the bar with bulbs on it, drawn as an old GIF would be (owner, Dec 25, 2026:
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
    if(m) f=m===3?k[1]:m===2?k[0]:"#24593a";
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
    // the cord hangs from hooks and sags between them, as a real one put up by hand: long droops and short ones, the hooks not
    // level, most at the bar's top edge (owner: even waves looked "randomly perfect"). Under a box it hangs from the box's foot
    // in shallow droops, so no bulb is behind it
    function hook(){ return !top?rnd()*3:rnd()<.65?2+rnd()*3:7+rnd()*12; }
    function free(a,b,low){ var h=a, first=true, w, short=rnd()<.5;   // hooks between a and b; low: a box stands at a, so the first is near and at the top
      if(b-a<56) return;
      for(;;){ w=first&&low?38+rnd()*45:(short=rnd()<(short?.3:.65))?46+rnd()*44:(top?135:95)+rnd()*(top?95:75);
        if(b-h-w<40){ if(first) P.push([a+(b-a)*(.35+rnd()*.3),2]); return; }
        h+=w; P.push([h,first?2+rnd()*2:hook()]); first=false; } }
    P.push([x,hook()]);
    Z.forEach(function(z,m){ var h=z[0]; if(h>x) free(x,h,m>0);
      P.push([h,41]); while(z[1]-h>125){ h+=48+rnd()*68; P.push([h,39+rnd()*2]); } P.push([z[1],41]); x=z[1]; });
    if(W+40>x){ free(x,W+40,Z.length>0); P.push([W+40,hook()]); }
    wire=[]; for(i=0;i<P.length-1;i++){ var a=P[i], b=P[i+1], L=b[0]-a[0], foot=top?(a[1]>38&&b[1]>38?45:L<100?15+rnd()*14:29+rnd()*16):(L<90?5:9)+rnd()*4, sag=L*(.17+rnd()*.17), q, t;
      if(L<=0) continue;
      function at(t){ return a[1]+(b[1]-a[1])*t+sag*4*t*(1-t); }
      function deepest(){ var m=0; for(var t=0;t<=1;t+=.05) m=Math.max(m,at(t)); return m; }
      foot=Math.max(foot,a[1]+1,b[1]+1); while(sag>.5&&deepest()>foot) sag*=.94;
      for(q=0;q<L;q+=.5) wire.push([a[0]+q,up+at(q/L)]); }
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
    g.fillStyle="#24593a"; wire.forEach(function(p){ g.fillRect(Math.round(p[0]),Math.round(p[1]),2,2); });
    B.forEach(function(b){ g.drawImage(art(b[2],b[3]),b[0]-26,b[1]-26); }); }
  size(); new ResizeObserver(size).observe(bar); setInterval(size,1000);   // the boxes can come or move after the bar
}

// ---- the snow: small pixel flakes, hard-edged and of four sizes, as an old web page's (owner: the soft round dots looked too smooth) ----
// drawn in a worker, a thread of its own, so it keeps falling while the page is busy (owner, Dec 25, 2026); a browser
// that can't do that draws it in the page. flurry runs in either place: it can use nothing from outside itself
function flurry(c,blank){
  var FLAKES=[["##","##"],[".#.","###",".#."],["..#..",".#.#.","#.#.#",".#.#.","..#.."],["...#...",".#.#.#.","..###..","#######","..###..",".#.#.#.","...#..."]],
    TINT=["#8fa3b8","#b9c9d9","#dfe9f3","#ffffff"];   // the farther, the smaller, slower and dimmer
  var g=c.getContext("2d"), W, H, F=[], last=0;
  var ART=FLAKES.map(function(f,k){ var a=blank(f.length), b=a.getContext("2d"); b.fillStyle=TINT[k];
    f.forEach(function(r,y){ for(var x=0;x<r.length;x++) if(r[x]==="#") b.fillRect(x,y,1,1); }); return a; });
  function flake(top){ var z=Math.random(), k=z<.4?0:z<.68?1:z<.88?2:3;
    return {k:k, x:Math.random()*W, y:top?-8:Math.random()*H, v:20+k*11+Math.random()*10, s:6+Math.random()*16, p:Math.random()*6.3}; }
  function draw(t){ requestAnimationFrame(draw);
    if(t-last<30) return;   // about 30 frames a second is plenty
    var k=Math.min((t-last)/1000,.1); last=t; g.clearRect(0,0,W,H);
    for(var i=0;i<F.length;i++){ var f=F[i]; f.y+=f.v*k; f.p+=k*.9; if(f.y>H+8||f.x>W+20) f=F[i]=flake(true);
      g.drawImage(ART[f.k],Math.round(f.x+Math.sin(f.p)*f.s),Math.round(f.y)); } }   // whole pixels only, so the edges stay hard
  return function(w,h){ if(w===W&&h===H) return;
    var first=W===undefined; W=w; H=h; c.width=W; c.height=H;
    var n=Math.min(240,Math.round(W*H/(W<=820?9000:11000))); F.length=Math.min(F.length,n); while(F.length<n) F.push(flake());
    if(first) requestAnimationFrame(draw); };
}
function snow(){
  var c=document.createElement("canvas"), size, w=null;
  c.id="snow"; c.setAttribute("aria-hidden","true"); document.body.appendChild(c);
  if(c.transferControlToOffscreen&&window.Worker) try{
    var url=URL.createObjectURL(new Blob(["var size,flurry="+flurry+";onmessage=function(e){var d=e.data;if(d.c)size=flurry(d.c,function(n){return new OffscreenCanvas(n,n)});size(d.w,d.h)}"],{type:"text/javascript"}));
    w=new Worker(url); }catch(e){ w=null; }
  if(w){ var o=c.transferControlToOffscreen(); w.postMessage({c:o,w:innerWidth,h:innerHeight},[o]);
    size=function(a,b){ w.postMessage({w:a,h:b}); }; }
  else{ size=flurry(c,function(n){ var a=document.createElement("canvas"); a.width=a.height=n; return a; }); size(innerWidth,innerHeight); }
  addEventListener("resize",function(){ size(innerWidth,innerHeight); });
}
// ---- the snow that settles: on the bottom iron bar and on the statue's ledges, thin at first, full in SETTLE minutes, then no
// more (owner, Jan 1, 2027). The visit's first page starts the clock (sessionStorage), so it goes on from page to page ----
var SETTLE=8, LEDGES=[   // the statue's (420x420, as shown): the depth at most, then x,y along each ledge, left to right
  [8,143,54,147,51,152,48,157,46,180,47,201,49],[6,202,36,204,32,214,29,220,26,228,20,232,22,238,27,245,36],   // shoulder, hood
  [5,197,88,215,89,236,92,244,95],[4,250,78,263,78],[4,257,95,272,98,281,108],   // forearm, sword's pommel, hand
  [5,264,138,273,142,282,152,290,163],[5,282,117,290,125,297,134],   // sword's guard, the cloak behind
  [4,53,358,59,355,64,359],[3,60,377,66,374,71,388],[5,70,409,107,410,130,412],[4,112,384,124,384],[4,124,382,132,382],   // the ruins
  [5,131,386,147,384,165,377,176,388],[6,225,391,235,388,254,388,275,396,305,409,322,415]];   // the feet
function settle(){
  var t0=Date.now(), J=[], bar=document.querySelector(".of-iron.b"), st=document.querySelector(".of-statue");
  try{ t0=+sessionStorage.getItem("snowT")||t0; sessionStorage.setItem("snowT",t0); }catch(e){}
  function rand(s){ return function(){ s=(s*16807)%2147483647; return (s%10000)/10000; }; }   // the same drifts on every page
  // a pile: cols are [x, the surface's y, depth at most, how far it hangs over the edge, when its grains land]
  function pile(c){ var g=c.getContext("2d"), P={cols:[],had:[],draw:function(a){ P.cols.forEach(function(k,i){
      var h=Math.floor(k[2]*a+k[4]), d=h?Math.round(k[3]*a):0, n=h+d, y=k[1]-h, j; if(P.had[i]===n) return;
      P.had[i]=n;
      for(j=0;j<n;j++){ g.fillStyle=j===n-1&&n>2?"#8fa3b8":j>=n-2&&n>3?"#b9c9d9":j?"#dfe9f3":"#fff"; g.fillRect(k[0],y+j,1,1); } }); }};
    J.push(P); return P; }
  function wave(r,step){ var A=[]; return function(x){ var i=Math.floor(x/step), f=x/step-i; while(A.length<i+2) A.push(r()); f=f*f*(3-2*f); return A[i]+(A[i+1]-A[i])*f; }; }   // smooth ups and downs, 0 to 1
  function canvas(w,h){ var c=document.createElement("canvas"); c.width=w; c.height=h; c.setAttribute("aria-hidden","true"); return c; }
  if(st){ var sc=canvas(420,420), sp=pile(sc), r=rand(11); st.appendChild(sc);
    LEDGES.forEach(function(L){ var a=L[1], b=L[L.length-2], up=wave(r,7), lip=wave(r,4), i, x;
      for(i=1;i<L.length-2;i+=2) for(x=L[i];x<L[i+2];x++){
        var m=(L[i+3]-L[i+1])/(L[i+2]-L[i]), end=Math.min(1,(Math.min(x-a,b-x)+1)/5);   // less on a slope, and towards the ends
        sp.cols.push([x,Math.round(L[i+1]+m*(x-L[i])),L[0]*end*Math.max(.3,1-Math.abs(m)*.45)*(.7+.3*up(x-a)),1+2*lip(x-a)*end,.15+r()*.6]); } }); }
  if(bar){ var bc=canvas(1,14), bp=pile(bc), W=0;
    bc.className="xmas"; bc.style.top="-9px"; bar.insertBefore(bc,bar.firstChild);   // under the lights
    var fit=function(){ var w=bar.clientWidth, r=rand(5), big=wave(rand(3),90), mid=wave(rand(8),19), lip=wave(rand(21),6), x; if(!w||w===W) return;
      W=bc.width=w; bp.cols=[]; bp.had=[];
      for(x=0;x<w;x++) bp.cols.push([x,9,3+3.5*big(x)+1.7*mid(x),.5+3.5*lip(x),.15+r()*.6]);
      tick(); };
    new ResizeObserver(fit).observe(bar); }
  function tick(){ var t=Math.max(0,Math.min(1,(Date.now()-t0)/(SETTLE*6e4))), a=1-Math.pow(1-t,1.5);
    J.forEach(function(P){ P.draw(a); }); return t<1; }
  if(tick()) var iv=setInterval(function(){ if(!tick()) clearInterval(iv); },1000);
}
if(document.body) start(); else document.addEventListener("DOMContentLoaded",start);
})();
