  // One static linear-light pyramid for the cached view. No repeat terrain draw.
  if(!renderer.extensions.has('EXT_color_buffer_float')) throw Error('Float color targets required');
  // Study 01 bundles selected r188 exports. These two are internal in that bundle.
  const halfFloatType = THREE.HalfFloatType ?? 1016;
  const trilinear = THREE.LinearMipmapLinearFilter ?? 1008;
  const decoded = new THREE.WebGLRenderTarget(target.width,target.height,{
    type:halfFloatType,depthBuffer:false,generateMipmaps:true,
    minFilter:trilinear
  });
  const unpack = new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({
    uniforms:{sourceImage:{value:target.texture}},
    vertexShader:`void main(){gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`DECODE_SHADER`,
    depthTest:false,depthWrite:false,blending:THREE.NoBlending
  }));
  view.add(unpack);
  renderer.setRenderTarget(decoded);
  renderer.render(view,lens);
  renderer.setRenderTarget(null);
  view.remove(unpack);
  unpack.geometry.dispose();
  unpack.material.dispose();
  uniforms.linearCache={value:decoded.texture};
