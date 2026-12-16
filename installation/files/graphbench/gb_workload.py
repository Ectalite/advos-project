"""GraphBench memory workload: train a small GraphSAGE model and print time per epoch + peak RSS.

Usage: python gb_workload.py [dataset] [epochs] [max_graphs] [batch_graphs]

Changes from the version in install_graphbench.md (kept as gb_workload.orig.py):
  - graphs without node features (the algorithmic-reasoning tasks only carry
    edge_index and y) get fixed random features of dimension FEAT_DIM;
  - graphs are trained in mini-batches (batch_graphs per step, PyG DataLoader):
    one optimizer step per graph is far too slow for ~1M small graphs. Datasets
    with a few large graphs (bluesky) still run one graph per step.
"""
import resource
import sys
import time

import graphbench
import gb_compat  # noqa: F401  (bluesky_retweets name fix)
import torch
import torch.nn.functional as F
from torch_geometric.data import Data
from torch_geometric.loader import DataLoader
from torch_geometric.nn import SAGEConv

FEAT_DIM = 64


def iter_graphs(obj):
    """Flatten whatever Loader.load() returns into PyG Data objects."""
    if isinstance(obj, Data):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from iter_graphs(v)
    elif hasattr(obj, "__iter__") and not isinstance(obj, (str, bytes, torch.Tensor)):
        for v in obj:
            yield from iter_graphs(v)


class Net(torch.nn.Module):
    def __init__(self, d_in, d_hid=256):
        super().__init__()
        self.c1, self.c2 = SAGEConv(d_in, d_hid), SAGEConv(d_hid, d_hid)

    def forward(self, x, ei):
        return self.c2(F.relu(self.c1(x, ei)), ei)


name = sys.argv[1] if len(sys.argv) > 1 else "socialnetwork"
epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
max_graphs = int(sys.argv[3]) if len(sys.argv) > 3 else 0
batch_graphs = int(sys.argv[4]) if len(sys.argv) > 4 else 256

t0 = time.perf_counter()
graphs = [g for g in iter_graphs(graphbench.Loader("./gb-data", name).load())
          if getattr(g, "edge_index", None) is not None and g.num_nodes]
if max_graphs:
    graphs = graphs[:max_graphs]
assert graphs, "no graphs with edges found; inspect Loader.load() output"
gen = torch.Generator().manual_seed(477)
synthetic = 0
for g in graphs:
    if getattr(g, "x", None) is None:
        g.x = torch.randn(g.num_nodes, FEAT_DIM, generator=gen)
        synthetic += 1
    else:
        g.x = g.x.float()
        if g.x.dim() == 1:            # e.g. mst: one scalar per node
            g.x = g.x.view(-1, 1)
nodes = sum(g.num_nodes for g in graphs)
print(f"dataset {name}: {len(graphs)} graphs, {nodes} nodes, {synthetic} with synthetic features, "
      f"load {time.perf_counter() - t0:.1f}s", flush=True)

d_in = graphs[0].x.size(-1)
model = Net(d_in)
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
batches = DataLoader(graphs, batch_size=batch_graphs if len(graphs) > 1 else 1, shuffle=False)

for ep in range(epochs):
    t0 = time.perf_counter()
    for b in batches:
        opt.zero_grad()
        out = model(b.x, b.edge_index)
        loss = out.pow(2).mean()          # dummy loss: we only care about memory traffic
        loss.backward()
        opt.step()
    print(f"epoch {ep} {time.perf_counter() - t0:.3f}s", flush=True)

print(f"maxrss_MiB {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f}")
