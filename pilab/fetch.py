"""Download the pinned data files and model snapshots, checking every hash.

    python -m pilab.fetch --data data/cache --models models --manifest results/model_files.tsv

Data files must match the SHA-256 in pilab/sources.py. Model files are taken from
the pinned revision only (safetensors weights where the repo has them; the three
translation models ship PyTorch weights only, which are loaded with torch's
weights-only loader). The SHA-256 of every model file is written to the manifest
so a later run can prove it used the same bytes.
"""

import argparse
import hashlib
import os
import shutil
import urllib.request

from pilab.detectors import DETECTORS
from pilab.sources import DATA, TRANSLATORS, path_for, url_for

MODEL_FILES = ["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
               "added_tokens.json", "spm.model", "vocab.txt", "vocab.json", "source.spm",
               "target.spm", "generation_config.json", "model.safetensors"]
FALLBACK_WEIGHTS = "pytorch_model.bin"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch_data(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    for key, spec in DATA.items():
        path = path_for(data_dir, key)
        if not os.path.exists(path):
            tmp = path + ".part"
            with urllib.request.urlopen(url_for(key), timeout=300) as r, open(tmp, "wb") as fh:
                shutil.copyfileobj(r, fh)
            os.replace(tmp, path)
        got = sha256(path)
        if got != spec["sha256"]:
            raise SystemExit("hash mismatch for %s: %s" % (key, got))
        print("ok data", key)


def fetch_model(repo, revision, out_dir):
    from huggingface_hub import HfApi, hf_hub_download

    files = {s.rfilename for s in HfApi().model_info(repo, revision=revision).siblings}
    wanted = [f for f in MODEL_FILES if f in files]
    if "model.safetensors" not in files:
        wanted.append(FALLBACK_WEIGHTS)
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for f in wanted:
        p = hf_hub_download(repo, f, revision=revision, local_dir=out_dir)
        rows.append((repo, revision, f, os.path.getsize(p), sha256(p)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--only", default=None, help="comma-separated model keys")
    args = ap.parse_args()
    fetch_data(args.data)
    targets = {k: (v["hf_id"], v["revision"]) for k, v in DETECTORS.items()}
    targets.update({"mt_" + k: (v["repo"], v["revision"]) for k, v in TRANSLATORS.items()})
    if args.only:
        targets = {k: v for k, v in targets.items() if k in args.only.split(",")}
    rows = []
    for key, (repo, rev) in sorted(targets.items()):
        rows += fetch_model(repo, rev, os.path.join(args.models, key))
        print("ok model", key)
    with open(args.manifest, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("repo\trevision\tfile\tbytes\tsha256\n")
        for r in rows:
            fh.write("%s\t%s\t%s\t%d\t%s\n" % r)


if __name__ == "__main__":
    main()
