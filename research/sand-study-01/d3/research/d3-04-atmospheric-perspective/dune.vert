varying vec2 slope;
varying vec3 toEye;
void main(){
  slope=uv;
  toEye=vec3(0.,136.,0.)-position;
  float d=-position.z;
  gl_Position=vec4(position.x*2., (position.y-136.)*3.55555556+.51*d, 1.00008*d-2., d);
}
