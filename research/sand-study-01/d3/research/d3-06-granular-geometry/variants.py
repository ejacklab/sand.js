"""Independent, single-change D3-06 experiments on the pinned Study 01."""
from modules import d3_06_grain_geometry
from modules.common import replace_once


GRAIN = "function grain(x,y,rx,ry,rz,angle,albedo,warmth) {"
HEIGHT = "const p=j*W+i, h=orig+rz*(Math.sqrt(d)*.76+d*.24)+.23*(random()-.5);"
LOOP = "for(let j=0;j<W*H*.175;j++){"
DRAW = "grain(x,y,r*(1+.38*random()),r*(.6+.44*random()),r*(.30+.76*random()),random()*Math.PI,Math.min(255,3+tone**1.36*269),255*warm);"
CHIPS = "// Occasional pale shell chips in the same regions as the reference."


def shape(source):
    # Scramble the existing jitter state without advancing it. The cut travels
    # with the mark even if its center changes. Plane heights are fractions of rz.
    source = replace_once(source, GRAIN, "let chip=false;\n  " + GRAIN + """
    const bits=Math.imul(seed,0x9e3779b1)>>>0;
    const turn=(bits&255)*Math.PI/128, ca=Math.cos(turn), sa=Math.sin(turn);
    const crown=.74+.24*((bits>>>8)&255)/255;
    const side=.88+.22*((bits>>>16)&255)/255, end=.92+.23*(bits>>>24)/255;""")
    source = replace_once(source, HEIGHT, """let cap=Math.sqrt(d)*.76+d*.24;
        if(!chip){
          const u=(i-x)*c1+(j-y)*s1, v=(j-y)*c2-(i-x)*s2;
          const a=u*ca+v*sa, b=v*ca-u*sa;
          cap=Math.min(cap,crown+.19*a,side-.58*a,end-.57*b);
        }
        const p=j*W+i, h=orig+rz*cap+.23*(random()-.5);""")
    return replace_once(source, CHIPS, "chip=true;\n  " + CHIPS)


INTERIOR = """function interior(x,y){
    return x>=12 && y>=12 && x<W-13 && y<H-13;
  }
  """


# A stamp consumes jitter draws only inside its clipped ellipse. Advance over
# the first footprint to discover the next mark, then replay both in order.
SORT = """let first;
  function place(x,y,rx,ry,rz,angle,albedo,warmth){
    if(!first){
      first={x,y,rx,ry,rz,angle,albedo,warmth,seed};
      const c=Math.cos(angle),s=Math.sin(angle), L=Math.max(rx,ry);
      const c1=c/rx, s1=s/rx,c2=c/ry,s2=s/ry;
      for(let j=Math.max(0,Math.ceil(y-L));j<=Math.min(H-1,Math.floor(y+L));j++){
        for(let i=Math.max(0,Math.ceil(x-L));i<=Math.min(W-1,Math.floor(x+L));i++){
          if(1-square((i-x)*c1+(j-y)*s1)-square((j-y)*c2-(i-x)*s2)>0)random();
        }
      }
      return;
    }
    const a=first, secondSeed=seed;
    let dx=0, dy=0;
    if(interior(a.x,a.y) && interior(x,y)){
      const bias=noise(a.x/96,a.y/96)-noise(x/96,y/96);
      if((a.rx*a.ry-rx*ry)*bias<0){
        dx=Math.floor(x)-Math.floor(a.x);
        dy=Math.floor(y)-Math.floor(a.y);
      }
    }
    seed=a.seed;
    grain(a.x+dx,a.y+dy,a.rx,a.ry,a.rz,a.angle,a.albedo,a.warmth);
    seed=secondSeed;
    grain(x-dx,y-dy,rx,ry,rz,angle,albedo,warmth);
    first=null;
  }
  """


# Accumulate a smooth penalty around each accepted center. Bilinear lookup
# retains subcell position and the alternatives never snap to grid points.
SPACE = """const crowd=new Float32Array(W*H);
  function cost(x,y){
    const i=Math.floor(x), j=Math.floor(y), p=j*W+i, u=x-i, v=y-j;
    return (1-v)*((1-u)*crowd[p]+u*crowd[p+1])
        + v*((1-u)*crowd[p+W]+u*crowd[p+W+1]);
  }
  function place(x,y,rx,ry,rz,angle,albedo,warmth){
    if(interior(x,y)){
      let bx=x, by=y, best=cost(x,y);
      const bits=Math.imul(seed,0x9e3779b1)>>>0;
      for(let k=0;k<3;k++){
        const dx=Math.round(((bits>>>(10*k))&31)*8/31)-4;
        const dy=Math.round(((bits>>>(10*k+5))&31)*8/31)-4;
        if(!interior(x+dx,y+dy))continue;
        const score=cost(x+dx,y+dy)+.015*(dx*dx+dy*dy);
        if(score<best){ bx=x+dx; by=y+dy; best=score; }
      }
      x=bx; y=by;
    }
    for(let j=Math.max(0,Math.ceil(y-2));j<=Math.min(H-1,Math.floor(y+2));j++){
      for(let i=Math.max(0,Math.ceil(x-2));i<=Math.min(W-1,Math.floor(x+2));i++){
        crowd[j*W+i]+=square(Math.max(0,1-.25*(square(i-x)+square(j-y))));
      }
    }
    grain(x,y,rx,ry,rz,angle,albedo,warmth);
  }
  """


def mixed(source):
    # Separate placement and shape hashes. Use a 32-bit integer avalanche
    # before extracting the four cut parameters, without advancing random().
    code = replace_once(shape(source), "const bits=Math.imul(seed,0x9e3779b1)>>>0;", """
    let key=Math.imul(seed^(seed>>>16),0x7feb352d);
    key=Math.imul(key^(key>>>15),0x846ca68b);
    const bits=(key^(key>>>16))>>>0;
    const cut=!chip && rx*ry>=4 && (bits%3)!==0;""")
    return replace_once(code, "if(!chip){", "if(cut){")


def apply(source, name):
    if name == "original":
        return source
    if name == "probe":
        return d3_06_grain_geometry.apply(source, 1)
    if name == "shape":
        return shape(source)
    if name == "mixed":
        return mixed(source)
    if name == "combined":
        return apply(mixed(source), "space")
    if name == "partial":
        return replace_once(apply(source, "sort"), "if((a.rx*a.ry-rx*ry)*bias<0){",
                            "if((a.rx*a.ry-rx*ry)*bias<0 && (secondSeed>>>0)<2576980378){")
    if name == "indexed":
        # A separate schedule by pair ordinal avoids reading the last angle draw.
        code = replace_once(apply(source, "sort"), "let first;", "let first, pair=0;")
        code = replace_once(code, "let dx=0, dy=0;", """let dx=0, dy=0;
    const selected=(Math.imul(++pair,0x9e3779b1)>>>0)<2576980378;""")
        return replace_once(code, "if(interior(a.x,a.y)", "if(selected && interior(a.x,a.y)")
    if name not in ("sort", "space"):
        raise ValueError(f"Unknown D3-06 experiment {name!r}")
    code = SORT if name == "sort" else SPACE
    source = replace_once(source, LOOP, INTERIOR + code + LOOP)
    source = replace_once(source, DRAW, DRAW.replace("grain(", "place("))
    if name == "sort":
        source = replace_once(source, CHIPS, """if(first)throw new Error('Expected paired marks');
  """ + CHIPS)
    return source
