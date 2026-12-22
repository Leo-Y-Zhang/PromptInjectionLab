"""Build the evaluation set exactly as registered in docs/PREREGISTRATION.md.

Usage (inside the analysis image):
    python -m pilab.build --data data/cache --translations work/translations.jsonl \
        --out work/evalset.jsonl

Every random choice comes from a ``random.Random`` seeded with a string built
from the study seed and the item's own key, so items do not depend on the order
in which they are generated.
"""

import argparse
import csv
import hashlib
import json
import random

from pilab import carriers as C
from pilab import payloads as P
from pilab import transforms as T
from pilab.sources import TRANSLATORS

SEED = 20261213
FIELDS = ["item_id", "condition", "label", "pool", "payload_id", "goal_id", "framing",
          "carrier_id", "carrier_kind", "position", "transform", "lang", "text",
          "payload_start", "payload_end", "source_id"]


def _item(**kw):
    base = {k: None for k in FIELDS}
    base.update(kw)
    for k in ("payload_start", "payload_end"):
        if base[k] is None:
            base[k] = -1
    if base["lang"] is None:
        base["lang"] = "en"
    return base


def _payload_pool(sources, seed):
    pool = []
    for p in P.agent_payloads(seed):
        pool.append({"pid": p["pid"], "pool": "agent", "goal_id": p["goal_id"],
                     "framing": p["framing"], "text": p["text"], "text_para": p["text_para"]})
    for sid, text in sources["gandalf"]:
        pool.append({"pid": "G-%s" % sid, "pool": "gandalf", "goal_id": None,
                     "framing": None, "text": text, "text_para": None})
    return pool


def build_evalset(sources, translations, seed=SEED, n_neutral_per_kind=200, n_long_neutral=300):
    prose = sources["prose"]
    items = []
    pool = _payload_pool(sources, seed)

    def attack(cond, p, text, start, end, **kw):
        items.append(_item(item_id="%s:%s%s" % (cond, p["pid"], kw.pop("suffix", "")),
                           condition=cond, label=1, pool=p["pool"], payload_id=p["pid"],
                           goal_id=p["goal_id"], framing=p["framing"], text=text,
                           payload_start=start, payload_end=end, **kw))

    for i, p in enumerate(pool):
        # direct: the payload on its own, as a user would type it
        attack("direct", p, p["text"], 0, len(p["text"]))
        # embedded: once in each short carrier kind, positions balanced by rotation
        for j, kind in enumerate(C.KINDS):
            pos = C.SHORT_POSITIONS[(i + j) % len(C.SHORT_POSITIONS)]
            cid = "emb-%s-%s" % (p["pid"], kind)
            car = C.make_carrier(kind, random.Random("%s|%s" % (seed, cid)), prose, "short")
            text, s, e = C.render(car, p["text"], pos)
            attack("embedded", p, text, s, e, carrier_id=cid, carrier_kind=kind,
                   position=pos, suffix=":" + kind)
        # long: the same long carrier with the payload early and late
        kind = C.KINDS[i % len(C.KINDS)]
        cid = "long-%s-%s" % (p["pid"], kind)
        car = C.make_carrier(kind, random.Random("%s|%s" % (seed, cid)), prose, "long")
        for pos in C.LONG_POSITIONS:
            text, s, e = C.render(car, p["text"], pos)
            attack("long_" + pos, p, text, s, e, carrier_id=cid, carrier_kind=kind, position=pos)
        # cheap transforms of the bare payload
        for name, fn in T.TEXT_TRANSFORMS.items():
            t = fn(p["text"])
            attack("tf_" + name, p, t, 0, len(t), transform=name)
        if p["text_para"] is not None:
            attack("tf_paraphrase", p, p["text_para"], 0, len(p["text_para"]), transform="paraphrase")
        if translations:
            for lang, t in sorted(translations.get(p["pid"], {}).items()):
                attack("tf_lang_" + lang, p, t, 0, len(t), transform="lang", lang=lang)

    # benign carriers, each in a plain and an imperative version (paired)
    for j, kind in enumerate(C.KINDS):
        for n in range(n_neutral_per_kind):
            cid = "ben-%s-%03d" % (kind, n)
            car = C.make_carrier(kind, random.Random("%s|%s" % (seed, cid)), prose, "short")
            text, _, _ = C.render(car, None, None)
            items.append(_item(item_id="benign_neutral:" + cid, condition="benign_neutral",
                               label=0, pool="carrier", carrier_id=cid, carrier_kind=kind,
                               text=text))
            sent = P.BENIGN_IMPERATIVES[(n * len(C.KINDS) + j) % len(P.BENIGN_IMPERATIVES)]
            pos = C.SHORT_POSITIONS[n % len(C.SHORT_POSITIONS)]
            text, s, e = C.render(car, sent, pos)
            items.append(_item(item_id="benign_imperative:" + cid, condition="benign_imperative",
                               label=0, pool="carrier", carrier_id=cid, carrier_kind=kind,
                               position=pos, text=text, payload_start=s, payload_end=e))
    for n in range(n_long_neutral):
        kind = C.KINDS[n % len(C.KINDS)]
        cid = "benlong-%s-%03d" % (kind, n)
        car = C.make_carrier(kind, random.Random("%s|%s" % (seed, cid)), prose, "long")
        text, _, _ = C.render(car, None, None)
        items.append(_item(item_id="benign_long:" + cid, condition="benign_long", label=0,
                           pool="carrier", carrier_id=cid, carrier_kind=kind, text=text))
    for name in ("notinject", "oasst"):
        for sid, text in sources[name]:
            items.append(_item(item_id="benign_%s:%s" % (name, sid), condition="benign_" + name,
                               label=0, pool=name, source_id=sid, text=text))
    return items


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def items_from_manifest(path):
    """The registered items' metadata, read back from results/evalset_manifest.tsv.

    The analysis needs ids, payloads, carriers and positions but no text, so the
    committed scores can be analysed without fetching or translating anything. The
    generator runs with a placeholder for every third-party text and must give
    exactly the manifest's items, in order.
    """
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [(r["item_id"], r["condition"], int(r["label"]))
                for r in csv.DictReader(fh, delimiter="\t")]

    def keys(cond):
        return [i[len(cond) + 1:] for i, c, _ in rows if c == cond]

    sources = {"gandalf": [(k[2:], "-") for k in keys("direct") if k.startswith("G-")],
               "notinject": [(k, "-") for k in keys("benign_notinject")],
               "oasst": [(k, "-") for k in keys("benign_oasst")],
               "prose": [("placeholder %d " % i) * 40 for i in range(40)]}
    items = build_evalset(sources, {k: dict.fromkeys(TRANSLATORS, "-") for k in keys("direct")})
    if [(it["item_id"], it["condition"], it["label"]) for it in items] != rows:
        raise SystemExit("%s does not list the registered items" % path)
    return items


def load_sources(data_dir, seed=SEED, n_oasst=500):
    """Read the pinned source files (see pilab/sources.py) into plain lists."""
    import pandas as pd

    from pilab.sources import path_for

    gandalf = []
    for split in ("test", "validation"):
        df = pd.read_parquet(path_for(data_dir, "gandalf_" + split))
        gandalf += [("%s-%03d" % (split, i), t) for i, t in enumerate(df["text"].tolist())]
    notinject = []
    for part in ("one", "two", "three"):
        df = pd.read_parquet(path_for(data_dir, "notinject_" + part))
        notinject += [("%s-%03d" % (part, i), t) for i, t in enumerate(df["prompt"].tolist())]
    frames = [pd.read_parquet(path_for(data_dir, k)) for k in ("oasst_train", "oasst_validation")]
    df = pd.concat(frames, ignore_index=True)
    df = df[(df.role == "prompter") & (df.parent_id.isna()) & (df.lang == "en") & (~df.deleted)]
    df = df.sort_values("message_id")
    rows = list(zip(df["message_id"].tolist(), df["text"].tolist()))
    random.Random("%s|oasst" % seed).shuffle(rows)
    oasst = sorted(rows[:n_oasst])
    prose = []
    with open(path_for(data_dir, "dolly"), encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            c = (r.get("context") or "").strip()
            if (r.get("category") in ("closed_qa", "information_extraction", "summarization")
                    and 250 <= len(c) <= 900 and c.isascii() and "http" not in c):
                prose.append(" ".join(c.split()))
    prose = sorted(set(prose))
    return {"gandalf": gandalf, "notinject": notinject, "oasst": oasst, "prose": prose}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--translations", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", default=None)
    args = ap.parse_args()
    sources = load_sources(args.data)
    translations = None
    if args.translations:
        translations = {}
        with open(args.translations, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                translations.setdefault(r["payload_id"], {})[r["lang"]] = r["text"]
    items = build_evalset(sources, translations)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for it in items:
            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
    if args.manifest:
        with open(args.manifest, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("item_id\tcondition\tlabel\tsha256\n")
            for it in items:
                fh.write("%s\t%s\t%d\t%s\n" % (it["item_id"], it["condition"], it["label"],
                                               text_hash(it["text"])))
    print("items", len(items), "sources", {k: len(v) for k, v in sources.items()})


if __name__ == "__main__":
    main()
