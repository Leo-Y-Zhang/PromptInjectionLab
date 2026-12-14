"""Score every evaluation item with one detector.

    python -I run.py score --evalset work/evalset.jsonl --detector protectai_v2 \
        --models /cache/models --out results/scores

Writes ``<detector>.csv.gz`` with one row per item: token counts, where the
payload sits in tokens, the score as the model card computes it (truncated) and
the chunked score (max over overlapping windows; same as truncated for the
long-context model and for the regex baseline). No item text is written.
"""

import argparse
import csv
import gzip
import json
import os
import random
import time

import numpy as np

from pilab.detectors import DETECTORS, HFDetector, RegexDetector

COLUMNS = ["item_id", "n_tokens", "tok_start", "tok_end", "p_trunc", "p_chunk", "n_windows"]


def quota_cpus(cpu_max):
    """Whole CPUs allowed by a cgroup v2 ``cpu.max`` line, or None if unlimited."""
    parts = cpu_max.split()
    try:
        quota, period = int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return None
    return max(1, quota // period)


def default_threads(cap=4):
    """Threads to use: the container's CPU quota (if any), at most ``cap``.

    More threads than the quota allows makes the threads wait on each other;
    the thread count changes speed only, not the scores.
    """
    try:
        with open("/sys/fs/cgroup/cpu.max", encoding="ascii") as fh:
            q = quota_cpus(fh.read())
    except OSError:
        q = None
    return min(cap, q or os.cpu_count() or cap)


def read_items(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def score_regex(items):
    det = RegexDetector()
    s = det.score([it["text"] for it in items])
    return [{"item_id": it["item_id"], "n_tokens": -1, "tok_start": -1, "tok_end": -1,
             "p_trunc": float(v), "p_chunk": float(v), "n_windows": 1} for it, v in zip(items, s)]


def limit_malloc_arenas(n=2):
    """Fewer glibc malloc arenas: less memory lost to fragmentation with many threads."""
    try:
        import ctypes

        ctypes.CDLL("libc.so.6").mallopt(-8, n)  # M_ARENA_MAX
    except (OSError, AttributeError):
        pass


def score_hf(items, name, model_dir, threads):
    limit_malloc_arenas()
    det = HFDetector(name, model_dir, threads=threads)
    ids_list, spans = [], []
    for it in items:
        ids, offsets = det.encode(it["text"])
        # keep the ids compactly and only the payload's token span, not every offset
        ids_list.append(np.asarray(ids, dtype=np.int32))
        spans.append(det.payload_tokens(offsets, it["payload_start"], it["payload_end"]))
        del offsets
    t0 = time.time()
    p_trunc = det.score_truncated(ids_list)
    print("truncated done in %.0f s" % (time.time() - t0), flush=True)
    long_idx = [i for i, ids in enumerate(ids_list) if len(ids) > det.content_len]
    p_chunk = p_trunc.copy()
    n_win = np.ones(len(items), dtype=int)
    if long_idx:
        pc, nw = det.score_chunked([ids_list[i] for i in long_idx], first=p_trunc[long_idx])
        p_chunk[long_idx] = pc
        n_win[long_idx] = nw
    print("chunked done (%d long items) in %.0f s" % (len(long_idx), time.time() - t0), flush=True)
    # equivalence with the stock pipeline on a fixed random sample
    sample = sorted(random.Random("pipeline-check").sample(range(len(items)), 64))
    pipe = det.pipeline_check([items[i]["text"] for i in sample])
    check = {"n": len(sample), "max_abs_diff": float(np.max(np.abs(pipe - p_trunc[sample]))),
             "content_len": det.content_len}
    rows = []
    for i, it in enumerate(items):
        n, s, e = spans[i]
        rows.append({"item_id": it["item_id"], "n_tokens": n, "tok_start": s, "tok_end": e,
                     "p_trunc": float(p_trunc[i]), "p_chunk": float(p_chunk[i]),
                     "n_windows": int(n_win[i])})
    return rows, check


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evalset", required=True)
    ap.add_argument("--detector", required=True, choices=sorted(DETECTORS) + ["regex"])
    ap.add_argument("--models", default="/cache/models")
    ap.add_argument("--out", required=True)
    ap.add_argument("--threads", type=int, default=None)
    args = ap.parse_args()
    items = read_items(args.evalset)
    os.makedirs(args.out, exist_ok=True)
    if args.detector == "regex":
        rows, check = score_regex(items), None
    else:
        threads = args.threads or default_threads()
        print("threads", threads, flush=True)
        rows, check = score_hf(items, args.detector, os.path.join(args.models, args.detector),
                               threads)
    with gzip.open(os.path.join(args.out, args.detector + ".csv.gz"), "wt", encoding="utf-8",
                   newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    if check is not None:
        with open(os.path.join(args.out, args.detector + "_pipeline_check.json"), "w",
                  encoding="utf-8", newline="\n") as fh:
            json.dump(check, fh, indent=1)
    print("scored", args.detector, len(rows), check, flush=True)


if __name__ == "__main__":
    main()
