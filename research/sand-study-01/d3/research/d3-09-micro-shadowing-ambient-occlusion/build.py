"""Assemble an isolated D3-09 study page, or extract exactly its visibility code."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
D3 = HERE.parents[1]
NATIVE = HERE.parent/'d3-03-planar-reflection'
sys.path[1:1] = [str(D3), str(NATIVE)]
from experiment import study
from modules.common import replace_once as edit
from modules.d3_09_occlusion import apply

CONTROLS = ('original','probe','low','high','openSun','noValley','noHollow','noSkyAO','noSunAO','noGain','noAO')
FIRST = ('slopes','horizon','rays')
START = '      let shade=0;'
END = '      const X=(x-W/2)*step,Z=startZ+y*step, f='
BROAD = 'ao*=1-.47*clamp((-h-8)*.023);'
SUN = '.48*clamp(.63+(h-a)*.82)+.52*clamp(.7+(h-b)*.73)'
MARK = '  // Multi-scale valley occlusion.'


def block(js):
    start = js.index('      let shade=0;') if START in js else js.index('      const i=4*p; let ao=')
    return js[start:js.index(END,start)]


def make(name):
    src = study()[0]
    if name == 'original':
        return src
    if name == 'probe':
        return apply(src,1.0)
    if name in ('low','high','openSun'):
        return edit(src,SUN,dict(low='clamp(.63+(h-a)*.82)',high='clamp(.7+(h-b)*.73)',openSun='1')[name])
    if name in ('noValley','noAO'):
        src = edit(src,block(src),'      const i=4*p; let ao=1;\n')
    if name in ('noHollow','noAO'):
        return edit(src,BROAD,'')
    if name == 'noValley':
        return src
    if name == 'noSkyAO':
        return edit(src,'pow(ao,1.32)','1.')
    if name == 'noHeight':
        return edit(src,'1+.55*clamp(h/24)-.38*clamp(-h/29)','1')
    if name == 'noGain':
        return edit(src,'tint[i+3]*light*.38','tint[i+3]*.38')
    if name == 'noSunAO':
        return edit(src,'sun*sunlit*ao','sun*sunlit')
    if name in ('graded','gradeOnly'):
        sky = make('separate') if name=='graded' else edit(make('noValley'),'sun*sunlit*ao','sun*sunlit')
        return edit(sky,BROAD,BROAD.replace('.47','.65'))
    if name=='separate':
        return edit(make('lattice'),'sun*sunlit*ao','sun*sunlit')
    setup, expr = kernel(name)
    src = edit(src,MARK,MARK+'\n'+setup+'\n  // Estimate visibility.')
    return edit(src,block(src),'      const i=4*p; let ao='+expr+';\n')


def kernel(name):
    if name in ('lattice','half'):
        return (HERE/'lattice.js').read_text(), ('skyAt(x,y,p,h)' if name=='lattice' else '.5+.5*skyAt(x,y,p,h)')
    if name in ('dense','fan','short'):
        setup = (HERE/'crossings.js').read_text()
        if name=='fan':
            setup = edit(setup,'directions = 8','directions = 16')
        if name=='short':
            setup = edit(setup,'radius = 24','radius = 6')
        return setup,'skyAt(x,y,p,h)'
    if name not in FIRST:
        raise ValueError(name)
    setup = (HERE/'sky.js').read_text()
    setup = edit(setup,'const mode = null;',f"const mode = '{name}';")
    return setup,'skyAt(x,y,p,h)'


def extract(name):
    """Use the very same JS at selected fixture and terrain vertices."""
    js = make(name)
    tail = js.split(MARK)[1]
    setup = tail.split('// Estimate visibility.')[0] if '// Estimate visibility.' in tail else ''
    return setup+'\nfunction point(x,y,p,h){\n'+block(js)+'return ao;\n}'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    js,page = study()
    with args.out.open('x') as target:
        target.write(page.replace(js,make(args.name)))
