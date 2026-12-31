// Fixed metre-scale, wind-built dune fixture. Coordinates are x, elevation, -range.
'use strict';
function bed() {
  const nx = 1200, nz = 2560;
  const positions = new Float32Array(((nx+1)*(nz+1)+4)*3);
  const indices = new Uint32Array(nx*nz*6+6);
  let seed = 83704216;
  const table = Float32Array.from({length:65536}, () => {
    seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
    return (seed>>>0)/2147483648-1;
  });
  function noise(x,z) {
    const ix=Math.floor(x), iz=Math.floor(z), k=(ix+257*iz)&65535;
    let u=x-ix, v=z-iz;
    u=u*u*(3-2*u); v=v*v*(3-2*v);
    return (1-v)*((1-u)*table[k]+u*table[(k+1)&65535])
            +v*((1-u)*table[(k+257)&65535]+u*table[(k+258)&65535]);
  }
  function dune(x,z,period,offset) {
    const a=x/period, b=z/period;
    const warp=.43*noise(.88*a+offset,.61*b)+.12*noise(2.1*a,1.3*b+offset);
    const phase=b-.53*a+warp*.77+offset+.026*noise(4*a,b*3);
    const t=phase-Math.floor(phase);
    // Long convex stoss slope and a shorter steep lee, meeting at a sharp crest.
    const along=t<.30 ? 1-t/.30 : (t-.30)/.70;
    return (along*along*(1.53-.53*along)-.31) * (.84+.28*noise(a*1.6,b));
  }
  function height(x,z) {
    const fore=87*Math.exp(-Math.pow((z+70+x*.3)/265,2));
    const broad=18*noise(x/730,z/820)+11*noise(x/320,z/440);
    const distant=Math.min(1,Math.max(0,(z-800)/2900));
    const shelf=15*Math.exp(-Math.pow((z-154+x*.6)/62,2))*Math.exp(-Math.pow((x+68)/110,2));
    return 28+fore+broad+shelf
      +distant*(135+113*dune(x,z,1430,.5)+59*noise(x/610,z/680))
      +Math.min(1,z/550)*45*dune(x,z,398,1.33)
      +9.3*dune(x,z,142,2.8)/(1+z/1050)+2.3*dune(x,z,43,4.1)/(1+z/250)
      +(.27*noise(x/6,z/8)+.025*noise(x/1.6,z/1.3))/(1+z/140);
  }
  let k=0;
  for(let j=0;j<=nz;j++) {
    const z=2*Math.pow(5000,j/nz);
    for(let i=0;i<=nx;i++) {
      const x=(i/nx-.5)*z*1.04, p=j*(nx+1)+i;
      positions[p*3]=x; positions[p*3+1]=height(x,z); positions[p*3+2]=-z;
      if(i<nx && j<nz) {
        const q=p+nx+1;
        indices[k++]=p; indices[k++]=p+1; indices[k++]=q;
        indices[k++]=q; indices[k++]=p+1; indices[k++]=q+1;
      }
    }
  }
  const p=(nx+1)*(nz+1);
  positions.set([-11000,-8000,-18000,11000,-8000,-18000,-11000,8000,-18000,11000,8000,-18000],3*p);
  indices.set([p,p+1,p+2,p+2,p+1,p+3],k);
  const slopes=new Float32Array(positions.length/3*2);
  for(let j=0;j<=nz;j++) {
    for(let i=0;i<=nx;i++){
      const q=j*(nx+1)+i, k=q*3;
      const a=i ? k-3:k, b=i<nx?k+3:k;
      const c=j ? k-3*(nx+1):k, d=j<nz?k+3*(nx+1):k;
      const dx=(positions[b+1]-positions[a+1])/(positions[b]-positions[a]);
      slopes[q*2]=dx;
      slopes[q*2+1]=(positions[d+1]-positions[c+1]-dx*(positions[d]-positions[c]))/
                      (positions[d+2]-positions[c+2]);
    }
  }
  return {positions,indices,slopes};
}
if (typeof process !== 'undefined') {
  const {positions,indices,slopes}=bed();
  process.stdout.write(Buffer.from(new Uint32Array([positions.length,indices.length]).buffer));
  process.stdout.write(Buffer.from(positions.buffer));
  process.stdout.write(Buffer.from(slopes.buffer));
  process.stdout.write(Buffer.from(indices.buffer));
}
