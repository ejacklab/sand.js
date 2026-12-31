"""Replay the display end of the lens on identical pre-curve samples."""
import ctypes as ct
import json
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
from PIL import Image
from storage import mesa,replay
from operators import glsl,tone

Y=np.array([.2126,.7152,.0722])
VERTEX='''void main(){
  gl_Position=vec4(gl_VertexID==1 ? 3. : -1., gl_VertexID==2 ? 3. : -1.,0.,1.);
}'''


def match(name, samples, target):
    lo,hi=-5.,5.
    for _ in range(20):
        ev=(lo+hi)*.5
        c=tone(name,samples[:,:3]*2**ev)
        rgb=np.clip(c**(1/2.2)+(samples[:,3:4]-.5)*.009,0,1)
        if (rgb@Y).mean()*255<target:
            lo=ev
        else:
            hi=ev
    return ev


def render(path,name):
    data=np.load(path.parent/'plain/linear-lens.npy')
    goal=float((np.array(Image.open(path.parent/'plain/byte.png'))@Y).mean())
    ev=match(name,data[::8,::8].reshape(-1,4).astype(float),goal)
    gl=mesa()
    h,w=data.shape[:2]
    frame,_=replay.target(gl,(w,h),False)
    tex=replay.texture(gl,1,1)
    gl.glTexImage2D(replay.TEXTURE,0,0x8814,w,h,0,replay.RGBA,0x1406,ct.c_void_p(data.ctypes.data))
    gl.glBindFramebuffer(replay.FRAME,frame)
    gl.glBindVertexArray(replay.object_id(gl.glGenVertexArrays))
    gl.glViewport(0,0,w,h)
    header='''uniform highp sampler2D raw;
    uniform highp float exposure;
    '''+glsl(name)+'''
    void main(){
      vec4 v=texelFetch(raw,ivec2(gl_FragCoord.xy),0);
      vec3 c=tone(v.rgb*exposure);
      vec3 color=pow(c,vec3(1./2.2));
      gl_FragColor=vec4(color+(v.a-.5)*.009,1.);
    }'''
    pid=replay.program(gl,VERTEX,header)
    gl.glUseProgram(pid)
    output=np.empty((h,w,4),'uint8')
    stats={}
    for tag,stop in [('fixed',0.),('matched',ev),('high',2.),('low',-2.)]:
        gl.glUniform1f(gl.glGetUniformLocation(pid,b'exposure'),ct.c_float(2**stop))
        ms=[]
        for _ in range(6 if tag=='fixed' else 1):
            start=perf_counter()
            gl.glDrawArrays(4,0,3)
            gl.glFinish()
            ms.append(round(1000*(perf_counter()-start),4))
        # Data were uploaded in top-first order. Keep that order on readback.
        gl.glReadPixels(0,0,w,h,replay.RGBA,replay.BYTE,ct.c_void_p(output.ctypes.data))
        replay.check(gl)
        rgb=output[:,:,:3]
        a=data[::8,::8].astype(float)
        ref=np.clip(tone(name,a[:,:,:3]*2**stop)**(1/2.2)+(a[:,:,3:]-.5)*.009,0,1)*255
        err=abs(ref-rgb[::8,::8])
        if not np.isfinite(err).all() or err.max()>1:
            raise ValueError((name,tag,err.max()))
        mean=float((rgb@Y).mean())
        if tag=='matched' and abs(mean-goal)>.5:
            raise ValueError(('Missed brightness match',mean,goal))
        stats[tag]=dict(ev=stop,mean=mean,max_code_error=float(err.max()),ms=ms)
        Image.fromarray(rgb).save(path/(tag+'.png'),compress_level=1)
    (path/'stats.json').write_text(json.dumps(stats,indent=2))


if __name__=='__main__':
    render(Path(sys.argv[1]),sys.argv[2])
