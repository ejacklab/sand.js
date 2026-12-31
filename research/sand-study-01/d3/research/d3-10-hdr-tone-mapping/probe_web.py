"""Read actual WebGL half-float terrain, retaining the three color maxima."""
from playwright.sync_api import sync_playwright
from storage import experiment,replace_once,d3_10_hdr
import os
import json

from browser import script

def inspect(corrected):
    js,page=experiment.study()
    src=replace_once(script() if corrected else d3_10_hdr.apply(js,1),'const triangles=renderer.info.render.triangles;',"""
  { const gl=renderer.getContext(), w0=target.width, h0=target.height;
  const floating=gl.getFramebufferAttachmentParameter(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,
        gl.FRAMEBUFFER_ATTACHMENT_COMPONENT_TYPE)===gl.FLOAT;
  const values=floating?new Float32Array(w0*h0*4):new Uint8Array(w0*h0*4);
  const divisor=floating?1:255;
  gl.readPixels(0,0,w0,h0,gl.RGBA,floating?gl.FLOAT:gl.UNSIGNED_BYTE,values);
  let peak=0,sum=0,above=0,clipped=0;
  for(let i=0;i<values.length;i+=4){
    const v=Math.max(values[i],values[i+1],values[i+2])/divisor;
    peak=Math.max(peak,v);
    sum+=(values[i]+values[i+1]+values[i+2])/divisor;
    if(v>1)above++;
    if(v>1/.45)clipped++;
  }
  window.reading={floating,exported:THREE.HalfFloatType!==undefined,type:target.texture.type,peak,sum,above,clipped,w0,h0,error:gl.getError(),
    redBits:gl.getParameter(gl.RED_BITS),version:gl.getParameter(gl.VERSION)}; }
  const triangles=renderer.info.render.triangles;""")
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=[
            '--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader',
            '--disable-dev-shm-usage','--ignore-gpu-blocklist'])
        p=b.new_page(offline=True)
        p.on("pageerror", lambda error: print(error, file=__import__("sys").stderr))
        p.set_default_timeout(240000)
        p.set_content(page.replace(js,src))
        p.wait_for_function('window.completeStudy || window.failStudy')
        result=p.evaluate('window.reading')
        assert result and result['error']==0, (result,p.evaluate('document.body.innerText.slice(0,120)'))
        result['browser']=b.version
        b.close()
        return result


if __name__=='__main__':
    print(json.dumps(dict(shipped=inspect(False),corrected=inspect(True)),indent=2))
