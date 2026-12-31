"""Test whether sunlit dust reveals shadow structure above the sand.

Integrate single scattering through a low dust layer in eight steps.
Three elevation checks per step approximate visibility toward the low sun.
The coarse ray march may miss small occluders and omits multiple scattering.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    source = replace_once(source, """varying vec3 toEye;
      void main(){""", """varying vec3 toEye;
      uniform highp sampler2D elevation;
      uniform float cell,start;
      float dustLight(vec3 point,vec3 L){
        vec2 size=vec2(textureSize(elevation,0));
        float light=1.;
        for(int j=0;j<3;j++){
          vec3 q=point+L*(j==0?12.:(j==1?42.:120.));
          vec2 uv=(vec2(size.x*.5,0.)+vec2(q.x,q.z-start)/cell+.5)/size;
          float height=texture2D(elevation,uv).r;
          light*=smoothstep(-2.,2.,q.y-height);
        }
        return light;
      }
      void main(){""")
    output = "gl_FragColor=vec4(sqrt(rgb*.45),"
    return replace_once(source, output, f"""// Integrate from the receiver toward the camera through sunlit dust.
        vec3 surface=cameraPosition-toEye;
        float ds=max(0.,50.-surface.y)/(8.*V.y);
        const float g=.35;
        float phase=(1.-g*g)/(12.56637*pow(1.+g*g-2.*g*dot(-L,V),1.5));
        for(int i=0;i<8;i++){{
          vec3 q=surface+V*((float(i)+.5)*ds);
          float density=1.-smoothstep(0.,50.,q.y);
          float transmission=exp(-float({amount})*.0011*ds*density);
          rgb=mix(sun*phase*dustLight(q,L),rgb,transmission);
        }}
        {output}""")
