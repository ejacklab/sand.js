"""Integrated WebGL2 variant with paired encoder/decoder fallback."""
import json
from pathlib import Path
import subprocess
import sys
from srr import run_group,prepare_review
from storage import HERE,experiment,replace_once
from operators import glsl
from capture import environment,frame,sha,metrics
from checks import verified

GATE="""const gl=renderer.getContext();
  const scale=Math.min(1.48,renderer.capabilities.maxTextureSize/w);
  const tw=Math.floor(w*scale), th=Math.floor(h*scale);
  let hdr=renderer.extensions.has('EXT_color_buffer_float');
  let target;
  if(hdr){
    target=new THREE.WebGLRenderTarget(tw,th,{type:THREE.HalfFloatType ?? 1016});
    renderer.setRenderTarget(target);
    hdr=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE
        && gl.getParameter(gl.RED_BITS)===16
        && gl.getFramebufferAttachmentParameter(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,
              gl.FRAMEBUFFER_ATTACHMENT_COMPONENT_TYPE)===gl.FLOAT;
    renderer.setRenderTarget(null);
    if(!hdr)target.dispose();
  }
  if(!hdr)target=new THREE.WebGLRenderTarget(tw,th);
"""


def script(name='partial', force=False, audit=False):
    src=experiment.study()[0]
    src=replace_once(src,'''const scale=Math.min(1.48,renderer.capabilities.maxTextureSize/w);
  const target=new THREE.WebGLRenderTarget(Math.floor(w*scale),Math.floor(h*scale));''','')
    gate=GATE
    if force:
        gate=replace_once(gate,"renderer.extensions.has('EXT_color_buffer_float')",'false')
    if audit:
        gate+="  if(hdr!=="+str(not force).lower()+")throw Error('Wrong test branch');\n  "
    src=replace_once(src,'const {top,tint}=makeSurface();',gate+'const {top,tint}=makeSurface();')
    for old,new in [('sqrt(rgb*.45)','max(rgb,vec3(0.))'),('sum+=s*s;', 'sum+=s;'),
                    ('sum/(.45*float(samples))','sum/float(samples)'),
                    ('c=c/(1.+c*vec3(.60,.72,.73));','c=tone(c);'),
                    ('uniform sampler2D raw;', 'uniform highp sampler2D raw;\n'+glsl(name))]:
        src=replace_once(src,old,'${hdr ? '+json.dumps(new)+' : '+json.dumps(old)+'}')
    return src


def check(obs):
    path=Path(obs['path'])
    html=verified(path,obs['html']).decode()
    subprocess.run(['node','--check'],input=html.split('<script>')[-1].split('</script>')[0].encode(),check=True)
    png,seconds=frame(html,obs['runtime'])
    path.with_suffix('.png').write_bytes(png)
    baseline=(HERE.parents[2]/'Sand-Study-01.png').read_bytes()
    return dict(png=sha(png),seconds=seconds,**metrics(png,baseline))


if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    js,page=experiment.study()
    jobs={}
    for name in ['supported','forced','knee','probe']:
        effective=script(name if name in ('probe','knee') else 'partial',force=name=='forced',audit=True)
        html=page.replace(js,effective).encode()
        path=out/(name+'.html')
        path.write_bytes(html)
        jobs[name]=(sys.modules[__name__],dict(path=str(path),html=sha(html),runtime=environment()))
    result=run_group(out,jobs,max_workers=1)
    for name,e in result.items():
        verified(out/(name+'.png'),e.result['png'])
    print(prepare_review(out,'capability',result,required=set(jobs),
                         instructions='Check forced byte identity and compare integrated HDR with offline native.'))
    (out/'capability.json').write_text(json.dumps({k:v.result for k,v in result.items()},indent=2))
