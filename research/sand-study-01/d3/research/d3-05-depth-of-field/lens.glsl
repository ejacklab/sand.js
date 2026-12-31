// All distances are axial Study units. UV y increases upward.
uniform float pupil;
uniform vec2 picked;
const vec2 frameSize = vec2(2048.,1152.);
const float projectionPx = 5400.*2048./1672.;

float axial(vec2 uv, float alpha) {
    float slope = (uv.y-.5)*940.5/5400.;
    return (3500.+3200.*alpha)/(sqrt(.84)+.4*slope);
}

float circle(float z, float plane) {
    return pupil*projectionPx*(1./z-1./plane);
}

#ifdef LINEAR_CACHE
uniform highp sampler2D linearCache;
#endif

vec3 radiance(vec2 uv, vec4 encoded, float radius) {
#ifdef LINEAR_CACHE
    float lod = 0.;
#ifdef FOOTPRINT
    float scale = float(textureSize(raw,0).x)/frameSize.x;
    lod = log2(max(1.,scale*radius*1.5/sqrt(float(TAPS))));
#endif
    vec4 level = textureLod(linearCache,uv,lod);
    vec3 filtered = level.rgb;
#ifdef GUARD
    float edge = smoothstep(.5,2.,255.*abs(level.a-encoded.a));
    filtered = mix(filtered,textureLod(linearCache,uv,0.).rgb,edge);
#endif
    return mix(encoded.rgb*encoded.rgb,filtered,smoothstep(.5,2.,radius));
#else
    return encoded.rgb*encoded.rgb;
#endif
}

vec3 gatherLens(vec2 p, float rnd) {
    vec4 center = texture2D(raw,p);
    float plane = focus;
    if(picked.x>=0.) {
        ivec2 size = textureSize(raw,0);
        ivec2 pixel = clamp(ivec2(picked*vec2(size)),ivec2(0),size-1);
        plane = axial((vec2(pixel)+.5)/vec2(size),texelFetch(raw,pixel,0).a);
    }
    float z0 = axial(p,center.a);
    float coc = circle(z0,plane);
#ifdef MIXED
    // A center straddling two surfaces can have a fictitious intermediate depth.
    ivec2 dim = textureSize(raw,0);
    ivec2 texel = ivec2(p*vec2(dim));
    float visible = circle(axial((vec2(texel)+.5)/vec2(dim),texelFetch(raw,texel,0).a),plane);
    float sharp = 1.-smoothstep(.1,.5,abs(visible));
    coc = mix(coc,0.,sharp*smoothstep(.1,.5,visible-coc));
#endif
    float radius = abs(coc);
    float angle = 6.28318530718*rnd;
    vec2 dir = vec2(cos(angle),sin(angle));
    vec3 sum = vec3(0.);
    float count = 0.;
#ifdef LAYERS
    // A second disk estimates the fraction obscured by nearer defocused sand.
    float reach = max(0.,circle(4400.,plane));
    vec3 front = vec3(0.);
    float coverage = 0.;
#endif
    for(int i=0;i<TAPS;++i) {
        vec2 unit = dir*sqrt((float(i)+.5)/float(TAPS));
        vec2 uv = p+unit*radius/frameSize;
        vec4 tap = texture2D(raw,uv);
        float w = 1.;
#ifdef BILATERAL
        w = 1.-smoothstep(16.,64.,abs(axial(uv,tap.a)-z0));
#endif
#ifdef LAYERS
        float sampleCoC = circle(axial(uv,tap.a),plane);
        // A sharp foreground must not tint the blurred background behind it.
        w = 1.-smoothstep(.1,1.,sampleCoC-coc);
#ifdef SELECTIVE
        // Two defocused surfaces behind the focus plane can mix.
        float closestCoC = sampleCoC;
#ifdef CLOSEST
        if(w<1. && sampleCoC<-.5) {
            ivec2 size = textureSize(raw,0);
            ivec2 base = ivec2(floor(uv*vec2(size)-.5));
            for(int j=0;j<2;++j) for(int k=0;k<2;++k) {
                ivec2 pos = clamp(base+ivec2(k,j),ivec2(0),size-1);
                float z = axial((vec2(pos)+.5)/vec2(size),texelFetch(raw,pos,0).a);
                closestCoC = max(closestCoC,circle(z,plane));
            }
        }
#endif
        w = mix(1.,w,smoothstep(-1.5,-.5,closestCoC));
#endif
        vec2 q = p+unit*reach/frameSize;
        vec4 nearTap = texture2D(raw,q);
        float source = circle(axial(q,nearTap.a),plane);
        float reaches = smoothstep(-.5,.5,source-length(unit)*reach);
        float nearer = smoothstep(.1,1.,source-max(coc,0.));
        float a = nearer*reaches*pow(reach/max(1.,source),2.);
        coverage += a;
        front += a*radiance(q,nearTap,max(0.,source));
#endif
        sum += w*radiance(uv,tap,radius);
        count += w;
        dir = mat2(-.73736888,.67549029,-.67549029,-.73736888)*dir;
    }
    vec3 result = count>1.e-5 ? sum/count : center.rgb*center.rgb;
#ifdef LAYERS
    if(coverage>0.) result = mix(result,front/coverage,min(1.,coverage/float(TAPS)));
#endif
    return result/.45;
}
