"""Apply exactly one reversible change to the pinned HTML in memory."""
import math

CULL = """
  // Project all eight corners of each tile's conservative world-space box.
  // Reject only when all corners are outside the SAME clip plane.
  eye.updateMatrixWorld(true);
  const clip=eye.projectionMatrix.clone().multiply(eye.matrixWorldInverse).elements;
  const ids=new Int32Array(terrain.instanceCount);
  let count=0;
  for (let id=0;id<terrain.instanceCount;id++){
    const x0=id%(W/128)*128, z0=Math.floor(id/(W/128))*128;
    const x1=Math.min(W-1,x0+128), z1=Math.min(H-1,z0+128);
    let low=Infinity,high=-Infinity;
    for(let j=z0;j<=z1;j++){
      for(let i=x0;i<=x1;i++){
        const h=top[j*W+i];
        low=Math.min(low,h);
        high=Math.max(high,h);
      }
    }
    let outside=63;
    for(const i of [x0,x1]) for(const j of [z0,z1]) for(const y of [low,high]){
      const x=(i-W/2)*step,z=startZ+j*step;
      const at=k=>clip[k]*x+clip[4+k]*y+clip[8+k]*z+clip[12+k];
      const X=at(0), Y=at(1), Z=at(2), w=at(3)+.01;
      outside &= (X < -w ? 1:0) | (X > w ? 2:0) | (Y < -w ? 4:0) |
        (Y > w ? 8:0) | (Z < -w ? 16:0) | (Z > w ? 32:0);
    }
    if(!outside) ids[count++]=id;
  }
  terrain.instanceCount=count;
  console.log('visible tiles',count);
"""

def swap(html, old, new):
    if html.count(old)!=1:
        raise ValueError('Missing or ambiguous patch anchor: '+old)
    return html.replace(old,new)

def variant(html, spec):
    method=spec['method']
    if method=='baseline':
        return html
    if method=='cull':
        html=swap(html,'  const sand=new THREE.Mesh(terrain,',CULL+'  const sand=new THREE.Mesh(terrain,')
        html=swap(html,'elevation:{value:texture(top,','activeTiles:{value:ids}, elevation:{value:texture(top,')
        html=swap(html,'uniform highp sampler2D elevation;', 'uniform int activeTiles[360]; uniform highp sampler2D elevation;')
        return swap(html,'ivec2 p=ivec2(gl_InstanceID%tiles,gl_InstanceID/tiles)*128',
                    'int tileId=activeTiles[gl_InstanceID]; ivec2 p=ivec2(tileId%tiles,tileId/tiles)*128')
    if method=='scale':
        value=float(spec['value'])
        if not math.isfinite(value) or not 0.5<=value<1.48:
            raise ValueError('Scale must be in [0.5,1.48)')
        return swap(html,'const scale=Math.min(1.48,',f'const scale=Math.min({value},')
    if method=='samples':
        taps=spec['value']
        if type(taps)!=int or not 1<=taps<52:
            raise ValueError('Use an integer from 1 to 51')
        return swap(html,'const int samples=52;',f'const int samples={taps};')
    raise ValueError(method)
