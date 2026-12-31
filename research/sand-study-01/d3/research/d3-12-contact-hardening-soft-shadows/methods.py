"""Isolated JavaScript kernels for the fixed Study sun azimuth."""
CENTER = """
  const line=new Float64Array(W+1).fill(-Infinity), age=new Uint32Array(W+1);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
    const p=y*W+x,h=top[p],a=line[x+1]-step*Math.SQRT2*sn/cs0;
    const n=age[x+1]+1;
    line[x]=Math.max(h,a);
    age[x]=h>=a?0:n;
    const t=(h-a)/(radius*(n*Math.SQRT2*step/cs0+(a-h)*sn));
    result[p]=h-a>=n*Math.SQRT2*step?1:segment(t);
  }
"""

MAP = """
  let lo=Infinity,hi=-Infinity;
  const uSize=W+H-1;
  function depth(p){
    const s=(p%W-Math.floor(p/W))*Math.SQRT1_2;
    return [top[p]/step*cs0-s*sn,s*cs0+top[p]/step*sn];
  }
  for(let p=0;p<top.length;p++){
    const v=depth(p)[0];
    lo=Math.min(lo,v);hi=Math.max(hi,v);
  }
  const rows=Math.ceil(4*(hi-lo))+1;
  const map=new Float32Array(rows*uSize).fill(-Infinity);
  for(let y=1;y<H;y++)for(let x=0;x<W-1;x++){
    const p=y*W+x,[a,d]=depth(p),[b,f]=depth(p+1-W);
    for(let k=Math.ceil(4*(Math.min(a,b)-lo));k<=4*(Math.max(a,b)-lo);k++){
      const i=(x+y)*rows+k;
      map[i]=Math.max(map[i],a===b?Math.max(d,f):d+(f-d)*(lo+k/4-a)/(b-a));
    }
  }
  const offsets=Array.from({length:16},(_,i)=>{
    const r=Math.sqrt((i+.5)/16),a=i*2.39996323;
    return [Math.SQRT2*r*Math.cos(a),4*r*Math.sin(a)];
  });
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){
    const p=y*W+x,[v,d]=depth(p),u=x+y,k=(v-lo)*4;
    function gap(i,j){
      return i<0||i>=uSize||j<0||j>=rows?-Infinity:map[i*rows+j]-d;
    }
    let sum=0,count=0;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
      const g=gap(u+i,Math.round(k)+j);
      if(g>.75){sum+=g;count++;}
    }
    let light=1;
    if(count){
      const size=radius*sum/count;
      for(const [du,dv] of offsets)
        if(gap(u+Math.round(size*du),Math.round(k+size*dv))>.75) light-=1/16;
    }
    result[p]=light;
  }
"""

SLICES = """
  let ceiling=-Infinity,floorHeight=Infinity;
  for(const h of top){ceiling=Math.max(h,ceiling);floorHeight=Math.min(h,floorHeight);}
  for(let k=0;k<K;k++){
    const s=(2*k+1)/K-1,weight=segment(s+1/K)-segment(s-1/K);
    const span=Math.sqrt(1-s*s)*radius;
    const phi=Math.atan(s*radius/cs0)-Math.PI/4;
    const dx=Math.cos(phi),dy=Math.sin(phi);
    const high=(sn+cs0*span)/(cs0-sn*span),low=(sn-cs0*span)/(cs0+sn*span);
    // Ordered crossings of grid lines and triangle diagonals.
    const events=[];
    for(const rate of [dx,-dy,Math.abs(dx+dy)])
      for(let j=1;j<rate*(W+H) && j/rate*low*step<=ceiling-floorHeight;j++)
        events.push(j/rate);
    events.sort((a,b)=>a-b);
    const path=[];
    for(const t of events){
      if(path.length && t-path[path.length-1].t<1e-9)continue;
      const a=t*dx,b=t*dy;
      const ix=Math.abs(a-Math.round(a))<1e-9,iy=Math.abs(b-Math.round(b))<1e-9;
      const x=ix?Math.round(a):Math.floor(a);
      // Stride 1-W goes right and up. Start a diagonal at its larger y.
      const y=iy?Math.round(b):(ix?Math.floor(b):Math.ceil(b));
      path.push({t,x,y,i:x+W*y,stride:ix?(iy?0:W):(iy?1:1-W),f:ix?(iy?0:b-y):a-x,d:t*step});
    }
    for(let y=0;y<H;y++)for(let x=0;x<W;x++){
      const p=y*W+x;
      if(select && !select[p])continue;
      const h=top[p];
      let slope=low;
      for(let j=0;j<path.length;j++){
        const q=path[j];
        if(x+q.x>=W-(q.stride===1||q.stride<0?1:0)||y+q.y<(q.stride<0?1:0)||h+slope*q.d>=ceiling)break;
        const i=p+q.i,z=top[i]+q.f*(top[i+q.stride]-top[i]);
        slope=Math.max(slope,(z-h)/q.d);
        if(slope>=high)break;
      }
      result[p]+=weight*clamp(.5+.5*(sn-cs0*slope)/(span*(cs0+sn*slope)));
    }
  }
"""

REFINE = """
  const select=new Uint8Array(W*H);
  for(let p=0;p<result.length;p++){
    const v=result[p];
    if((v>0&&v<1)||v!==result[p-1]||v!==result[p+1]||v!==result[p-W]||v!==result[p+W])
      select[p]=1;
  }
  for(let p=0;p<result.length;p++)if(select[p])result[p]=0;
"""


def scan(name,e,r):
    import math
    if not 0<r<e<1.4:
        raise ValueError('Require a low light above the horizon')
    if name in ('disk5','adaptive'):
        # The five slice centers span s = -0.8 ... 0.8. Traversal assumes
        # positive dx and -dy and a finite, forward upper elevation slope.
        if e+r >= math.pi/2 or .8*math.tan(r) >= math.cos(e):
            raise ValueError('Slices must stay below zenith and travel toward +x and -y')
    header = f"""
  const sn={math.sin(e)},cs0={math.cos(e)},radius={math.tan(r)};
  const result=new Float32Array(W*H);
  function segment(t){{
    return t<=-1?0:t>=1?1:.5+(Math.asin(t)+t*Math.sqrt(1-t*t))/Math.PI;
  }}
"""
    kernels = dict(hard=CENTER.replace('segment(t)','Number(h>=a)'),center=CENTER,pcss=MAP,
                   disk5='  const K=5,select=null;'+SLICES,
                   adaptive=CENTER+REFINE+'  const K=5;'+SLICES)
    return header+kernels[name]+"""
  for(let p=0;p<W*H;p++){
      const visibility=clamp(result[p]);
      tint[p*4+3]=255*visibility;
  }
"""
