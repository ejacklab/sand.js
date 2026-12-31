"""Sample seven low-sun elevations along the original azimuth. Check penumbra continuity and contact contrast. This is a 1D sun approximation."""
from .common import replace_once


def apply(source: str, amount: float) -> str:
    start = '  // A pair of horizons from the low sun.'
    end = '  // Multi-scale valley occlusion.'
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("Unknown horizon sweep")
    original = source[source.index(start):source.index(end)]
    # Keep both endpoint responses, then blend in a normalized trapezoidal integral.
    return replace_once(source, original, f'''  // Average seven elevations across the same low-sun interval.
  const horizons=Array.from({{length:7}},()=>new Float32Array(W).fill(-1000));
  for(let y=0;y<H;y++){{
    for(let x=0;x<W-1;x++){{
      const p=y*W+x, h=top[p];
      let pair=0, integral=0;
      for(let k=0;k<=6;k++){{
        const f=k/6, ray=horizons[k], a=ray[x+1]-(.237+.115*f)*step;
        ray[x]=Math.max(a,h);
        const vis=clamp(.63+.07*f+(h-a)*(.82-.09*f));
        if(k===0) pair+=.48*vis;
        if(k===6) pair+=.52*vis;
        integral+=(k===0||k===6 ? .5 : 1)*vis;
      }}
      tint[p*4+3]=255*(pair+{amount}*(integral/6-pair));
    }}
  }}
''')
