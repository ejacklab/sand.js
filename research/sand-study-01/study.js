// Sand.js — study 01. All surface data is generated from the seed below.
// Tap the scene to set the focal plane, or press R to restore the original focus.
'use strict';
const canvas = document.querySelector('#sand'), message = document.querySelector('#msg');
const W=2304, H=2560, step=1.13, startZ=-1700, distance=5400, pitch=.40;
const cs=Math.sqrt(1-pitch*pitch), clamp=x=>Math.min(1, Math.max(0,x));
let seed=83704216;
function random(){
  seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
  return (seed>>>0)/4294967296;
}
const table=Float32Array.from({length:65536},()=>random()*2-1);
function noise(x,y) {
  const i=Math.floor(x),j=Math.floor(y), k=(i+257*j)&65535;
  let u=x-i,v=y-j; u*=u*(3-2*u); v*=v*(3-2*v);
  return (1-v)*((1-u)*table[k]+u*table[(k+1)&65535])
       + v*((1-u)*table[(k+257)&65535]+u*table[(k+258)&65535]);
}
const square=x=>x*x;
function hill(u,v,x,y,rx,ry,slope=0) {
  let t=square((u-x)/rx)+square((v-y-(u-x)*slope)/ry);
  return t>6?0:Math.exp(-t);
}
// A gently warped, tapered stamp. The back slope and the piled lip have separate profiles.
function hollow(u,v,x,y,rx,ry,tilt,depth,bank,skew) {
  const a=(u-x)/rx;
  if(Math.abs(a)>1.58)return 0;
  const b=(v-y-tilt*(u-x))/(ry*(1+skew*a));
  if(Math.abs(b)>1.8)return 0;
  const r=Math.sqrt(a*a+b*b);
  let k=clamp((1.03-r)/.67); k=k*k*(3-2*k);
  const pile=bank*Math.exp(-square((r-1.07)/.243))*(1-.21*a+.12*b);
  let softness=clamp((1.05-a)*.81);
  let broken=.72+.37*noise(u*.016,v*.026)+.14*noise(u*.072,v*.08);
  return pile*broken*softness-depth*k*(1-.42*a-.12*b)*softness;
}
function land(X,Z) {
  const f=1/(1-Z*cs/distance), u=836+X*f,v=470.25+Z*pitch*f;
  const q=noise(X*.0044,Z*.0044), w=noise(X*.011,Z*.011);
  let h=9*q+4.3*w+1.6*noise(X*.024,Z*.024)+.95*noise(X*.063,Z*.063);
  let a=u+17*noise(X/140,Z/140)+6*w+4*noise(X/20,Z/20);
  let b=v+7*noise(Z/128,X/128)+3.6*noise(Z/37,X/37)+1.9*noise(Z/12,X/12);
  h+=hollow(a,b,564,333,381,76,.155,78,14,.185);
  h+=hollow(a,b,574,191,100,31,.17,37,6,.12);
  h+=hollow(a,b,223,34,270,64,.129,86,27,.18);
  h+=hollow(a,b,176,441,191,47,.087,29,8,.04);
  h+=hill(a,b,407,365,92,33,.22)*15+hill(a,b,587,412,97,35,.16)*14;
  h+=hill(a,b,357,352,125,35,.23)*20+hill(a,b,555,258,117,39,.10)*11;
  h+=hill(a,b,777,321,174,44,.30)*12;
  h+=hill(a,b,291,330,159,28,.24)*-18;
  h+=hill(a,b,290,294,77,17,.10)*-27;
  h+=hill(a,b,287,315,185,16,.23)*12;
  h+=hill(a,b,302,255,90,30,-.20)*-10;
  h+=hill(a,b,1226,641,292,100,.2)*-30;
  h+=hill(a,b,850,579,320,90,.14)*-33;
  h+=hill(a,b,287,730,303,56,.12)*-19;
  h+=hill(a,b,406,865,182,45,.24)*16;
  h+=hill(a,b,201,890,329,80,.17)*22;
  h+=hill(a,b,73,570,138,80,.32)*-37;
  h+=hill(a,b,557,90,74,63,.2)*48;
  h+=hill(a,b,137,148,135,25,.13)*16;
  h+=hill(a,b,662,562,218,44,.15)*-26 + hill(a,b,866,653,222,42,.17)*17;
  h+=hill(a,b,205,707,229,80,.21)*-23 + hill(a,b,216,822,236,69,.1)*23;
  h+=hill(a,b,3,597,100,76,.06)*53;
  h+=hill(a,b,944,480,174,44,.31)*-12;
  h+=hill(a,b,1265,263,180,40,.15)*7 + 9*noise(X/410,Z/410);
  return h;
}
function makeSurface() {
  const top = new Float32Array(W*H), tint = new Uint8Array(W*H*4);
  // Sample the larger forms, then lift the surface by the exposed caps of mineral grains.
  const stride=W/3+1, base=new Float32Array(stride*(Math.ceil(H/3)+1));
  for(let j=0; j<=Math.ceil(H/3);j++){
    for(let i=0;i<stride;i++)base[j*stride+i]=land((i*3-W/2)*step,startZ+j*3*step);
  }
  for(let y=0;y<H;y++){
    const k=Math.floor(y/3)*stride, b=(y%3)/3;
    for(let x=0;x<W;x++){
      const i=k+Math.floor(x/3), a=x%3/3, p=x+y*W;
      top[p]=((1-a)*base[i]+a*base[i+1])*(1-b)+((1-a)*base[i+stride]+a*base[i+stride+1])*b;
    }
  }
  const bed=top.slice();
  for(let i=0;i<W*H;i++){
    top[i]+=random()*.98;
    tint[i*4]=75+random()*97;
    tint[i*4+1]=random()*225;
  }
  function grain(x,y,rx,ry,rz,angle,albedo,warmth) {
    const c=Math.cos(angle),s=Math.sin(angle), L=Math.max(rx,ry);
    const orig=bed[Math.round(y)*W+Math.round(x)]-.32;
    const left=Math.max(0,Math.ceil(x-L)),right=Math.min(W-1,Math.floor(x+L));
    const c1=c/rx, s1=s/rx,c2=c/ry,s2=s/ry;
    for(let j=Math.max(0,Math.ceil(y-L));j<=Math.min(H-1,Math.floor(y+L));j++){
      for(let i=left;i<=right;i++){
        let d=1-square((i-x)*c1+(j-y)*s1)-square((j-y)*c2-(i-x)*s2);
        if(d<=0)continue;
        const p=j*W+i, h=orig+rz*(Math.sqrt(d)*.76+d*.24)+.23*(random()-.5);
        if(h>top[p]){
          top[p]=h;
          tint[p*4]=albedo;
          tint[p*4+1]=warmth;
        }
      }
    }
  }
  for(let j=0;j<W*H*.175;j++){
    const x=random()*(W-1),y=random()*(H-1);
    const r=1.05+2.82*random()**4.05 + (random()<.029?random()*3.9:0);
    let tone=random(), warm=random();
    grain(x,y,r*(1+.38*random()),r*(.6+.44*random()),r*(.30+.76*random()),random()*Math.PI,Math.min(255,3+tone**1.36*269),255*warm);
  }
  // Occasional pale shell chips in the same regions as the reference.
  for(let [u,v,r,t] of [[1086,475,16,.54],[1498,168,17,.05],[915,170,10,.24],[582,733,19,.13],[130,763,9,.4],[194,311,8,.3],[485,105,9,.28],[955,203,9,.21],[1036,100,7,.23],[1311,352,9,.4]]){
    let f=1/(1+(v-470.25)*cs/(pitch*distance));
    grain(W/2+(u-836)*f/step,((v-470.25)*f/pitch-startZ)/step,r,r*.57,r*.56,t,255,38);
  }
  // A pair of horizons from the low sun. One step toward the light is (+1,-1).
  const horizon1=new Float32Array(W), horizon2=new Float32Array(W);
  horizon1.fill(-1000);horizon2.fill(-1000);
  for(let y=0;y<H;y++){
    for(let x=0;x<W-1;x++){
      const p=y*W+x;
      const h=top[p],a=horizon1[x+1]-.237*step,b=horizon2[x+1]-.352*step;
      horizon1[x]=Math.max(a,h); horizon2[x]=Math.max(b,h);
      tint[p*4+3]=255*(.48*clamp(.63+(h-a)*.82)+.52*clamp(.7+(h-b)*.73));
    }
  }
  // Multi-scale valley occlusion. Keep track walls darker without painting in a shadow.
  for(let y=0;y<H;y++){
    for(let x=0;x<W;x++){
      const p=y*W+x, h=top[p];
      let shade=0;
      if(y>=96&&x>=96&&x<W-96&&y<H-96){
        for(let r=3;r<=96;r*=2){
          const z=W*r;
          let s=Math.max(0,top[p+r]-h)+Math.max(0,top[p-r]-h)
              + Math.max(0,top[p+z]-h)+Math.max(0,top[p-z]-h);
          shade+=s/(4*r);
        }
      }
      const i=4*p;
      let ao=Math.exp(-shade*.58);
      const X=(x-W/2)*step,Z=startZ+y*step, f=1/(1-Z*cs/distance), u=836+X*f,v=470.25+Z*pitch*f;
      // Broad soft shading from high spots and hollows.
      ao*=1-.47*clamp((-h-8)*.023);
      tint[i+2]=255*ao;
      let light=1+.55*clamp(h/24)-.38*clamp(-h/29);
      light+=.23*noise(X/118,Z/118)+.21*noise(X/386,Z/386);
      light*=1.-.23*clamp((v-500)/150);
      light+=1.30*hill(u,v,333,317,175,31,.24)+.89*hill(u,v,546,241,140,39,.12);
      light+=.83*hill(u,v,189,139,255,42,-.01)+.49*hill(u,v,562,69,95,63,.2);
      tint[i+3]=Math.min(255,tint[i+3]*light*.38);
    }
  }
  return {top,tint};
}
function render(){
  const t=performance.now();
  const renderer=new THREE.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true});
  const w=2048, h=Math.round(w*9/16);
  renderer.setSize(w,h,false);
  function texture(data,format,type) {
    const tex=new THREE.DataTexture(data,W,H,format,type);
    tex.magFilter=tex.minFilter=THREE.NearestFilter;
    tex.needsUpdate=true;
    return tex;
  }
  const {top,tint}=makeSurface();
  console.log('Surface built in',Math.round(performance.now()-t),'ms');
  const eye=new THREE.PerspectiveCamera(2*Math.atan(470.25/distance)*180/Math.PI,16/9,2000,9000);
  eye.position.set(0,distance*pitch,distance*cs);
  eye.lookAt(0,0,0);
  const scene=new THREE.Scene();
  // Reuse one indexed 128x128 patch across the full height field.
  const tile=new THREE.PlaneGeometry(1,1,128,128);
  const terrain=new THREE.InstancedBufferGeometry();
  terrain.setIndex(tile.index);
  terrain.setAttribute('position',tile.attributes.position);
  terrain.instanceCount=W*H/(128*128);
  const sand=new THREE.Mesh(terrain,new THREE.ShaderMaterial({
    uniforms:{
      elevation:{value:texture(top,THREE.RedFormat,THREE.FloatType)},
      mineral:{value:texture(tint,THREE.RGBAFormat,THREE.UnsignedByteType)},
      cell:{value:step}, start:{value:startZ}
    },
    vertexShader:`
      uniform highp sampler2D elevation;
      uniform highp sampler2D mineral;
      uniform float cell,start;
      varying vec4 mat;
      varying vec3 n;
      varying vec3 toEye;
      float ht(ivec2 p){ return texelFetch(elevation,p,0).r; }
      void main(){
        ivec2 sz=textureSize(elevation,0);
        int tiles=sz.x/128;
        ivec2 p=ivec2(gl_InstanceID%tiles,gl_InstanceID/tiles)*128
              +ivec2(gl_VertexID%129,gl_VertexID/129);
        p=min(p,sz-1);
        vec3 pos=vec3(float(p.x-sz.x/2)*cell,ht(p),start+float(p.y)*cell);
        const ivec2 x=ivec2(1,0), z=ivec2(0,1);
        n=vec3(ht(p-x)-ht(p+x),cell*2.,ht(p-z)-ht(p+z));
        mat=texelFetch(mineral,p,0);
        toEye=cameraPosition-pos;
        gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);
      }`,
    fragmentShader:`
      varying vec4 mat;
      varying vec3 n;
      varying vec3 toEye;
      void main(){
        vec3 V=normalize(toEye), L=normalize(vec3(1.,.29,-1.));
        vec3 N=normalize(n);
        float albedo=.23+1.74*mat.r;
        float warm=mat.g-.5, ao=mat.b;
        float light=max(0.,dot(N,L));
        vec3 base=vec3(1.+.26*warm,.94-.4*warm,.87-.86*warm)*albedo;
        vec3 sky=vec3(.069,.071,.068)*pow(ao,1.32)+vec3(.005,.0015,.0004);
        vec3 sun=vec3(2.22,.70,.233);
        float sunVis=mat.a/.38; float sunlit=sunVis*(.069+1.04*light);
        vec3 H=normalize(L+V);
        float micro=pow(max(0.,dot(N,H)),116.);
        float glint=5.8*micro*sunVis*pow(mat.r,1.3);
        float sparkle=pow(smoothstep(.68,1.,mat.r),4.)*pow(smoothstep(.43,.90,light),2.);
        vec3 rgb=vec3(1.4,.99,.57)*sparkle*sunVis+base*(sky+sun*sunlit*ao)+vec3(1.,.66,.39)*glint+pow(mat.r,6.)*sunVis*vec3(.51,.32,.23);
        gl_FragColor=vec4(sqrt(rgb*.45),clamp((toEye.z-3500.)/3200.,0.,1.));
      }`, blending:THREE.NoBlending
  }));
  sand.frustumCulled=false;
  scene.add(sand);
  const scale=Math.min(1.48,renderer.capabilities.maxTextureSize/w);
  const target=new THREE.WebGLRenderTarget(Math.floor(w*scale),Math.floor(h*scale));
  renderer.setRenderTarget(target);
  renderer.render(scene,eye);
  const triangles=renderer.info.render.triangles;
  renderer.setRenderTarget(null);
  const view=new THREE.Scene(), lens=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  const uniforms={raw:{value:target.texture},focus:{value:0}};
  view.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({
    uniforms, depthWrite:false,depthTest:false,blending:THREE.NoBlending,
    vertexShader:`
      varying vec2 coord;
      void main(){coord=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
      varying vec2 coord;
      uniform sampler2D raw;
      uniform float focus;
      float rand(vec2 p) {
        vec3 t=fract(vec3(p.xyx)*.1031);
        t+=dot(t,t.yzx+33.33);
        return fract((t.x+t.y)*t.z);
      }
      void main(){
        vec2 p=coord;
        float a=texture2D(raw,p).a;
        float radius=.52+abs(a-focus)*(a>focus?5.4:13.8);
        float rnd=rand(gl_FragCoord.xy);
        float angle=6.283185*rnd;
        vec2 d=vec2(cos(angle),sin(angle));
        vec3 sum=vec3(0.);
        const int samples=52;
        for(int i=0;i<samples;i++){
          vec2 offset=d*radius*sqrt((float(i)+.5)/float(samples))/vec2(1672.,940.5);
          vec3 s=texture2D(raw,p+offset).rgb;
          sum+=s*s;
          d=mat2(-.73736888,.67549029,-.67549029,-.73736888)*d;
        }
        vec3 c=sum/(.45*float(samples));
        c=c/(1.+c*vec3(.60,.72,.73));
        vec3 color=pow(c,vec3(1./2.2));
        gl_FragColor=vec4(color+(rnd-.5)*.009,1.);
      }`
  })));
  // Focus changes use the offscreen depth and radiance. The mesh does not need to be redrawn.
  let point=.352;
  function refocus(y){
    point=clamp(y);
    let v=point*940.5-470.25, depth=v/(pitch+v*cs/distance);
    uniforms.focus.value=(distance*cs-depth-3500)/3200;
    renderer.render(view,lens);
  }
  refocus(point);
  terrain.dispose(); tile.dispose();
  sand.material.uniforms.elevation.value.dispose();
  sand.material.uniforms.mineral.value.dispose();
  sand.material.dispose();
  scene.remove(sand);
  canvas.addEventListener('pointerdown',e=>{
    const r=canvas.getBoundingClientRect();refocus((e.clientY-r.top)/r.height);
  });
  canvas.ondblclick=()=>refocus(.352);
  window.onkeydown=e=>{
    if(e.key.toLowerCase()==='r')refocus(.352);
    if(e.key==='ArrowUp')refocus(point-.04);
    if(e.key==='ArrowDown')refocus(point+.04);
  };
  message.hidden=true;
  console.log('Three.js r'+THREE.REVISION,'triangles',triangles,'output',w,h,'ms to submit',Math.round(performance.now()-t));
  window.completeStudy=true;
}
requestAnimationFrame(()=>{try{render()}catch(e){window.failStudy=true;message.textContent='Unable to render this study. Please open it in a WebGL 2 browser.';console.error(e);}});
