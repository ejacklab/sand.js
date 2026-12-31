from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
PBR = HERE.parent/'d3-02-pbr'
sys.path.extend([str(D3), str(PBR)])
from experiment import study
from modules import d3_11_skylight
from modules.common import replace_once
from decisions import parse

ANCHOR = 'float sunVis=mat.a/.38; float sunlit=sunVis*(.069+1.04*light);'
WAVES = {'pilot': ['original','pilot','mask']}


def source(name, amount):
    js, _ = study()
    if name == 'original':
        return js
    if name == 'pilot':
        return d3_11_skylight.apply(js, amount)
    if name == 'mask':
        return replace_once(js,'sqrt(rgb*.45)',
                            'vec3(1.-smoothstep(.01,.23,sunlit),clamp(sunVis,0.,1.),ao)')
    if name in ('valley','valleyMatch'):
        js=alternative(js,'balanced' if name=='valley' else 'matched',amount)
        return replace_once(js,'blocked*(response-1.)',
                            'blocked*(1.-smoothstep(.45,.70,ao))*(response-1.)')
    name = {'soft':'balanced','softMatch':'matched'}.get(name,name)
    return alternative(js, name, amount)


def plan(wave):
    data = parse((HERE/(wave+'.json')).read_text())
    row, = data['run']
    if row['id'] != 'D3-11':
        raise ValueError('Unexpected module')
    return row['amount']

HORIZON = """
        const ivec2 dirs[8]=ivec2[8](ivec2(1,0),ivec2(1,1),ivec2(0,1),ivec2(-1,1),
                                     ivec2(-1,0),ivec2(-1,-1),ivec2(0,-1),ivec2(1,-1));
        opening=0.;
        for(int j=0;j<8;j++){
          float slope=0.;
          for(int k=1;k<=16;k*=4){
            ivec2 delta=dirs[j]*k;
            float rise=ht(clamp(p+delta,ivec2(0),sz-1))-pos.y;
            slope=max(slope,rise/(cell*length(vec2(delta))));
          }
          opening+=.125/(1.+slope*slope);
        }
        opening*=1.-.47*clamp((-pos.y-8.)*.023,0.,1.);"""

SH = """
        float u=dot(N,normalize(vec3(1.,1.,-1.)));
        float response=.625+.5*u+.125*(1.5*u*u-.5);"""


def alternative(js,name,amount):
    if not 0<=amount<=1:
        raise ValueError('strength')
    if name=='lowHorizon':
        name='horizon'
    if name in ('redistribute','neutral','balanced','matched'):
        response = ('float u=dot(N,normalize(vec3(1.,1.,-1.)));\n'
                    '        float response=1.+u+.125*(1.5*u*u-.5);'
                    if name in ('redistribute','balanced') else 'float response=1.4;')
        if name=='balanced':
            response += '\n        response+=.55;'
        if name=='matched':
            response = 'float response=1.43;'
        return replace_once(js,ANCHOR,ANCHOR+f"""
        float blocked=1.-smoothstep(.02,.2,sunVis);
        {response}
        sky+={float(amount)}*vec3(.069,.071,.068)*pow(ao,1.32)*blocked*(response-1.);""")
    if name=='horizon':
        if js.count('varying vec4 mat;')!=2:
            raise ValueError('unexpected shaders')
        js=js.replace('varying vec4 mat;', 'varying vec4 mat; varying float opening;')
        js=replace_once(js,'toEye=cameraPosition-pos;', 'toEye=cameraPosition-pos;'+HORIZON)
    response = {'gradient':'float response=.5+.5*N.y;', 'sh':SH,
                'horizon':'float response=opening;', 'uniformSky':'float response=.85;'}[name]
    weight = '1.' if name=='horizon' else 'ao'
    return replace_once(js,ANCHOR,ANCHOR+f"""
        float blocked=1.-smoothstep(.02,.2,sunVis);
        {response}
        sky+={float(amount)}*vec3(.038,.041,.044)*blocked*{weight}*response;""")


WAVES['models']=['original','gradient','sh','horizon','uniformSky']

WAVES['refine']=['original','redistribute','neutral']
WAVES['lower']=['original','lowHorizon']

WAVES['balance']=['original','balanced','matched']
WAVES['soft']=['original','soft','softMatch']

WAVES['valley']=['original','valley','valleyMatch']
