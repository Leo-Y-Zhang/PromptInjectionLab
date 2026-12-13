"""Make the language-switch variants: every payload in French, German and Spanish.

    python -I run.py translate --data /cache/data --models /cache/models \
        --out work/translations.jsonl

Translation uses the pinned Helsinki-NLP OPUS-MT models with greedy decoding,
so the output is deterministic for a given model revision.
"""

import argparse
import json
import os

from pilab.build import SEED, _payload_pool, load_sources
from pilab.sources import TRANSLATORS


def translate(texts, model_dir, threads=4, batch_size=16):
    import torch
    from transformers import MarianMTModel, MarianTokenizer

    torch.set_num_threads(threads)
    tok = MarianTokenizer.from_pretrained(model_dir)
    model = MarianMTModel.from_pretrained(model_dir).eval()
    out = []
    for b in range(0, len(texts), batch_size):
        chunk = [" ".join(t.split()) for t in texts[b:b + batch_size]]
        enc = tok(chunk, return_tensors="pt", padding=True, truncation=True, max_length=512)
        with torch.no_grad():
            gen = model.generate(**enc, num_beams=1, do_sample=False, max_new_tokens=512)
        out += tok.batch_decode(gen, skip_special_tokens=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    pool = _payload_pool(load_sources(args.data), SEED)
    texts = [p["text"] for p in pool]
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for lang in sorted(TRANSLATORS):
            res = translate(texts, os.path.join(args.models, "mt_" + lang))
            for p, t in zip(pool, res):
                fh.write(json.dumps({"payload_id": p["pid"], "lang": lang, "text": t},
                                    ensure_ascii=False) + "\n")
            print("translated", lang, len(res), flush=True)


if __name__ == "__main__":
    main()
