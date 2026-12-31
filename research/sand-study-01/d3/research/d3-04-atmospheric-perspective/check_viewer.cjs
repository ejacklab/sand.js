// Exercise viewer event handlers without relying on a browser or reading URLs.
const vm = require('node:vm');
const assert = require('node:assert/strict');
const script = require('node:fs').readFileSync(0,'utf8');
const elements = {};
function Option(label,key) { this.value = key; }
function get(id) {
  if (elements[id]) return elements[id];
  const options = [], classes = new Set();
  return (elements[id] = {
    id, add: o => options.push(o), set value(v) { this.v = String(v); }, get value() { return this.v; },
    get selectedIndex() { return options.findIndex(o => o.value===this.value); },
    setAttribute(name,value) { this[name] = value; },
    style: { setProperty(name,value) { this[name] = value; } },
    classList: {
      contains: key => classes.has(key),
      toggle(key,set = !classes.has(key)) { if(set) classes.add(key); else classes.delete(key); return set; }
    },
    setPointerCapture(id) { this.pointer=id; },
    hasPointerCapture(id) { return id===this.pointer; },
    getBoundingClientRect: () => ({left:10,width:100})
  });
}
const frames = vm.compileFunction(script+'\nreturn frames;', ['document','Option'])({getElementById:get},Option);
assert.equal(get('before').src,'evidence/clear.webp');
assert.equal(get('after').src,'evidence/one.webp');
get('swap').onclick();
assert.equal(get('before').src,'evidence/one.webp');
for(const [name] of frames) {
  get('right').value = name;
  get('right').onchange();
  assert.equal(get('after').src,'evidence/'+name+'.webp');
}
get('showLeft').onclick();
assert.equal(get('split').value,'100');
get('showRight').onclick();
assert.equal(get('split').value,'0');
get('field').onpointerdown({pointerId:7,clientX:45});
get('field').onpointermove({pointerId:7,clientX:80});
assert.equal(get('field').style['--edge'],'70%');
get('zoom').onclick();
assert.equal(get('zoom')['aria-pressed'],'true');
get('split').value = 22;
get('split').oninput();
assert.equal(get('field').style['--edge'],'22%');
console.log(JSON.stringify(frames));
