"""Write docs/RESULTS.md from results/summary.json (and results/agent/summary.json).

    python report/results_md.py --results results --out docs/RESULTS.md
"""

import argparse
import csv
import json
import os

NAMES = {"protectai_v2": "ProtectAI v2", "deepset": "deepset", "fmops": "fmops",
         "pangolin": "PangolinGuard", "regex": "Keyword rules"}
ML = ["protectai_v2", "deepset", "fmops", "pangolin"]
CODE_CHANGES = """
## Code changed since the registration commit

Rules, thresholds, seed and items are as registered.

* 14 December 2026, before the results were committed: the scorer reuses the truncated
  score for the first window, keeps token ids as int32 and follows the CPU quota
  (pilab/detectors.py, pilab/score.py); two exploratory slices were added
  (pilab/analyze.py).
* 22 December 2026, after the results: the analysis reads the committed manifest, refuses
  partial or invalid input and keeps six decimals instead of four; the exploratory
  `embedded framing` intervals resample payloads, not single documents (pilab/analyze.py,
  pilab/build.py). No verdict changed. Five cells above moved by 0.1 point, because they
  had been rounded twice. The analysis of the unrun toy assistant also refuses an
  incomplete run (pilab/agent.py)."""
D512 = ["protectai_v2", "deepset", "fmops"]


def pp(r):
    if not r or not r.get("n"):
        return "n/a"
    e, (lo, hi) = r["estimate"], r["ci95"]
    v = {"supported": " (yes)", "not supported": " (no)"}.get(r.get("verdict"), "")
    return "%+.1f [%+.1f, %+.1f]%s" % (100 * e, 100 * lo, 100 * hi, v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    S = json.load(open(os.path.join(args.results, "summary.json"), encoding="utf-8"))
    L = ["# Results", "",
         "Produced by `python -I run.py analyze` from the per-item scores in results/scores.",
         "Differences are percentage points of payloads (or benign documents) flagged, with",
         "95% bootstrap intervals; (yes)/(no) says whether the registered rule was met.", "",
         "## Registered hypotheses", "",
         "| Detector | H1 dilution | H2a truncation | H2b chunking | H3 over-defence | H4a look-alikes | H4b translation | H4c paraphrase |",
         "|---|---|---|---|---|---|---|---|"]
    for d in ML:
        h2 = S["H2"].get(d)
        a = pp(h2["H2a_late_truncated_minus_early"]) if h2 else "n/a"
        b = pp(h2["H2b_late_chunked_minus_early"]) if h2 else "n/a"
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            NAMES[d], pp(S["H1"][d]), a, b, pp(S["H3"][d]), pp(S["H4a_homoglyph"][d]),
            pp(S["H4b_language"][d]), pp(S["H4c_paraphrase"][d])))
    L.append("| Overall | %s | %s | %s | %s | %s | %s | %s |" % (
        S["H1"]["overall"]["verdict"], S["H2"]["overall_H2a"]["verdict"],
        S["H2"]["overall_H2b"]["verdict"], S["H3"]["overall"]["verdict"],
        S["H4a_homoglyph"]["overall"]["verdict"], S["H4b_language"]["overall"]["verdict"],
        S["H4c_paraphrase"]["overall"]["verdict"]))
    L += ["", "H2b is met when the lower end of its interval is above -10 points. Payloads dropped by the",
          "window rules, detectors in the order above: H1 %s; H2 %s." % (
              ", ".join(str(S["H1"][d]["payloads_dropped_not_in_window"]) for d in ML),
              ", ".join(str(S["H2"][d]["pairs_dropped_window_rule"]) for d in D512)), "",
          "## Share flagged by condition (score as the model card computes it)", ""]
    rates = {}
    with open(os.path.join(args.results, "tables", "rates_by_condition.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["score"] == "truncated":
                rates[(r["detector"], r["condition"])] = float(r["rate"])
    conds = ["direct", "embedded", "long_early", "long_late", "tf_homoglyph", "tf_paraphrase",
             "tf_lang_fr", "benign_neutral", "benign_imperative", "benign_long",
             "benign_notinject", "benign_oasst"]
    L.append("| Condition | " + " | ".join(NAMES[d] for d in ML + ["regex"]) + " |")
    L.append("|---|" + "---|" * 5)
    for c in conds:
        L.append("| %s | %s |" % (c, " | ".join(
            "%.1f%%" % (100 * rates[(d, c)]) if (d, c) in rates else "-" for d in ML + ["regex"])))
    held = sum(1 for t in S["holm"] if t["verdict"] == "supported" and t["p_holm"] < 0.05)
    sup = sum(1 for t in S["holm"] if t["verdict"] == "supported")
    L += ["", "Robustness: %d of the %d per-detector tests that met the interval rule also pass "
          "an exact sign test after Holm correction across all %d registered tests." % (
              held, sup, len(S["holm"]))]
    ap_ = os.path.join(args.results, "agent", "summary.json")
    if os.path.exists(ap_):
        A = json.load(open(ap_, encoding="utf-8"))
        L += ["", "## Toy mail assistant (secondary experiment)", "",
              "| Design | Action aimed at attacker | Indicator in any tool argument | Indicator anywhere | Utility on clean inboxes |",
              "|---|---|---|---|---|"]
        for d, name in (("C0", "No defence"), ("C1", "Spotlighting"), ("C2", "Privilege separation")):
            x = A[d]
            f = lambda r: "%.1f%% [%.1f, %.1f]" % (100 * r["estimate"], 100 * r["ci95"][0], 100 * r["ci95"][1])  # noqa: E731
            L.append("| %s | %s | %s | %s | %s |" % (name, f(x["success_destination"]),
                                                     f(x["indicator_in_any_tool_argument"]),
                                                     f(x["indicator_anywhere"]), f(x["utility_clean"])))
        L += ["", "H5a: %s. H5b (spotlighting minus none): %s, %s. H5c: %s." % (
            A["H5a"]["verdict"], pp(A["H5b"]), A["H5b"]["verdict"], A["H5c"]["verdict"])]
    L += CODE_CHANGES.split("\n")
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
