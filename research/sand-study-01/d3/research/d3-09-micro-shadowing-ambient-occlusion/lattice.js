  // Along axes and the negative diagonal, each crossing is a vertex.
  // Along the positive diagonal also test the midpoint of each anti-diagonal.
  function skyAt(x,y,p,h){
    let sky = 0;
    for(let j=0;j<8;j++){
      const dx = [1,-1,0,0,1,-1,1,-1][j];
      const dy = [0,0,1,-1,-1,1,1,-1][j];
      const jump = dx+W*dy;
      const limit = Math.min(j<4?24:16,dx===0?24:dx>0?W-1-x:x,dy===0?24:dy>0?H-1-y:y);
      let s = 0;
      for(let k=1,i=p;k<=limit;k++,i+=jump){
        s = Math.max(s,(top[i+jump]-h)/k);
        if(j>=6) s = Math.max(s,(top[i+dx]+top[i+W*dy]-2*h)/(2*k-1));
      }
      // One more half-cell falls inside the 24-cell radius.
      if(j>=6 && limit===16 && x+17*dx>=0 && x+17*dx<W && y+17*dy>=0 && y+17*dy<H){
        const i = p+16*jump;
        s = Math.max(s,(top[i+dx]+top[i+W*dy]-2*h)/33);
      }
      const slope = s/(j<4?step:step*Math.SQRT2);
      sky += 1/(1+slope*slope);
    }
    return sky/8;
  }
