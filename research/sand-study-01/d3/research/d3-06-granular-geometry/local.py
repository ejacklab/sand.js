"""Separate SRR follow-up at distance 1100. Original angular framing and seed."""
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from srr import run_group, prepare_review

from measure import rgb, frame, CENTER, mean
from run import jobs_for, study, replace_once, save, sha, verified
from variants import mixed


def script(factor, stamps, use_mixed=False):
    source = study()[0]
    if use_mixed:
        source = mixed(source)
    dz = -4300*(1-.4**2)**.5
    for a, b in [
        ("16/9,2000,9000", "16/9,100,18000"),
        ("0,distance*pitch,distance*cs", "0,1100*pitch,1100*cs"),
        ("toEye.z-3500.", f"toEye.z-({dz:.10f})-3500."),
        ("(distance*cs-depth-3500)", "(distance*cs-3500)"),
    ]:
        source = replace_once(source, a, b)
    if factor == 1:
        return source
    start = "function grain(x,y,rx,ry,rz,angle,albedo,warmth) {"
    source = replace_once(source, start, """
  const F=FACTOR, reStamp=STAMPS, offX=W/2-W/(2*F), offZ=1504-H/(2*F);
  const fine=new Float32Array(W*H), color=new Uint8Array(W*H*4);
  function interpolate(){
    for(let j=0;j<H;j++)for(let i=0;i<W;i++){
      const x=offX+i/F,z=offZ+j/F,p=i+j*W,k=Math.floor(z)*W+Math.floor(x);
      const a=x%1,b=z%1,h=Math.max(0,a+b-1);
      fine[p]=(1-a-b+h)*top[k]+(a-h)*top[k+1]+(b-h)*top[k+W]+h*top[k+W+1];
      for(let m=0;m<2;m++){
        const s=k*4+m;
        color[4*p+m]=Math.round((1-a-b+h)*tint[s]+(a-h)*tint[s+4]
                      +(b-h)*tint[s+4*W]+h*tint[s+4*W+4]);
      }
    }
  }
  if(reStamp)interpolate();
  """.replace("FACTOR", str(factor)).replace("STAMPS", str(stamps).lower())+start)
    anchor = "const c1=c/rx, s1=s/rx,c2=c/ry,s2=s/ry;"
    source = replace_once(source, anchor, anchor+"""
    if(reStamp && x+L>=offX && x-L<offX+W/F && y+L>=offZ && y-L<offZ+H/F){
      for(let j=Math.max(0,Math.ceil((y-L-offZ)*F));j<H && j<=(y+L-offZ)*F;j++){
        for(let i=Math.max(0,Math.ceil((x-L-offX)*F));i<W && i<=(x+L-offX)*F;i++){
          const dx=offX+i/F-x,dz=offZ+j/F-y;
          const d=1-square(dx*c1+dz*s1)-square(dz*c2-dx*s2);
          if(d<=0)continue;
          const p=j*W+i,h=orig+rz*(Math.sqrt(d)*.76+d*.24);
          if(h>fine[p]){fine[p]=h;color[p*4]=albedo;color[p*4+1]=warmth;}
        }
      }
    }""")
    if use_mixed:
        # Share the native stamp's cut flag and plane parameters. Use precisely
        # its cap equation at fine sample offsets, without drawing new jitter.
        start = source.index("let cap=Math.sqrt(d)")
        stop = source.index("const p=j*W+i, h=orig+rz*cap", start)
        cut = source[start:stop].replace("(i-x)", "dx").replace("(j-y)", "dz")
        source = replace_once(source, "const p=j*W+i,h=orig+rz*(Math.sqrt(d)*.76+d*.24);",
                              cut+"const p=j*W+i,h=orig+rz*cap;")
    anchor = "const horizon1=new Float32Array(W), horizon2=new Float32Array(W);"
    source = replace_once(source, anchor, """
  if(!reStamp)interpolate();
  else for(let j=0;j<H;j+=F)for(let i=0;i<W;i+=F){
    const p=j*W+i,k=(offZ+j/F)*W+offX+i/F;
    fine[p]=top[k]; color[p*4]=tint[k*4]; color[p*4+1]=tint[k*4+1];
  }
  top.set(fine);tint.set(color);
  const rows1=new Float32Array(W*F),rows2=new Float32Array(W*F);
  const horizon1=rows1,horizon2=rows2;""")
    # One horizon per phase. Preserve physical tap offsets for shadows and AO.
    for a,b in [
        ("x<W-1;x++","x<W-F;x++"),
        ("horizon1[x+1]","horizon1[(y%F)*W+x+F]"),
        ("horizon2[x+1]","horizon2[(y%F)*W+x+F]"),
        ("horizon1[x]","horizon1[(y%F)*W+x]"),
        ("horizon2[x]","horizon2[(y%F)*W+x]"),
        ("y>=96&&x>=96&&x<W-96&&y<H-96","y>=96*F&&x>=96*F&&x<W-96*F&&y<H-96*F"),
        ("const z=W*r;","const z=W*r*F;"),
        ("top[p+r]","top[p+r*F]"), ("top[p-r]","top[p-r*F]"),
        ("const X=(x-W/2)*step,Z=startZ+y*step","const X=(x-W/2)*step/F,Z=startZ+(offZ+y/F)*step"),
        ("return {top,tint};","return {top,tint,F,offZ};"),
        ("const {top,tint}=makeSurface();","const {top,tint,F,offZ}=makeSurface();"),
        ("cell:{value:step}, start:{value:startZ}","cell:{value:step/F}, start:{value:startZ+offZ*step}"),
    ]:
        source = replace_once(source,a,b)
    return source


def run(out, reference):
    os.environ["MESA_SHADER_CACHE_DISABLE"] = "true"
    jobs = {}
    for factor, mode in [(1,"native"),(2,"linear"),(2,"caps"),(4,"linear"),(4,"caps"),
                         (1,"mixed"),(2,"mixed")]:
        name = mode+str(factor)
        folder = out/name
        folder.mkdir(exist_ok=True, parents=True)
        # Reuse the primary jobs' environment fingerprints and checker.
        module, obs = next(iter(jobs_for(out, ["original"], [83704216]).values()))
        data = script(factor, mode in ("caps","mixed"), mode=="mixed").encode()
        save(folder/"study.js", data)
        obs.update(js=sha(data), path=str(folder), sweep=0, samples=0)
        jobs[name] = module, obs
    records = {}
    base = rgb(reference)
    report = {}
    images = {}
    for name, job in jobs.items():
        records.update(run_group(out, {name: job}, max_workers=1))
        for key, digest in records[name].result.items():
            verified(out/name/key, digest)
        image = rgb(out/name/"study.png")
        if name == "native1":
            np.testing.assert_array_equal(image, base)
        if name == "mixed1":
            np.testing.assert_array_equal(image, rgb(reference.parents[1]/"mixed_83704216"/"near.png"))
        images[name] = image[CENTER]
        row = frame(image, base)
        report[name] = {k:v for k,v in row.items() if k.startswith("center_")}
        report[name]["sha256"] = records[name].result["study.png"]
        print(name, report[name], flush=True)
    print(prepare_review(out,"local",records,required=set(jobs),
                         instructions="Compare central crops at 1100 against LOCAL.md."))
    sheet = Image.new("RGB", (1100, len(images)*190), "#1C2125")
    draw = ImageDraw.Draw(sheet)
    for i, (name, center) in enumerate(images.items()):
        draw.text((12, i*190+80), name, font=ImageFont.load_default(size=21))
        for j, x in enumerate((0, 408)):
            patch = center[90:270,x:x+312]
            sheet.paste(Image.fromarray(patch.astype("uint8")), (135+j*320, i*190+5))
        inset = center[150:210,308:412]
        sheet.paste(Image.fromarray(inset.astype("uint8")).resize((312,180), Image.Resampling.NEAREST),
                    (775, i*190+5))
        if name.startswith("caps"):
            report[name]["mae_vs_linear"] = mean(np.abs(center-images["linear"+name[-1]]))
    for baseline in ("mixed1", "caps2"):
        report["mixed2"]["mae_vs_"+baseline] = mean(np.abs(images["mixed2"]-images[baseline]))
    sheet.save(out/"local.webp",lossless=True)
    (out/"local.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
