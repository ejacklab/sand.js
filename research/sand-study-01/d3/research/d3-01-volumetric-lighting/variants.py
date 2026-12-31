"""Independent edits of the D3-01 probe. Input is always the original Study 01."""
from modules import d3_01_volumetric
from modules.common import replace_once


# Vertical column remaining above y, in study units. Below zero, density is one.
# With u = 1 - y/50 the transition is 3u² - 2u³. Integrate from u=0.
COLUMN = """float dustColumn(float y){
        float u=clamp(1.-y/50.,0.,1.);
        return max(-y,0.)+50.*u*u*u*(1.-.5*u);
      }
      """


def horizon(source, steps):
    # The light travels one cell up the grid and one to the right for each
    # .29*step rise. Include the cell itself so buried samples stay occluded.
    build = """const horizon=new Float32Array(W*H);
  for(let y=0;y<H;y++){
    for(let x=0;x<W;x++){
      const p=y*W+x;
      horizon[p]=(y===0 || x===W-1) ? top[p]
          : Math.max(top[p],horizon[p-W+1]-.29*step);
    }
  }"""
    anchor = "const {top,tint}=makeSurface();"
    source = replace_once(source, anchor, anchor + "\n  " + build)
    anchor = "cell:{value:step}, start:{value:startZ}"
    source = replace_once(source, anchor, anchor + """,
      dustHorizon:{value:texture(horizon,THREE.RedFormat,THREE.FloatType)}""")
    anchor = "sand.material.dispose();"
    source = replace_once(source, anchor, "sand.material.uniforms.dustHorizon.value.dispose();\n  " + anchor)

    start = "float dustLight(vec3 point,vec3 L){"
    end = "return light;\n      }"
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Unexpected D3-01 visibility function")
    old = source[source.index(start):source.index(end) + len(end)]
    source = replace_once(source, old, """uniform highp sampler2D dustHorizon;
      float dustLight(vec3 point){
        ivec2 size=textureSize(dustHorizon,0);
        vec2 grid=vec2(size.x/2,0)+vec2(point.x,point.z-start)/cell;
        ivec2 p=ivec2(floor(grid+.5));
        if(any(lessThan(p,ivec2(0))) || any(greaterThanEqual(p,size))) return 1.;
        float height=texelFetch(dustHorizon,p,0).r;
        return smoothstep(-2.,2.,point.y-height);
      }""")
    source = replace_once(source, "dustLight(q,L)", "dustLight(q)")
    source = replace_once(source, "/(8.*V.y)", f"/({steps}.*V.y)")
    return replace_once(source, "for(int i=0;i<8;i++)", f"for(int i=0;i<{steps};i++)")


def apply(source, amount, name, steps=8):
    if type(steps) is not int or steps < 1 or (name != "B" and steps != 8):
        raise ValueError("Only B supports varying the positive integer step count")
    if not 0 <= amount <= 1:
        raise ValueError("Expected dust amount in [0, 1]")
    source = d3_01_volumetric.apply(source, float(amount))
    if name == "B":
        return horizon(source, steps)
    anchor = "float dustLight(vec3 point,vec3 L){"
    source = replace_once(source, anchor, COLUMN + anchor)
    if name == "A":
        # Only optical thickness changes. Keep illumination at the midpoint.
        source = replace_once(source, "float density=1.-smoothstep(0.,50.,q.y);",
                              """float halfRise=.5*ds*V.y;
          float column=(dustColumn(q.y-halfRise)-dustColumn(q.y+halfRise))/V.y;""")
        return replace_once(source, ".0011*ds*density", ".0011*column")
    if name == "C":
        # Attenuate the illumination reaching the scatterer, leaving the
        # study's already graded surface and the view integration unchanged.
        return replace_once(source, "rgb=mix(sun*phase*dustLight(q,L),rgb,transmission);",
                            f"""float beam=exp(-float({float(amount)})*.0011*dustColumn(q.y)/L.y);
          rgb=mix(sun*phase*dustLight(q,L)*beam,rgb,transmission);""")
    raise ValueError(f"Unknown D3-01 experiment {name!r}")
