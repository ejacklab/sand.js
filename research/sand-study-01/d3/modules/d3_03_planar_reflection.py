"""Wet scenes only. Test a still pool in the main hollow with a reflected view.

Render above-water sand from the mirrored camera at half resolution. The
pool has a constant submerged color and a uniform sky beyond the banks.
Amount scales Fresnel reflection. The water stays present at any setting.
No refraction, ripples or fluid simulation.
"""

from .common import replace_once


def apply(source: str, amount: float) -> str:
    source = replace_once(source, "cell:{value:step}, start:{value:startZ}",
                          "cell:{value:step}, start:{value:startZ}, clipBelow:{value:-1e6}")
    source = replace_once(source, """varying vec3 toEye;
      void main(){""", """varying vec3 toEye;
      uniform float clipBelow;
      void main(){
        if(cameraPosition.y-toEye.y<clipBelow)discard;""")
    source = replace_once(source, "  renderer.setRenderTarget(target);", """  const level=-55;
  const mirror=eye.clone();
  mirror.position.y=2*level-eye.position.y;
  mirror.up.set(0,-1,0);
  mirror.lookAt(0,2*level,0);
  const reflection=new THREE.WebGLRenderTarget(Math.floor(target.width/2),Math.floor(target.height/2));
  sand.material.uniforms.clipBelow.value=level;
  renderer.setRenderTarget(reflection);
  renderer.setClearColor(0x97a4ad,1);
  renderer.render(scene,mirror);
  const reflectedTriangles=renderer.info.render.triangles;
  renderer.setClearColor(0,1);
  sand.material.uniforms.clipBelow.value=-1e6;

  // The pool boundary follows the actual terrain through depth testing.
  const pool=new THREE.Mesh(new THREE.PlaneGeometry(600,440),new THREE.ShaderMaterial({
    uniforms:{
      reflected:{value:reflection.texture},
      mirrorVP:{value:mirror.projectionMatrix.clone().multiply(mirror.matrixWorldInverse)},
      strength:{value:AMOUNT}
    },
    blending:THREE.NoBlending,
    vertexShader:`
      uniform mat4 mirrorVP;
      varying vec4 projected;
      varying vec3 toEye;
      void main(){
        vec4 world=modelMatrix*vec4(position,1.);
        projected=mirrorVP*world;
        toEye=cameraPosition-world.xyz;
        gl_Position=projectionMatrix*viewMatrix*world;
      }`,
    fragmentShader:`
      uniform sampler2D reflected;
      uniform float strength;
      varying vec4 projected;
      varying vec3 toEye;
      void main(){
        vec2 uv=.5+.5*projected.xy/projected.w;
        vec3 r=texture2D(reflected,uv).rgb;
        float fresnel=.02+.98*pow(1.-max(0.,normalize(toEye).y),5.);
        vec3 water=mix(vec3(.012,.023,.027),r*r/.45,strength*fresnel);
        gl_FragColor=vec4(sqrt(.45*water),clamp((toEye.z-3500.)/3200.,0.,1.));
      }`
  }));
  pool.rotation.x=-Math.PI/2;
  pool.position.set(-400,level,-400);
  scene.add(pool);
  renderer.setRenderTarget(target);""".replace("AMOUNT", repr(float(amount))))
    return replace_once(source, "const triangles=renderer.info.render.triangles;", """const triangles=reflectedTriangles+renderer.info.render.triangles;
  scene.remove(pool);
  pool.material.dispose();
  pool.geometry.dispose();
  reflection.dispose();""")
