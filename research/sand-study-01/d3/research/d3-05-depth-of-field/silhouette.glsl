    // Test whether the lip projects a larger or smaller disk than this receiver.
    float front = coc;
#ifdef BOUNDED
    vec2 toward = vec2(0.);
#endif
    float span = max(abs(coc), max(0., circle(4400.,plane)));
    for(int j=0;j<12;j++) {
        float angle = float(j)*.7853981634;
        float probe = span;
        if(j>=8) {
            angle = float(j-8)*1.570796327;
            probe = min(span, max(2., abs(coc)));
        }
        vec2 at = p+probe*vec2(cos(angle),sin(angle))/frameSize;
        float z = axial(at,texture2D(raw,at).a);
        float observed = circle(z,plane);
#ifdef BOUNDED
        if(observed>front) toward = vec2(cos(angle),sin(angle));
#endif
        front = max(front,observed);
    }
    float radius = mix(abs(coc),abs(front),smoothstep(.25,.8,front-coc));
#ifdef MASKED
    // Keep filtering the background when a sharp foreground blocks part of the pupil.
    float sharpFront = (1.-smoothstep(.25,1.,abs(front)))*smoothstep(.1,.5,front-coc);
#ifdef BOUNDED
    vec2 testPoint = p+toward*abs(front)/frameSize;
    float limit = circle(axial(testPoint,texture2D(raw,testPoint).a),plane);
    float tooFar = 1.-smoothstep(.1,.5,limit-coc);
    sharpFront = max(sharpFront,tooFar*smoothstep(.1,.5,front-coc));
#endif
    radius = mix(radius,abs(coc),sharpFront);
#endif
