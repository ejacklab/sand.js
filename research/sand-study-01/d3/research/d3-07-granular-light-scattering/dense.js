// Prepend this file to the sparse kernel renamed sparse(). Full triangle tests.
function transport(W,H,step,top,tint,owner,mode,material,L){
  if(mode!=='dense')return sparse(W,H,step,top,tint,owner,mode,material,L);
  const rho={dry:.85,wet:.60,quartz:.94,dark:.30}[material];
  const [lx,ly,lz]=L||[1,.29,-1].map(v=>v/Math.hypot(1,.29,1));
  const links=[];
  for(let x=-3;x<=3;x++)for(let z=-3;z<=3;z++){
    const r=x*x+z*z;
    if(r===0 || r>10)continue;
    const taps=[];
    // Grid edges are integer x, z and x+z. Barycentric evaluation at crossings.
    for(const d of new Set([Math.abs(x),Math.abs(z),Math.abs(x+z)])){
      for(let i=1;i<d;i++){
        const t=i/d, a=Math.floor(x*t), b=Math.floor(z*t);
        const u=x*t-a,v=z*t-b,h=Math.max(0,u+v-1);
        const weights=[1-u-v+h,u-h,v-h,h];
        const samples=[];
        weights.forEach((w,k)=>{
          if(w>1e-10)samples.push([a+(k%2)+(b+(k>>1))*W,w]);
        });
        taps.push({t,samples});
      }
    }
    links.push({x,z,r,taps});
  }
  const n=W*H,out=new Float32Array(4*n),normal=new Float32Array(3*n);
  for(let p=0;p<n;p++){
    const x=p%W;
    const a=top[x?p-1:p]-top[x<W-1?p+1:p];
    const b=top[p>=W?p-W:p]-top[p<n-W?p+W:p];
    const inv=1/Math.sqrt(a*a+b*b+4*step*step);
    normal[3*p]=a*inv; normal[3*p+1]=2*step*inv; normal[3*p+2]=b*inv;
  }
  const dest=new Int32Array(links.length), weights=new Float64Array(links.length);
  for(let p=0;p<n;p++){
    const i=4*p,j=3*p;
    if(!tint[i+3] || !tint[i+2])continue;
    const nx=normal[j],ny=normal[j+1],nz=normal[j+2],px=p%W;
    const light=Math.max(0,nx*lx+ny*ly+nz*lz);
    const power=tint[i+3]/(255*.38)*(.069+1.04*light)*(tint[i+2]/255)*(.23+1.74*tint[i]/255);
    const warm=tint[i+1]/255-.5;
    let sum=0,count=0;
    outer: for(const {x,z,r,taps} of links){
      const q=p+x+z*W;
      if(px+x<0 || px+x>=W || q<0 || q>=n || owner[p]===owner[q])continue;
      const h=(top[q]-top[p])/step,m=3*q;
      const from=nx*x+ny*h+nz*z,to=-(normal[m]*x+normal[m+1]*h+normal[m+2]*z);
      if(from<=0 || to<=0)continue;
      for(const {t,samples} of taps){
        let y=0;
        for(const [offset,w] of samples)y+=w*top[p+offset];
        if(y>=top[p]+t*(top[q]-top[p])-1e-7)continue outer;
      }
      const weight=from*to/(Math.PI*(r+h*h)**2);
      dest[count]=q; weights[count++]=weight; sum+=weight;
    }
    out[i+3]=Math.min(sum,.8);
    const gain=sum>.8?.8/sum:1;
    for(let k=0;k<count;k++){
      const m=4*dest[k],tone=(.23+1.74*tint[m]/255)*.5,t=tint[m+1]/255-.5;
      const v=power*gain*weights[k]*rho;
      out[m]+=v*(1+.26*warm)*2.22*Math.min(1,tone*(1+.26*t));
      out[m+1]+=v*(.94-.4*warm)*.70*Math.min(1,tone*(.94-.4*t));
      out[m+2]+=v*(.87-.86*warm)*.233*Math.min(1,tone*(.87-.86*t));
    }
  }
  return out;
}
