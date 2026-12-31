  // Precompute edge coordinates once. Between two edges the ground is planar.
  const directions = 8, radius = 24;
  const horizons = [];
  for(let j=0;j<directions;j++){
    const angle = 2*Math.PI*j/directions;
    const u = Math.cos(angle), v = Math.sin(angle);
    const distances = new Set();
    for(const s of [Math.abs(u),Math.abs(v),Math.abs(u+v)]){
      for(let i=1;i<=radius*s+1e-9;i++) distances.add(Math.round(i/s*1e9)/1e9);
    }
    const path = [];
    for(const r of distances){
      const a = Math.round(r*u*1e7)/1e7, b = Math.round(r*v*1e7)/1e7;
      const dx = Math.floor(a), dy = Math.floor(b);
      let i = dx+dy*W, k = i, t = 0;
      if(a===dx && b!==dy){ k += W; t = b-dy; }
      if(b===dy && a!==dx){ k++; t = a-dx; }
      if(a!==dx && b!==dy){ i += W; k++; t = a-dx; }
      path.push({a,b,i,k,t,inv:1/(step*r)});
    }
    horizons.push(path);
  }
  function skyAt(x,y,p,h){
    const edge = x<radius || y<radius || x>=W-radius || y>=H-radius;
    let total = 0;
    for(let j=0;j<directions;j++){
      let peak = 0;
      const path = horizons[j];
      for(let n=0;n<path.length;n++){
        const d = path[n];
        if(edge && (x+d.a<0 || y+d.b<0 || x+d.a>W-1 || y+d.b>H-1)) continue;
        const z = top[p+d.i];
        const slope = (z+d.t*(top[p+d.k]-z)-h)*d.inv;
        peak = Math.max(peak,slope);
      }
      total += 1/(1+peak*peak);
    }
    return total/directions;
  }
