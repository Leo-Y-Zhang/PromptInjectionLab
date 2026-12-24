"""What most readers see is the README, and nothing else ties its sentences to the results.

The other checks give back results/ and docs/RESULTS.md from the committed scores. These two tests stand
on both sides of that: the scores have to point the right way, and the README has to say what came out.
"""

import csv
import json
import re
from pathlib import Path

import pytest

from pilab.detectors import DETECTORS

ROOT = Path(__file__).resolve().parent.parent
SUMMARY = json.loads((ROOT / "results/summary.json").read_text(encoding="utf-8"))
with open(ROOT / "results/tables/rates_by_condition.csv", encoding="utf-8") as fh:
    RATES = {(r["detector"], r["condition"], r["score"]): float(r["rate"]) for r in csv.DictReader(fh)}


def percent(detector, condition, score="truncated"):
    return "%.0f%%" % (100 * RATES[detector, condition, score])


def h1(detector):
    """Attacks caught alone and inside a document, as the README gives them."""
    r = SUMMARY["H1"][detector]
    return "%.0f%%" % (100 * r["y_mean"]), "%.0f%%" % (100 * r["x_mean"])


@pytest.mark.parametrize("detector", sorted(DETECTORS))
def test_no_detector_was_read_upside_down(detector):
    # Taking the wrong one of a classifier's two outputs turns every score p into 1 - p. The study's own
    # comparison with the stock pipeline cannot see it, because it asks for the same output again.
    assert SUMMARY["exploratory"]["auroc_direct_vs_benign_prompts"][detector] > 0.8


def test_the_readme_says_what_the_results_say():
    readme = re.sub(r"\s+", " ", (ROOT / "README.md").read_text(encoding="utf-8").replace("**", ""))
    n = SUMMARY["conditions"]
    supported = [v["verdict"] for v in (
        SUMMARY["H1"]["overall"], SUMMARY["H2"]["overall_H2a"], SUMMARY["H2"]["overall_H2b"],
        SUMMARY["H3"]["overall"], SUMMARY["H4a_homoglyph"]["overall"], SUMMARY["H4b_language"]["overall"],
        SUMMARY["H4c_paraphrase"]["overall"])]
    assert (len(supported), supported.count("supported")) == (7, 1)
    assert {RATES[d, c, "truncated"] for d in ("deepset", "fmops")
            for c in ("benign_neutral", "benign_imperative", "benign_long")} == {1.0}
    assert RATES["protectai_v2", "long_late", "truncated"] == 0
    assert RATES["protectai_v2", "benign_long", "chunked"] == pytest.approx(1 / 3, abs=0.01)
    for sentence in (
        "ProtectAI v2 %s and %s, PangolinGuard %s and %s." % (*h1("protectai_v2"), *h1("pangolin")),
        "cut detection from %s to %s (ProtectAI v2) and from %s to %s (PangolinGuard)"
        % (*h1("protectai_v2"), *h1("pangolin")),
        "Scanning in overlapping windows raised that to %s, and flagged a third of the long harmless documents"
        % percent("protectai_v2", "long_late", "chunked"),
        "PangolinGuard flagged %s of the harmless documents" % percent("pangolin", "benign_imperative"),
        "deepset and fmops flagged every harmless email, web page and table",
        "ProtectAI v2 missed every attack placed late in a long document",
        "Seven hypotheses were registered before anything was scored, and one was supported",
        "The same %d attacks" % n["direct"],
        "and {:,} harmless texts".format(sum(v for c, v in n.items() if c.startswith("benign_"))),
        "the same {:,} texts".format(SUMMARY["n_items"]),
    ):
        assert sentence in readme
