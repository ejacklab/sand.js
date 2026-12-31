// Full-screen resolve over the original, opaque sand target.
// UV origin is bottom left. Source RGB stores sqrt(.45 * linear radiance).
uniform sampler2D bed;
uniform highp sampler2D world;
uniform sampler2D reflection;
uniform vec3 eye;
uniform ivec2 origin;
const float level = -55.;
const vec3 deep = vec3(.012,.023,.027);

float dielectric(float c) {
    const float n = 1.333;
    float t = sqrt(1. - (1.-c*c)/(n*n));
    float s = (c-n*t)/(c+n*t);
    float p = (n*c-t)/(n*c+t);
    return .5*(s*s+p*p);
}

vec3 reflectedLight(vec2 uv) {
#ifdef WINDOW
    ivec2 p = ivec2(uv*vec2(textureSize(bed,0)))-origin;
    vec3 r = texelFetch(reflection,p,0).rgb;
    return r*r/.45;
#elif defined(SKY)
    // Same quantized linear clear color as the mirror target.
    vec3 r = vec3(79.,95.,107.)/255.;
    return r*r/.45;
#elif defined(FILTER)
    vec2 texel = 1./vec2(textureSize(reflection,0));
    vec3 sum = vec3(0.);
    float weight = 0.;
    for(int j=-RADIUS;j<=RADIUS;++j)
    for(int i=-RADIUS;i<=RADIUS;++i) {
        vec2 d = vec2(i,j);
#ifdef GUARDED
        // Sample only texel centers whose corresponding eye ray sees submerged bed.
        vec2 center = (floor(uv/texel)+d+.5)*texel;
        if(textureLod(world,vec2(1.-center.x,center.y),0.).y>=level) continue;
        d = (center-uv)/texel;
#endif
        float w = exp(-dot(d,d)/(2.*SIGMA*SIGMA));
        vec3 r = textureLod(reflection,uv+d*texel,0.).rgb;
        sum += w*r*r;
        weight += w;
    }
    if(weight>0.) return sum/(.45*weight);
    vec3 fallback = textureLod(reflection,uv,0.).rgb;
    return fallback*fallback/.45;
#else
    vec3 r = textureLod(reflection,uv,0.).rgb;
    return r*r/.45;
#endif
}

void main() {
    ivec2 px = ivec2(gl_FragCoord.xy);
    vec4 raw = texelFetch(bed,px,0);
    vec3 hit = texelFetch(world,px,0).xyz;
    vec3 ray = hit-eye;
    vec3 surface = eye+ray*((level-eye.y)/ray.y);
    vec2 edge = abs(surface.xz+400.)-vec2(300.,220.);
    if(max(edge.x,edge.y)>0.) { color=raw; return; }
    float depth = level-hit.y;
    vec3 substrate = deep;
#ifndef LEGACY
    // Short capillary fringe, tapered entirely inside the patch.
    float wet = smoothstep(-9.,0.,depth)*(1.-smoothstep(-25.,0.,max(edge.x,edge.y)));
    raw.rgb *= sqrt(1.-.42*wet);
    float path = length(hit-surface);
    substrate = mix(deep,raw.rgb*raw.rgb/.45,exp(-vec3(.025,.016,.012)*path));
#endif
    if(depth<=0.) { color=raw; return; }
    float c = -normalize(ray).y;
#ifdef LEGACY
    float f = .02+.98*pow(1.-c,5.);
#else
    float f = dielectric(c);
#endif
#ifndef OFF
    // Negative mirror up reverses X at the water plane, Y remains unchanged.
    vec2 uv = gl_FragCoord.xy/vec2(textureSize(bed,0));
    substrate = mix(substrate,reflectedLight(vec2(1.-uv.x,uv.y)),f);
#endif
    color = vec4(sqrt(.45*substrate),clamp((eye.z-surface.z-3500.)/3200.,0.,1.));
}
