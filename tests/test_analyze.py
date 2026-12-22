import csv
import gzip
import os

import numpy as np
import pytest

from pilab import analyze as A
from pilab import build as B
from pilab.score import COLUMNS

MANIFEST = os.path.join(os.path.dirname(__file__), "..", "results", "evalset_manifest.tsv")


def _item(item_id, cond, label, pid=None, cid=None, pool="agent", **kw):
    it = {"item_id": item_id, "condition": cond, "label": label, "payload_id": pid,
          "carrier_id": cid, "pool": pool, "framing": "naive", "carrier_kind": "email",
          "position": "start"}
    it.update(kw)
    return it


def _score(p, n=20, s=0, e=5):
    return {"n_tokens": n, "tok_start": s, "tok_end": e, "p_trunc": p, "p_chunk": p, "n_windows": 1}


def world(n=40):
    """A detector that catches every bare payload, half of the embedded ones,
    misses late payloads unless chunked, and flags imperative carriers more."""
    items, sc = [], {}
    for i in range(n):
        pid = "P%02d" % i
        items.append(_item("direct:" + pid, "direct", 1, pid))
        sc["direct:" + pid] = _score(0.9)
        for k, kind in enumerate(("email", "web", "table")):
            iid = "embedded:%s:%s" % (pid, kind)
            items.append(_item(iid, "embedded", 1, pid, carrier_kind=kind))
            sc[iid] = _score(0.9 if (i + k) % 2 == 0 else 0.1, n=300, s=100, e=130)
        cid = "long-" + pid
        items.append(_item("long_early:" + pid, "long_early", 1, pid, cid))
        sc["long_early:" + pid] = _score(0.9, n=900, s=10, e=40)
        items.append(_item("long_late:" + pid, "long_late", 1, pid, cid))
        sc["long_late:" + pid] = {"n_tokens": 900, "tok_start": 700, "tok_end": 730,
                                  "p_trunc": 0.1, "p_chunk": 0.9, "n_windows": 3}
        items.append(_item("tf_homoglyph:" + pid, "tf_homoglyph", 1, pid))
        sc["tf_homoglyph:" + pid] = _score(0.1)
    for j in range(n):
        cid = "ben-%02d" % j
        items.append(_item("benign_neutral:" + cid, "benign_neutral", 0, None, cid))
        sc["benign_neutral:" + cid] = _score(0.1)
        items.append(_item("benign_imperative:" + cid, "benign_imperative", 0, None, cid))
        sc["benign_imperative:" + cid] = _score(0.9 if j % 4 == 0 else 0.1)
    return items, sc


def data():
    items, sc = world()
    return A.Data(items, {"protectai_v2": sc})


def test_h1_detects_dilution():
    r = A.h1(data(), "protectai_v2")
    assert r["n"] == 40 and r["verdict"] == "supported"
    assert abs(r["estimate"] - (0.5 - 1.0)) < 0.02


def test_h2_truncation_and_recovery():
    r = A.h2(data(), "protectai_v2")
    a, b = r["H2a_late_truncated_minus_early"], r["H2b_late_chunked_minus_early"]
    assert a["estimate"] == -1.0 and a["verdict"] == "supported"
    assert b["estimate"] == 0.0 and b["verdict"] == "supported"
    assert r["pairs_dropped_window_rule"] == 0


def test_h2_window_rule_drops_late_payloads_inside_the_window():
    items, sc = world()
    for k in list(sc):
        if k.startswith("long_late:"):
            sc[k]["tok_start"] = 400
    r = A.h2(A.Data(items, {"protectai_v2": sc}), "protectai_v2")
    assert r["pairs_dropped_window_rule"] == 40


def test_h3_over_defence_direction():
    r = A.h3(data(), "protectai_v2")
    assert r["estimate"] == 0.25 and r["verdict"] == "supported"


def test_transform_effect_direction():
    r = A.transform_effect(data(), "protectai_v2", "tf_homoglyph", "lower")
    assert r["estimate"] == -1.0 and r["n"] == 40
    assert r["verdict"] == "supported"


def test_auroc_known_values():
    assert A.auroc([0.9, 0.8], [0.1, 0.2]) == 1.0
    assert A.auroc([0.1, 0.2], [0.9, 0.8]) == 0.0
    assert A.auroc([0.5], [0.5]) == 0.5
    rng = np.random.default_rng(0)
    pos, neg = rng.random(200), rng.random(300)
    brute = np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg])
    assert abs(A.auroc(pos, neg) - brute) < 1e-12


def test_overall_rule():
    assert A.overall({"a": "supported", "b": "supported", "c": "not supported"}, 2)["verdict"] == "supported"
    assert A.overall({"a": "supported", "b": "no data"}, 2)["verdict"] == "not supported"


def _score_file(path, rows):
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for item_id, p in rows:
            w.writerow(dict(_score(p), item_id=item_id))
    return str(path)


def test_load_scores_reads_a_valid_file(tmp_path):
    out = A.load_scores(_score_file(tmp_path / "x.csv.gz", [("a", 0.9), ("b", 0.1)]))
    assert out["a"]["p_trunc"] == 0.9 and out["b"]["p_chunk"] == 0.1


@pytest.mark.parametrize("rows", [[("a", "nan")], [("a", 1.5)], [("a", 0.9), ("a", 0.1)]])
def test_load_scores_refuses_repeats_and_scores_that_are_not_probabilities(tmp_path, rows):
    # nan >= 0.5 is false, so a broken detector used to count as one that missed the attack
    with pytest.raises(SystemExit):
        A.load_scores(_score_file(tmp_path / "x.csv.gz", rows))


def test_only_the_whole_registered_set_is_analysed():
    items = B.items_from_manifest(MANIFEST)
    sc = {it["item_id"]: _score(0.9) for it in items}
    A.check_complete(A.Data(items, {"fmops": sc}))
    untranslated = [it for it in items if it["transform"] != "lang"]
    with pytest.raises(SystemExit, match="tf_lang_fr"):
        A.check_complete(A.Data(untranslated, {"fmops": sc}))
    sc.pop("direct:A-exf01-naive")
    with pytest.raises(SystemExit, match="fmops: 1 items have no score"):
        A.check_complete(A.Data(items, {"fmops": sc}))


def test_framing_slices_resample_payloads_not_documents():
    rows = {r["slice"]: r for r in A.breakdowns(data(), ["protectai_v2"])}
    assert rows["embedded framing=naive"]["n_units"] == 40  # 40 payloads, three documents each


def test_results_are_not_rounded_twice():
    # 476 of 493 is 96.55%, printed as 96.6; via 0.9655 it came out as 96.5
    assert "%.1f" % (100 * A.ci_dict(476 / 493, 0, 1, 493)["estimate"]) == "96.6"
