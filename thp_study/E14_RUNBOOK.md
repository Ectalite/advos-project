# E14: re-run with the new 256/64 promotion thresholds

**Why.** Every experiment before E13 pinned the handler's old thresholds (density 384, run 256). The E13 sweep made 256/64 the new default, but only on pointer chase and matrix at 128 MiB. E14 re-runs the two sets that the slides and the 5 % verdict depend on:

- the synthetic programs: E1's setup, which feeds `VERDICT_5PCT.md` ("3 of 12 end to end");
- the external programs: E6's setup, which feeds slide 7, "Slow, but in some cases interesting".

Each set runs the old and new thresholds on the same boot, so the two can be compared fairly.

## What runs

| Step | Command | Setup | Configurations | Size |
|---|---|---|---|---|
| 1. Synthetic | `python3 thp_study/run_study.py E14` | matrix / chase / hash × dense / sparse / random / phase, 512 MiB, `defrag=always`, `use_zero_page=0`, 10 iterations | `disabled`, `always`, `selective` at 256/64; `selective` at 384/256 | 5 repetitions |
| 2. External | `E6_SET=newpol E6_EXP=E14_external E6_REPS=3 python3 thp_study/run_external.py` | GUPS, GAPBS, Redis, fleetbench, GraphSAGE on clean memory | `never`, `always`, interposer `selective` at 384/256 and at 256/64 | 60 runs (3 repetitions) |

Before these, the pipeline runs a preflight, `make evaluation-build`, `make -C src/interpose` and `make evaluation-correctness`. It stops if any correctness sample fails.

**Kernel: 6.8**, the same as E1 and E6. The pipeline refuses to run on any other kernel. Do not reboot the server for it without Xavier's go-ahead.

## Files (local copy: `/Users/xavier/Downloads/AdvOS Project/thp_study`, base commit 55232519, uncommitted)

- `pipeline_e14.sh` (new): the whole run, unattended. It writes `results/E14_pipeline/<stamp>/` with `STATUS`, `pipeline.log`, one log per step and `provenance.txt`. It assumes `ROOT=$HOME/gregory/CS477-Proj-THP_Benchmarking`.
- `run_study.py`: a new `e14()` function, registered as `"E14"` in `EXPERIMENTS`.
- `run_external.py`: a new `NEWPOL_CONFIGS` set, selected with `E6_SET=newpol`. The handler thresholds are passed through `THP_DENSITY_THRESHOLD_PAGES` / `THP_RUN_THRESHOLD_PAGES`.

To see the two script changes:

```bash
git -C "/Users/xavier/Downloads/AdvOS Project" diff -- thp_study
```

## Deploy and start

1. Compare the server's `thp_study/run_study.py` and `run_external.py` with commit 55232519. If they are the same, copy the three files over. If they differ, add only the new blocks: `e14()` with its `EXPERIMENTS` entry, and `NEWPOL_CONFIGS` with `if E6_SET == "newpol"`. Then run `chmod +x thp_study/pipeline_e14.sh`.
2. On the server, check that `uname -r` gives 6.8.x, that `sudo -n true` works, and that no other benchmark is running.
3. From the project root:

```bash
setsid nohup thp_study/pipeline_e14.sh > /dev/null 2>&1 < /dev/null &
```

## Follow, stop, resume

```bash
cat thp_study/results/E14_pipeline/latest/STATUS
```

```bash
tail -f thp_study/results/E14_pipeline/latest/pipeline.log
```

To stop it:

```bash
kill -- -$(cat thp_study/results/E14_pipeline/latest/PID)
```

Then put the host back with `make evaluation-recover` and `python3 thp_study/run_study.py --restore`.

To resume, start the pipeline again. Every run that already has a `DONE.json` is skipped.

## Results

- Synthetic: `thp_study/results/E14_newpol/{t256_64,t384_256}/`, with the same driver output as E1.
- External: `thp_study/results/E14_external/<config>__<case>__r<rep>/DONE.json`, the same format as E6.
- Check: `settings_after.txt` in the pipeline folder must show the host's original THP settings.

These results are not analysed yet. To compare them: run `verdict.py` against `E14_newpol` instead of E1, and compare `E14_external` with the E6 handler rows (`summarize_e6.py`). If 256/64 changes the picture, update slides 7 and 9 and the speaker script.
