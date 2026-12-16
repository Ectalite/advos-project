"""Download + preprocess one GraphBench dataset into ./gb-data and report what Loader.load() returns.

Usage: python gb_load.py <dataset_name>
"""
import resource
import sys
import time

import graphbench
import gb_compat  # noqa: F401  (bluesky_retweets name fix)
import torch
from torch_geometric.data import Data


def iter_graphs(obj):
    if isinstance(obj, Data):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from iter_graphs(v)
    elif hasattr(obj, "__iter__") and not isinstance(obj, (str, bytes, torch.Tensor)):
        for v in obj:
            yield from iter_graphs(v)


name = sys.argv[1]
t0 = time.perf_counter()
ds = graphbench.Loader("./gb-data", name).load()
graphs = list(iter_graphs(ds))
with_x = [g for g in graphs if getattr(g, "x", None) is not None and getattr(g, "edge_index", None) is not None]
nodes = sum(g.num_nodes or 0 for g in with_x)
edges = sum(g.edge_index.size(1) for g in with_x)
print(f"{name}: type={type(ds).__name__} len={len(ds) if hasattr(ds, '__len__') else '?'} "
      f"graphs={len(graphs)} with_features={len(with_x)} nodes={nodes} edges={edges} "
      f"feat_dim={with_x[0].x.size(-1) if with_x else '-'} "
      f"load_s={time.perf_counter() - t0:.1f} maxrss_MiB={resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f}")
sys.exit(0 if graphs else 2)   # algoreas graphs carry no x: gb_workload.py synthesizes features
