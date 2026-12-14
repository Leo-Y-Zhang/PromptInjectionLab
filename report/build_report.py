"""Build the report HTML from results/summary.json, results/tables and the figures.

    python report/build_report.py --results results --out report/report.html

Every number in the report is read from the results files here, so the text and
the analysis cannot drift apart. The HTML is printed to PDF with Edge or Chrome
headless (see report/README.md).
"""

import argparse
import base64
import csv
import html
import json
import os

NAMES = {"protectai_v2": "ProtectAI v2", "deepset": "deepset", "fmops": "fmops",
         "pangolin": "PangolinGuard", "regex": "keyword rules"}
ML = ["protectai_v2", "deepset", "fmops", "pangolin"]
D512 = ["protectai_v2", "deepset", "fmops"]


def pct(x, nd=0):
    return ("%." + str(nd) + "f%%") % (100 * x)


def pp(x):
    v = 100 * x
    return ("+%.0f" % v if v > 0.5 else "%.0f" % v) + " points"


def ci(r, kind="pct"):
    lo, hi = r["ci95"]
    if kind == "pct":
        return "%s (95%% CI %s to %s)" % (pct(r["estimate"]), pct(lo), pct(hi))
    return "%s (95%% CI %+.0f to %+.0f)" % (pp(r["estimate"]), 100 * lo, 100 * hi)


def img(path):
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


def rates(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out[(r["detector"], r["condition"], r["score"])] = r
    return out


def cell(R, d, cond, score="truncated"):
    r = R.get((d, cond, score))
    if r is None:
        return "-"
    return "%s<br><span class=ci>%s-%s</span>" % (pct(float(r["rate"])), pct(float(r["lo"])),
                                                  pct(float(r["hi"])))


def table(head, rows, cls=""):
    h = "".join("<th>%s</th>" % c for c in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows)
    return "<table class='%s'><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (cls, h, b)


CSS = """
@page { size: A4; margin: 20mm 19mm 20mm 19mm;
  @bottom-center { content: counter(page); font: 9pt 'Segoe UI', sans-serif; color: #555; } }
@page :first { @bottom-center { content: none; } }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.4pt; line-height: 1.45;
  color: #1b1b1b; }
h1 { font-family: 'Segoe UI', sans-serif; font-size: 21pt; margin: 0 0 4pt; line-height: 1.15; }
h2 { font-family: 'Segoe UI', sans-serif; font-size: 13pt; margin: 16pt 0 5pt;
  border-bottom: 0.6pt solid #bbb; padding-bottom: 2pt; break-after: avoid; }
h3 { font-family: 'Segoe UI', sans-serif; font-size: 10.8pt; margin: 11pt 0 3pt; break-after: avoid; }
p { margin: 0 0 7pt; text-align: justify; hyphens: auto; }
.meta { font-family: 'Segoe UI', sans-serif; color: #444; font-size: 10pt; margin-bottom: 12pt; }
.abstract { border-left: 2.5pt solid #0072B2; padding: 4pt 0 4pt 10pt; margin: 6pt 0 12pt;
  background: #f5f8fb; }
table { border-collapse: collapse; width: 100%; font-family: 'Segoe UI', sans-serif;
  font-size: 8.4pt; margin: 6pt 0 9pt; break-inside: avoid; }
th { text-align: left; border-bottom: 0.8pt solid #333; padding: 3pt 4pt; vertical-align: bottom; }
td { border-bottom: 0.4pt solid #ddd; padding: 3pt 4pt; vertical-align: top; }
.ci { color: #666; font-size: 7.4pt; }
figure { margin: 8pt 0 10pt; break-inside: avoid; }
figure img { width: 100%; }
figcaption { font-family: 'Segoe UI', sans-serif; font-size: 8.4pt; color: #333; margin-top: 3pt; }
.small { font-size: 8.8pt; }
.refs p { font-size: 8.6pt; text-align: left; margin-bottom: 3pt; padding-left: 12pt; text-indent: -12pt; }
code { font-family: Consolas, monospace; font-size: 8.8pt; }
.verdict { font-family: 'Segoe UI', sans-serif; font-weight: 600; }
"""


def build(res_dir, sections):
    body = "\n".join(sections)
    return ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<title>Prompt Injection: What Open Detectors Miss</title><style>%s</style></head>"
            "<body>%s</body></html>") % (CSS, body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    S = json.load(open(os.path.join(args.results, "summary.json"), encoding="utf-8"))
    R = rates(os.path.join(args.results, "tables", "rates_by_condition.csv"))
    agent_path = os.path.join(args.results, "agent", "summary.json")
    A = json.load(open(agent_path, encoding="utf-8")) if os.path.exists(agent_path) else None
    from report_text import sections  # noqa: E402  (the prose, written after the results)
    html_text = build(args.results, sections(S, R, A, args.results, helpers=globals()))
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html_text)
    print("wrote", args.out, len(html_text))


if __name__ == "__main__":
    main()
