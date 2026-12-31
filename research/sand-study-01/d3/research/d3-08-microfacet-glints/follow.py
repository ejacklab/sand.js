"""Re-render the finalist, check the first patch, a second patch and a geometry pair."""
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import json
import sys
import numpy as np

from models import source, study
from modules import d3_06_grain_geometry as cuts
from motion import VIEWS, PHASE, draw, packed, prepare, metrics, evaluate, es, DIAGNOSTIC_SHA
from checks import save, verified
from capture import sha

PAIR = ("original","ellipse","limited","off")


def score(f):
    ref = f["ref8"]
    same_mean = f["original"]*(f["limited"].sum()/f["original"].sum())
    return {n:metrics(arr,ref) for n,arr in {**{k:f[k] for k in PAIR},
            "equalMeanPoint":same_mean, "ref4":f["ref4"]}.items()}


def archive(folder,label,fields):
    b = BytesIO()
    np.savez_compressed(b,**{k:fields[k] for k in ("original","limited","ref8")})
    path = folder/(label+".npz")
    save(path,b.getvalue())
    return sha(b.getvalue())


def main(folder):
    old = json.loads((folder/"motion.json").read_text())
    if old.get("diagnostic_sha") != DIAGNOSTIC_SHA:
        raise ValueError("Changed diagnostic. Regenerate motion.py outputs in a fresh directory.")
    r = prepare()
    if old["scene"]!=r.scene_sha or old["driver"]!=r.driver:
        raise ValueError("Changed renderer")
    rows = {}
    report = dict(scene=r.scene_sha,driver=r.driver,views=rows,diagnostic_sha=DIAGNOSTIC_SHA,
                  sources={n:sha(source(n).encode()) for n in PAIR})
    for view,factor in VIEWS.items():
        path = folder/f"motion-{view}.npz"
        verified(path,old["files"][path.name])
        prev = dict(np.load(path))
        seq = np.stack([draw(r,factor,p,1,packed(PAIR)) for p in PHASE])
        fields = {n:seq[:,:,:,j] for j,n in enumerate(PAIR)}
        for n in ("original","ellipse","off"):
            np.testing.assert_allclose(fields[n],prev[n],atol=1e-6,rtol=1e-5)
        np.testing.assert_allclose(fields["limited"],np.minimum(prev["ellipse"],prev["original"]),
                                   atol=1e-6,rtol=1e-5)
        fields.update(ref8=prev["ref8"],ref4=prev["ref4"])
        rows[view] = dict(score=score(fields),sha=archive(folder,"check-"+view,fields))
        print(view,rows[view]["score"]["limited"],flush=True)
    # New location on the sharp bank, with no changes to the estimator.
    r.center = (680,1290)
    fields = evaluate(r,1.,PAIR)
    rows["bank"] = dict(center=r.center,score=score(fields),sha=archive(folder,"check-bank",fields))
    print("bank",rows["bank"]["score"]["limited"],flush=True)
    # One interaction. Only the stock cut strength changes, from 0 to 1.
    script,page = study()
    bed = cuts.apply(script,1.)
    with patch.object(es,"study",return_value=(bed,page.replace(script,bed,1))):
        other = prepare()
    if other.scene_sha==r.scene_sha or other.driver!=r.driver:
        raise ValueError("Invalid geometry pair")
    fields = evaluate(other,1.,PAIR)
    rows["cut"] = dict(script=sha(bed.encode()),scene=other.scene_sha,score=score(fields),
                       sha=archive(folder,"check-cut",fields))
    print("cut",rows["cut"]["score"]["limited"],flush=True)
    save(folder/"follow.json",(json.dumps(report,indent=2)+"\n").encode())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
