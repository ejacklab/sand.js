// Shader-space diffuse redistribution on the original grid. No rendering state.
function transport(W,H,step,top,tint,owner,mode,material,L){
  const inside=mode==='inside', passes=mode==='walk'?3:1;
  if(!inside && mode!=='bounce' && mode!=='walk')throw Error('Unknown transport mode');
  // In-grain partition, RGB attenuation per cell, diffuse return multiplier.
  const [share,sr,sg,sb,rho]={
    dry:[.24,.20,.34,.54,.85],
    wet:[.32,.16,.28,.46,.60],
    quartz:[.42,.06,.07,.09,.94],
    dark:[.10,.90,1.10,1.30,.30]
  }[material];
  const len=Math.hypot(1,.29,1);
  const [lx,ly,lz]=L || [1/len,.29/len,-1/len];
  const n=W*H, out=new Float32Array(4*n);
  const normal=new Float32Array(3*n);
  for(let p=0;p<n;p++){
    const x=p%W;
    const a=top[x?p-1:p]-top[x<W-1?p+1:p];
    const b=top[p>=W?p-W:p]-top[p<n-W?p+W:p];
    const inv=1/Math.sqrt(a*a+b*b+4*step*step);
    normal[3*p]=a*inv;
    normal[3*p+1]=2*step*inv;
    normal[3*p+2]=b*inv;
  }
  const dx=inside?[1,-1,0,0,1,-1,1,-1]:[2,-2,0,0,2,-2,2,-2,3,-3,0,0];
  const dz=inside?[0,0,1,-1,1,1,-1,-1]:[0,0,2,-2,2,2,-2,-2,0,0,3,-3];
  // Only the walk needs a pair of independent RGB frontiers.
  let prev=passes>1?new Float32Array(3*n):null;
  let next=passes>1?new Float32Array(3*n):null;
  for(let pass=0;pass<passes;pass++){
    const last=pass===passes-1;
    if(!last)next.fill(0);
    for(let p=0;p<n;p++){
      const i=4*p, j=3*p;
      const nx=normal[j], ny=normal[j+1], nz=normal[j+2];
      let r,g,b;
      if(pass===0){
        if(!tint[i+3] || !tint[i+2] || (inside && !owner[p]))continue;
        const light=Math.max(0,nx*lx+ny*ly+nz*lz);
        const direct=tint[i+3]/(255*.38)*(.069+1.04*light)*(tint[i+2]/255);
        const power=direct*(.23+1.74*tint[i]/255), warm=tint[i+1]/255-.5;
        r=power*(1+.26*warm)*2.22;
        g=power*(.94-.4*warm)*.70;
        b=power*(.87-.86*warm)*.233;
      }else{
        r=prev[j]; g=prev[j+1]; b=prev[j+2];
        if(r===0 && g===0 && b===0)continue;
      }
      let debit=0;
      const x=p%W;
      for(let k=0;k<dx.length;k++){
        const a=dx[k], c=dz[k], q=p+a+c*W;
        if(x+a<0 || x+a>=W || q<0 || q>=n)continue;
        const h=(top[q]-top[p])/step, d2=a*a+c*c+h*h;
        let weight,tr,tg,tb;
        if(inside){
          if(owner[q]!==owner[p])continue;
          if(a && c && owner[p+a]!==owner[p] && owner[p+c*W]!==owner[p])continue;
          const d=Math.sqrt(d2);
          weight=share/8;
          tr=Math.exp(-sr*d); tg=Math.exp(-sg*d); tb=Math.exp(-sb*d);
        }else{
          if(owner[p]===owner[q])continue;
          const m=3*q;
          const from=nx*a+ny*h+nz*c;
          const to=-(normal[m]*a+normal[m+1]*h+normal[m+2]*c);
          if(from<=0 || to<=0)continue;
          if(k<8){
            if(2*top[(p+q)/2]>=top[p]+top[q])continue;
          }else{
            const jump=(q-p)/3;
            if(3*top[p+jump]>=2*top[p]+top[q] || 3*top[q-jump]>=top[p]+2*top[q])continue;
          }
          weight=from*to/(Math.PI*d2*d2);
          const tone=(.23+1.74*tint[4*q]/255)*.5, warm=tint[4*q+1]/255-.5;
          tr=rho*Math.min(1,tone*(1+.26*warm));
          tg=rho*Math.min(1,tone*(.94-.4*warm));
          tb=rho*Math.min(1,tone*(.87-.86*warm));
        }
        debit+=weight;
        const dest=last?out:next, t=(last?4:3)*q;
        dest[t]+=weight*r*tr;
        dest[t+1]+=weight*g*tg;
        dest[t+2]+=weight*b*tb;
      }
      if(pass===0)out[i+3]=debit;
      else{
        out[i]+=(1-debit)*r;
        out[i+1]+=(1-debit)*g;
        out[i+2]+=(1-debit)*b;
      }
    }
    const tmp=prev; prev=next; next=tmp;
  }
  return out;
}
