varying vec2 slope;
varying vec3 toEye;
float hash(vec2 q){
  vec3 p=fract(q.xyx*vec3(.1031,.1030,.0973));
  p+=dot(p,p.yzx+33.33);
  return fract((p.x+p.y)*p.z);
}
float noise(vec2 p){
  vec2 i=floor(p), t=fract(p);
  t=t*t*(3.-2.*t);
  return mix(mix(hash(i),hash(i+vec2(1,0)),t.x),
             mix(hash(i+vec2(0,1)),hash(i+vec2(1)),t.x),t.y);
}
void main(){
  vec3 V=normalize(toEye), L=normalize(vec3(-.68,.34,-.66));
  vec3 pos=vec3(0.,136.,0.)-toEye;
  vec3 N=normalize(vec3(-slope.x,1.,-slope.y));
  float mu=clamp(dot(-V,L),-1.,1.);
  vec3 rgb;
  if(toEye.z>15000.){
    float horizon=exp(-max(-V.y,0.)*13.);
    rgb=mix(vec3(.17,.38,.68),vec3(.69,.73,.78),horizon)
       +vec3(.58,.34,.17)*pow(max(mu,0.),16.);
  } else {
    vec2 p=pos.xz;
    float grain=hash(gl_FragCoord.xy)-.5;
    float phase=dot(p,vec2(4.2,9.4))+10.*noise(p*.18)+1.4*noise(p*.6);
    float ripple=(sin(phase)+.35*sin(2.*phase))*(.5+noise(p*.095));
    float light=max(0.,dot(N,L)+ripple*.055*(1.-smoothstep(30.,170.,toEye.z)));
    float strata=.74+.23*noise(p*.009)+.11*noise(p*.051)+.055*noise(p*.21);
    float crest=smoothstep(.0,.18,light);
    vec3 sand=vec3(1.,.424,.173)*strata;
    rgb=sand*(vec3(.117,.137,.205)*(.65+.35*N.y)
        +vec3(2.65,1.85,1.12)*light+vec3(.10,.06,.034)*crest);
    rgb*=1.+grain*.23*(1.-smoothstep(35.,320.,toEye.z));
    // AIR
  }
  gl_FragColor=vec4(pow(rgb/(1.+rgb),vec3(1./2.2)),1.);
}
