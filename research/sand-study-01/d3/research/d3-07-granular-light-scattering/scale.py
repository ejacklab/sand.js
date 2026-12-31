"""Fresh Node workers. Compare identical terrain within each count."""
import json
from render import bake, source_for

rows = {}
for k in (.5,1,1.5):
    group = {}
    for mode in ('inside','bounce','walk','dense'):
        _, row = bake(source_for(''),mode,k)
        group[mode]=row
    for key in ('top','tint'):
        assert len({r[key] for r in group.values()})==1
    rows[str(k)] = group
print(json.dumps(rows,indent=2))
