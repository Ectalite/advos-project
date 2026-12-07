# GraphBench as a memory-management workload

This guide uses GraphBench (`graphbench-lib`) to generate memory traffic so we can measure how transparent huge page (THP) settings affect it. We don't care about model accuracy here. What matters is the memory behaviour: large, long-lived graph tensors, irregular reads that follow the edges, and many short-lived intermediate tensors.

Links: [repository](https://github.com/graphbench/package) · [PyPI](https://pypi.org/project/graphbench-lib/) · [paper](https://arxiv.org/abs/2512.04475)

> Run all of this on the **Linux** machine (home server or AWS). macOS has no THP settings.

## 1. Environment

```bash
python3 -m venv ~/gb-env
source ~/gb-env/bin/activate
pip install --upgrade pip
```

We need Python 3.10 or newer. Use the **CPU** build of PyTorch, so that all the memory goes through the Linux kernel's page tables and not through GPU memory:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install torch_geometric
pip install graphbench-lib
```

Check the install:

```bash
python -c "import torch, torch_geometric, graphbench; print(torch.__version__, torch_geometric.__version__)"
```

Measurement tools (Debian/Ubuntu package names):

```bash
sudo apt install linux-tools-common linux-tools-$(uname -r) sysstat
```

## 2. Download the datasets

Each `dataset_name` loads a whole domain. The README lists `socialnetwork`, `co`, `sat`, `algorithmic_reasoning_easy`, `algorithmic_reasoning_medium`, `algorithmic_reasoning_hard`, `electronic_circuits`, `chipdesign` and `weather`.

Download them once, **before** running any experiment, so that download time and the page cache don't skew the measurements:

```bash
python - <<'EOF'
import graphbench
for name in ["socialnetwork", "algorithmic_reasoning_easy"]:   # start small, add more later
    ds = graphbench.Loader("./gb-data", name).load()
    print(name, type(ds))
EOF
```

> The README does not say what `Loader.load()` returns (a list of splits, a dict, or a PyG dataset). Look at the printed type before relying on the script below. The `iter_graphs` helper in `gb_workload.py` tries to handle all of these cases.

## 3. Workload script (`gb_workload.py`)

The script trains a small GraphSAGE model for a fixed number of epochs. It prints the time per epoch and the peak memory use (RSS).

```python
import sys, time, resource, torch
import torch.nn.functional as F
import graphbench
from torch_geometric.data import Data
from torch_geometric.nn import SAGEConv

def iter_graphs(obj):
    """Flatten whatever Loader.load() returns into PyG Data objects."""
    if isinstance(obj, Data):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values(): yield from iter_graphs(v)
    elif hasattr(obj, "__iter__") and not isinstance(obj, (str, bytes, torch.Tensor)):
        for v in obj: yield from iter_graphs(v)

class Net(torch.nn.Module):
    def __init__(self, d_in, d_hid=256):
        super().__init__()
        self.c1, self.c2 = SAGEConv(d_in, d_hid), SAGEConv(d_hid, d_hid)
    def forward(self, x, ei):
        return self.c2(F.relu(self.c1(x, ei)), ei)

name   = sys.argv[1] if len(sys.argv) > 1 else "socialnetwork"
epochs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
graphs = [g for g in iter_graphs(graphbench.Loader("./gb-data", name).load())
          if getattr(g, "x", None) is not None and g.edge_index is not None]
assert graphs, "no graphs with node features found; inspect Loader.load() output"

d_in  = graphs[0].x.size(-1)
model = Net(d_in)
opt   = torch.optim.Adam(model.parameters(), lr=1e-3)

for ep in range(epochs):
    t0 = time.perf_counter()
    for g in graphs:
        opt.zero_grad()
        out  = model(g.x.float(), g.edge_index)
        loss = out.pow(2).mean()          # dummy loss: we only care about memory traffic
        loss.backward()
        opt.step()
    print(f"epoch {ep} {time.perf_counter() - t0:.3f}s", flush=True)

print(f"maxrss_MiB {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f}")
```

## 4. Switching THP settings

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled        # [always] madvise never
echo madvise | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
echo defer+madvise | sudo tee /sys/kernel/mm/transparent_hugepage/defrag
```

Configurations to compare:

| config | `enabled` | `defrag` |
|---|---|---|
| A | `never` | – |
| B | `always` | `always` |
| C | `always` | `defer` |
| D | `madvise` | `madvise` (+ `THP_MEM_ALLOC_ENABLE=1`) |

In `madvise` mode, the PyTorch CPU allocator calls `madvise(MADV_HUGEPAGE)` on large allocations only when it runs with `THP_MEM_ALLOC_ENABLE=1` (available in recent PyTorch versions on Linux). This is the "the application asks for huge pages" case.

Before each run, drop the page cache and compact memory so every configuration starts from the same state:

```bash
sync; echo 3 | sudo tee /proc/sys/vm/drop_caches; echo 1 | sudo tee /proc/sys/vm/compact_memory
```

## 5. Measuring

```bash
grep -E 'thp_|compact_stall' /proc/vmstat > vmstat.before
perf stat -e dTLB-load-misses,dTLB-store-misses,iTLB-load-misses,page-faults \
    taskset -c 2 python gb_workload.py socialnetwork 5 2>&1 | tee run.log
grep -E 'thp_|compact_stall' /proc/vmstat > vmstat.after
diff vmstat.before vmstat.after
```

While the script runs, see how much of its memory is backed by huge pages:

```bash
grep AnonHugePages /proc/$(pgrep -f gb_workload.py)/smaps_rollup
```

What to record for each configuration:

- **time per epoch** (ignore epoch 0, which includes warm-up)
- **dTLB misses** from `perf stat`
- **`thp_fault_alloc`, `thp_collapse_alloc`, `thp_fault_fallback`, `compact_stall`** from the `/proc/vmstat` difference
- **AnonHugePages** and **maxrss** (memory bloat)

Run each configuration at least 5 times and report the median. To vary the working-set size, use datasets of different sizes and change `d_hid` in the script.
