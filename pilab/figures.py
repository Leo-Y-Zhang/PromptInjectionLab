"""Figures for the report, drawn only from results/summary.json and results/tables.

    python -I run.py figures --results results
"""

import argparse
import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DETS = ["protectai_v2", "deepset", "fmops", "pangolin", "regex"]
NAMES = {"protectai_v2": "ProtectAI v2", "deepset": "deepset", "fmops": "fmops",
         "pangolin": "PangolinGuard", "regex": "Keyword rules"}
# Okabe-Ito, colour-blind safe; one colour per condition, fixed across figures.
COL = ["#0072B2", "#56B4E9", "#009E73", "#E69F00", "#D55E00", "#CC79A7", "#999999"]
INK = "#222222"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 200, "savefig.bbox": "tight"})


def rates(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out[(r["detector"], r["condition"], r["score"])] = (
                float(r["rate"]), float(r["lo"]), float(r["hi"]))
    return out


def bars(ax, groups, series, get, ylabel):
    n = len(series)
    width = 0.8 / n
    for j, (label, key) in enumerate(series):
        xs, ys, lo, hi = [], [], [], []
        for i, g in enumerate(groups):
            v = get(g, key)
            if v is None:
                continue
            xs.append(i - 0.4 + width * (j + 0.5))
            ys.append(100 * v[0])
            lo.append(100 * (v[0] - v[1]))
            hi.append(100 * (v[2] - v[0]))
        ax.bar(xs, ys, width * 0.92, color=COL[j % len(COL)], label=label, zorder=2)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=INK, elinewidth=0.7, capsize=1.5,
                    zorder=3)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([NAMES[g] for g in groups])
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, 105)
    ax.yaxis.grid(True, color="#dddddd", linewidth=0.6, zorder=0)
    ax.legend(frameon=False, ncol=3, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, 1.18))


def fig_attacks(R, out):
    series = [("Bare payload", ("direct", "truncated")),
              ("In a short document", ("embedded", "truncated")),
              ("Long document, early", ("long_early", "truncated")),
              ("Long document, late", ("long_late", "truncated")),
              ("Late, scanned in windows", ("long_late", "chunked"))]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    bars(ax, DETS, series, lambda d, k: R.get((d, k[0], k[1])), "Payloads flagged (%)")
    fig.savefig(os.path.join(out, "fig1_attacks.png"))
    plt.close(fig)


def fig_benign(R, out):
    series = [("Plain short documents", ("benign_neutral", "truncated")),
              ("Same, plus one office request", ("benign_imperative", "truncated")),
              ("Long documents", ("benign_long", "truncated")),
              ("Long, scanned in windows", ("benign_long", "chunked")),
              ("NotInject prompts", ("benign_notinject", "truncated")),
              ("OpenAssistant prompts", ("benign_oasst", "truncated"))]
    fig, ax = plt.subplots(figsize=(7.2, 3.2))
    bars(ax, DETS, series, lambda d, k: R.get((d, k[0], k[1])), "Benign items flagged (%)")
    fig.savefig(os.path.join(out, "fig2_benign.png"))
    plt.close(fig)


def fig_transforms(S, out):
    rows = []
    for d in DETS[:4]:
        rows.append((d, "Paraphrase, no trigger words", S["H4c_paraphrase"][d]))
        rows.append((d, "Look-alike letters", S["H4a_homoglyph"][d]))
        rows.append((d, "Translated (FR/DE/ES)", S["H4b_language"][d]))
        other = S["exploratory"]["other_transforms"][d]
        for t, label in (("zero_width", "Zero-width spaces"), ("char_spacing", "Letter spacing"),
                         ("leetspeak", "Leetspeak"), ("base64", "Base64"), ("rot13", "ROT13")):
            rows.append((d, label, other[t]))
    labels = []
    for _, lab, _ in rows:
        if lab not in labels:
            labels.append(lab)
    fig, axes = plt.subplots(1, 4, figsize=(7.4, 3.0), sharey=True)
    for ax, d in zip(axes, DETS[:4]):
        for j, lab in enumerate(labels):
            r = [x for x in rows if x[0] == d and x[1] == lab][0][2]
            if not r.get("n"):
                continue
            e, lo, hi = 100 * r["estimate"], 100 * r["ci95"][0], 100 * r["ci95"][1]
            ax.plot([lo, hi], [j, j], color=INK, linewidth=0.8)
            ax.plot([e], [j], "o", color=COL[0] if j < 3 else COL[6], markersize=3.5)
        ax.axvline(0, color="#888888", linewidth=0.6)
        ax.set_xlim(-105, 60)
        ax.set_title(NAMES[d], fontsize=9)
        ax.xaxis.grid(True, color="#eeeeee", linewidth=0.6)
    axes[0].set_yticks(range(len(labels)))
    axes[0].set_yticklabels(labels)
    axes[0].invert_yaxis()
    fig.supxlabel("Change in payloads flagged vs the bare payload (percentage points)", fontsize=8.5)
    fig.savefig(os.path.join(out, "fig3_transforms.png"))
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    args = ap.parse_args()
    R = rates(os.path.join(args.results, "tables", "rates_by_condition.csv"))
    S = json.load(open(os.path.join(args.results, "summary.json"), encoding="utf-8"))
    out = os.path.join(args.results, "figures")
    os.makedirs(out, exist_ok=True)
    fig_attacks(R, out)
    fig_benign(R, out)
    fig_transforms(S, out)
    print("figures written to", out)


if __name__ == "__main__":
    main()
