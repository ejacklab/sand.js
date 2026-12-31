"""Warm terrain pass only. Rotate first position and verify the warm-up frame."""
import json
import math
from pathlib import Path
import statistics
import sys
from time import perf_counter_ns

from capture import sha
from checks import save
from replay import Replay
from models import apply


def benchmark(packet):
    rows = packet["results"]
    replay = Replay()
    programs = {}
    for name, row in rows.items():
        script = apply(replay.source, name)
        if sha(script.encode()) != row["js_sha"] or replay.scene_sha != row["scene"]:
            raise ValueError("Scene mismatch")
        pid = programs[name] = replay.compile(script)
        raw, rgb = replay.capture(pid)
        if (sha(rgb.tobytes()) != row["rgb_sha"] or row["driver"] != replay.driver
                or (raw[:, :, :3] == 255).sum(axis=(0, 1)).tolist() != row["raw_ceiling"]):
            raise ValueError(f"Warm-up mismatch for {name}")
    samples = {n: [] for n in programs}
    names = list(programs)
    rounds = max(5, len(names))
    for index in range(rounds):
        i = index % len(names)
        for name in names[i:] + names[:i]:
            t = perf_counter_ns()
            replay.draw(programs[name])
            samples[name].append(round((perf_counter_ns()-t)/1e6, 3))
        print("Round", index+1, flush=True)
    rows = {n: dict(ms=s, median=statistics.median(s),
                    p95=sorted(s)[math.ceil(.95*len(s))-1]) for n, s in samples.items()}
    return dict(driver=replay.driver, scene=replay.scene_sha, order=names,
                rounds=rounds, warmup=1, results=rows)


if __name__ == "__main__":
    packet = json.loads(Path(sys.argv[1]).read_text())
    data = benchmark(packet)
    save(Path(sys.argv[2]), (json.dumps(data, indent=2)+"\n").encode())
