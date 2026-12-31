  const mode = null;
  const paths = [], angles = mode === 'rays' ? 24 : 8;
  for(let j=0;j<angles;j++){
    const q = (j+.5)/angles;
    const phi = mode === 'rays' ? j*2.399963229728653+.31 : j*Math.PI/4;
    const path = [];
    for(const r of [1,2,3,6,12,24]){
      const u = r*Math.cos(phi), v = r*Math.sin(phi);
      if(mode === 'rays'){
        // Three corners of the triangle under this point.
        const a = Math.floor(u), b = Math.floor(v);
        const flip = u-a+v-b>1, sign = flip ? -1 : 1;
        const dx = a+Number(flip), dy = b+Number(flip);
        path.push({u,v,offset:dx+W*dy,sign,s:sign*(u-dx),t:sign*(v-dy),
                   rise:r*step*Math.sqrt(1/q-1)});
      }else{
        const dx = Math.round(u), dy = Math.round(v);
        path.push({dx,dy,offset:dx+W*dy,inv:1/(step*Math.hypot(dx,dy))});
      }
    }
    paths.push(path);
  }
  function skyAt(x,y,p,h){
    const edge = x<24 || y<24 || x>=W-24 || y>=H-24;
    let sum = 0;
    for(let j=0;j<angles;j++){
      const path = paths[j];
      let peak = 0;
      for(let k=0;k<path.length;k++){
        const d = path[k];
        if(mode === 'rays'){
          if(edge && (x+d.u<0 || y+d.v<0 || x+d.u>=W-1 || y+d.v>=H-1)) break;
          const i = p+d.offset, z = top[i];
          if(z+d.s*(top[i+d.sign]-z)+d.t*(top[i+W*d.sign]-z)>h+d.rise){
            peak = 1;
            break;
          }
        }else{
          if(edge && (x+d.dx<0 || y+d.dy<0 || x+d.dx>=W || y+d.dy>=H)) break;
          const slope = Math.max(0,(top[p+d.offset]-h)*d.inv);
          if(mode === 'slopes') sum += slope;
          else peak = Math.max(peak,slope);
        }
      }
      if(mode === 'rays') sum += 1-peak;
      if(mode === 'horizon') sum += 1/(1+peak*peak);
    }
    return mode === 'slopes' ? Math.exp(-.58*sum/angles) : sum/angles;
  }
