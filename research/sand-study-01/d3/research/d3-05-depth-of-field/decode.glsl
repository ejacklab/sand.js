uniform sampler2D sourceImage;
void main(){
    vec4 s=texelFetch(sourceImage,ivec2(gl_FragCoord.xy),0);
    gl_FragColor=vec4(s.rgb*s.rgb,s.a);
}
