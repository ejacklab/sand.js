"""Each case starts from the verified Study 01 page."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
PBR = HERE.parent/"d3-02-pbr"
sys.path.extend([str(D3), str(PBR)])
from experiment import study
from modules import d3_08_glints
from modules.common import replace_once

MICRO = "float micro=pow(max(0.,dot(N,H)),116.);"
SPARK = "vec3(1.4,.99,.57)*sparkle*sunVis+"
PALE = "+pow(mat.r,6.)*sunVis*vec3(.51,.32,.23)"
MAIN = ("original","off","probe","ellipse","quad","facets")
CONTROLS = ("original","off","noSpark","noPale","plain","probe")

ELLIPSE = """vec3 dx=dFdx(N-H), dy=dFdy(N-H), r=N-H;
        float k=116./12.;
        float a=1.+k*dot(dx,dx), b=k*dot(dx,dy), c=1.+k*dot(dy,dy);
        float det=max(a*c-b*b,1.);
        vec2 z=vec2(dot(dx,r),dot(dy,r));
        float d2=dot(r,r)-k*dot(z,vec2(c*z.x-b*z.y,a*z.y-b*z.x))/det;
        float micro=exp(-58.*max(d2,0.))*inversesqrt(det);"""

QUAD = """vec3 nx=dFdx(n), ny=dFdy(n), hx=dFdx(H), hy=dFdy(H);
        float sx=dFdx(sunVis), sy=dFdy(sunVis), mx=dFdx(mat.r), my=dFdy(mat.r);
        float glint=0.;
        for(int i=0;i<4;++i){
          float x=(i%2==0 ? -.25 : .25), y=(i<2 ? -.25 : .25);
          vec3 nf=normalize(n+nx*x+ny*y);
          vec3 hf=normalize(H+hx*x+hy*y);
          float lit=clamp(sunVis+sx*x+sy*y,0.,1./.38);
          glint+=1.45*pow(max(dot(nf,hf),0.),116.)*lit*pow(clamp(mat.r+mx*x+my*y,0.,1.),1.3);
        }"""

FACETS = """float p=pow(clamp(dot(N,H),0.,1.),116.);
        vec2 cellXZ=floor((cameraPosition-toEye).xz/2.26);
        vec3 hash3=fract(cellXZ.xyx*vec3(.1031,.1030,.0973));
        hash3+=dot(hash3,hash3.yzx+33.33);
        vec4 draws=fract((hash3.xxyz+hash3.yzzx)*hash3.zyxy+vec4(.13,.41,.73,.93));
        float fraction=dot(1.-step(vec4(p),draws),vec4(.25));
        float micro=mix(fraction,p,smoothstep(3900.,8100.,length(toEye)));"""

GLINT = "float glint=5.8*micro*sunVis*pow(mat.r,1.3);"


def source(name):
    js,_ = study()
    if name == "original":
        return js
    if name == "probe":
        return d3_08_glints.apply(js,1.)
    if name in ("off","noSpark","noPale","plain"):
        for key,term,repl in [("off",GLINT,"float glint=0.;"),("noSpark",SPARK,""),("noPale",PALE,"")]:
            if name in ("plain",key):
                js = replace_once(js,term,repl)
        return js
    if name == "limited":
        return replace_once(js,MICRO,ELLIPSE+"\n        micro=min(micro,pow(max(0.,dot(N,H)),116.));")
    if name == "quad":
        return replace_once(replace_once(js,MICRO,""),GLINT,QUAD)
    return replace_once(js,MICRO,{"ellipse":ELLIPSE,"facets":FACETS}[name])


if __name__ == "__main__":
    name, dest = sys.argv[1:]
    js,page = study()
    with Path(dest).open("x") as stream:
        stream.write(page.replace(js,source(name),1))
