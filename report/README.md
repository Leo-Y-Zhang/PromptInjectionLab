# Report

`build_report.py` writes `report.html` from `results/` (summary.json, tables,
figures and, when present, agent/summary.json). The prose lives in
`report_text.py` (fixed sections) and `results_text.py` (results and discussion);
every number is read from the results files at build time.

To make the PDF, print the HTML with a Chromium-based browser in headless mode and
switch the browser's own header and footer off (otherwise it stamps the local file
path on every page). Page numbers come from the page's CSS.

```
python report/build_report.py --results results --out report/report.html
msedge --headless=new --no-pdf-header-footer --print-to-pdf=report.pdf report/report.html
```
