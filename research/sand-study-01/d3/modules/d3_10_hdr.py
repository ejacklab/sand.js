"""Hold linear radiance in a half-float target through defocus and adjust highlight roll-off. Check bright grain detail and color."""
from .common import replace_once


def apply(source: str, amount: float) -> str:
    source = replace_once(source, 'const target=new THREE.WebGLRenderTarget(Math.floor(w*scale),Math.floor(h*scale));',
                          '''if (!renderer.extensions.has('EXT_color_buffer_float')) throw Error('Float target unavailable');
  const target=new THREE.WebGLRenderTarget(Math.floor(w*scale),Math.floor(h*scale),{type:THREE.HalfFloatType});''')
    source = replace_once(source, 'sqrt(rgb*.45)', 'max(rgb,vec3(0.))')
    source = replace_once(source, 'sum+=s*s;', 'sum+=s;')
    source = replace_once(source, 'vec3 c=sum/(.45*float(samples));', 'vec3 c=sum/float(samples);')
    return replace_once(source, 'c=c/(1.+c*vec3(.60,.72,.73));',
                        f'c=c/(1.+c*mix(vec3(.60,.72,.73),vec3(1.),{float(amount)}));')
