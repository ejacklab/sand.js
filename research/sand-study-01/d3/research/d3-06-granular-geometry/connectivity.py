"""Check final grain ownership using the edges of Study 01's indexed triangles."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from run import HERE, script_for
from grains import COUNT, sample
from capture import sha


def patches(labels, count):
    # Compact mineral vertices only. Zero is the bed, higher IDs are shell chips.
    mineral = (labels > 0) & (labels <= count)
    owners = labels[mineral]
    ids = np.full(labels.shape, -1, np.int32)
    ids[mineral] = np.arange(owners.size, dtype=np.int32)
    # PlaneGeometry joins the bottom left to the top right of each quad.
    edges = []
    for left, right in [(ids[:, :-1], ids[:, 1:]), (ids[:-1], ids[1:]),
                        (ids[1:, :-1], ids[:-1, 1:])]:
        keep = (left >= 0) & (right >= 0)
        i, j = left[keep], right[keep]
        same = owners[i] == owners[j]
        edges.append((i[same], j[same]))
    a, b = (np.concatenate(t) for t in zip(*edges))
    graph = csr_matrix((np.ones(len(a), np.uint8), (a, b)), shape=(owners.size, owners.size))
    n, component = connected_components(graph, directed=False)
    # Every component has exactly one owner, so one assignment per vertex suffices.
    grain = np.empty(n, owners.dtype)
    grain[component] = owners
    fragments = np.bincount(grain, minlength=count+1)
    vertices = np.bincount(owners, minlength=count+1)
    return dict(connected=int(((fragments == 1) & (vertices >= 2)).sum()),
                fragmented=int((fragments > 1).sum()))


def measure(item):
    name, surface = item
    method, seed = name.rsplit("_", 1)
    labels = sample(script_for(method, int(seed)))[1]
    if sha(labels) != surface["winner_sha"]:
        raise ValueError(f"Ownership mismatch for {name}")
    row = patches(labels, COUNT)
    if sum(row.values()) != surface["exposed"] - surface["singletons"]:
        raise ValueError(f"Vertex counts disagree for {name}")
    return name, row


if __name__ == "__main__":
    rows = json.loads((HERE/"evidence/surfaces.json").read_text())
    with ProcessPoolExecutor(max_workers=3) as pool:
        print(json.dumps(dict(pool.map(measure, rows.items())), indent=2))
