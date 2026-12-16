"""Work around graphbench-lib catalog bugs. Import before using graphbench.Loader.

- datasets.csv names the Bluesky repost graph `bluesky_retweets` (and `socialnetwork`
  includes it), but BlueSkyDataset only accepts `bluesky_reposts`: translate the name.
"""
import graphbench.datasets as _ds

_orig_init = _ds.BlueSkyDataset.__init__


def _init(self, *args, **kwargs):
    if kwargs.get("name") == "bluesky_retweets":
        kwargs["name"] = "bluesky_reposts"
    elif args and args[0] == "bluesky_retweets":
        args = ("bluesky_reposts", *args[1:])
    _orig_init(self, *args, **kwargs)


_ds.BlueSkyDataset.__init__ = _init
