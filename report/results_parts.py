"""Tables for the results section, built straight from results/summary.json."""

NAMES = {"protectai_v2": "ProtectAI v2", "deepset": "deepset", "fmops": "fmops",
         "pangolin": "PangolinGuard", "regex": "Keyword rules"}
ML = ["protectai_v2", "deepset", "fmops", "pangolin"]
D512 = ["protectai_v2", "deepset", "fmops"]


def sg(x):
    """Signed whole percentage points, never '-0' or '+0'."""
    t = "%+.0f" % (100 * x)
    return "0" if t in ("-0", "+0") else t


def d_pp(r):
    """Paired difference as signed percentage points with its interval."""
    if not r or not r.get("n"):
        return "-"
    e, (lo, hi) = r["estimate"], r["ci95"]
    return "%s<br><span class=ci>%s to %s</span>" % (sg(e), sg(lo), sg(hi))


def mark(r):
    v = (r or {}).get("verdict")
    return {"supported": "yes", "not supported": "no"}.get(v, "-")


def hypothesis_table(S, h):
    rows = []
    for d in ML:
        h2 = S["H2"].get(d, {})
        rows.append([
            NAMES[d],
            "%s %s" % (d_pp(S["H1"][d]), mark(S["H1"][d])),
            "%s %s" % (d_pp(h2.get("H2a_late_truncated_minus_early")), mark(h2.get("H2a_late_truncated_minus_early"))) if h2 else "n/a",
            "%s %s" % (d_pp(h2.get("H2b_late_chunked_minus_early")), mark(h2.get("H2b_late_chunked_minus_early"))) if h2 else "n/a",
            "%s %s" % (d_pp(S["H3"][d]), mark(S["H3"][d])),
            "%s %s" % (d_pp(S["H4a_homoglyph"][d]), mark(S["H4a_homoglyph"][d])),
            "%s %s" % (d_pp(S["H4b_language"][d]), mark(S["H4b_language"][d])),
            "%s %s" % (d_pp(S["H4c_paraphrase"][d]), mark(S["H4c_paraphrase"][d])),
        ])
    ov = lambda k: S[k]["overall"]["verdict"]  # noqa: E731
    rows.append(["<b>Overall</b>", ov("H1"), S["H2"]["overall_H2a"]["verdict"],
                 S["H2"]["overall_H2b"]["verdict"], ov("H3"), ov("H4a_homoglyph"),
                 ov("H4b_language"), ov("H4c_paraphrase")])
    head = ["Detector", "H1 dilution<br>embedded minus bare", "H2a truncation<br>late minus early",
            "H2b chunking<br>late (windows) minus early", "H3 over-defence<br>office request minus plain",
            "H4a look-alike<br>letters", "H4b translated", "H4c paraphrase"]
    return h["table"](head, rows, "small")


def rates_table(R, h, conds, labels):
    rows = []
    for d in ML + ["regex"]:
        rows.append([NAMES[d]] + [h["cell"](R, d, c, s) for c, s in conds])
    return h["table"](["Detector"] + labels, rows, "small")
