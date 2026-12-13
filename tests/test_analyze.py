import numpy as np

from pilab import analyze as A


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
