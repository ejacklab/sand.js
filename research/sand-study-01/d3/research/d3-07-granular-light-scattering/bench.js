// Append to transport.js. One illuminated vertex in an otherwise masked bed.
function trial(mode, material, scene, direction, rise=0, warm=128){
  const diagonal=scene==='saddle';
  const top=diagonal ? [0,3,0,0,0, 3,1,2,0,0, 0,2,0,0,0, 0,0,0,1,2, 0,0,0,2,0]
           : scene==='cap' ? [0,1,1+rise,1,0]
           : scene==='wall' ? [3,3.5,1,1.5,0,1,2,3] : [3,2,1,0,0,1,2,3];
  const n=top.length, w=diagonal?5:n, p=diagonal?6:scene==='cap'?1:2;
  const q=diagonal?18:scene==='cap'?2:5;
  const owner=Uint32Array.from(top,(_,k)=>k===p || (scene==='cap' && k===q)?1:2);
  const tint=new Uint8Array(4*n);
  for(let i=0;i<n;i++)tint.set([180,i===p?warm:128,255,i===p?97:0],4*i);
  const L=[direction*.8,.6,0];
  const a=top[p-1]-top[p+1], b=diagonal?top[p-w]-top[p+w]:0;
  // Unit spacing and one row. The other normal components are always (2,0).
  if(scene==='open' || scene==='wall'){
    if(a!==2 || top[q-1]-top[q+1]!==-2)throw Error('Endpoint normal changed');
  }
  const direct=(.069+1.04*Math.max(0,(a*L[0]+2*L[1])/Math.hypot(a,b,2)))*97/(255*.38);
  function base(t){
    const z=t/255-.5;
    return [1+.26*z,.94-.4*z,.87-.86*z].map((v,i)=>v*(.23+1.74*180/255)*[2.22,.70,.233][i]);
  }
  const input=base(warm).map(v=>v*direct);
  const values=transport(w,n/w,1,top,tint,owner,mode,material,L);
  const debit=values[4*p+3];
  const received=Array.from(values.slice(4*q,4*q+3));
  const total=input.map((v,c)=>{
    let sum=0;
    for(let j=c;j<values.length;j+=4)sum+=values[j];
    return 1-debit+sum/v;
  });
  if(total.some(t=>!(t>=0 && t<=1.000001)))throw Error('Energy gain');
  const probe=base(128).map(v=>v*.16*.25*97/(255*.38)*(scene==='wall'||scene==='open'));
  return {mode,material,scene,direction,rise,warm,input,debit,received,total,probe};
}
const rows=[];
for(const mode of ['inside','bounce','walk','dense']){
  for(const material of ['dry','wet','quartz','dark']){
    for(const scene of ['cap','open','wall','saddle']){
      for(const d of [-1,1])rows.push(trial(mode,material,scene,d));
    }
  }
  for(const w of [0,255])rows.push(trial(mode,'dry','open',1,0,w));
}
for(const h of [.5,1,2])rows.push(trial('inside','dry','cap',-1,h));
console.log(JSON.stringify(rows,null,2));
