"""Evaluate the actual shader expressions on controlled inputs in GLES."""
import numpy as np
from sky import ANCHOR, source, HORIZON
import replay


def sample(gl, vertex, fragment, count):
    pid=replay.program(gl,vertex,fragment)
    gl.glUseProgram(pid)
    gl.glViewport(0,0,count,1)
    gl.glDrawArrays(4,0,3)
    a=np.empty((count,4),dtype='uint8')
    gl.glReadPixels(0,0,count,1,replay.RGBA,replay.BYTE,replay.POINTER(a.ctypes.data))
    gl.glDeleteProgram(pid)
    replay.check(gl)
    return a[:,0].astype(float)


TRIANGLE='gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);'


def probe():
    gl=replay.start()
    replay.target(gl,(10,1),False)
    normals=np.array([[0,1,0],[1,0,0],[1,1,-1],[-1,-1,1],[1,0,1]],float)
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    u=normals@normals[2]
    angles={'gradient':(1+normals[:,1])/2, 'sh':.5625+.5*u+.1875*u*u,
            'balanced':.4875+u+.1875*u*u}
    prefix="""
    void main(){
      vec3 N=normalize(vec3[5](vec3(0,1,0),vec3(1,0,0),vec3(1,1,-1),
                         vec3(-1,-1,1),vec3(1,0,1))[int(gl_FragCoord.x)]);
      float ao=.6;
      vec3 sky=vec3(0.);
    """
    for case,response in angles.items():
        for amount,sun,gate in [(0.,0.,1.),(1.,.02,1.),(.55,.11,.5),(.5,.20,0.)]:
            body=source(case,amount).split(ANCHOR)[1].split('vec3 H=')[0]
            frag=prefix+f'float sunVis={sun};'+body+'gl_FragColor=vec4(.25+sky.r*11.);}'
            values=sample(gl,'void main(){'+TRIANGLE+'}',frag,5)
            unit=.069*.6**1.32 if case=='balanced' else .038*.6
            expected=(.25+11*response*amount*gate*unit)*255
            np.testing.assert_allclose(values,expected,atol=.51)
        print(case,'20 channel checks passed')
    for ao,weight in [(.25,1.),(.45,1.),(.575,.5),(.70,0.),(1.,0.)]:
        body=source('valley',.75).split(ANCHOR)[1].split('vec3 H=')[0]
        frag=prefix.replace('ao=.6','ao='+str(ao))+'float sunVis=0.;'+body+'gl_FragColor=vec4(.25+sky.r*11.);}'
        vals=sample(gl,'void main(){'+TRIANGLE+'}',frag,5)
        np.testing.assert_allclose(vals,255*(.25+11*.75*.069*ao**1.32*weight*angles['balanced']),atol=.51)
    print('valley 25 checks passed')
    # Evaluate the actual vertex block on six height functions.
    for i,(height,expected) in enumerate([('0.',1.),('length(d)',.5),
            ('d.x',41/48),('d.x==2.?100.:0.',1.),('100.*length(d)',1/10001),
            ('(d.x>0.&&d.y==0.)?d.x:0.',.9375)]):
        vert='varying float opening; float ht(ivec2 q){vec2 d=vec2(q-32);return '+height+''';}
        void main(){ivec2 p=ivec2(32),sz=ivec2(65);float cell=1.;vec3 pos=vec3(0.);
        '''+HORIZON+TRIANGLE+'}'
        values=sample(gl,vert,'varying float opening;void main(){gl_FragColor=vec4(opening);}',1)
        np.testing.assert_allclose(values,255*expected,atol=.51)
        print(i,values[0],round(expected,6))


if __name__=='__main__':
    probe()
